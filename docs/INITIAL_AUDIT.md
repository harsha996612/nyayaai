# NyayaAI Initial Codebase Audit

**Audit date:** 14 December 2026

**Scope:** Backend API, model providers, query pipeline, retrieval and local corpus, graph, evaluation scripts, and Next.js user interface. This is a code and behavior audit; it is not a legal validation of the indexed rules.

## Executive summary

NyayaAI is a runnable research prototype with a staged API pipeline, local BM25 plus lexical-vector retrieval, a small static graph, a configurable model adapter, and a user interface. It is not a complete agent system or a validated Indian-law assistant. The largest immediate reliability problem was that provider failures could be converted into plausible legal text, which made a failed model look like a successful answer. The image fallback also claimed to see document details without inspecting an image. Both false-success paths have been removed in Phase 1.

## Findings and actions

| Severity | Finding observed in code | Phase 1 action / status |
| --- | --- | --- |
| Critical | Gemini, Groq, and OpenAI-compatible provider errors could be returned as answer text; the reasoning stage then fell back to generic legal conclusions. | Providers now raise `LLMProviderError`; the reasoning stage propagates provider outages. Malformed model output uses a cautious, explicitly limited fallback. Regression tests cover both paths. |
| Critical | Vision fallback returned invented FIR/order type, official seals, investigation markings, and timestamps without OCR. | Removed fabricated fallback. Image analysis now requires Gemini and returns a visible service error when unavailable; the synchronous SDK call runs off the async event loop. |
| High | Upload handling read unbounded files, accepted arbitrary extensions, decoded invalid PDFs as text, and silently truncated extraction. | Restricted to PDF/TXT/MD/JPG/PNG/WEBP, capped uploads at 10 MB, rejected unreadable PDFs and invalid UTF-8, and surfaced truncation. |
| High | CORS allowed every origin with credentials. | Replaced wildcard origins with configurable `NYAYAAI_ALLOWED_ORIGINS`, defaulting to local development origins. |
| High | The UI marked model inference complete before making the model call. | Completion now follows reasoning; failures mark the model/reasoning stages failed. No-source runs skip the model stage. |
| High | Every query appended a `pending` feedback record, suggesting a human had reviewed it. | Automatic pending feedback writes removed. The UI and API state that explicit feedback is process-memory-only and does not train the model. |
| High | Settings exposed controls for provider, strict grounding, and federated privacy that were not connected to backend behavior. | Replaced fake toggles with read-only backend status and an accurate note about server-side configuration and unsupported privacy controls. |
| High | Browser metadata and feature copy claimed production-grade/federated operation and a complete Constitution index. | Reworded project claims to describe a selective local corpus and research prototype. |
| High | Optional breakthrough enrichment and IRAC analysis could make two slow model calls per query; outputs could silently fall back after model timeouts. | Combined IRAC and source-checkable breakthrough suggestions into one JSON model call, added a 30-second Gemini timeout, and surfaced provider timeouts in the chat. Two short Article 21 questions completed through Gemini 3.5 Flash-Lite in 4.5 and 4.8 seconds; Gemini 3.8 Flash had returned a 504 in an earlier run. |
| High | A direct Article 21 question could retrieve only related graph cases because the lexical coverage gate rejected the named provision. | Added protection/protect inflection matching, an exact article/section override, and multi-digit scope-reference matching; plain Article 21 questions proceed to retrieval. |
| Medium | Sidebar displayed fabricated sample conversations; saved questions were written to local storage but not connected to the sidebar. | Sidebar now shows saved questions, loads/deletes them through the app state, and starts an empty chat instead of showing demo history. Selecting a saved question reuses its query; it does not restore an old answer. |
| Medium | User query and retrieved text were concatenated into the model prompt without explicit data boundaries. | Reasoning prompt now serializes query, local records, and graph notes as JSON and instructs the model to treat them as untrusted data, not instructions. This is a mitigation, not a prompt-injection guarantee. |

## Architecture actually present

- **Intake:** keyword-based jurisdiction and domain routing. It is a heuristic and currently refuses some unsupported legal areas.
- **Planning/allocation:** deterministic fixed task creation and tool labels. Allocation batches are descriptive; separate task agents are not executed.
- **Retrieval:** local BM25 plus a dense score. The default dense backend is a hashing lexical embedding; optional Sentence Transformers support exists. Search and an in-memory graph lookup run concurrently. Exact article/section references receive a bounded boost. Ranking scores are query-relative.
- **Graph:** a small hard-coded NetworkX graph (or local fallback) with manually written relationships. It does not dynamically ingest amendments or judgments and its edges lack source/version provenance.
- **Reasoning:** one configured LLM call produces IRAC-shaped JSON and optional source-checkable breakthrough suggestions when retrieved records exist. Suggestions are checked against retrieved text. Citation checks are rule-based. Neither the IRAC format nor the checks prove the answer is legally correct.
- **Trust signal:** token overlap, explicit reference matching, and a jurisdiction weighting formula. It is not a calibrated confidence or hallucination probability and does not check primary sources.
- **Feedback:** explicit accept/edit/reject events are held in process memory only. They do not persist across restart or change retrieval/model behavior.
- **Corpus:** the shipped index contains 35 curated statutory records plus 10 supplementary constitutional provisions. The full Constitution JSON is absent. Source URLs, as-of dates, and systematic amendment/repeal metadata are not present for each record.
- **Evaluation:** the included 105 retrieval questions are generated from those same 35 indexed records. Their labels are derived from query construction; they are not independent or attorney-reviewed. The separate scope diagnostic has 10 hand-picked examples.
- **Frontend:** Next.js client UI with query streaming, file upload, local saved-query list, heuristic evidence display, and the staged pipeline visualization. No frontend automated test suite is configured.

## Remaining high-priority gaps

1. **Primary-law provenance and review:** attach official source URLs, version/as-of dates, amendment and repeal status, and reviewer records to every legal record. Validate legal text against current official sources before expanding answers.
2. **Independent evaluation:** create an independently authored, lawyer-reviewed dataset with answer and citation labels; prevent train/evaluation overlap; measure citation precision/recall, unsupported claims, temporal correctness, and refusal behavior.
3. **Trust evaluation:** replace the current percentage-as-confidence presentation with calibrated, measured metrics after annotation; separately verify citation identity, quoted text, authority, and current status.
4. **Retrieval research:** compare sparse, actual semantic dense, and hybrid retrieval on independent queries, reporting confidence intervals and per-domain results. Current synthetic results cannot establish generalization.
5. **Graph lifecycle:** model source provenance, effective dates, amendments, overruling/limiting treatment, ingestion review, and temporal queries. The current graph is static.
6. **State and privacy:** persist only with a documented retention policy; add authentication, authorization, rate limits, and tenant isolation before any shared deployment. Review handling of uploaded case material.
7. **Agent claims:** either execute independently planned tasks and demonstrate their contribution, or keep the system described as a staged pipeline. Do not infer multi-agent independence from the stage count.
8. **Operational validation:** test provider connectivity and timeout behavior, SSE cancellation, PDF/image edge cases, deployment configuration, and the complete UI/API flow against a real configured model.

## Phase 1 verification

The 17-test safety/retrieval suite, Python bytecode compilation, ESLint, production build, and synthetic retrieval/scope diagnostic passed in the current checkpoint. Two short browser-to-API-to-Gemini Article 21 questions completed in 4,543 ms and 4,759 ms. These are smoke runs, not independent legal validation or evidence of general model reliability. Exact diagnostic results and limitations are recorded in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).
