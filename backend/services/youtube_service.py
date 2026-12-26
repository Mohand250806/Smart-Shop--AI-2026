"""Official YouTube Data API search, metadata caching, and authorized transcript analysis service."""

from datetime import datetime, timedelta, timezone
import logging
import re
from typing import Callable, Dict, List, Optional, Tuple
import httpx
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from config.settings import Settings, get_settings
from models.product import Product, ReviewVideo
from schemas.review import (
    ProductVideosResponse,
    ReviewVideoResponse,
    VideoTranscriptAnalysis,
    VideoTranscriptAnalysisResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import (
    UNTRUSTED_REVIEW_SYSTEM_PROMPT,
    build_transcript_analysis_prompt,
)
from services.ai.response_parser import parse_structured_model

logger = logging.getLogger("smart_shop.youtube")

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"

CATEGORY_HINTS: Dict[str, str] = {
    "smartphones": "camera battery gaming review",
    "laptops": "performance thermals battery review",
    "televisions": "picture quality gaming review",
    "headphones": "sound anc mic battery review",
    "refrigerators": "cooling noise energy review",
    "washing machines": "wash quality spin noise review",
}


class _AIVideoTranscriptPayload(BaseModel):
    advantages: List[str] = []
    disadvantages: List[str] = []
    performance_observations: str = "Not discussed in available transcript."
    build_quality_observations: str = "Not discussed in available transcript."
    battery_observations: str = "Not discussed in available transcript."
    camera_observations: str = "Not discussed in available transcript."
    final_opinion: str = ""
    limitations: List[str] = []


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _clean_text(text: Optional[str], max_len: int = 240) -> str:
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or "")).strip()[:max_len]


def _parse_int_or_none(raw_val: object) -> Optional[int]:
    if raw_val is None or isinstance(raw_val, bool):
        return None
    try:
        val = int(str(raw_val).strip())
        return val if val >= 0 else None
    except (TypeError, ValueError):
        return None


def build_youtube_review_query(product: Product) -> str:
    """Build category-specific review search query from product title, brand, and category."""
    brand = (product.brand or "").strip()
    title = re.sub(r"\([^)]*\)", "", product.title or "").strip()
    words = title.split()
    short_title = " ".join(words[:6]).strip()
    base = short_title if (brand.lower() in short_title.lower() or not brand) else f"{brand} {short_title}"
    hint = CATEGORY_HINTS.get((product.category or "").strip().lower(), "review")
    query = f"{base} {hint}".strip()
    return query[:180]


def _video_to_response(video: ReviewVideo) -> ReviewVideoResponse:
    parsed_analysis: Optional[VideoTranscriptAnalysis] = None
    if video.transcript_available and video.transcript_analysis_json:
        try:
            parsed_analysis = VideoTranscriptAnalysis.model_validate(video.transcript_analysis_json)
        except Exception:
            parsed_analysis = None

    return ReviewVideoResponse(
        id=video.id,
        product_id=video.product_id,
        youtube_video_id=video.youtube_video_id,
        title=video.title,
        channel_name=video.channel_name,
        thumbnail_url=video.thumbnail_url,
        video_url=video.video_url,
        description=video.description,
        published_at=video.published_at,
        view_count=video.view_count,
        like_count=video.like_count,
        duration_iso=video.duration_iso,
        search_query_used=video.search_query_used,
        transcript_available=video.transcript_available,
        transcript_summary=video.transcript_summary,
        transcript_analysis=parsed_analysis,
        last_fetched_at=video.last_fetched_at,
    )


def _load_cached_videos(db: Session, product_id: int) -> List[ReviewVideo]:
    return list(
        db.scalars(
            select(ReviewVideo)
            .where(ReviewVideo.product_id == product_id)
            .order_by(desc(ReviewVideo.last_fetched_at), desc(ReviewVideo.id))
        ).all()
    )


def _paginate_videos(videos: List[ReviewVideo], page: int, page_size: int) -> List[ReviewVideoResponse]:
    start = (page - 1) * page_size
    return [_video_to_response(v) for v in videos[start : start + page_size]]


def _extract_quota_or_error_reason(resp: httpx.Response) -> Tuple[str, str]:
    """Parse safe error category without exposing URLs or API keys."""
    status_code = resp.status_code
    reason = ""
    try:
        err_json = resp.json()
        errors = err_json.get("error", {}).get("errors") or []
        if errors and isinstance(errors, list):
            reason = str(errors[0].get("reason") or "")
    except Exception:
        reason = ""

    low_reason = reason.lower()
    if status_code == 403 and any(
        k in low_reason for k in ("quota", "dailylimit", "ratelimit", "userratelimit")
    ):
        return (
            "quota_exceeded",
            "YouTube Data API daily quota exceeded. Existing cached videos remain available.",
        )
    if status_code in (400, 401, 403) and any(k in low_reason for k in ("keyinvalid", "forbidden", "accessnotconfigured")):
        return (
            "provider_error",
            "YouTube API authentication or project access error. Check YOUTUBE_API_KEY configuration.",
        )
    return (
        "provider_error",
        f"YouTube Data API request failed (HTTP {status_code}). Existing valid records were preserved.",
    )


def _fetch_youtube_api_payload(
    query: str,
    api_key: str,
    max_results: int,
    page_token: Optional[str],
    http_client: Optional[httpx.Client] = None,
) -> Tuple[str, Optional[str], List[dict], Optional[str], Optional[str]]:
    """Call YouTube search.list & videos.list cleanly without ever logging api_key."""
    search_params = {
        "part": "snippet",
        "type": "video",
        "q": query,
        "maxResults": min(max(max_results, 1), 20),
        "relevanceLanguage": "en",
        "safeSearch": "moderate",
        "key": api_key,
    }
    if page_token:
        search_params["pageToken"] = page_token

    def _do_requests(client: httpx.Client):
        s_resp = client.get(YOUTUBE_SEARCH_URL, params=search_params, timeout=12.0)
        if s_resp.status_code != 200:
            code_status, msg = _extract_quota_or_error_reason(s_resp)
            return code_status, msg, [], None, None

        s_json = s_resp.json()
        items = s_json.get("items") or []
        next_tok = s_json.get("nextPageToken")
        prev_tok = s_json.get("prevPageToken")

        # Extract deduplicated non-empty video IDs
        ordered_ids: List[str] = []
        seen_ids = set()
        snippet_fallback: Dict[str, dict] = {}
        for entry in items:
            vid = ((entry.get("id") or {}).get("videoId") or "").strip()
            if not vid or vid in seen_ids:
                continue
            seen_ids.add(vid)
            ordered_ids.append(vid)
            snippet_fallback[vid] = entry.get("snippet") or {}

        if not ordered_ids:
            return "connected", None, [], next_tok, prev_tok

        # Fetch full statistics, descriptions, durations & verify video availability
        v_resp = client.get(
            YOUTUBE_VIDEOS_URL,
            params={
                "part": "snippet,statistics,contentDetails,status",
                "id": ",".join(ordered_ids),
                "key": api_key,
            },
            timeout=12.0,
        )
        if v_resp.status_code != 200:
            code_status, msg = _extract_quota_or_error_reason(v_resp)
            return code_status, msg, [], None, None

        v_json = v_resp.json()
        v_map = {str(v.get("id")): v for v in (v_json.get("items") or []) if v.get("id")}

        normalized: List[dict] = []
        for vid in ordered_ids:
            # Skip unavailable/deleted/private videos absent from videos.list or blocked
            full_item = v_map.get(vid)
            if not full_item:
                continue
            status_obj = full_item.get("status") or {}
            if status_obj.get("privacyStatus") in ("private", "rejected") or status_obj.get("uploadStatus") == "deleted":
                continue

            snip = full_item.get("snippet") or snippet_fallback.get(vid) or {}
            title = (snip.get("title") or "").strip()
            if not title or title.lower() in ("deleted video", "private video"):
                continue

            thumbs = snip.get("thumbnails") or {}
            thumb_url = (
                (thumbs.get("high") or {}).get("url")
                or (thumbs.get("medium") or {}).get("url")
                or (thumbs.get("default") or {}).get("url")
                or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            )
            stats = full_item.get("statistics") or {}
            details = full_item.get("contentDetails") or {}

            normalized.append(
                {
                    "youtube_video_id": vid[:64],
                    "title": title[:300],
                    "channel_name": (snip.get("channelTitle") or "YouTube Creator").strip()[:160],
                    "thumbnail_url": str(thumb_url)[:1024],
                    "video_url": f"https://www.youtube.com/watch?v={vid}",
                    "description": (snip.get("description") or "").strip()[:3000] or None,
                    "published_at": str(snip.get("publishedAt") or "")[:64] or None,
                    "view_count": _parse_int_or_none(stats.get("viewCount")),
                    "like_count": _parse_int_or_none(stats.get("likeCount")),
                    "duration_iso": str(details.get("duration") or "")[:32] or None,
                }
            )
        return "connected", None, normalized, next_tok, prev_tok

    try:
        if http_client is not None:
            return _do_requests(http_client)
        with httpx.Client(timeout=12.0) as client:
            return _do_requests(client)
    except httpx.HTTPError as exc:
        logger.warning("YouTube Data API network error: %s", type(exc).__name__)
        return (
            "provider_error",
            f"YouTube Data API connection error ({type(exc).__name__}). Cached videos remain preserved.",
            [],
            None,
            None,
        )


def _upsert_youtube_videos(
    db: Session,
    product_id: int,
    search_query: str,
    records: List[dict],
) -> None:
    now = datetime.now(timezone.utc)
    seen = set()
    for row in records:
        vid = row["youtube_video_id"]
        if vid in seen:
            continue
        seen.add(vid)

        existing = db.scalar(
            select(ReviewVideo).where(
                ReviewVideo.product_id == product_id,
                ReviewVideo.youtube_video_id == vid,
            )
        )
        if existing:
            existing.title = row["title"]
            existing.channel_name = row["channel_name"]
            existing.thumbnail_url = row["thumbnail_url"]
            existing.video_url = row["video_url"]
            existing.description = row.get("description")
            existing.published_at = row.get("published_at")
            existing.view_count = row.get("view_count")
            existing.like_count = row.get("like_count")
            existing.duration_iso = row.get("duration_iso")
            existing.search_query_used = search_query
            existing.last_fetched_at = now
        else:
            db.add(
                ReviewVideo(
                    product_id=product_id,
                    youtube_video_id=vid,
                    title=row["title"],
                    channel_name=row["channel_name"],
                    thumbnail_url=row["thumbnail_url"],
                    video_url=row["video_url"],
                    description=row.get("description"),
                    published_at=row.get("published_at"),
                    view_count=row.get("view_count"),
                    like_count=row.get("like_count"),
                    duration_iso=row.get("duration_iso"),
                    search_query_used=search_query,
                    transcript_available=False,
                    last_fetched_at=now,
                )
            )
    db.flush()


def get_or_refresh_product_videos(
    db: Session,
    product_id: int,
    refresh: bool = False,
    page: int = 1,
    page_size: int = 6,
    page_token: Optional[str] = None,
    max_results: int = 6,
    settings: Optional[Settings] = None,
    http_client: Optional[httpx.Client] = None,
) -> Optional[ProductVideosResponse]:
    """Return cached YouTube review videos or refresh safely via YouTube Data API."""
    product = db.get(Product, product_id)
    if not product:
        return None

    cfg = settings or get_settings()
    cached = _load_cached_videos(db, product_id)
    search_query = build_youtube_review_query(product)
    now = datetime.now(timezone.utc)

    cache_fresh = False
    if cached and not refresh and not page_token:
        newest = max(
            (_ensure_utc(v.last_fetched_at) for v in cached if v.last_fetched_at is not None),
            default=None,
        )
        if newest is not None and (now - newest) < timedelta(hours=cfg.youtube_cache_hours):
            cache_fresh = True

    if cache_fresh:
        return ProductVideosResponse(
            product_id=product.id,
            product_title=product.title,
            status="cached",
            notice=f"Served from database cache (valid up to {cfg.youtube_cache_hours}h).",
            search_query_used=cached[0].search_query_used or search_query,
            cache_hit=True,
            page=page,
            page_size=page_size,
            total_cached=len(cached),
            videos=_paginate_videos(cached, page, page_size),
        )

    api_key = (cfg.youtube_api_key or "").strip()
    if not api_key:
        return ProductVideosResponse(
            product_id=product.id,
            product_title=product.title,
            status="awaiting_api_configuration",
            notice=(
                "YOUTUBE_API_KEY is not configured in backend/.env. "
                "Live YouTube video review discovery awaits API configuration."
            ),
            search_query_used=search_query,
            cache_hit=bool(cached),
            page=page,
            page_size=page_size,
            total_cached=len(cached),
            videos=_paginate_videos(cached, page, page_size),
        )

    fetch_status, err_msg, records, next_tok, prev_tok = _fetch_youtube_api_payload(
        query=search_query,
        api_key=api_key,
        max_results=max_results,
        page_token=page_token,
        http_client=http_client,
    )

    if fetch_status != "connected":
        # Never delete or corrupt existing cached video rows on quota/API errors
        return ProductVideosResponse(
            product_id=product.id,
            product_title=product.title,
            status=fetch_status,
            notice=err_msg,
            search_query_used=search_query,
            cache_hit=bool(cached),
            page=page,
            page_size=page_size,
            total_cached=len(cached),
            videos=_paginate_videos(cached, page, page_size),
        )

    if records:
        _upsert_youtube_videos(db, product_id, search_query, records)
    updated_videos = _load_cached_videos(db, product_id)

    notice = None if records else "No relevant available review videos matched this query on YouTube."
    return ProductVideosResponse(
        product_id=product.id,
        product_title=product.title,
        status="connected",
        notice=notice,
        search_query_used=search_query,
        cache_hit=False,
        page=page,
        page_size=page_size,
        total_cached=len(updated_videos),
        next_page_token=next_tok,
        prev_page_token=prev_tok,
        videos=_paginate_videos(updated_videos, page, page_size),
    )


def _default_transcript_fetcher(youtube_video_id: str) -> Optional[str]:
    """Fetch official public captions if enabled without bypassing any YouTube restrictions."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        fetched = YouTubeTranscriptApi().fetch(youtube_video_id, languages=["en", "en-IN", "en-US"])
        pieces = []
        for entry in fetched:
            txt = getattr(entry, "text", None)
            if txt is None and isinstance(entry, dict):
                txt = entry.get("text")
            if txt:
                pieces.append(str(txt).strip())
        joined = " ".join(pieces).strip()
        return joined if len(joined) >= 80 else None
    except Exception:
        return None


def _summarize_transcript_deterministically(transcript_text: str) -> _AIVideoTranscriptPayload:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", transcript_text) if len(s.strip()) > 15]
    adv: List[str] = []
    dis: List[str] = []
    perf = "Not discussed in available transcript."
    build = "Not discussed in available transcript."
    batt = "Not discussed in available transcript."
    cam = "Not discussed in available transcript."

    for s in sentences:
        low = s.lower()
        clean = _clean_text(s, 180)
        if any(w in low for w in ("great", "good", "impressive", "love", "fast", "smooth", "bright", "recommend")):
            adv.append(clean)
        if any(w in low for w in ("bad", "poor", "slow", "heat", "heavy", "expensive", "miss", "lack", "con", "downside")):
            dis.append(clean)
        if perf.startswith("Not discussed") and any(w in low for w in ("performance", "speed", "chip", "gaming", "fps", "audio")):
            perf = clean
        if build.startswith("Not discussed") and any(w in low for w in ("build", "hinge", "design", "aluminum", "plastic", "weight")):
            build = clean
        if batt.startswith("Not discussed") and any(w in low for w in ("battery", "charging", "hour", "backup", "watt")):
            batt = clean
        if cam.startswith("Not discussed") and any(w in low for w in ("camera", "photo", "video", "sensor", "megapixel", "mic")):
            cam = clean

    return _AIVideoTranscriptPayload(
        advantages=list(dict.fromkeys(adv))[:5],
        disadvantages=list(dict.fromkeys(dis))[:5],
        performance_observations=perf,
        build_quality_observations=build,
        battery_observations=batt,
        camera_observations=cam,
        final_opinion=_clean_text(sentences[-1], 220) if sentences else "Summary derived from transcript excerpt.",
        limitations=[
            "Reflects only observations from the speaker transcript; AI keys unavailable for abstractive synthesis."
        ],
    )


def analyze_video_transcript(
    db: Session,
    video_id: int,
    transcript_text: Optional[str] = None,
    preferred_provider: Optional[str] = None,
    ai_manager: Optional[AIManager] = None,
    transcript_fetcher: Optional[Callable[[str], Optional[str]]] = None,
) -> Optional[VideoTranscriptAnalysisResponse]:
    """Analyze authorized transcript text only; never summarize from title when unavailable."""
    video = db.get(ReviewVideo, video_id)
    if not video:
        return None

    # Reuse cached verified transcript analysis unless fresh authorized transcript text is supplied
    if (
        not transcript_text
        and video.transcript_available
        and video.transcript_analysis_json
    ):
        return VideoTranscriptAnalysisResponse(
            video=_video_to_response(video),
            status="completed",
            message="Loaded cached transcript analysis.",
            ai_status="cached",
            fallback_triggered=False,
        )

    cleaned_input = (transcript_text or "").strip()
    if not cleaned_input:
        fetcher = transcript_fetcher or _default_transcript_fetcher
        cleaned_input = (fetcher(video.youtube_video_id) or "").strip()

    if len(cleaned_input) < 80:
        # Honest unavailability — do NOT pretend to summarize or fabricate from video title!
        video.transcript_available = False
        video.transcript_summary = None
        video.transcript_analysis_json = None
        db.flush()
        return VideoTranscriptAnalysisResponse(
            video=_video_to_response(video),
            status="transcript_unavailable",
            message=(
                "Authorized captions or transcript text are unavailable for this video. "
                "Watch on YouTube directly; no summary was fabricated from the title alone."
            ),
            ai_status="not_requested",
            fallback_triggered=False,
        )

    trimmed_transcript = re.sub(r"[\x00-\x1f\x7f]+", " ", cleaned_input)[:12000]
    mgr = ai_manager or get_ai_manager()
    ai_res = mgr.generate(
        AIRequest(
            messages=[
                AIMessage(
                    role="user",
                    content=build_transcript_analysis_prompt(video.title, trimmed_transcript),
                )
            ],
            system_instruction=UNTRUSTED_REVIEW_SYSTEM_PROMPT,
            max_tokens=800,
            temperature=0.15,
        ),
        preferred_provider=preferred_provider,
    )

    parsed: Optional[_AIVideoTranscriptPayload] = None
    if ai_res.status == "connected" and ai_res.text:
        parsed = parse_structured_model(ai_res.text, _AIVideoTranscriptPayload)

    if parsed is None:
        parsed = _summarize_transcript_deterministically(trimmed_transcript)
        prov_used = "deterministic-transcript"
        model_used = "transcript-extractor-v1"
        ai_status = "invalid_ai_json" if ai_res.status == "connected" else ai_res.status
    else:
        prov_used = ai_res.provider_used
        model_used = ai_res.model_used
        ai_status = "connected"

    now = datetime.now(timezone.utc)
    analysis_obj = VideoTranscriptAnalysis(
        advantages=[_clean_text(a, 180) for a in parsed.advantages[:6] if _clean_text(a, 180)],
        disadvantages=[_clean_text(d, 180) for d in parsed.disadvantages[:6] if _clean_text(d, 180)],
        performance_observations=_clean_text(parsed.performance_observations, 220)
        or "Not discussed in available transcript.",
        build_quality_observations=_clean_text(parsed.build_quality_observations, 220)
        or "Not discussed in available transcript.",
        battery_observations=_clean_text(parsed.battery_observations, 220)
        or "Not discussed in available transcript.",
        camera_observations=_clean_text(parsed.camera_observations, 220)
        or "Not discussed in available transcript.",
        final_opinion=_clean_text(parsed.final_opinion, 240),
        limitations=[_clean_text(lim, 200) for lim in parsed.limitations[:5] if _clean_text(lim, 200)]
        or ["Analysis covers available transcript text only and reflects one reviewer's opinion."],
        provider_used=prov_used,
        model_used=model_used,
        analyzed_at=now,
    )

    video.transcript_available = True
    video.transcript_summary = analysis_obj.final_opinion
    video.transcript_analysis_json = analysis_obj.model_dump(mode="json")
    db.flush()

    return VideoTranscriptAnalysisResponse(
        video=_video_to_response(video),
        status="completed",
        message="Analyzed available video transcript text.",
        ai_status=ai_status,
        fallback_triggered=ai_res.fallback_triggered,
    )
