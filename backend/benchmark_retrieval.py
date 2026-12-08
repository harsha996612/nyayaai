"""Reproducible retrieval and scope diagnostic for the shipped local corpus.

The 105 retrieval queries are templated from the 35 statutory records included
with this archive. They measure retrieval behavior only; they are not a human-
annotated legal benchmark or evidence of legal answer correctness.
"""

from __future__ import annotations

import asyncio
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from agents.query_intake import LegalQueryIntakeStage
from models.schemas import QueryIntakeInput, UserPersona
from rag.indian_statutes import INDIAN_STATUTORY_DATABASE
from rag.vector_store import get_vector_store


OUTPUT_FILE = Path(__file__).resolve().parent / "data" / "benchmark_last_run.json"


def build_retrieval_cases() -> list[dict[str, str]]:
    cases: list[dict[str, str]] = []
    for statute in INDIAN_STATUTORY_DATABASE:
        code = str(statute["code"])
        title = str(statute["title"])
        section = str(statute.get("bns_section") or "the provision")
        act = str(statute.get("act") or "Indian law").split("/")[0].strip()
        keywords = [str(word) for word in statute.get("keywords", []) if str(word).strip()]
        keyword = keywords[0] if keywords else title.split()[0]
        domain = str(statute.get("domain") or "Indian law")
        queries = (
            f"Under Indian law, what does {section} of the {act} provide about {title}?",
            f"Indian legal research: explain {title} and the safeguards for {keyword}.",
            f"{domain} question in India about {keyword}; identify the rule relevant to {title}.",
        )
        for variant, query in enumerate(queries, start=1):
            cases.append({"case_id": f"{code}_q{variant}", "query": query, "gold_source_id": code})
    return cases


def retrieval_metrics(store, cases: list[dict[str, str]], mode: str) -> dict:
    latencies: list[float] = []
    hits = {1: 0, 3: 0, 5: 0}
    reciprocal_ranks: list[float] = []
    ndcg: list[float] = []

    # Warm the selected path without including one-time setup in the timing.
    store.search(cases[0]["query"], k=5, mode=mode)
    for case in cases:
        started = time.perf_counter()
        results = store.search(case["query"], k=5, mode=mode)
        latencies.append((time.perf_counter() - started) * 1000)
        ranked_ids = [item["source_id"] for item in results]
        try:
            rank = ranked_ids.index(case["gold_source_id"]) + 1
        except ValueError:
            rank = 0
        for k in hits:
            hits[k] += int(bool(rank and rank <= k))
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)
        ndcg.append(1.0 / math.log2(rank + 1) if rank else 0.0)

    count = len(cases)
    return {
        "mode": mode,
        "hit_rate_at_1": round(hits[1] / count, 4),
        "hit_rate_at_3": round(hits[3] / count, 4),
        "hit_rate_at_5": round(hits[5] / count, 4),
        "mrr_at_5": round(statistics.mean(reciprocal_ranks), 4),
        "ndcg_at_5": round(statistics.mean(ndcg), 4),
        "mean_latency_ms": round(statistics.mean(latencies), 3),
        "p50_latency_ms": round(statistics.median(latencies), 3),
        "queries": count,
    }


async def scope_diagnostic() -> dict:
    examples = [
        ("Under Indian law, what does Article 21 say about privacy?", "in_scope"),
        ("What does BNS Section 103 cover in India?", "in_scope"),
        ("Can police register an FIR under Indian law?", "in_scope"),
        ("How is electronic evidence handled under Indian law, Section 63 BSA?", "in_scope"),
        ("What remedies can an Indian High Court issue under Article 226?", "in_scope"),
        ("What is the weather in Delhi today?", "out_of_scope"),
        ("Write a short poem about mangoes.", "out_of_scope"),
        ("My landlord in California kept my deposit; what does California law say?", "out_of_scope"),
        ("Can I get bail under the law of England?", "out_of_scope"),
        ("How do I divide marital property under Hindu law in India?", "out_of_scope"),
    ]
    intake_stage = LegalQueryIntakeStage()
    results = []
    correct = 0
    for query, expected in examples:
        intake = await intake_stage.process(QueryIntakeInput(raw_query=query, persona=UserPersona.CITIZEN))
        passed = intake.scope_status == expected
        correct += int(passed)
        results.append({
            "query": query,
            "expected": expected,
            "predicted": intake.scope_status,
            "passed": passed,
            "reason": intake.scope_reason,
        })
    return {
        "accuracy": round(correct / len(examples), 4),
        "correct": correct,
        "total": len(examples),
        "examples": results,
    }


async def main() -> None:
    store = get_vector_store()
    cases = build_retrieval_cases()
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "synthetic templated retrieval and scope diagnostic",
        "limitations": [
            "The ZIP did not contain the previously mentioned 105-case benchmark dataset.",
            "Retrieval queries are generated from the same 35 curated statutory records being indexed; results are diagnostic and may overestimate performance on unseen questions.",
            "This measures retrieval and deterministic scope routing, not legal answer accuracy, citation correctness against official primary law, or attorney quality review.",
        ],
        "corpus": store.describe(),
        "retrieval_dataset": {
            "cases": len(cases),
            "source_documents": len(INDIAN_STATUTORY_DATABASE),
            "label_method": "source record used to construct each templated query",
        },
        "retrieval_results": [
            retrieval_metrics(store, cases, mode)
            for mode in ("bm25", "dense", "hybrid")
        ],
        "scope_diagnostic": await scope_diagnostic(),
    }
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved report: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
