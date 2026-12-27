"""Google Gemini API provider using the modern google-genai Interactions API."""

import logging
from typing import Any, List, Optional
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from config.settings import Settings
from services.ai.base import AIRequest, AIResponse, BaseAIProvider
from services.ai.response_parser import extract_json_payload

logger = logging.getLogger("smart_shop.ai.gemini")

CURRENT_GEMINI_MODELS = (
    "gemini-4-hydrogen",
    "gemini-4-argon",
    "gemini-4-neon",
    "gemini-4-carbon",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
)

DEPRECATED_PREFIXES = ("gemini-1.0", "gemini-1.5", "gemini-2.0", "gemini-2.5")


class GeminiAIProvider(BaseAIProvider):
    """Primary Gemini AI adapter powered by Google GenAI SDK."""

    name = "gemini"

    def __init__(self, settings: Settings, client: Optional[Any] = None) -> None:
        self.settings = settings
        self._injected_client = client

    @property
    def model_name(self) -> str:
        configured = (self.settings.gemini_model or "").strip() or "gemini-3.8-flash"
        if configured.startswith(DEPRECATED_PREFIXES):
            return "gemini-3.8-flash"
        return configured

    def is_configured(self) -> bool:
        return bool(self.settings.gemini_api_key.strip()) or self._injected_client is not None

    def _get_client(self) -> genai.Client:
        if self._injected_client is not None:
            return self._injected_client
        return genai.Client(
            api_key=self.settings.gemini_api_key.strip(),
            http_options=genai_types.HttpOptions(timeout=12000),
        )

    def list_models(self) -> List[str]:
        return list(CURRENT_GEMINI_MODELS)

    def generate(self, request: AIRequest) -> AIResponse:
        if not self.is_configured():
            return AIResponse(
                text="",
                provider_used=self.name,
                model_used=self.model_name,
                status="awaiting_api_configuration",
                error_reason="GEMINI_API_KEY is not configured.",
            )

        client = self._get_client()
        target_model = self.model_name

        # Prepare messages in Google GenAI contents format
        contents = []
        for msg in request.messages:
            if msg.role == "system":
                continue
            role = "user" if msg.role == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg.content}]})

        if not contents:
            contents = [{"role": "user", "parts": [{"text": "Hello"}]}]

        config: dict[str, Any] = {}
        if request.system_instruction:
            config["system_instruction"] = request.system_instruction
        if request.max_tokens:
            config["max_output_tokens"] = request.max_tokens
        if request.response_schema:
            config["response_mime_type"] = "application/json"
            config["response_schema"] = request.response_schema

        candidate_models = [
            target_model,
            "gemini-3.5-flash-lite",
            "gemini-4-hydrogen",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
        ]
        seen = set()
        ordered_candidates = [m for m in candidate_models if not (m in seen or seen.add(m))]

        last_error = ""
        for model_to_try in ordered_candidates:
            try:
                response = client.models.generate_content(
                    model=model_to_try,
                    contents=contents,
                    config=config if config else None,
                )
                content = response.text or ""
                parsed = extract_json_payload(content) if request.response_schema else None
                return AIResponse(
                    text=content,
                    provider_used=self.name,
                    model_used=model_to_try,
                    status="connected",
                    parsed_json=parsed,
                    usage={},
                )
            except genai_errors.ClientError as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                low = str(exc).lower()
                if any(k in low for k in ("api key", "api_key_invalid", "permission", "unauthorized", "401", "403")):
                    logger.warning("Gemini auth error on %s; aborting fallback loop.", model_to_try)
                    break
                logger.warning("Gemini model %s client error: %s. Trying next candidate.", model_to_try, type(exc).__name__)
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                logger.warning("Gemini model %s failed: %s. Trying next candidate.", model_to_try, type(exc).__name__)

        return AIResponse(
            text="",
            provider_used=self.name,
            model_used=target_model,
            status="error",
            error_reason=f"Gemini API error ({last_error[:120]})",
        )
