"""Pydantic schemas for Price History, Price Intelligence, Buy Advice, Smart Score, and Snapshots."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from schemas.product import PriceHistoryPoint, ProductPriceResponse


class WindowPriceChange(BaseModel):
    days: int
    past_price: Optional[float] = None
    current_price: Optional[float] = None
    change_amount: Optional[float] = None
    change_percent: Optional[float] = None
    available: bool = False
    note: str = "Not enough historical data yet."


class PriceHistoryDetailResponse(BaseModel):
    product_id: int
    product_title: str
    currency: str
    total_points: int
    verified_live_points: int
    reference_seed_points: int
    contains_reference_seed_data: bool
    notice: Optional[str] = None
    points: List[PriceHistoryPoint] = []


class PriceIntelligenceResponse(BaseModel):
    product_id: int
    product_title: str
    currency: str
    current_lowest_price: Optional[float] = None
    current_highest_price: Optional[float] = None
    lowest_store_name: Optional[str] = None
    store_count: int = 0
    historical_min_price: Optional[float] = None
    lowest_price_date: Optional[datetime] = None
    lowest_price_store: Optional[str] = None
    historical_max_price: Optional[float] = None
    highest_price_date: Optional[datetime] = None
    historical_avg_price: Optional[float] = None
    percent_vs_average: Optional[float] = None
    historical_savings_vs_max: Optional[float] = None
    volatility_percent: Optional[float] = None
    trend_label: str
    window_changes: List[WindowPriceChange] = []
    store_comparison: List[ProductPriceResponse] = []
    history_point_count: int = 0
    verified_live_history_count: int = 0
    reference_seed_history_count: int = 0
    contains_reference_seed_data: bool = False
    insufficient_history_notice: Optional[str] = None
    last_updated_at: Optional[datetime] = None
    ai_explanation: Optional[str] = None
    ai_status: str = "not_requested"
    provider_used: str = "none"


class BuyAdviceResponse(BaseModel):
    product_id: int
    product_title: str
    currency: str
    recommendation: str  # BUY NOW | WAIT | GOOD DEAL | INSUFFICIENT DATA
    current_price: Optional[float] = None
    historical_average: Optional[float] = None
    lowest_recorded_price: Optional[float] = None
    lowest_recorded_date: Optional[datetime] = None
    percentage_diff_from_average: Optional[float] = None
    supporting_reasons: List[str] = []
    potential_risks: List[str] = []
    data_confidence: str  # High | Medium | Low
    contains_reference_seed_data: bool = False
    last_updated_at: Optional[datetime] = None
    ai_summary: Optional[str] = None
    ai_status: str = "not_requested"
    provider_used: str = "none"


class ScoreComponentItem(BaseModel):
    name: str
    score: float
    max_score: float
    explanation: str
    data_available: bool = True


class SmartScoreResponse(BaseModel):
    product_id: int
    product_title: str
    total_score: float
    grade: str  # Excellent Deal | Very Good Deal | Good | Average | Poor Deal
    confidence: str  # High | Medium | Low
    data_coverage_percent: float
    components: List[ScoreComponentItem] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    contains_reference_seed_data: bool = False
    calculated_at: datetime


class PriceSnapshotRequest(BaseModel):
    product_id: Optional[int] = Field(default=None, ge=1)
    query: Optional[str] = Field(default=None, max_length=200)
    force: bool = False


class PriceSnapshotResponse(BaseModel):
    status: str
    provider_used: str
    products_checked: int
    snapshots_created: int
    skipped_duplicates: int
    errors: List[str] = []
    notice: Optional[str] = None
    scheduler_enabled: bool = False
