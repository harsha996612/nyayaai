# NyayaAI

NyayaAI is an educational Indian-law research prototype. It combines a staged query pipeline, sparse and dense retrieval, a small curated legal graph, IRAC-shaped analysis, deterministic citation checks, and a Next.js interface. It is not a production legal service or a substitute for advice from an enrolled advocate.

## What is included

- A 13-stage pipeline with typed Pydantic inputs and outputs.
- Weighted BM25 and dense-vector fusion over the local corpus. If a cached Sentence Transformers model is unavailable, NyayaAI uses a deterministic offline hashing embedding and identifies it as a lexical embedding.
- A local corpus of 35 curated statutory records and 10 supplementary constitutional provisions. A full Constitution JSON file is not included in this archive; the loader can read one placed at `backend/data/constitution_of_india.json`.
- A small in-memory graph of selected constitutional articles, doctrines, and landmark cases. Its coverage is intentionally limited.
- A scope gate that stops non-legal, foreign-jurisdiction, and unsupported-area queries before legal reasoning.
- A rule-based audit that checks explicit article, section, and case references against retrieved records. Its evidence score is a heuristic, not a calibrated measure of legal correctness.
- Parallel source-search and knowledge-graph lookup workers.

## Run locally

### Backend

Use Python 3.11 or later:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Add GEMINI_API_KEY and choose LLM_PROVIDER=gemini in .env
python main.py
```

The API listens on `http://127.0.0.1:8001`; interactive documentation is at `http://127.0.0.1:8001/docs`. Set `LLM_PROVIDER` and the matching API key or local endpoint in `backend/.env`. An in-scope request that retrieves evidence fails visibly if its configured model is unavailable; the backend no longer substitutes a canned legal answer. Queries with no usable local source receive a cautious no-evidence response.

Optional settings can be copied from `backend/.env.example`. To use a cached Sentence Transformers model, install `backend/requirements-embeddings.txt`, set `NYAYAAI_DENSE_BACKEND=sentence-transformers`, and set `NYAYAAI_EMBEDDING_MODEL` to its model name or local path. To allow the model to be downloaded at startup, explicitly set `NYAYAAI_ALLOW_MODEL_DOWNLOAD=1`. The default offline embedding is not semantic language-model retrieval. Uploads are limited to 10 MB; image OCR requires a configured Gemini key, and PDF extraction is limited to 20 pages and 8,000 characters.

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

The UI listens on `http://localhost:3000` and calls the backend at `http://127.0.0.1:8001`. Set `NEXT_PUBLIC_API_URL` to use another backend address.

## Retrieval and scope diagnostic

From `backend`, run:

```powershell
python benchmark_retrieval.py
```

The script compares BM25, dense-only, and weighted hybrid retrieval using Hit Rate@1/3/5, MRR@5, nDCG@5, and latency. It also records a small deterministic scope-routing diagnostic. The script writes `backend/data/benchmark_last_run.json`.

The archive did **not** include the previously mentioned 105-case benchmark. The diagnostic creates 105 templated queries from the 35 local statutory records, so its labels come from the same source records used to build the index. It is a reproducible implementation check, not a blinded, human-annotated benchmark and not evidence of legal answer accuracy. Use an independently reviewed dataset before making research-performance claims.

## Important limitations

- The source corpus is selective and may omit controlling, amended, repealed, or jurisdiction-specific law. Search result scores are query-relative ranking signals, not probabilities.
- Citation checks compare extracted references with retrieved record metadata and text. They do not verify sources against official gazettes, India Code, or current court databases.
- A high evidence score does not establish that an answer is legally correct. A low score or unverified reference should prompt primary-source and lawyer review.
- The graph and statutory summaries are curated prototype data. Verify every rule and case status against current primary sources.
- Do not upload confidential or personally identifying case material to an unreviewed deployment. The prototype has no authentication, tenant isolation, or production data-retention controls.

## Legal disclaimer

NyayaAI is intended for education and legal research prototyping. It does not create an advocate-client relationship or provide formal legal advice. Consult an enrolled legal practitioner for case-specific guidance.
