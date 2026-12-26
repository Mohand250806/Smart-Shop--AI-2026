"""Deterministic Price Intelligence and Buy Now / Wait Advisor service."""

import json
import statistics
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.product import PriceHistory, Product, ProductPrice
from schemas.intelligence import (
    BuyAdviceResponse,
    PriceHistoryDetailResponse,
    PriceIntelligenceResponse,
    WindowPriceChange,
)
from schemas.product import PriceHistoryPoint, ProductPriceResponse
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import SHOPPING_SYSTEM_PROMPT


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _load_product_for_intelligence(db: Session, product_id: int) -> Optional[Product]:
    stmt = (
        select(Product)
        .options(
            joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(Product.price_history).joinedload(PriceHistory.store),
        )
        .where(Product.id == product_id)
    )
    return db.scalars(stmt).unique().first()


def _classify_trend(history_sorted: List[PriceHistory], current_lowest: Optional[float]) -> str:
    """Classify price trajectory deterministically using baseline vs latest prices."""
    if len(history_sorted) < 2:
        return "Insufficient Data"

    prices = [h.price for h in history_sorted]
    first_half = prices[: max(1, len(prices) // 2)]
    baseline = sum(first_half) / len(first_half)
    latest = current_lowest if current_lowest is not None else prices[-1]

    if baseline <= 0:
        return "Insufficient Data"

    pct_change = ((latest - baseline) / baseline) * 100.0
    if pct_change <= -8.0:
        return "Strongly Decreasing"
    if pct_change <= -2.5:
        return "Decreasing"
    if pct_change < 2.5:
        return "Stable"
    if pct_change < 8.0:
        return "Increasing"
    return "Strongly Increasing"


def _compute_window_changes(
    history_sorted: List[PriceHistory],
    current_lowest: Optional[float],
    now: datetime,
) -> List[WindowPriceChange]:
    """Compute price delta across 7, 30, 90, and 180 day lookback windows."""
    windows = [7, 30, 90, 180]
    results: List[WindowPriceChange] = []

    if not history_sorted or current_lowest is None:
        for d in windows:
            results.append(WindowPriceChange(days=d, available=False, note="Not enough historical data yet."))
        return results

    oldest_ts = _ensure_utc(history_sorted[0].recorded_at)
    for days in windows:
        cutoff = now - timedelta(days=days)
        # Need history spanning back near/before the window, or points inside the window
        in_window = [h for h in history_sorted if (_ensure_utc(h.recorded_at) or now) >= cutoff]
        before_or_at = [h for h in history_sorted if (_ensure_utc(h.recorded_at) or now) <= cutoff]

        if before_or_at:
            ref_point = before_or_at[-1]
        elif len(in_window) >= 2 and oldest_ts and (now - oldest_ts).days >= max(2, days // 3):
            ref_point = in_window[0]
        else:
            results.append(
                WindowPriceChange(
                    days=days,
                    current_price=current_lowest,
                    available=False,
                    note="Not enough historical data yet.",
                )
            )
            continue

        past_p = ref_point.price
        diff = round(current_lowest - past_p, 2)
        pct = round((diff / past_p) * 100.0, 2) if past_p > 0 else 0.0
        direction = "decreased" if diff < 0 else ("increased" if diff > 0 else "unchanged")
        results.append(
            WindowPriceChange(
                days=days,
                past_price=past_p,
                current_price=current_lowest,
                change_amount=diff,
                change_percent=pct,
                available=True,
                note=f"Price {direction} by {abs(pct):.1f}% over ~{days} days.",
            )
        )

    return results


def get_product_price_history_detail(
    db: Session, product_id: int
) -> Optional[PriceHistoryDetailResponse]:
    """Return chronological price history with explicit seed vs live retailer provenance."""
    product = _load_product_for_intelligence(db, product_id)
    if not product:
        return None

    history_sorted = sorted(
        product.price_history,
        key=lambda h: (_ensure_utc(h.recorded_at) or datetime.min.replace(tzinfo=timezone.utc), h.id),
    )
    points = [
        PriceHistoryPoint(
            id=h.id,
            store_id=h.store_id,
            store_name=h.store.name if h.store else "Store",
            price=h.price,
            original_price=h.original_price,
            currency=h.currency,
            recorded_at=h.recorded_at,
        )
        for h in history_sorted
    ]

    seed_count = sum(1 for h in history_sorted if getattr(h, "is_reference_seed", False) or product.is_reference_seed)
    live_count = len(history_sorted) - seed_count

    notice = None
    if len(history_sorted) < 2:
        notice = "Not enough historical data yet."
    elif seed_count > 0:
        notice = (
            f"{seed_count} history point(s) belong to the development reference dataset, "
            "not live external retailer scraping."
        )

    currency = history_sorted[0].currency if history_sorted else (product.prices[0].currency if product.prices else "INR")
    return PriceHistoryDetailResponse(
        product_id=product.id,
        product_title=product.title,
        currency=currency,
        total_points=len(points),
        verified_live_points=live_count,
        reference_seed_points=seed_count,
        contains_reference_seed_data=seed_count > 0,
        notice=notice,
        points=points,
    )


def analyze_price_intelligence(
    db: Session,
    product_id: int,
    include_ai: bool = False,
    ai_manager: Optional[AIManager] = None,
) -> Optional[PriceIntelligenceResponse]:
    """Run deterministic historical and cross-store price intelligence for a product."""
    product = _load_product_for_intelligence(db, product_id)
    if not product:
        return None

    now = datetime.now(timezone.utc)
    sorted_prices = sorted(product.prices, key=lambda p: p.current_price)
    lowest_offer = sorted_prices[0] if sorted_prices else None
    highest_offer = sorted_prices[-1] if sorted_prices else None
    current_lowest = lowest_offer.current_price if lowest_offer else None
    current_highest = highest_offer.current_price if highest_offer else None
    currency = lowest_offer.currency if lowest_offer else "INR"

    store_items = [
        ProductPriceResponse(
            id=p.id,
            store_id=p.store_id,
            store_name=p.store.name if p.store else "Unknown Store",
            store_slug=p.store.slug if p.store else "unknown",
            store_domain=p.store.domain if p.store else None,
            current_price=p.current_price,
            original_price=p.original_price,
            discount_percent=p.discount_percent,
            currency=p.currency,
            delivery_info=p.delivery_info,
            availability=p.availability,
            product_url=p.product_url,
            rating=p.rating,
            is_lowest=(current_lowest is not None and p.current_price == current_lowest),
            last_checked_at=p.last_checked_at,
        )
        for p in sorted_prices
    ]

    history_sorted = sorted(
        product.price_history,
        key=lambda h: (_ensure_utc(h.recorded_at) or datetime.min.replace(tzinfo=timezone.utc), h.id),
    )

    seed_count = sum(1 for h in history_sorted if getattr(h, "is_reference_seed", False) or product.is_reference_seed)
    live_count = len(history_sorted) - seed_count

    hist_min = hist_max = hist_avg = pct_vs_avg = savings_vs_max = volatility = None
    lowest_date = highest_date = lowest_store = None
    insufficient_notice = None

    if history_sorted:
        prices_vals = [h.price for h in history_sorted]
        min_row = min(history_sorted, key=lambda h: h.price)
        max_row = max(history_sorted, key=lambda h: h.price)

        hist_min = min_row.price
        lowest_date = min_row.recorded_at
        lowest_store = min_row.store.name if min_row.store else None

        hist_max = max_row.price
        highest_date = max_row.recorded_at

        hist_avg = round(sum(prices_vals) / len(prices_vals), 2)
        if current_lowest is not None and hist_avg > 0:
            pct_vs_avg = round(((current_lowest - hist_avg) / hist_avg) * 100.0, 2)
        if current_lowest is not None:
            savings_vs_max = round(max(0.0, hist_max - current_lowest), 2)
        if len(prices_vals) >= 2 and hist_avg > 0:
            volatility = round((statistics.pstdev(prices_vals) / hist_avg) * 100.0, 2)

    if len(history_sorted) < 2:
        insufficient_notice = "Not enough historical data yet."

    trend_label = _classify_trend(history_sorted, current_lowest)
    window_changes = _compute_window_changes(history_sorted, current_lowest, now)

    timestamps = [
        _ensure_utc(t)
        for t in (
            [p.last_checked_at for p in sorted_prices]
            + [h.recorded_at for h in history_sorted]
        )
        if t is not None
    ]
    last_updated = max(timestamps) if timestamps else product.updated_at

    ai_explanation = None
    ai_status = "not_requested"
    provider_used = "none"

    if include_ai:
        mgr = ai_manager or get_ai_manager()
        stats_ctx = {
            "title": product.title,
            "current_lowest_price": current_lowest,
            "historical_avg_price": hist_avg,
            "historical_min_price": hist_min,
            "historical_max_price": hist_max,
            "percent_vs_average": pct_vs_avg,
            "trend_label": trend_label,
            "volatility_percent": volatility,
            "history_point_count": len(history_sorted),
        }
        ai_res = mgr.generate(
            AIRequest(
                messages=[
                    AIMessage(
                        role="user",
                        content=(
                            "Summarize these exact price intelligence metrics in 2 concise factual sentences "
                            "without inventing future guarantees:\n"
                            f"{json.dumps(stats_ctx)}"
                        ),
                    )
                ],
                system_instruction=SHOPPING_SYSTEM_PROMPT,
                max_tokens=220,
            )
        )
        ai_status = ai_res.status
        provider_used = ai_res.provider_used
        if ai_res.status == "connected":
            ai_explanation = ai_res.text.strip()

    return PriceIntelligenceResponse(
        product_id=product.id,
        product_title=product.title,
        currency=currency,
        current_lowest_price=current_lowest,
        current_highest_price=current_highest,
        lowest_store_name=lowest_offer.store.name if lowest_offer and lowest_offer.store else None,
        store_count=len(sorted_prices),
        historical_min_price=hist_min,
        lowest_price_date=lowest_date,
        lowest_price_store=lowest_store,
        historical_max_price=hist_max,
        highest_price_date=highest_date,
        historical_avg_price=hist_avg,
        percent_vs_average=pct_vs_avg,
        historical_savings_vs_max=savings_vs_max,
        volatility_percent=volatility,
        trend_label=trend_label,
        window_changes=window_changes,
        store_comparison=store_items,
        history_point_count=len(history_sorted),
        verified_live_history_count=live_count,
        reference_seed_history_count=seed_count,
        contains_reference_seed_data=seed_count > 0,
        insufficient_history_notice=insufficient_notice,
        last_updated_at=last_updated,
        ai_explanation=ai_explanation,
        ai_status=ai_status,
        provider_used=provider_used,
    )


def generate_buy_advice(
    db: Session,
    product_id: int,
    include_ai: bool = False,
    ai_manager: Optional[AIManager] = None,
) -> Optional[BuyAdviceResponse]:
    """Produce a deterministic BUY NOW / WAIT / GOOD DEAL / INSUFFICIENT DATA recommendation."""
    intel = analyze_price_intelligence(db, product_id, include_ai=False)
    if not intel:
        return None

    reasons: List[str] = []
    risks: List[str] = []

    if intel.current_lowest_price is None or intel.history_point_count < 2 or intel.historical_avg_price is None:
        return BuyAdviceResponse(
            product_id=intel.product_id,
            product_title=intel.product_title,
            currency=intel.currency,
            recommendation="INSUFFICIENT DATA",
            current_price=intel.current_lowest_price,
            historical_average=intel.historical_avg_price,
            lowest_recorded_price=intel.historical_min_price,
            lowest_recorded_date=intel.lowest_price_date,
            percentage_diff_from_average=intel.percent_vs_average,
            supporting_reasons=[
                "Not enough historical price snapshots have been recorded yet to evaluate price timing reliably."
            ],
            potential_risks=[
                "Without historical baseline tracking, current discounts cannot be verified against past lows."
            ],
            data_confidence="Low",
            contains_reference_seed_data=intel.contains_reference_seed_data,
            last_updated_at=intel.last_updated_at,
        )

    cur = intel.current_lowest_price
    avg = intel.historical_avg_price
    hist_min = intel.historical_min_price or cur
    pct_diff = intel.percent_vs_average or 0.0
    max_discount = max((p.discount_percent or 0.0) for p in intel.store_comparison) if intel.store_comparison else 0.0

    # Confidence calculation based on history volume and live vs seed provenance
    if intel.verified_live_history_count >= 5:
        confidence = "High"
    elif intel.history_point_count >= 4:
        confidence = "Medium"
    else:
        confidence = "Low"

    if intel.contains_reference_seed_data:
        risks.append("Historical points include reference development dataset rather than live scraped history.")

    # Deterministic verdict rules
    near_hist_low = cur <= hist_min * 1.02
    well_below_avg = pct_diff <= -3.0

    if near_hist_low and (well_below_avg or intel.trend_label in ("Decreasing", "Strongly Decreasing")):
        verdict = "BUY NOW"
        reasons.append(f"Current lowest price ({intel.currency} {cur:,.0f}) is within 2% of its recorded low ({intel.currency} {hist_min:,.0f}).")
        reasons.append(f"Price is {abs(pct_diff):.1f}% below the historical average ({intel.currency} {avg:,.0f}).")
        if max_discount >= 10:
            reasons.append(f"Active retailer discount of {max_discount:.0f}% is available on {intel.lowest_store_name}.")
        risks.append("Retailer promotions and stock can still fluctuate; future price drops cannot be guaranteed.")
    elif pct_diff <= -1.0 or (pct_diff <= 1.0 and intel.trend_label in ("Decreasing", "Strongly Decreasing")) or (pct_diff <= 0.5 and max_discount >= 15.0):
        verdict = "GOOD DEAL"
        reasons.append(f"Priced {abs(pct_diff):.1f}% {'below' if pct_diff <= 0 else 'near'} historical average with {intel.trend_label.lower()} trend.")
        if intel.historical_savings_vs_max and intel.historical_savings_vs_max > 0:
            reasons.append(f"Saves {intel.currency} {intel.historical_savings_vs_max:,.0f} compared to historical peak.")
        risks.append("Prices have occasionally dipped lower in past snapshots; wait only if your purchase is not urgent.")
    else:
        verdict = "WAIT"
        if pct_diff > 0:
            reasons.append(f"Current price ({intel.currency} {cur:,.0f}) is {pct_diff:.1f}% above the historical average ({intel.currency} {avg:,.0f}).")
        else:
            reasons.append(f"Current price sits above recorded minimum ({intel.currency} {hist_min:,.0f}) without a downward dip.")
        if intel.trend_label in ("Increasing", "Strongly Increasing"):
            reasons.append(f"Recent price trajectory is {intel.trend_label.lower()}.")
        risks.append("Waiting does not guarantee a future drop if inventory tightens or seasonal sales end.")

    if intel.store_count < 2:
        risks.append("Only one active retailer listing is recorded; compare external stores before purchasing.")

    ai_summary = None
    ai_status = "not_requested"
    provider_used = "none"
    if include_ai:
        mgr = ai_manager or get_ai_manager()
        ai_res = mgr.generate(
            AIRequest(
                messages=[
                    AIMessage(
                        role="user",
                        content=(
                            f"Explain why the deterministic verdict for '{intel.product_title}' is {verdict}. "
                            f"Facts: current={cur}, avg={avg}, min={hist_min}, diff={pct_diff}%, trend={intel.trend_label}. "
                            f"Keep it to 2 factual sentences and never promise future price drops."
                        ),
                    )
                ],
                system_instruction=SHOPPING_SYSTEM_PROMPT,
                max_tokens=180,
            )
        )
        ai_status = ai_res.status
        provider_used = ai_res.provider_used
        if ai_res.status == "connected":
            ai_summary = ai_res.text.strip()

    return BuyAdviceResponse(
        product_id=intel.product_id,
        product_title=intel.product_title,
        currency=intel.currency,
        recommendation=verdict,
        current_price=cur,
        historical_average=avg,
        lowest_recorded_price=hist_min,
        lowest_recorded_date=intel.lowest_price_date,
        percentage_diff_from_average=pct_diff,
        supporting_reasons=reasons,
        potential_risks=risks,
        data_confidence=confidence,
        contains_reference_seed_data=intel.contains_reference_seed_data,
        last_updated_at=intel.last_updated_at,
        ai_summary=ai_summary,
        ai_status=ai_status,
        provider_used=provider_used,
    )
