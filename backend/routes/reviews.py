"""Review Intelligence, Individual Review Sentiment Analysis, and YouTube Video Review API routes."""

from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from database.session import get_db
from schemas.review import (
    AIProductInsightsResponse,
    AnalyzeReviewsRequest,
    AnalyzeTranscriptRequest,
    ProductVideosResponse,
    RefreshVideosRequest,
    ReviewIntelligenceResponse,
    ReviewListResponse,
    ReviewSingleAnalysisResponse,
    VideoTranscriptAnalysisResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.review_intelligence_service import (
    analyze_product_reviews,
    analyze_single_review,
    generate_ai_product_review_insights,
    get_product_review_intelligence,
    list_product_reviews,
)
from services.youtube_service import (
    analyze_video_transcript,
    get_or_refresh_product_videos,
)
from utils.rate_limit import enforce_rate_limit

router = APIRouter(tags=["Review Intelligence & YouTube Reviews"])


@router.get("/products/{product_id}/review-intelligence", response_model=ReviewIntelligenceResponse)
def get_review_intelligence(
    product_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Return deterministic review metrics and cached/extracted qualitative feedback themes."""
    res = get_product_review_intelligence(db, product_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.get("/products/{product_id}/reviews", response_model=ReviewListResponse)
def get_product_reviews(
    product_id: int = Path(..., ge=1),
    sentiment: Optional[str] = Query(
        default=None,
        pattern="^(all|positive|negative|neutral|mixed|unknown|Positive|Negative|Neutral|Mixed|Unknown)$",
    ),
    star_rating: Optional[int] = Query(default=None, ge=1, le=5),
    search: Optional[str] = Query(default=None, max_length=120),
    store_id: Optional[int] = Query(default=None, ge=1),
    sort_by: str = Query(
        default="date_desc",
        pattern="^(date_desc|date_asc|rating_desc|rating_asc)$",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """List paginated customer reviews filtered by sentiment, star rating, store, or text search."""
    res = list_product_reviews(
        db=db,
        product_id=product_id,
        sentiment=sentiment,
        star_rating=star_rating,
        search=search,
        store_id=store_id,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.post(
    "/products/{product_id}/analyze-reviews",
    response_model=ReviewIntelligenceResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def trigger_review_analysis(
    product_id: int = Path(..., ge=1),
    payload: Optional[AnalyzeReviewsRequest] = Body(default=None),
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Classify unanalyzed/version-stale customer reviews and synthesize themes via Groq/Gemini."""
    req = payload or AnalyzeReviewsRequest()
    res = analyze_product_reviews(
        db=db,
        product_id=product_id,
        force=req.force,
        preferred_provider=req.preferred_provider,
        ai_manager=ai_manager,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.post(
    "/products/{product_id}/ai-review-insights",
    response_model=AIProductInsightsResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def create_ai_product_review_insights(
    product_id: int = Path(..., ge=1),
    payload: Optional[AnalyzeReviewsRequest] = Body(default=None),
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Generate (or retrieve cached) Gemini AI-Generated Product Insights.

    Clearly distinguished from genuine customer reviews; never fabricates counts or ratings.
    """
    req = payload or AnalyzeReviewsRequest()
    res = generate_ai_product_review_insights(
        db=db,
        product_id=product_id,
        force=req.force,
        preferred_provider=req.preferred_provider or "gemini",
        ai_manager=ai_manager,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.get("/reviews/{review_id}/analysis", response_model=ReviewSingleAnalysisResponse)
def get_single_review_analysis(
    review_id: int = Path(..., ge=1),
    force: bool = Query(default=False),
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Return cached or fresh text-based sentiment classification for a single review."""
    res = analyze_single_review(
        db=db,
        review_id=review_id,
        force=force,
        ai_manager=ai_manager,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    return res


@router.get("/products/{product_id}/videos", response_model=ProductVideosResponse)
def get_product_youtube_videos(
    product_id: int = Path(..., ge=1),
    refresh: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=20),
    page_token: Optional[str] = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
):
    """Fetch cached YouTube review videos or query YouTube Data API when stale/requested."""
    res = get_or_refresh_product_videos(
        db=db,
        product_id=product_id,
        refresh=refresh,
        page=page,
        page_size=page_size,
        page_token=page_token,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.post(
    "/products/{product_id}/videos/refresh",
    response_model=ProductVideosResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def refresh_product_youtube_videos(
    product_id: int = Path(..., ge=1),
    payload: Optional[RefreshVideosRequest] = Body(default=None),
    db: Session = Depends(get_db),
):
    """Force-refresh YouTube video review metadata from the official YouTube Data API."""
    req = payload or RefreshVideosRequest()
    res = get_or_refresh_product_videos(
        db=db,
        product_id=product_id,
        refresh=req.force,
        page=1,
        page_size=req.max_results,
        page_token=req.page_token,
        max_results=req.max_results,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.post(
    "/videos/{video_id}/analyze-transcript",
    response_model=VideoTranscriptAnalysisResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def analyze_youtube_video_transcript(
    video_id: int = Path(..., ge=1),
    payload: Optional[AnalyzeTranscriptRequest] = Body(default=None),
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Analyze authorized video transcript text only; never generates summaries from title alone."""
    req = payload or AnalyzeTranscriptRequest()
    res = analyze_video_transcript(
        db=db,
        video_id=video_id,
        transcript_text=req.transcript_text,
        preferred_provider=req.preferred_provider,
        ai_manager=ai_manager,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video record not found.")
    return res
