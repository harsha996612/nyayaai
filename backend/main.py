import json
import os
import logging
from typing import Optional, List, Literal
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse
from dotenv import load_dotenv
import httpx

load_dotenv()

from agents.orchestrator import orchestrator, PIPELINE_STAGES_METADATA
from agents.human_feedback import feedback_manager
from agents.vision_document_engine import vision_engine
from models.schemas import FeedbackInput, DecisionOutput
from rag.vector_store import get_vector_store
from agents.vision_document_engine import VisionProcessingError
from llm.provider import LLMProviderError

logger = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

app = FastAPI(
    title="NyayaAI Backend",
    description="Educational Indian-law research prototype using a selective local corpus and a configurable language model.",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "NYAYAAI_ALLOWED_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=12000)
    persona: Literal["advocate", "citizen"] = "advocate"
    image_data: Optional[List[str]] = Field(default=None, max_length=4)
    document_attachments: Optional[List[str]] = Field(default=None, max_length=4)

class UserFeedbackRequest(BaseModel):
    query: str = Field(min_length=1, max_length=12000)
    action: Literal["accept", "edit", "reject"]
    correction: Optional[str] = Field(default=None, max_length=8000)
    original_recommendation: Optional[str] = None

@app.get("/")
def root():
    return {
        "app": "NyayaAI",
        "version": "2.1.0",
        "status": "operational",
        "features": [
            "13-Stage Legal Research Pipeline with Concurrent Retrieval Workers",
            "Weighted BM25 and Dense-Vector Search over a Selective Local Corpus",
            "Rule-Based Citation Reference Checks and Explicit Scope Handling",
            "Statutory Sections Discovery (BNS, IPC, BNSS, CrPC, BSA)",
            "Strategic Case Breakthroughs & Defense Angles Engine",
            "Multimodal Image & Document OCR Vision Engine",
            "Dual Persona: Advocate Strategy & Citizen Guidance"
        ],
        "docs": "/docs",
    }

@app.get("/api/health")
async def health():
    gemini_key = bool(os.getenv("GEMINI_API_KEY"))
    groq_key = bool(os.getenv("GROQ_API_KEY"))
    provider_type = os.getenv("LLM_PROVIDER", "gemini").lower()
    openai_compatible = provider_type in {"openai", "ollama"} or bool(os.getenv("OPENAI_BASE_URL"))
    try:
        retrieval = get_vector_store().describe()
    except Exception:
        retrieval = {"status": "unavailable"}
    else:
        retrieval = {"status": "ready", **retrieval}
    provider_configured = (
        groq_key if provider_type == "groq"
        else gemini_key if provider_type == "gemini"
        else openai_compatible
    )
    provider_reachable = None
    model_available = None
    configured_model = None
    if provider_type in {"openai", "ollama"} and provider_configured:
        base_url = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1").rstrip("/")
        configured_model = os.getenv("OPENAI_MODEL_NAME", "llama3")
        api_key = os.getenv("OPENAI_API_KEY", "dummy")
        headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "dummy" else {}
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(2.0, connect=1.0)
            ) as client:
                response = await client.get(f"{base_url}/models", headers=headers)
                response.raise_for_status()
                models = response.json().get("data", [])
                provider_reachable = True
                model_available = any(
                    str(item.get("id", "")).casefold() == configured_model.casefold()
                    for item in models
                    if isinstance(item, dict)
                )
        except Exception:
            provider_reachable = False

    return {
        "status": "healthy" if provider_configured and provider_reachable is not False else "degraded",
        "providers": {
            "selected": provider_type,
            "gemini": gemini_key,
            "groq": groq_key,
            "openai_compatible": openai_compatible,
            "configured": provider_configured,
            "connectivity_checked": provider_reachable is not None,
            "reachable": provider_reachable,
            "model_available": model_available,
            "model": configured_model,
        },
        "pipeline_stages_count": len(PIPELINE_STAGES_METADATA),
        "retrieval": retrieval,
        "scope_handling": "enabled",
    }

@app.get("/api/pipeline")
def get_pipeline():
    return {"stages": PIPELINE_STAGES_METADATA}

@app.post("/api/query/stream")
async def query_stream(req: QueryRequest):
    """
    SSE streaming endpoint executing the 13-stage pipeline live.
    Yields per-stage status updates, section mappings, breakthroughs, and final recommendations.
    """
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    async def event_generator():
        try:
            async for event in orchestrator.execute_stream(
                query=req.query,
                persona=req.persona or "advocate",
                image_data=req.image_data,
                document_attachments=req.document_attachments
            ):
                yield {
                    "event": event["event"],
                    "data": json.dumps(event["data"])
                }
        except LLMProviderError as exc:
            logger.warning("Configured model could not complete streaming query: %s", exc)
            yield {
                "event": "error",
                "data": json.dumps({"error": str(exc)})
            }
        except Exception:
            logger.exception("Streaming query failed")
            yield {
                "event": "error",
                "data": json.dumps({"error": "The legal research pipeline could not complete this query."})
            }

    return EventSourceResponse(event_generator())

@app.post("/api/query")
async def query_sync(req: QueryRequest):
    """Non-streaming query endpoint."""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    try:
        result = await orchestrator.execute(req.query, persona=req.persona or "advocate")
        return result
    except LLMProviderError as exc:
        logger.warning("Configured model could not complete the query: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Synchronous legal query failed")
        raise HTTPException(status_code=500, detail="The legal research pipeline could not complete this request.") from exc

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Multimodal Upload Endpoint:
    Accepts Case Documents (PDF, TXT, MD) and Evidence Images (PNG, JPG, JPEG, WEBP).
    Extracts text, stamp/signature details, and statutory references.
    Uses PyMuPDF (fitz) for proper page-by-page PDF text extraction.
    """
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Uploaded file must have a filename")
        filename = file.filename.lower()
        extension = os.path.splitext(filename)[1]
        allowed_images = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
        if extension not in {*allowed_images, ".pdf", ".txt", ".md"}:
            raise HTTPException(status_code=415, detail="Supported uploads are PDF, TXT, MD, JPG, PNG, and WEBP")
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds the 10 MB limit")
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        
        # Check if file is an image (FIR photo, court order scan, signature page)
        if extension in allowed_images:
            mime_type = allowed_images[extension]
            if file.content_type and file.content_type not in {mime_type, "application/octet-stream"}:
                raise HTTPException(status_code=415, detail="Uploaded image extension and content type do not match")
            vision_result = await vision_engine.analyze_legal_image(content, mime_type=mime_type)
            return {
                "filename": file.filename,
                "file_type": "image",
                "extracted_text": vision_result.get("extracted_text", ""),
                "summary": vision_result.get("summary", ""),
                "has_visual_evidence": True
            }

        # PDF: Use PyMuPDF for proper page-by-page layout-aware extraction
        if extension == ".pdf":
            try:
                import fitz  # PyMuPDF
                import io
                doc = fitz.open(stream=io.BytesIO(content), filetype="pdf")
                page_texts = []
                extracted_page_count = min(doc.page_count, 20)
                for page_num in range(extracted_page_count):
                    page = doc.load_page(page_num)
                    page_text = page.get_text("text")
                    if page_text.strip():
                        page_texts.append(f"[Page {page_num + 1}]\n{page_text.strip()}")
                total_page_count = doc.page_count
                doc.close()
                extracted_text = "\n\n".join(page_texts)
            except ImportError as exc:
                logger.exception("PyMuPDF is unavailable for PDF extraction")
                raise HTTPException(status_code=503, detail="PDF text extraction is not installed on this server") from exc
            except Exception as exc:
                logger.info("Uploaded PDF could not be parsed", exc_info=exc)
                raise HTTPException(status_code=422, detail="The uploaded PDF could not be read") from exc
        elif extension in {".txt", ".md"}:
            try:
                extracted_text = content.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise HTTPException(status_code=422, detail="Text uploads must use UTF-8 encoding") from exc
        else:
            raise HTTPException(status_code=415, detail="Unsupported upload type")

        cleaned = extracted_text.strip()[:8000]
        return {
            "filename": file.filename,
            "file_type": "document",
            "extracted_text": cleaned,
            "char_count": len(cleaned),
            "truncated": (
                len(extracted_text.strip()) > 8000
                or (extension == ".pdf" and total_page_count > extracted_page_count)
            ),
        }
    except VisionProcessingError as exc:
        logger.warning("Image analysis unavailable: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Uploaded file processing failed")
        raise HTTPException(status_code=500, detail="Failed to process the uploaded file") from e

@app.post("/api/feedback")
async def handle_feedback(req: UserFeedbackRequest):
    dummy_decision = DecisionOutput(
        primary_recommendation=req.original_recommendation or "Constitutional recommendation",
        alternatives=[],
        breakthroughs_summary=[],
        disclaimers=[]
    )
    result = await feedback_manager.process(FeedbackInput(
        query=req.query,
        decision=dummy_decision,
        user_action=req.action,
        correction=req.correction
    ))
    return {
        "status": "success",
        "action": req.action,
        "feedback_applied": result.feedback_applied,
        "adjusted_recommendation": result.adjusted_recommendation,
        "persistence": "process_memory_only",
        "updates_model": False,
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("BACKEND_PORT", "8001")))
