from typing import List
from models.schemas import ExplainabilityInput, ExplainabilityOutput
from agents.base import PipelineStage

class ExplainabilityEngineStage(PipelineStage):
    """
    Stage 8: Explainability Engine
    Produces a transparent human-readable audit trail:
    - Step-by-step reasoning chain
    - Explicit list of all cited constitutional provisions and case precedents
    - Plain-language explanation for non-lawyers
    """

    @property
    def stage_id(self) -> str:
        return "explainability"

    @property
    def stage_name(self) -> str:
        return "Explainability Engine"

    async def process(self, input_data: ExplainabilityInput) -> ExplainabilityOutput:
        analysis = input_data.reasoning.analysis
        docs = input_data.retrieval.retrieved_documents
        
        # 1. List the source records returned by retrieval.
        cited_sources = [d.title for d in docs]
        
        # 2. Step-by-step reasoning trace
        steps = [
            f"Step 1 (Issue Identification): Identified legal question as '{analysis.issue}'",
            f"Step 2 (Rule Retrieval): Retrieved local source records: {', '.join([d.source_id for d in docs[:3]]) or 'none'}",
            "Step 3 (Source limits): The local index is selective; current primary sources and case status were not independently checked.",
            f"Step 4 (Application): The analysis considered the available query facts: '{analysis.application[:140]}...'",
            f"Step 5 (Conclusion): Preliminary conclusion for human review: '{analysis.conclusion[:120]}...'"
        ]

        source_summary = ", ".join(d.source_id for d in docs[:2]) or "no sufficiently relevant local sources"
        plain_language = (
            f"This is a preliminary Indian-law research result for: '{analysis.issue}'. "
            f"The pipeline found {source_summary}. Check those records against current official sources and the full facts. "
            f"Conclusion for review: {analysis.conclusion}"
        )

        return ExplainabilityOutput(
            reasoning_steps=steps,
            plain_language_summary=plain_language,
            key_articles_cited=cited_sources
        )
