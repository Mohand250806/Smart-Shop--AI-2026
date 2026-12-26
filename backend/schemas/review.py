"""Pydantic schemas for Review Intelligence, Sentiment Analysis, and YouTube Review Integration."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ReviewItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    store_id: Optional[int] = None
    store_name: Optional[str] = None
    user_id: Optional[int] = None
    product_price_id: Optional[int] = None
    author_name: Optional[str] = None
    rating: Optional[float] = None
    title: Optional[str] = None
    content: str
    sentiment_label: str
    sentiment_score: float
    source_provider: str
    source_url: Optional[str] = None
    is_verified_purchase: Optional[bool] = None
    published_at: Optional[datetime] = None
    collected_at: datetime
    analysis_status: str
    analysis_version: Optional[str] = None
    sentiment_model: Optional[str] = None
    analyzed_at: Optional[datetime] = None


class ReviewListResponse(BaseModel):
    product_id: int
    product_title: str
    items: List[ReviewItemResponse] = []
    total: int
    page: int
    page_size: int
    total_pages: int
    sentiment_counts: Dict[str, int] = {}


class ReviewSingleAnalysisResponse(BaseModel):
    review_id: int
    product_id: int
    sentiment_label: str
    sentiment_score: float
    analysis_status: str
    analysis_version: Optional[str] = None
    sentiment_model: Optional[str] = None
    provider_used: str = "none"
    fallback_triggered: bool = False
    analyzed_at: Optional[datetime] = None
    cached: bool = False
    positives: List[str] = []
    negatives: List[str] = []
    aspects: Dict[str, str] = {}
    reasoning: str = ""
    original_rating: Optional[float] = None
    published_at: Optional[datetime] = None


class AspectFeedbackSummary(BaseModel):
    durability: str = "Not mentioned in available reviews."
    performance: str = "Not mentioned in available reviews."
    battery: str = "Not mentioned in available reviews."
    build_quality: str = "Not mentioned in available reviews."
    value_for_money: str = "Not mentioned in available reviews."
    reliability: str = "Not mentioned in available reviews."
    recurring_issues: List[str] = []


class AnalyzeReviewsRequest(BaseModel):
    force: bool = False
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class ReviewIntelligenceResponse(BaseModel):
    product_id: int
    product_title: str
    status: str  # completed | pending_analysis | insufficient_data
    total_reviews_analyzed: int = 0
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    mixed_count: int = 0
    unknown_count: int = 0
    positive_sentiment_percentage: float = 0.0
    negative_sentiment_percentage: float = 0.0
    neutral_sentiment_percentage: float = 0.0
    overall_sentiment: str = "Insufficient Data"
    main_positive_themes: List[str] = []
    main_negative_themes: List[str] = []
    common_complaints: List[str] = []
    frequently_appreciated_features: List[str] = []
    aspect_feedback: AspectFeedbackSummary = AspectFeedbackSummary()
    important_limitations: List[str] = []
    observed_metrics_source: str = "deterministic_database_aggregation"
    theme_extraction_source: str = "none"
    analysis_version: Optional[str] = None
    analysis_timestamp: Optional[datetime] = None
    ai_provider_used: str = "none"
    ai_model_used: str = "none"
    ai_status: str = "not_requested"
    fallback_triggered: bool = False
    cached: bool = False


class VideoTranscriptAnalysis(BaseModel):
    advantages: List[str] = []
    disadvantages: List[str] = []
    performance_observations: str = "Not discussed in available transcript."
    build_quality_observations: str = "Not discussed in available transcript."
    battery_observations: str = "Not discussed in available transcript."
    camera_observations: str = "Not discussed in available transcript."
    final_opinion: str = ""
    limitations: List[str] = []
    disclaimer: str = (
        "This summary reflects AI analysis of available video transcript text only "
        "and is not a verified statement of fact."
    )
    provider_used: str = "none"
    model_used: str = "none"
    analyzed_at: Optional[datetime] = None


class ReviewVideoResponse(BaseModel):
    id: int
    product_id: int
    youtube_video_id: str
    title: str
    channel_name: str
    thumbnail_url: str
    video_url: str
    description: Optional[str] = None
    published_at: Optional[str] = None
    view_count: Optional[int] = None
    like_count: Optional[int] = None
    duration_iso: Optional[str] = None
    search_query_used: Optional[str] = None
    transcript_available: bool = False
    transcript_summary: Optional[str] = None
    transcript_analysis: Optional[VideoTranscriptAnalysis] = None
    last_fetched_at: datetime


class ProductVideosResponse(BaseModel):
    product_id: int
    product_title: str
    status: str  # connected | cached | awaiting_api_configuration | quota_exceeded | provider_error
    notice: Optional[str] = None
    search_query_used: Optional[str] = None
    provenance_note: str = (
        "YouTube Data API search results reflect search relevance, "
        "not independent verified-purchase reviews."
    )
    cache_hit: bool = False
    page: int = 1
    page_size: int = 6
    total_cached: int = 0
    next_page_token: Optional[str] = None
    prev_page_token: Optional[str] = None
    videos: List[ReviewVideoResponse] = []


class RefreshVideosRequest(BaseModel):
    page_token: Optional[str] = Field(default=None, max_length=64)
    max_results: int = Field(default=6, ge=1, le=20)
    force: bool = True


class AnalyzeTranscriptRequest(BaseModel):
    transcript_text: Optional[str] = Field(default=None, max_length=25000)
    preferred_provider: Optional[str] = Field(default=None, pattern="^(groq|gemini)$")


class VideoTranscriptAnalysisResponse(BaseModel):
    video: ReviewVideoResponse
    status: str  # completed | transcript_unavailable
    message: str
    ai_status: str = "not_requested"
    fallback_triggered: bool = False
