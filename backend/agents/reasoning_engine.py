import json
from models.schemas import ReasoningInput, ReasoningOutput, IRACAnalysis
from agents.base import PipelineStage
from agents.breakthrough_engine import breakthrough_engine
from rag.indian_statutes import search_applicable_sections
from llm.provider import get_llm_provider

class LegalReasoningEngineStage(PipelineStage):
    """
    Stage 6 & 7: Foundation Model & Legal Reasoning Engine
    Executes structured IRAC (Issue, Rule, Application, Conclusion) analysis,
    maps all applicable statutory sections (BNS/IPC, BNSS/CrPC, BSA, Constitution),
    and discovers tactical case breakthroughs.
    """

    @property
    def stage_id(self) -> str:
        return "reasoning"

    @property
    def stage_name(self) -> str:
        return "Legal Reasoning & Breakthroughs Engine"

    async def process(self, input_data: ReasoningInput) -> ReasoningOutput:
        intake = input_data.intake
        retrieval = input_data.retrieval
        
        # 1. Search applicable statutory sections from Indian Law Database
        matched_statutes = search_applicable_sections(intake.normalized_query)
        applicable_sections_formatted = [
            {
                "act": s["act"],
                "section": s["bns_section"],
                "ipc_equivalent": s.get("ipc_equivalent", "N/A"),
                "title": s["title"],
                "bailable": s.get("bailable", "N/A"),
                "punishment": s.get("punishment", "N/A")
            }
            for s in matched_statutes
        ]

        # 2. Extract strategic case breakthroughs (hybrid: keyword + AI enrichment)
        breakthroughs = await breakthrough_engine.analyze_breakthroughs_async(intake, retrieval)

        # 3. Format citations
        citations_text = "\n\n".join([
            f"[{c.source_id}] {c.title}\n{c.text_snippet}"
            for c in retrieval.retrieved_documents
        ])
        
        system_prompt = (
            "You are a Senior Indian Constitutional Law Advocate and Criminal Defense Strategist. "
            "Perform a rigorous IRAC analysis and provide strategic legal breakthroughs for the case. "
            "STRICT GROUNDING: Rely strictly on Indian statutes (BNS/IPC, BNSS/CrPC, BSA) and constitutional jurisprudence. "
            "Return JSON matching:\n"
            "{\n"
            '  "issue": "Precise legal question presented",\n'
            '  "rule": "Governing statutory sections and landmark Supreme Court precedents",\n'
            '  "application": "Application of legal principles, tests (proportionality, arbitrariness, procedural notice)",\n'
            '  "conclusion": "Clear grounded legal answer",\n'
            '  "defense_strategy": "Concrete tactical steps for advocate/client to defend or pursue relief",\n'
            '  "prosecution_strengths": "Vulnerabilities or counter-arguments from the opposing side"\n'
            "}"
        )
        
        user_prompt = (
            f"Query/Case Details: {intake.normalized_query}\n"
            f"Persona: {intake.persona.value.upper()}\n"
            f"Domain: {intake.domain}\n"
            f"Statutory References: {', '.join([s['section'] for s in applicable_sections_formatted])}\n\n"
            f"--- STATUTES & PRECEDENTS ---\n{citations_text}\n\n"
            f"--- KNOWLEDGE GRAPH CONTEXT ---\n{retrieval.graph_context}\n\n"
            "Produce the IRAC analysis JSON."
        )

        llm = get_llm_provider()
        raw_response = await llm.generate_text(user_prompt, system_prompt=system_prompt, temperature=0.1)
        
        try:
            cleaned = raw_response.strip()
            if "```json" in cleaned:
                cleaned = cleaned.split("```json")[1].split("```")[0].strip()
            elif "```" in cleaned:
                cleaned = cleaned.split("```")[1].split("```")[0].strip()
            data = json.loads(cleaned)
            irac = IRACAnalysis(
                issue=data.get("issue", f"Legal question regarding {intake.normalized_query}"),
                rule=data.get("rule", f"Governed by {', '.join([s['section'] for s in applicable_sections_formatted[:3]])} and Indian constitutional jurisprudence."),
                application=data.get("application", "The action must satisfy the test of non-arbitrariness, proportionality, and statutory procedural safeguards."),
                conclusion=data.get("conclusion", "Actionable grounds exist under the governing statutory framework."),
                defense_strategy=data.get("defense_strategy", "Invoke procedural non-compliance and seek interim relief / quashing."),
                prosecution_strengths=data.get("prosecution_strengths", "Opposing party may contend prima facie statutory violations.")
            )
        except Exception:
            source_citations = retrieval.retrieved_documents[:4]
            if source_citations:
                source_refs = [
                    f"{citation.section_or_article or citation.source_id} ({citation.source_id})"
                    for citation in source_citations
                ]
                rule_text = (
                    "Local prototype sources available for review: "
                    + ", ".join(source_refs)
                    + ". The underlying primary text and its current status must be checked before relying on it."
                )
                application_text = (
                    "The indexed material can support preliminary issue spotting, but the facts and procedural history "
                    "are incomplete. Compare the cited source text with the user's documents and current primary law."
                )
                conclusion_text = (
                    "The available sources are insufficient for a definitive legal conclusion. A qualified Indian-law "
                    "practitioner should verify the applicable provisions and facts."
                )
            else:
                rule_text = "No sufficiently relevant local source was retrieved for this query."
                application_text = "Without a supporting source and complete facts, no legal rule should be inferred."
                conclusion_text = "The prototype cannot provide a grounded conclusion from the available material."
            irac = IRACAnalysis(
                issue=f"What Indian-law rules may apply to: {intake.normalized_query}",
                rule=rule_text,
                application=application_text,
                conclusion=conclusion_text,
                defense_strategy="Have counsel compare the retrieved material with the current official statute, binding decisions, and case-specific facts.",
                prosecution_strengths="Not assessed: no reliable model-generated adversarial analysis was available.",
            )

        return ReasoningOutput(
            analysis=irac,
            applicable_sections=applicable_sections_formatted,
            breakthroughs=breakthroughs
        )
