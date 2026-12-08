import logging
import asyncio
from typing import List

from agents.base import PipelineStage
from graph.legal_graph import legal_graph
from models.schemas import Citation, RetrievalInput, RetrievalOutput
from rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)


class RetrievalAgentStage(PipelineStage):
    """Search the local statute corpus and add related curated graph material."""

    @property
    def stage_id(self) -> str:
        return "retrieval"

    @property
    def stage_name(self) -> str:
        return "Hybrid Retrieval & Legal Knowledge Graph"

    async def process(self, input_data: RetrievalInput) -> RetrievalOutput:
        intake = input_data.intake
        store = get_vector_store()
        citations: List[Citation] = []
        seed_graph = {}

        # The source search and entity-led graph lookup are independent and run
        # concurrently. A second graph pass below follows any retrieved articles.
        async def search_sources():
            return await asyncio.to_thread(store.search, intake.normalized_query, 6)

        async def search_graph_seeds():
            return await asyncio.to_thread(
                legal_graph.query_graph_context,
                intake.identified_sections,
                intake.entities,
            )

        try:
            results, seed_graph = await asyncio.gather(search_sources(), search_graph_seeds())
            for result in results:
                source_id = str(result.get("source_id") or result.get("article_number") or "Legal source")
                section_or_article = str(result.get("section_or_article") or result.get("article_number") or "")
                citations.append(Citation(
                    source_id=source_id,
                    title=f"{result.get('act_name', 'Indian law')}: {result.get('title', source_id)}",
                    act_name=str(result.get("act_name") or "Indian law"),
                    section_or_article=section_or_article,
                    text_snippet=str(result.get("text") or "")[:1000],
                    relevance_score=float(result.get("relevance_score", 0.0)),
                    source_type=str(result.get("source_type") or "curated_source"),
                    retrieval_method=f"{result.get('retrieval_mode', 'hybrid')}:{result.get('dense_backend', 'unknown')}",
                    sparse_score=float(result.get("sparse_score", 0.0)),
                    dense_score=float(result.get("dense_score", 0.0)),
                ))
        except Exception:
            logger.exception("Hybrid retrieval failed; returning an empty evidence set")

        graph_data = await asyncio.to_thread(
            legal_graph.query_graph_context,
            [citation.source_id for citation in citations],
            intake.entities,
        )
        for key in ("precedents", "overrulings", "related_articles", "doctrines"):
            seen = {str(item.get("case_id") or item.get("name") or item.get("id") or item) for item in graph_data.get(key, [])}
            for item in seed_graph.get(key, []):
                identity = str(item.get("case_id") or item.get("name") or item.get("id") or item)
                if identity not in seen:
                    graph_data.setdefault(key, []).append(item)
                    seen.add(identity)
        graph_summary = legal_graph.format_graph_context_string(graph_data)

        for precedent in graph_data.get("precedents", [])[:3]:
            citations.append(Citation(
                source_id=str(precedent.get("case_id") or "curated_precedent"),
                title=f"Curated precedent: {precedent.get('name', 'Unnamed case')}",
                act_name="Curated legal knowledge graph",
                section_or_article="Precedent",
                text_snippet=(
                    f"{precedent.get('summary', '')} Relationship: "
                    f"{precedent.get('relation', 'RELATES_TO')} ({precedent.get('note', '')})"
                )[:1000],
                relevance_score=0.0,
                source_type="curated_graph_summary",
                retrieval_method="knowledge_graph",
            ))

        return RetrievalOutput(retrieved_documents=citations, graph_context=graph_summary)
