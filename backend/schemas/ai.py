"""Pydantic schemas for AI provider status, model verification, and grounded insights."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AIProviderItem(BaseModel):
    name: str
    configured: bool
    model: str
    supported_models: List[str] = []


class AIProviderStatusResponse(BaseModel):
    primary_provider: str
    fallback_provider: str
    status: str
    providers: List[AIProviderItem]


class AIVerifyRequest(BaseModel):
    provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")
    run_live_ping: bool = False


class AIVerifyResponse(BaseModel):
    status: str
    provider_used: str
    model_used: str
    fallback_triggered: bool
    attempts: List[Dict[str, str]]
    message: str


class AIExplainProductRequest(BaseModel):
    product_id: int = Field(..., ge=1)
    question: Optional[str] = Field(default=None, max_length=500)
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class AIExplainProductResponse(BaseModel):
    product_id: int
    product_title: str
    ai_status: str
    provider_used: str
    model_used: str
    fallback_triggered: bool
    summary: str
    advantages: List[str]
    disadvantages: List[str]
    best_for: str
    answer: str
    notice: Optional[str] = None


class AICompareSummaryRequest(BaseModel):
    product_ids: List[int] = Field(..., min_length=2, max_length=4)
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class AICompareSummaryResponse(BaseModel):
    product_ids: List[int]
    ai_status: str
    provider_used: str
    model_used: str
    fallback_triggered: bool
    summary: str
    value_winner: str
    performance_winner: str
    buyer_recommendations: List[Dict[str, Any]]
    notice: Optional[str] = None
