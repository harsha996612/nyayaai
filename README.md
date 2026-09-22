# NyayaAI — Production-Grade AI Legal Assistant (Constitution of India)

A production-grade, full-stack **Federated Agentic AI Framework for Secure and Privacy-Preserving Intelligent Legal Assistance** for Indian law. Grounded strictly in the **Constitution of India** with an inspectable **13-stage multi-agent pipeline** and an **iOS-grade frosted glassmorphism interface**.

---

## 🏛️ System Architecture

```
User Query / Legal Document
          ↓
[Stage 01] Legal Query Intake (Domain Classification & Entity Extraction)
          ↓
[Stage 02] Agent Orchestrator (Run State Machine & SSE Streaming)
          ↓
[Stage 03] Planning Agent (Sub-Task Decomposition)
          ↓
[Stage 04] Task Allocation Agent (Concurrency & Tool Assignment)
          ↓
[Stage 05] Retrieval Agent (Dense Hybrid Vector Search)
          ↓
[Stage 06] Dynamic Legal Knowledge Graph (Statutes ↔ Landmark Cases ↔ Overrulings ↔ Doctrines)
          ↓
[Stage 07] Foundation Model (Strict Context-Grounded LLM Call: Groq / Gemini / OpenAI)
          ↓
[Stage 08] Legal Reasoning Engine (IRAC: Issue → Rule → Application → Conclusion)
          ↓
[Stage 09] Explainability Engine (Audit Trail & Plain-Language Takeaway)
          ↓
[Stage 10] Trust Evaluation Module (Multi-Factor Scoring: Grounding, Hallucination, Jurisdictional Fit)
          ↓
[Stage 11] Decision Intelligence Module (Ranked Recommendation Options & Tradeoffs)
          ↓
[Stage 12] Human Feedback Module (Lawyer-in-the-Loop: Accept / Edit / Reject)
          ↓
[Stage 13] Final Legal Recommendation (Formatted Recommendation, Radial Trust Gauge & Citations)
```

---

## ✨ Key Features

1. **13 Inspectable Pipeline Modules** — Every stage is an isolated, typed class with Pydantic I/O contracts.
2. **Constitution of India Grounding** — Direct indexing over Articles 1–395, Parts, Schedules, and Fundamental Rights.
3. **Dynamic Legal Knowledge Graph** — In-memory NetworkX / Neo4j graph mapping citing precedents (e.g. *Kesavananda Bharati*, *Maneka Gandhi*, *Puttaswamy*) and flagging overruled judgments (e.g. *A.K. Gopalan*).
4. **Structured IRAC Legal Reasoning** — Rigorous methodology: Issue formulation → Rule identification → Application to facts → Grounded conclusion.
5. **Multi-Factor Trust Scoring** — Radial SVG confidence gauge measuring Source Grounding (%), Hallucination Risk (%), and Indian Statutory Fit (%).
6. **Pluggable Foundation Models** — Pluggable provider interface supporting Google Gemini, Groq (Llama 3.3 70B), or local OpenAI-compatible endpoints.
7. **Document Ingestion** — Drag-and-drop support for legal documents, petitions, FIRs, and contracts (PDF/Text).
8. **Lawyer-in-the-Loop Validation** — Interactive feedback controls to Accept, Edit (with custom caveats), or Flag recommendations, feeding back into retrieval ranking.
9. **iOS-Grade Glassmorphism UI** — Multi-depth frosted glass panels (`backdrop-filter`), inner edge highlights, Inter typography, adaptive light/dark theme, and Framer Motion micro-interactions. Zero generic SaaS templates or emoji UI.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 16 (App Router, TypeScript), Framer Motion, Lucide Icons |
| **Styling** | Vanilla CSS + Tailwind-ready Design Tokens (iOS-grade multi-depth glass) |
| **Backend** | Python 3.11+, FastAPI, SSE Streaming (`sse-starlette`), Pydantic v2 |
| **Multi-Agent Engine** | Stateful State Machine Orchestrator with Async Stage Streaming |
| **Knowledge Graph** | NetworkX / Neo4j-compatible In-Memory Dynamic Legal Graph |
| **Vector Search** | Hybrid FAISS / BM25 Constitution Semantic Retrieval |
| **Foundation LLM** | Google Gemini (Gemini 2.5 Flash / 1.5 Pro), Groq (Llama 3.3 70B), or Local |

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm

### 1. Backend Setup

```bash
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Create .env and configure API keys (optional, built-in fallback available)
# GEMINI_API_KEY=your_gemini_key
# GROQ_API_KEY=your_groq_key

# Run backend server
python main.py
```
Backend API will start on **http://localhost:8000** (Interactive Swagger docs at **http://localhost:8000/docs**).

### 2. Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install

# Start Next.js development server
npm run dev
```
Frontend web application will start on **http://localhost:3000**.

---

## 🧪 Testing the 13-Stage Pipeline

To run the full multi-agent pipeline via command line:
```bash
cd backend
python test_pipeline_e2e.py
```

---

## ⚖️ Legal Disclaimer
NyayaAI is an AI-powered legal research and decision-support assistant designed for educational and informational purposes. It does not create an advocate-client relationship under the Advocates Act, 1961. Always consult an enrolled legal practitioner for formal legal advice.
