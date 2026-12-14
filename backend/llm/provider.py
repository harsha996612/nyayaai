import os
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class LLMProviderError(RuntimeError):
    """Raised when the configured language model cannot produce a response."""

class BaseLLMProvider(ABC):
    """Abstract interface for LLM inference in NyayaAI."""
    
    @abstractmethod
    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        pass

class GeminiProvider(BaseLLMProvider):
    """Google Gemini LLM provider (using Gemini 2.5 Flash / 1.5 Pro)."""
    
    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-3.5-flash-lite"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = model_name
        self._client = None
        
        if self.api_key:
            try:
                from google import genai
                self._client = genai.Client(
                    api_key=self.api_key,
                    http_options=genai.types.HttpOptions(timeout=30_000),
                )
            except Exception as e:
                logger.exception("Failed to initialize Gemini client")
                raise LLMProviderError("Gemini client could not be initialized") from e

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        if not self._client:
            raise LLMProviderError("Gemini API key is not configured")
        
        try:
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"System Instructions:\n{system_prompt}\n\nUser Request:\n{prompt}"
            
            # Wrap synchronous generate_content() in asyncio.to_thread to avoid
            # blocking FastAPI's async event loop during LLM inference.
            def _sync_generate():
                from google.genai import types

                return self._client.models.generate_content(
                    model=self.model_name,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(
                        max_output_tokens=1024,
                        response_mime_type="application/json",
                    ),
                )
            
            response = await asyncio.to_thread(_sync_generate)
            text = response.text or ""
            if not text.strip():
                raise LLMProviderError("Gemini returned an empty response")
            return text
        except LLMProviderError:
            raise
        except Exception as e:
            logger.exception("Gemini generation failed")
            if getattr(e, "status_code", None) == 504:
                raise LLMProviderError("The Gemini service timed out before returning an answer") from e
            raise LLMProviderError("Gemini could not generate a response") from e

class GroqProvider(BaseLLMProvider):
    """Groq Cloud LLM provider (Llama 3.3 70B / Llama 3.1 8B)."""
    
    def __init__(self, api_key: Optional[str] = None, model_name: str = "llama-3.3-70b-versatile"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model_name = model_name

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        if not self.api_key:
            raise LLMProviderError("Groq API key is not configured")
        try:
            import httpx
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json={"model": self.model_name, "messages": messages, "temperature": temperature}
                )
                res.raise_for_status()
                data = res.json()
                text = data["choices"][0]["message"]["content"]
                if not isinstance(text, str) or not text.strip():
                    raise LLMProviderError("Groq returned an empty response")
                return text
        except LLMProviderError:
            raise
        except Exception as e:
            logger.exception("Groq generation failed")
            raise LLMProviderError("Groq could not generate a response") from e

class OpenAICompatibleProvider(BaseLLMProvider):
    """Generic OpenAI compatible API provider (Ollama, vLLM, DeepSeek, LocalAI)."""
    
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None, model_name: str = "llama3"):
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "dummy")
        self.model_name = model_name

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        try:
            import httpx
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            request_data = {
                "model": self.model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 768,
            }
            if os.getenv("LLM_PROVIDER", "").lower() == "ollama":
                request_data["response_format"] = {"type": "json_object"}
            
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=5.0, write=10.0, pool=5.0)
            ) as client:
                res = await client.post(
                    f"{self.base_url.rstrip('/')}/chat/completions",
                    headers=headers,
                    json=request_data
                )
                res.raise_for_status()
                data = res.json()
                text = data["choices"][0]["message"]["content"]
                if not isinstance(text, str) or not text.strip():
                    raise LLMProviderError("The configured model returned an empty response")
                return text
        except LLMProviderError:
            raise
        except Exception as e:
            logger.exception("OpenAI-compatible model generation failed")
            raise LLMProviderError("The configured model could not generate a response") from e

def get_llm_provider() -> BaseLLMProvider:
    """Factory to get the active LLM provider based on environment configuration."""
    provider_type = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider_type == "groq":
        return GroqProvider()
    elif provider_type in {"openai", "ollama"}:
        return OpenAICompatibleProvider(
            model_name=os.getenv("OPENAI_MODEL_NAME", "llama3")
        )
    elif provider_type == "gemini":
        return GeminiProvider(model_name=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    raise LLMProviderError(f"Unsupported LLM_PROVIDER value: {provider_type}")
