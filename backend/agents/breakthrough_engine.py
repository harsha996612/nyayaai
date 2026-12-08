"""
NyayaAI — Hybrid Case Breakthrough Engine
Combines:
1. Fast keyword-pattern breakthrough detection (zero latency, always runs)
2. AI-powered breakthrough discovery (LLM enrichment for case-specific angles)

Discovers: Procedural Flaws, Evidentiary Gaps, Constitutional Shields,
           Winning Precedents, Cross-Examination Angles, Quashing Grounds
"""

import json
import re
from typing import List, Optional
from models.schemas import CaseBreakthrough, QueryIntakeOutput, RetrievalOutput
from rag.indian_statutes import search_applicable_sections


ARTICLE_RE = re.compile(r"\b(?:article|art\.?)\s*#?\s*(\d+[a-z]?)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"\b(?:section|sec\.?)\s*#?\s*(\d+[a-z]?(?:\(\d+[a-z]?\))?)\b", re.IGNORECASE)
CASE_RE = re.compile(r"\b[A-Z][A-Za-z.'&-]*(?:\s+[A-Z][A-Za-z.'&-]*){0,5}\s+v\.?\s+[A-Z][A-Za-z.'&-]*(?:\s+[A-Z][A-Za-z.'&-]*){0,5}(?:\s+\(\d{4}\))?")


class CaseBreakthroughEngine:
    """
    Hybrid Legal Breakthrough & Strategy Engine.
    Phase 1 (synchronous): Rule-based pattern analysis — instant, no API call.
    Phase 2 (AI): LLM enrichment to discover case-specific angles.
    """

    # ─── Phase 1: Keyword-Pattern Breakthrough Rules ───

    def _keyword_breakthroughs(self, query_text: str) -> List[CaseBreakthrough]:
        """Create conditional issue-spotting prompts, never outcome guarantees."""
        q = query_text.casefold()
        breakthroughs: List[CaseBreakthrough] = []
        mentions_detention = any(word in q for word in ("detain", "detention", "arrest", "custody", "remand"))
        mentions_production = any(word in q for word in ("magistrate", "produce", "production", "24 hour", "24-hour"))
        if mentions_detention and mentions_production:
            breakthroughs.append(CaseBreakthrough(
                category="Constitutional Shield",
                title="Check the Article 22 production timeline",
                impact_level="Medium",
                description=(
                    "Article 22 addresses production of an arrested person before a magistrate within the constitutional "
                    "time limit, subject to its terms and exceptions. The question alone does not establish an unlawful detention."
                ),
                statutory_basis="Article 22, Constitution of India",
                tactical_advantage=(
                    "Ask counsel to verify the exact time and legal basis of arrest, production records, any remand order, "
                    "and whether a constitutional exception applies before considering a remedy."
                ),
            ))
        return breakthroughs

    @staticmethod
    def _ground_breakthroughs(
        breakthroughs: List[CaseBreakthrough], retrieval: RetrievalOutput
    ) -> List[CaseBreakthrough]:
        """Drop cards whose cited provisions or cases are absent from retrieved text."""
        source_text = "\n".join(
            f"{doc.source_id} {doc.title} {doc.act_name} {doc.section_or_article} {doc.text_snippet}"
            for doc in retrieval.retrieved_documents
        )
        known_articles = {value.casefold() for value in ARTICLE_RE.findall(source_text)}
        known_sections = {re.sub(r"[^a-z0-9]", "", value.casefold()) for value in SECTION_RE.findall(source_text)}
        known_cases = {re.sub(r"[^a-z0-9]", "", value.casefold()) for value in CASE_RE.findall(source_text)}

        grounded: List[CaseBreakthrough] = []
        for item in breakthroughs:
            card_text = " ".join((item.title, item.description, item.statutory_basis, item.tactical_advantage))
            articles = [value.casefold() for value in ARTICLE_RE.findall(card_text)]
            sections = [re.sub(r"[^a-z0-9]", "", value.casefold()) for value in SECTION_RE.findall(card_text)]
            cases = [re.sub(r"[^a-z0-9]", "", value.casefold()) for value in CASE_RE.findall(card_text)]
            if not articles and not sections and not cases:
                continue
            if any(value not in known_articles for value in articles):
                continue
            if any(value not in known_sections for value in sections):
                continue
            if any(value not in known_cases and value not in re.sub(r"[^a-z0-9]", "", source_text.casefold()) for value in cases):
                continue
            grounded.append(item)
        return grounded

    # ─── Phase 2: AI-Powered Breakthrough Discovery ───

    async def _ai_enrich_breakthroughs(
        self,
        intake: QueryIntakeOutput,
        retrieval: RetrievalOutput,
        existing_breakthroughs: List[CaseBreakthrough]
    ) -> List[CaseBreakthrough]:
        """
        Uses LLM to discover additional case-specific breakthroughs
        not captured by keyword patterns.
        """
        try:
            from llm.provider import get_llm_provider

            existing_titles = [b.title for b in existing_breakthroughs]
            sections_text = "\n".join([
                f"- {s.get('bns_section', '')} ({s.get('act', '')}): {s.get('title', '')}"
                for s in search_applicable_sections(intake.normalized_query)[:4]
            ])

            system_prompt = (
                "You are an elite Indian Criminal Defense Advocate with 30+ years of experience. "
                "Your task is to identify ADDITIONAL strategic legal breakthroughs for the given case — "
                "breakthroughs NOT already identified. Focus on: "
                "(1) Jurisdiction/procedural defects, "
                "(2) Missing mandatory procedural steps by police, "
                "(3) Constitutional violations, "
                "(4) Evidentiary chain defects, "
                "(5) Landmark precedent weapons specific to the facts. "
                "Return JSON array ONLY (no markdown fences):\n"
                '[\n'
                '  {\n'
                '    "category": "Procedural Flaw|Evidentiary Gap|Constitutional Shield|Winning Precedent|Cross-Examination Angle",\n'
                '    "title": "Short, precise breakthrough title",\n'
                '    "impact_level": "Critical|High|Medium",\n'
                '    "description": "Why this is a breakthrough — what went wrong",\n'
                '    "statutory_basis": "Exact section and case name",\n'
                '    "tactical_advantage": "Specific court action advocate should take"\n'
                '  }\n'
                ']\n'
                "Return MAXIMUM 2 additional breakthroughs. If no additional unique breakthroughs exist, return []."
            )

            user_prompt = (
                f"Case Facts / Legal Query:\n{intake.normalized_query}\n\n"
                f"Legal Domain: {intake.domain}\n"
                f"Applicable Sections:\n{sections_text}\n\n"
                f"Already Identified Breakthroughs (DO NOT REPEAT THESE):\n"
                + "\n".join([f"- {t}" for t in existing_titles]) +
                "\n\nIdentify additional unique breakthroughs not listed above."
            )

            llm = get_llm_provider()
            raw = await llm.generate_text(user_prompt, system_prompt=system_prompt, temperature=0.15)

            # Parse LLM response
            cleaned = raw.strip()
            if "```json" in cleaned:
                cleaned = cleaned.split("```json")[1].split("```")[0].strip()
            elif "```" in cleaned:
                cleaned = cleaned.split("```")[1].split("```")[0].strip()

            ai_data = json.loads(cleaned)
            if not isinstance(ai_data, list):
                return []

            new_breakthroughs = []
            for item in ai_data[:2]:  # Max 2 AI-discovered breakthroughs
                if not isinstance(item, dict):
                    continue
                bt = CaseBreakthrough(
                    category=item.get("category", "Winning Precedent"),
                    title=item.get("title", "Case-Specific Legal Breakthrough"),
                    impact_level=item.get("impact_level", "High"),
                    description=item.get("description", ""),
                    statutory_basis=item.get("statutory_basis", "Indian Constitutional Jurisprudence"),
                    tactical_advantage=item.get("tactical_advantage", "Consult with senior legal counsel.")
                )
                new_breakthroughs.append(bt)

            return new_breakthroughs

        except Exception as e:
            print(f"[BreakthroughEngine] AI enrichment error: {e}")
            return []

    def analyze_breakthroughs(self, intake: QueryIntakeOutput, retrieval: RetrievalOutput) -> List[CaseBreakthrough]:
        """
        Synchronous entry point: runs Phase 1 keyword analysis.
        Returns initial breakthroughs. AI enrichment is done separately via analyze_breakthroughs_async.
        """
        breakthroughs = self._keyword_breakthroughs(intake.normalized_query)

        return self._ground_breakthroughs(breakthroughs, retrieval)

    async def analyze_breakthroughs_async(
        self, intake: QueryIntakeOutput, retrieval: RetrievalOutput
    ) -> List[CaseBreakthrough]:
        """
        Full async analysis: Phase 1 keywords + Phase 2 AI enrichment.
        Used by the reasoning engine for maximum breakthrough coverage.
        """
        # Phase 1: synchronous keywords (instant)
        breakthroughs = self._keyword_breakthroughs(intake.normalized_query)

        # Phase 2: AI enrichment (async, adds case-specific breakthroughs)
        ai_breakthroughs = await self._ai_enrich_breakthroughs(intake, retrieval, breakthroughs)
        breakthroughs.extend(ai_breakthroughs)

        return self._ground_breakthroughs(breakthroughs, retrieval)


breakthrough_engine = CaseBreakthroughEngine()
