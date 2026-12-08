import re
from typing import Any

from agents.base import PipelineStage
from models.schemas import TrustInput, TrustOutput


ARTICLE_RE = re.compile(r"\b(?:article|art\.?)\s*#?\s*(\d+[a-z]?)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"\b(?:section|sec\.?)\s*#?\s*(\d+[a-z]?(?:\(\d+[a-z]?\))?)\b", re.IGNORECASE)
CASE_RE = re.compile(
    r"\b((?:[A-Z][A-Za-z.'&-]*\s+){1,6}v\.?\s+(?:[A-Z][A-Za-z.'&-]*\s*){1,6}(?:\(\d{4}\))?)"
)
TOKEN_RE = re.compile(r"[a-z0-9]{4,}", re.IGNORECASE)
STOPWORDS = {
    "that", "this", "with", "from", "into", "under", "where", "when", "what", "which", "their", "there",
    "have", "been", "being", "must", "should", "would", "could", "about", "after", "before", "between",
    "legal", "law", "case", "court", "issue", "rule", "application", "conclusion", "indian", "person",
}


def _normal(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _extract_references(text: str) -> list[tuple[str, str]]:
    refs = [("article", value) for value in ARTICLE_RE.findall(text)]
    refs.extend(("section", value) for value in SECTION_RE.findall(text))
    unique: dict[tuple[str, str], None] = {}
    for kind, value in refs:
        unique[(kind, _normal(value))] = None
    return list(unique)


class TrustEvaluationStage(PipelineStage):
    """Audit cited provisions against retrieved source metadata and text.

    The output is a deterministic evidence signal. It is not calibrated to predict
    legal correctness and does not replace lawyer review or primary-source checks.
    """

    @property
    def stage_id(self) -> str:
        return "trust"

    @property
    def stage_name(self) -> str:
        return "Evidence & Citation Verification"

    async def process(self, input_data: TrustInput) -> TrustOutput:
        analysis = input_data.reasoning.analysis
        documents = input_data.retrieval.retrieved_documents
        analysis_text = "\n".join((
            analysis.rule,
            analysis.application,
            analysis.conclusion,
            analysis.defense_strategy or "",
            analysis.prosecution_strengths or "",
            " ".join(
                f"{section.get('act', '')} {section.get('section', '')} {section.get('title', '')}"
                for section in input_data.reasoning.applicable_sections
            ),
            " ".join(
                f"{item.title} {item.description} {item.statutory_basis} {item.tactical_advantage}"
                for item in input_data.reasoning.breakthroughs
            ),
        ))

        citation_checks: list[dict[str, Any]] = []
        refs = _extract_references(analysis_text)
        for kind, value in refs:
            normalized_ref = _normal(value)
            supports: list[str] = []
            for document in documents:
                structured_refs = _extract_references(document.section_or_article)
                document_text = " ".join((
                    document.source_id,
                    document.title,
                    document.act_name,
                    document.section_or_article,
                    document.text_snippet,
                ))
                matching_structured = (kind, normalized_ref) in structured_refs
                matching_text = (kind, normalized_ref) in _extract_references(document_text)
                if matching_structured or matching_text:
                    supports.append(document.source_id)
            citation_checks.append({
                "reference": f"{kind.title()} {value}",
                "verified": bool(supports),
                "supporting_source_ids": sorted(set(supports)),
            })

        known_case_sources = [
            document for document in documents
            if document.source_type == "curated_graph_summary" or " v. " in document.title or " v " in document.title
        ]
        for match in CASE_RE.finditer(analysis_text):
            case_name = match.group(1).strip()
            normalized_case = _normal(case_name)
            supports = [
                document.source_id for document in known_case_sources
                if normalized_case in _normal(document.title + " " + document.text_snippet)
                or _normal(document.title) in normalized_case
            ]
            citation_checks.append({
                "reference": case_name,
                "verified": bool(supports),
                "supporting_source_ids": sorted(set(supports)),
            })

        verified = sum(1 for check in citation_checks if check["verified"])
        unverified = len(citation_checks) - verified
        citation_precision = (100.0 * verified / len(citation_checks)) if citation_checks else 0.0

        source_tokens = {
            token.casefold()
            for document in documents
            for token in TOKEN_RE.findall(" ".join((document.title, document.text_snippet)))
            if token.casefold() not in STOPWORDS
        }
        analysis_tokens = {
            token.casefold()
            for token in TOKEN_RE.findall(analysis_text)
            if token.casefold() not in STOPWORDS
        }
        overlap = len(analysis_tokens & source_tokens) / len(analysis_tokens) if analysis_tokens else 0.0
        evidence_overlap = min(100.0, overlap * 100.0)
        if citation_checks:
            source_grounding = 0.7 * citation_precision + 0.3 * evidence_overlap
        else:
            source_grounding = 0.35 * evidence_overlap
        source_grounding = round(max(0.0, min(100.0, source_grounding)), 1)
        hallucination_risk = round(100.0 - source_grounding, 1)

        jurisdictional_relevance = {
            "in_scope": 100.0,
            "uncertain": 65.0,
            "out_of_scope": 0.0,
        }.get(input_data.scope_status, 50.0)
        overall_score = round(source_grounding * 0.8 + jurisdictional_relevance * 0.2, 1)
        confidence = "high" if overall_score >= 85 and unverified == 0 else (
            "medium" if overall_score >= 55 and unverified == 0 else "low"
        )

        return TrustOutput(
            overall_score=overall_score,
            source_grounding=source_grounding,
            hallucination_risk=hallucination_risk,
            jurisdictional_relevance=jurisdictional_relevance,
            confidence_level=confidence,
            citation_precision=round(citation_precision, 1),
            verified_citations=verified,
            unverified_citations=unverified,
            citation_checks=citation_checks,
            evaluation_method="rule_based_reference_check_v1",
            score_note=(
                "Heuristic evidence signal from source text overlap and explicit citation checks; "
                "not a calibrated probability of legal correctness."
            ),
        )
