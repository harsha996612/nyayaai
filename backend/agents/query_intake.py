import re
from typing import List

from agents.base import PipelineStage
from models.schemas import QueryIntakeInput, QueryIntakeOutput


FOREIGN_JURISDICTION_PATTERNS = (
    r"\b(?:united states|u\.s\.?a?\.?|usa|us law|american law|u\.k\.?|united kingdom|england|wales|scotland|"
    r"canada|ontario|australia|new zealand|singapore|hong kong|germany|german law|france|french law|"
    r"japan|texas|california|new york|florida|illinois|massachusetts|washington state)\b"
)
LEGAL_SIGNAL = re.compile(
    r"\b(?:law|legal|court|judge|judgment|lawyer|advocate|police|arrest|detain|detention|fir|bail|"
    r"constitution|constitutional|article\s+\d+|section\s+\d+|sec\.?\s*\d+|act\s+\d+|statute|"
    r"bns|bnss|ipc|crpc|bsa|pocso|ndps|pmla|it act|"
    r"rights?|contract|agreement|tenant|landlord|employer|employee|wages|fraud|theft|murder|crime|"
    r"complaint|notice|summons|petition|appeal|trial|evidence|injunction|divorce|custody|property|"
    r"consumer|sue|dispute|tax|copyright|patent|trademark)\b",
    re.IGNORECASE,
)


class LegalQueryIntakeStage(PipelineStage):
    """Normalize a query, identify its subject, and state the system's scope."""

    @property
    def stage_id(self) -> str:
        return "intake"

    @property
    def stage_name(self) -> str:
        return "Legal Query Intake"

    async def process(self, query_input: QueryIntakeInput) -> QueryIntakeOutput:
        raw_text = query_input.raw_query.strip()
        if query_input.document_attachments:
            raw_text += "\n" + "\n".join(query_input.document_attachments)
        normalized = re.sub(r"\s+", " ", raw_text).strip()
        lower = normalized.casefold()

        if any(w in lower for w in ["marriage", "divorce", "custody", "maintenance", "succession", "will", "hindu", "muslim", "498a", "dowry"]):
            domain = "Family & Personal Law"
        elif any(w in lower for w in ["murder", "theft", "fir", "police", "arrest", "bail", "ipc", "crpc", "bns", "bnss", "remand", "custody", "detain", "detention", "crime"]):
            domain = "Criminal Law & Procedure"
        elif any(w in lower for w in ["consumer", "deficiency of service", "consumer forum"]):
            domain = "Consumer Law"
        elif any(w in lower for w in ["evidence", "admissible", "admissibility", "bsa", "65b"]):
            domain = "Evidence Law"
        elif any(w in lower for w in ["cyber", "phishing", "hacking", "online fraud", "identity theft"]):
            domain = "Cyber & Criminal Law"
        elif any(w in lower for w in ["contract", "breach", "property", "rent", "tenant", "tort", "cpc", "damages", "agreement", "lease"]):
            domain = "Civil & Commercial Law"
        elif any(w in lower for w in ["company", "shares", "director", "tax", "gst", "sebi", "merger", "insolvency", "ibc", "money laundering", "pmla"]):
            domain = "Corporate & Financial Law"
        elif any(w in lower for w in ["worker", "union", "wages", "termination", "gratuity", "industrial dispute"]):
            domain = "Labor & Employment Law"
        else:
            domain = "Constitutional Law"

        entities: list[str] = []
        identified_sections: list[str] = []
        for match in re.findall(r"(?:Section|Sec\.?)\s*(\d+[A-Z]?(?:\(\d+\))?)", normalized, re.IGNORECASE):
            label = f"Section {match.upper()}"
            identified_sections.append(label)
            entities.append(label)
        for match in re.findall(r"(?:Article|Art\.?)\s*(\d+[A-Z]?)", normalized, re.IGNORECASE):
            label = f"Article {match.upper()}"
            identified_sections.append(label)
            entities.append(label)

        concepts = [
            ("fundamental rights", "Fundamental Rights (Part III)"),
            ("privacy", "Right to Privacy (Article 21)"),
            ("speech", "Freedom of Speech (Article 19)"),
            ("life", "Right to Life and Liberty (Article 21)"),
            ("arrest", "Arrest safeguards (BNSS / CrPC)"),
            ("bail", "Bail and Personal Liberty"),
            ("quash", "High Court quashing jurisdiction (BNSS / CrPC)"),
            ("default bail", "Statutory default bail (BNSS / CrPC)"),
            ("electronic evidence", "Electronic record certification (BSA / Evidence Act)"),
            ("writ", "Writ jurisdiction (Articles 32 / 226)"),
            ("habeas corpus", "Writ of habeas corpus"),
            ("mandamus", "Writ of mandamus"),
        ]
        entities.extend(label for term, label in concepts if term in lower)
        if not entities:
            entities.append("Indian legal framework")
        entities = list(dict.fromkeys(entities))

        foreign_match = re.search(FOREIGN_JURISDICTION_PATTERNS, lower)
        explicit_india = any(token in lower for token in (
            "india", "indian", "bharatiya", "bns", "bnss", "crpc", "ipc", "bsa", "fir", "supreme court of india",
        ))
        legal_signal = bool(LEGAL_SIGNAL.search(normalized))
        supported_area = domain in {
            "Constitutional Law", "Criminal Law & Procedure", "Cyber & Criminal Law", "Consumer Law", "Evidence Law",
        }
        if domain == "Family & Personal Law":
            supported_area = any(token in lower for token in ("498a", "dowry", "cruelty", "section 85"))
        if domain == "Corporate & Financial Law":
            supported_area = "pmla" in lower or "money laundering" in lower

        if foreign_match:
            scope_status = "out_of_scope"
            scope_reason = f"The query names a non-Indian jurisdiction ({foreign_match.group(0).strip()}); this prototype only indexes selected Indian legal material."
            jurisdiction = foreign_match.group(0).strip()
        elif not legal_signal:
            scope_status = "out_of_scope"
            scope_reason = "This does not appear to be a legal question. NyayaAI only handles selected Indian-law research queries."
            jurisdiction = "India"
        elif not supported_area:
            scope_status = "out_of_scope"
            scope_reason = f"{domain} is outside the legal material indexed by this prototype. The available sources are selective and incomplete."
            jurisdiction = "India"
        elif explicit_india:
            scope_status = "in_scope"
            scope_reason = "The query appears to concern Indian law and an area represented in the local source corpus."
            jurisdiction = "India"
        else:
            scope_status = "uncertain"
            scope_reason = "Jurisdiction was not stated. Any analysis assumes Indian law; specify another jurisdiction for a scoped answer."
            jurisdiction = "India (assumed)"

        return QueryIntakeOutput(
            normalized_query=normalized,
            persona=query_input.persona,
            domain=domain,
            entities=entities,
            identified_sections=identified_sections,
            has_visual_evidence=bool(query_input.image_data),
            scope_status=scope_status,
            scope_reason=scope_reason,
            jurisdiction=jurisdiction,
        )
