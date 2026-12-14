# NyayaAI Implementation Status

**Updated:** 14 December 2026

**Current checkpoint:** Reliability fixes, live Gemini integration, and plain-language scope handling

**Read with:** [Initial codebase audit](INITIAL_AUDIT.md)

## Work completed in this checkpoint

- Provider outages no longer become plausible legal prose. Errors are surfaced in the chat, and Gemini calls have a 30-second client timeout.
- IRAC and source-checkable breakthrough suggestions now come from one model request per query. Model-suggested authorities are filtered against retrieved source text.
- Gemini output requests JSON with a sufficient output budget. The default model is Gemini 3.5 Flash-Lite; the local API key stays in the ignored `backend/.env` file.
- Exact Article/Section references are included and boosted during retrieval. Basic protection/protection-form variants are grouped for matching.
- Query intake now accepts multi-digit references such as a plain “Article 21” question while still rejecting unrelated questions.
- The SSE client parses complete event blocks and reports a stream that ends without a result instead of leaving the chat disabled.
- Provider health diagnostics check OpenAI-compatible `/models` endpoints. Gemini key configuration is shown accurately; the health endpoint does not claim to test Gemini connectivity.
- Backend requirements now resolve together: FastAPI 0.115.6, `httpx` 0.28.1, and `sse-starlette` 2.2.1. A project-local virtual environment avoids the machine's incompatible global NumPy/Pillow install.
- Added safety and retrieval regression tests. Existing UI copy continues to identify heuristic trust scores, curated data, and the selective corpus honestly.

## Verification run

| Check | Result |
| --- | --- |
| Backend `python -m unittest discover -s tests -v` in `backend/.venv` | Passed, 17 tests |
| Backend `python -m compileall -q .` in `backend/.venv` | Passed |
| Frontend `npm run lint` | Passed |
| Frontend `npm run build` | Passed; production build and TypeScript check completed |
| `python benchmark_retrieval.py` in `backend/.venv` | Completed; latest report saved to `backend/data/benchmark_last_run.json` |
| Live browser-to-API-to-Gemini queries | Two short Article 21 questions passed in 4,543 ms and 4,759 ms using Gemini 3.5 Flash-Lite |

The live question was “Explain Article 21 of the Indian Constitution in two plain-language sentences. State the source you used.” The run retrieved the Article 21 text and produced an IRAC answer plus one source-grounded constitutional issue. This demonstrates that generation is connected; it does not validate the answer's legal completeness or accuracy.

## Retrieval diagnostic, not a legal-performance claim

Generated 14 December 2026 at 10:49 UTC using 105 templated queries derived from 35 local statutory records. The reported corpus has 45 records including supplementary constitutional provisions. Dense retrieval used `hashing_dense_lexical`, not a transformer embedding model.

| Retrieval mode | Hit@1 / Hit@3 / Hit@5 | MRR@5 | nDCG@5 | Mean latency |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 86.67% / 97.14% / 97.14% | 0.9190 | 0.9328 | 2.051 ms |
| Dense lexical hashing | 92.38% / 97.14% / 97.14% | 0.9476 | 0.9539 | 2.109 ms |
| Weighted hybrid | 87.62% / 97.14% / 97.14% | 0.9238 | 0.9363 | 2.094 ms |

The scope diagnostic matched 10/10 hand-picked examples. Retrieval labels are derived from the same records used to create the queries, and the scope set is hand-picked. These diagnostics do not measure legal answer correctness, authoritative citation accuracy, temporal consistency, or performance on independent questions.

## Observed model limitation

Gemini 3.8 Flash returned a 504 `DEADLINE_EXCEEDED` during a later bounded request; an earlier run took about three minutes and produced a fallback IRAC answer. The local configuration now uses Gemini 3.5 Flash-Lite, which completed two short, same-topic Article 21 queries in 4.5 and 4.8 seconds. These smoke runs do not show reliability on full case fact patterns. The health page verifies Gemini configuration only, not live connectivity.

## Not yet validated or implemented

- No independently authored, lawyer-reviewed answer benchmark exists. No claim is made that answer correctness, citation precision, unsupported-claim rate, or temporal consistency has been measured.
- The local legal data is selective and is not systematically checked against current official primary sources, effective dates, amendments, repeals, or case treatment.
- The graph is static and curated. It does not ingest or validate new judgments or amendments dynamically.
- The displayed stages are not 13 independent agents. Planning and allocation are substantially deterministic; there is no demonstrated independent-agent contribution or parallel reasoning evaluation.
- Trust scores remain rule-based overlap/reference signals, not calibrated probabilities or verified hallucination rates.
- Feedback is in process memory only. Authentication, tenant isolation, durable retention controls, and deployment safeguards are absent.
- Only two successful, short same-topic Gemini queries were observed. Large fact patterns, image input, provider quotas, broad repeated-query reliability, and prompt-injection resistance remain unvalidated.

## Next phases

1. **Legal data provenance:** attach official source URLs, versions, effective dates, amendment/repeal status, and review records; quarantine unverified entries.
2. **Independent evaluation:** prepare a blinded, independently authored and lawyer-reviewed set; define citation, unsupported-claim, temporal, refusal, and answer metrics before testing.
3. **Retrieval study:** compare sparse, real semantic embeddings, and fusion on independent queries, reporting uncertainty, domain breakdowns, and latency.
4. **Graph lifecycle:** model sourced, dated legal relationships and reviewed update procedures before claiming a dynamic graph.
5. **Agent evaluation:** measure each executed worker's independent contribution and latency; remove labels for agents that are not independently executed.
6. **Operational safeguards:** decide retention and deployment boundaries, then add appropriate authentication, access control, and isolation before shared use.

NyayaAI remains a research prototype. The current changes make one end-to-end model path work and several failure modes visible; they do not make it 10/10, legally validated, or production-ready.
