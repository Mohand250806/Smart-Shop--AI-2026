"""AI Manager orchestrating Groq (primary) and Google Gemini (secondary fallback)."""

from typing import Dict, List, Optional

from config.settings import Settings, get_settings
from services.ai.base import AIRequest, AIResponse, BaseAIProvider
from services.ai.gemini_provider import GeminiAIProvider
from services.ai.groq_provider import GroqAIProvider


class AIManager:
    """Routes AI tasks to the configured primary provider with automatic secondary fallback."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        groq_provider: Optional[BaseAIProvider] = None,
        gemini_provider: Optional[BaseAIProvider] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.providers: Dict[str, BaseAIProvider] = {
            "groq": groq_provider or GroqAIProvider(self.settings),
            "gemini": gemini_provider or GeminiAIProvider(self.settings),
        }

    def get_provider_order(self, preferred_provider: Optional[str] = None) -> List[BaseAIProvider]:
        """Return ordered providers. Prefer Gemini first, with Groq as reliable fallback."""
        primary_key = (preferred_provider or self.settings.ai_provider or "gemini").strip().lower()
        if primary_key == "gemini":
            return [self.providers["gemini"], self.providers["groq"]]
        return [self.providers["groq"], self.providers["gemini"]]

    def get_status(self) -> dict:
        """Return safe non-secret readiness summary for Groq and Gemini providers."""
        order = self.get_provider_order()
        groq_p = self.providers["groq"]
        gemini_p = self.providers["gemini"]
        any_ready = groq_p.is_configured() or gemini_p.is_configured()
        return {
            "primary_provider": order[0].name if order else "none",
            "fallback_provider": order[1].name if len(order) > 1 else "none",
            "status": "ready" if any_ready else "awaiting_api_configuration",
            "providers": [
                {
                    "name": groq_p.name,
                    "configured": groq_p.is_configured(),
                    "model": groq_p.model_name,
                    "supported_models": groq_p.list_models() if not groq_p.is_configured() else [],
                },
                {
                    "name": gemini_p.name,
                    "configured": gemini_p.is_configured(),
                    "model": gemini_p.model_name,
                    "supported_models": gemini_p.list_models(),
                },
            ],
        }

    def generate(
        self,
        request: AIRequest,
        preferred_provider: Optional[str] = None,
    ) -> AIResponse:
        """Execute inference with automatic primary -> secondary fallback."""
        order = self.get_provider_order(preferred_provider)
        attempts: List[Dict[str, str]] = []

        for idx, provider in enumerate(order):
            if not provider.is_configured():
                attempts.append(
                    {
                        "provider": provider.name,
                        "model": provider.model_name,
                        "status": "awaiting_api_configuration",
                        "reason": f"{provider.name.upper()}_API_KEY is not configured.",
                    }
                )
                continue

            response = provider.generate(request)
            if response.status == "connected" and response.text:
                response.fallback_triggered = idx > 0
                response.attempts = attempts + [
                    {
                        "provider": provider.name,
                        "model": response.model_used or provider.model_name,
                        "status": "connected",
                    }
                ]
                return response

            attempts.append(
                {
                    "provider": provider.name,
                    "model": response.model_used or provider.model_name,
                    "status": response.status,
                    "reason": response.error_reason or "Empty response returned.",
                }
            )

        any_configured = any(p.is_configured() for p in order)
        final_status = "error" if any_configured else "awaiting_api_configuration"
        return AIResponse(
            text="",
            provider_used="none",
            model_used="none",
            status=final_status,
            fallback_triggered=len(attempts) > 1,
            attempts=attempts,
            error_reason=(
                "All configured AI providers failed during inference."
                if any_configured
                else "Neither GROQ_API_KEY nor GEMINI_API_KEY is configured."
            ),
        )


def get_ai_manager() -> AIManager:
    """FastAPI dependency / helper returning an AIManager instance."""
    return AIManager()
