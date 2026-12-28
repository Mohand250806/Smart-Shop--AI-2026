"""Google Gemini API provider powered by the Google GenAI SDK with optional Search grounding."""

import logging
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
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


def _safe_http_url(raw_url: Any) -> Optional[str]:
    if not raw_url or not isinstance(raw_url, str):
        return None
    s = raw_url.strip()
    try:
        parsed = urlparse(s)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return s[:1024]
    except Exception:
        return None
    return None


def _extract_grounding_sources(response: Any) -> List[Dict[str, str]]:
    """Extract verified web source titles and URIs from Gemini grounding_metadata."""
    sources: List[Dict[str, str]] = []
    seen_urls = set()
    try:
        candidates = getattr(response, "candidates", None) or []
        for cand in candidates:
            meta = getattr(cand, "grounding_metadata", None)
            if not meta:
                continue
            chunks = getattr(meta, "grounding_chunks", None) or []
            for ch in chunks:
                web = getattr(ch, "web", None)
                if not web:
                    continue
                uri = _safe_http_url(getattr(web, "uri", None))
                if not uri or uri in seen_urls:
                    continue
                seen_urls.add(uri)
                title = str(getattr(web, "title", None) or urlparse(uri).netloc).strip()[:160]
                sources.append({"title": title, "url": uri})
                if len(sources) >= 12:
                    return sources
    except Exception as exc:
        logger.debug("Could not extract grounding metadata: %s", type(exc).__name__)
    return sources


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

    def _get_client(self, timeout_seconds: Optional[float] = None) -> genai.Client:
        if self._injected_client is not None:
            return self._injected_client
        timeout_ms = int(max(5.0, min(60.0, timeout_seconds or 18.0)) * 1000)
        return genai.Client(
            api_key=self.settings.gemini_api_key.strip(),
            http_options=genai_types.HttpOptions(timeout=timeout_ms),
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

        client = self._get_client(timeout_seconds=request.timeout_seconds)
        target_model = self.model_name

        contents = []
        for msg in request.messages:
            if msg.role == "system":
                continue
            role = "user" if msg.role == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg.content}]})

        if not contents:
            contents = [{"role": "user", "parts": [{"text": "Hello"}]}]

        base_config: dict[str, Any] = {}
        if request.system_instruction:
            base_config["system_instruction"] = request.system_instruction
        if request.max_tokens:
            base_config["max_output_tokens"] = request.max_tokens

        candidate_models = [
            target_model,
            "gemini-3.5-flash-lite",
            "gemini-4-hydrogen",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
        ]
        seen = set()
        ordered_candidates = [m for m in candidate_models if not (m in seen or seen.add(m))]

        # Build attempt configs: if web search grounding is requested, try grounded first,
        # then fall back cleanly to non-grounded if a model/tier doesn't allow the search tool.
        attempt_modes = [True, False] if request.enable_web_search else [False]

        last_error = ""
        for use_search in attempt_modes:
            config = dict(base_config)
            if use_search:
                config["tools"] = [{"google_search": {}}]
            elif request.response_schema:
                config["response_mime_type"] = "application/json"
                config["response_schema"] = request.response_schema

            for model_to_try in ordered_candidates:
                for retry_idx in range(2):
                    try:
                        response = client.models.generate_content(
                            model=model_to_try,
                            contents=contents,
                            config=config if config else None,
                        )
                        content = getattr(response, "text", None) or ""
                        sources = _extract_grounding_sources(response) if use_search else []
                        parsed = extract_json_payload(content) if request.response_schema else None
                        return AIResponse(
                            text=content,
                            provider_used=self.name,
                            model_used=model_to_try,
                            status="connected",
                            parsed_json=parsed,
                            usage={},
                            sources=sources,
                            grounded=bool(use_search and len(sources) > 0),
                        )
                    except genai_errors.ClientError as exc:
                        last_error = f"{type(exc).__name__}: {exc}"
                        low = str(exc).lower()
                        if any(k in low for k in ("api key", "api_key_invalid", "permission", "unauthorized", "401", "403")):
                            logger.warning("Gemini auth error on %s; aborting fallback loop.", model_to_try)
                            return AIResponse(
                                text="",
                                provider_used=self.name,
                                model_used=target_model,
                                status="error",
                                error_reason="Gemini API authentication failed.",
                            )
                        if ("429" in low or "resource_exhausted" in low or "quota" in low) and retry_idx == 0:
                            time.sleep(0.4)
                            continue
                        logger.warning(
                            "Gemini model %s (grounded=%s) client error: %s. Trying next option.",
                            model_to_try,
                            use_search,
                            type(exc).__name__,
                        )
                        break
                    except Exception as exc:
                        last_error = f"{type(exc).__name__}: {exc}"
                        low = str(exc).lower()
                        if retry_idx == 0 and any(k in low for k in ("timeout", "temporar", "503", "500", "connection")):
                            time.sleep(0.35)
                            continue
                        logger.warning(
                            "Gemini model %s (grounded=%s) failed: %s. Trying next option.",
                            model_to_try,
                            use_search,
                            type(exc).__name__,
                        )
                        break

        return AIResponse(
            text="",
            provider_used=self.name,
            model_used=target_model,
            status="error",
            error_reason=f"Gemini API error ({last_error[:120]})",
        )
