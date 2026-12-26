"""Groq API provider using the official groq Python SDK."""

import logging
from typing import List, Optional
from groq import Groq, GroqError

from config.settings import Settings
from services.ai.base import AIRequest, AIResponse, BaseAIProvider
from services.ai.response_parser import extract_json_payload

logger = logging.getLogger("smart_shop.ai.groq")

SUPPORTED_GROQ_MODELS = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3-32b",
)


class GroqAIProvider(BaseAIProvider):
    """Primary high-speed LLM inference adapter powered by Groq."""

    name = "groq"

    def __init__(self, settings: Settings, client: Optional[Groq] = None) -> None:
        self.settings = settings
        self._injected_client = client

    @property
    def model_name(self) -> str:
        configured = (self.settings.groq_model or "").strip()
        if not configured:
            return "openai/gpt-oss-120b"
        if configured == "llama-3.3-70b-versatile":
            logger.warning(
                "Groq model 'llama-3.3-70b-versatile' is deprecated for developer-tier usage; "
                "consider updating GROQ_MODEL to 'openai/gpt-oss-120b'."
            )
        elif configured not in SUPPORTED_GROQ_MODELS:
            logger.info("Using custom Groq model '%s'", configured)
        return configured

    def is_configured(self) -> bool:
        return bool(self.settings.groq_api_key.strip()) or self._injected_client is not None

    def _get_client(self) -> Groq:
        if self._injected_client is not None:
            return self._injected_client
        return Groq(api_key=self.settings.groq_api_key.strip(), timeout=25.0)

    def list_models(self) -> List[str]:
        if not self.is_configured():
            return list(SUPPORTED_GROQ_MODELS)
        try:
            client = self._get_client()
            resp = client.models.list()
            return [m.id for m in (resp.data or []) if getattr(m, "id", None)]
        except Exception as exc:
            logger.warning("Groq model listing failed: %s", type(exc).__name__)
            return list(SUPPORTED_GROQ_MODELS)

    def generate(self, request: AIRequest) -> AIResponse:
        if not self.is_configured():
            return AIResponse(
                text="",
                provider_used=self.name,
                model_used=self.model_name,
                status="awaiting_api_configuration",
                error_reason="GROQ_API_KEY is not configured.",
            )

        messages = []
        if request.system_instruction:
            sys_text = request.system_instruction
            if request.response_schema:
                sys_text += "\nAlways respond strictly with valid JSON matching the requested schema."
            messages.append({"role": "system", "content": sys_text})

        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})

        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "temperature": request.temperature,
            "max_completion_tokens": request.max_tokens,
        }
        if request.response_schema:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            client = self._get_client()
            completion = client.chat.completions.create(**kwargs)
            content = (
                completion.choices[0].message.content
                if completion and completion.choices
                else ""
            ) or ""
            usage_obj = getattr(completion, "usage", None)
            usage = {
                "prompt_tokens": getattr(usage_obj, "prompt_tokens", None),
                "completion_tokens": getattr(usage_obj, "completion_tokens", None),
                "total_tokens": getattr(usage_obj, "total_tokens", None),
            }
            parsed = extract_json_payload(content) if request.response_schema else None
            return AIResponse(
                text=content,
                provider_used=self.name,
                model_used=self.model_name,
                status="connected",
                parsed_json=parsed,
                usage=usage,
            )
        except GroqError as exc:
            logger.warning("Groq inference error: %s", type(exc).__name__)
            return AIResponse(
                text="",
                provider_used=self.name,
                model_used=self.model_name,
                status="error",
                error_reason=f"Groq API error ({type(exc).__name__})",
            )
        except Exception as exc:
            logger.warning("Unexpected Groq failure: %s", type(exc).__name__)
            return AIResponse(
                text="",
                provider_used=self.name,
                model_used=self.model_name,
                status="error",
                error_reason=f"Groq client error ({type(exc).__name__})",
            )
