"""Abstract AI provider contract and request/response data structures."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AIMessage:
    role: str  # "user" | "assistant" | "system"
    content: str


@dataclass
class AIRequest:
    messages: List[AIMessage]
    system_instruction: Optional[str] = None
    response_schema: Optional[Dict[str, Any]] = None
    max_tokens: int = 1024
    temperature: float = 0.25
    enable_web_search: bool = False
    timeout_seconds: Optional[float] = None


@dataclass
class AIResponse:
    text: str
    provider_used: str
    model_used: str
    status: str = "connected"  # connected | awaiting_api_configuration | error
    parsed_json: Optional[Dict[str, Any]] = None
    fallback_triggered: bool = False
    usage: Dict[str, Any] = field(default_factory=dict)
    attempts: List[Dict[str, str]] = field(default_factory=list)
    error_reason: Optional[str] = None
    sources: List[Dict[str, str]] = field(default_factory=list)
    grounded: bool = False


class BaseAIProvider(ABC):
    """Interface implemented by Groq and Google Gemini AI providers."""

    name: str = "base"

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return configured model identifier for this provider."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when valid API credentials exist in environment."""

    @abstractmethod
    def generate(self, request: AIRequest) -> AIResponse:
        """Execute inference and return normalized AIResponse."""

    def list_models(self) -> List[str]:
        """Optional model discovery helper when credentials are configured."""
        return []
