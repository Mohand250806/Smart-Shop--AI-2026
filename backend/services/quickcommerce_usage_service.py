"""QuickCommerce Credit Protection & Daily Usage Tracking Service.

Enforces strict credit safety to protect limited API credit allocations:
1. Verifies remaining credits via QuickCommerce /v1/credits before calling search.
2. Enforces daily request cap (QUICKCOMMERCE_MAX_REQUESTS_PER_DAY=5).
3. Verifies whether valid PostgreSQL cache already exists to prevent duplicate calls.
4. Tracks daily requests and credit consumption accurately.
"""

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config.settings import Settings, get_settings
from models.product import Product
from services.providers.quickcommerce_provider import QuickCommerceProductProvider

logger = logging.getLogger("smart_shop.services.quickcommerce_usage")

# In-memory daily usage tracking
_daily_usage_cache = {
    "date": date.today().isoformat(),
    "requests_today": 0,
    "last_credit_check": None,
    "cached_credits": None,
}


def _get_today_str() -> str:
    return date.today().isoformat()


def _ensure_today():
    today = _get_today_str()
    if _daily_usage_cache["date"] != today:
        _daily_usage_cache["date"] = today
        _daily_usage_cache["requests_today"] = 0


def get_quickcommerce_usage_summary(
    settings: Optional[Settings] = None,
    force_refresh_credits: bool = False,
) -> dict:
    """Return transparent status of QuickCommerce usage, remaining credits, and daily limits."""
    cfg = settings or get_settings()
    _ensure_today()
    qc_provider = QuickCommerceProductProvider(cfg)

    cred_info = qc_provider.check_credits(force_refresh=force_refresh_credits)
    _daily_usage_cache["cached_credits"] = cred_info
    _daily_usage_cache["last_credit_check"] = datetime.now(timezone.utc).isoformat()

    requests_today = _daily_usage_cache["requests_today"]
    max_per_day = getattr(cfg, "quickcommerce_max_requests_per_day", 5)
    total_available = cred_info.get("total_available", 0)

    is_enabled = bool(getattr(cfg, "quickcommerce_enabled", True))
    is_configured = qc_provider.is_configured()

    if not is_enabled:
        status_text = "disabled_by_config"
    elif not is_configured:
        status_text = "unconfigured"
    elif total_available <= 0:
        status_text = "credits_exhausted"
    elif requests_today >= max_per_day:
        status_text = "daily_limit_reached"
    else:
        status_text = "active_protected"

    return {
        "enabled": is_enabled,
        "configured": is_configured,
        "status": status_text,
        "daily_requests_today": requests_today,
        "daily_limit": max_per_day,
        "daily_requests_remaining": max(0, max_per_day - requests_today),
        "credits_available": total_available,
        "credits_used": cred_info.get("total_used", 0),
        "is_exhausted": cred_info.get("is_exhausted", total_available <= 0),
        "last_checked_at": _daily_usage_cache["last_credit_check"],
    }


def can_call_quickcommerce(
    db: Session,
    query: str,
    category: Optional[str] = None,
    settings: Optional[Settings] = None,
) -> Tuple[bool, str]:
    """
    Evaluate whether a QuickCommerce API search request is permitted.
    Returns (True, "permitted") or (False, reason).
    """
    cfg = settings or get_settings()

    # 1. Feature Flag Check
    if not getattr(cfg, "quickcommerce_enabled", True):
        return False, "QuickCommerce is disabled by configuration (QUICKCOMMERCE_ENABLED=false)."

    # 2. Key configuration check
    qc_provider = QuickCommerceProductProvider(cfg)
    if not qc_provider.is_configured():
        return False, "QUICKCOMMERCE_API_KEY is not configured in backend/.env."

    # 3. Daily Request Safety Limit Check
    _ensure_today()
    requests_today = _daily_usage_cache["requests_today"]
    max_per_day = getattr(cfg, "quickcommerce_max_requests_per_day", 5)
    if requests_today >= max_per_day:
        logger.info(
            "QuickCommerce daily safety limit reached (%d/%d requests). Protecting credits.",
            requests_today,
            max_per_day,
        )
        return False, f"Daily QuickCommerce limit reached ({requests_today}/{max_per_day} requests today). Preserving credits."

    # 4. Check Credits endpoint (/v1/credits)
    cred_info = qc_provider.check_credits()
    total_avail = cred_info.get("total_available", 0)
    if total_avail <= 0 or cred_info.get("is_exhausted"):
        logger.info("QuickCommerce has 0 credits available (%s). Skipping request.", cred_info)
        return False, "QuickCommerce account has 0 available credits. Preserving API credits."

    # 5. PostgreSQL Cache Check (prevent repeated API calls for same product)
    now = datetime.now(timezone.utc)
    cache_window = getattr(cfg, "offer_refresh_interval_minutes", 120)
    cutoff = now - timedelta(minutes=cache_window)
    clean_q = query.strip()

    if clean_q:
        cached_count = db.scalar(
            select(func.count(Product.id)).where(
                Product.source_provider == "quickcommerce",
                Product.title.ilike(f"%{clean_q}%"),
                Product.updated_at >= cutoff,
            )
        ) or 0
        if cached_count >= 1:
            logger.info("Reusing %d valid cached QuickCommerce products for '%s'.", cached_count, clean_q)
            return False, f"Reusing {cached_count} cached QuickCommerce products from PostgreSQL (updated within {cache_window}m)."

    return True, "permitted"


def record_quickcommerce_request(query: str, endpoint: str = "/v1/groupsearch") -> int:
    """Record a consumed QuickCommerce request to enforce the daily safety cap."""
    _ensure_today()
    _daily_usage_cache["requests_today"] += 1
    logger.info(
        "Recorded QuickCommerce API request for '%s' on %s. Today's total: %d",
        query,
        endpoint,
        _daily_usage_cache["requests_today"],
    )
    return _daily_usage_cache["requests_today"]
