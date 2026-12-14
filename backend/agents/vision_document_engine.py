import os
import base64
import asyncio
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()


class VisionProcessingError(RuntimeError):
    """Raised when image text could not be analyzed by a configured vision model."""

class VisionDocumentEngine:
    """
    Multimodal Case Document & Image Analysis Engine.
    Processes photos of FIRs, scanned summons, handwritten legal notices,
    court orders, and digital evidence documents.
    """

    def __init__(self):
        self.gemini_key = os.getenv("GEMINI_API_KEY")

    async def analyze_legal_image(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> Dict[str, Any]:
        """
        Extracts legal text, stamps, signatures, dates, and evidence details from image.
        Uses Gemini Vision when configured. It never fabricates OCR results.
        """
        if not self.gemini_key:
            raise VisionProcessingError("Image analysis requires a configured Gemini API key")

        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=self.gemini_key)

            prompt = (
                "Transcribe visible text from this image. Identify possible document type, case number, "
                "sections, dates, and visible marks only when legible. Label uncertain text as uncertain. "
                "Do not infer that seals, signatures, dates, or endorsements exist when they are not visible."
            )

            def _sync_generate():
                return client.models.generate_content(
                    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                    contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime_type), prompt],
                )

            response = await asyncio.to_thread(_sync_generate)
            extracted_text = response.text or ""
            if not extracted_text.strip():
                raise VisionProcessingError("The vision model returned no readable text")
            return {
                "status": "success",
                "source": "gemini_vision_ocr",
                "extracted_text": extracted_text,
                "summary": extracted_text[:300],
                "has_visual_evidence": True,
            }
        except VisionProcessingError:
            raise
        except Exception as exc:
            raise VisionProcessingError("The configured vision model could not analyze this image") from exc

vision_engine = VisionDocumentEngine()
