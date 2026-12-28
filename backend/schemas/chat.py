"""Pydantic schemas for AI Shopping Chatbot and Recommendation Engine."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from schemas.product import ProductSummaryResponse


class ChatSendRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[int] = Field(default=None, ge=1)
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class RecommendedProductItem(BaseModel):
    product: ProductSummaryResponse
    match_score: float
    reasons: List[str] = []
    limitations: List[str] = []


class ChatComparisonSummary(BaseModel):
    compared_titles: List[str] = []
    lowest_price_title: Optional[str] = None
    highest_rated_title: Optional[str] = None
    notes: Optional[str] = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    recommended_product_ids: List[int] = []
    recommended_products: List[ProductSummaryResponse] = []
    provider_used: Optional[str] = None
    model_used: Optional[str] = None
    created_at: datetime


class ChatSessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    title: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatSessionDetailResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageResponse] = []


class ChatReplyResponse(BaseModel):
    conversation_id: int
    conversation_title: str
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    recommended_product_ids: List[int] = []
    recommendations: List[RecommendedProductItem] = []
    comparison: Optional[ChatComparisonSummary] = None
    data_source: str
    ai_status: str
    provider_used: str
    model_used: str
    fallback_triggered: bool = False
    notice: Optional[str] = None


class RecommendationRequest(BaseModel):
    recommendation_type: str = Field(
        default="value",
        pattern="^(budget|value|similar|alternative_brands|feature|gaming|student|programming|camera|battery)$",
    )
    query: Optional[str] = Field(default=None, max_length=300)
    category: Optional[str] = Field(default=None, max_length=80)
    max_price: Optional[float] = Field(default=None, gt=0)
    product_id: Optional[int] = Field(default=None, ge=1)
    limit: int = Field(default=4, ge=1, le=10)
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class RecommendationResponse(BaseModel):
    recommendation_type: str
    summary: str
    insufficient_data: bool = False
    data_source: str
    ai_status: str
    provider_used: str
    model_used: str
    fallback_triggered: bool = False
    items: List[RecommendedProductItem] = []
    limitations: List[str] = []


class ProductRelatedRecommendationsResponse(BaseModel):
    product_id: int
    product_title: str
    category: str = ""
    recommended_products: List[RecommendedProductItem] = []
    similar_products: List[RecommendedProductItem] = []
    alternative_brands: List[RecommendedProductItem] = []
    similar_price_range: List[RecommendedProductItem] = []
    data_source: str
    notice: Optional[str] = None
