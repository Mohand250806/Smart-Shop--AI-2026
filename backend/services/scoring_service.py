"""Deterministic, explainable Smart Shopping Score (0-100) engine."""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from models.product import PriceHistory, Product, ProductPrice
from schemas.intelligence import ScoreComponentItem, SmartScoreResponse
from services.price_intelligence_service import analyze_price_intelligence


def _grade_from_score(score: float) -> str:
    if score >= 90:
        return "Excellent Deal"
    if score >= 75:
        return "Very Good Deal"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Average"
    return "Poor Deal"


def calculate_smart_shopping_score(db: Session, product_id: int) -> Optional[SmartScoreResponse]:
    """Compute transparent 0-100 Smart Shopping Score strictly from verified database data."""
    stmt = (
        select(Product)
        .options(
            joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(Product.price_history).joinedload(PriceHistory.store),
            joinedload(Product.reviews),
        )
        .where(Product.id == product_id)
    )
    product = db.scalars(stmt).unique().first()
    if not product:
        return None

    intel = analyze_price_intelligence(db, product_id, include_ai=False)
    strengths: List[str] = []
    weaknesses: List[str] = []
    components: List[ScoreComponentItem] = []

    # ------------------------------------------------------------------
    # 1. Price Competitiveness (35 points)
    # ------------------------------------------------------------------
    if not product.prices or intel is None or intel.current_lowest_price is None:
        price_comp_score = 0.0
        price_comp_avail = False
        price_comp_exp = "No active retailer prices recorded; 0/35 awarded."
        weaknesses.append("Missing active store price offers")
    else:
        price_comp_avail = True
        cur = intel.current_lowest_price
        max_discount = max((p.discount_percent or 0.0) for p in product.prices)

        # Compare against category peer lowest prices via SQL aggregate (avoids loading all ORM graphs)
        peer_stmt = (
            select(func.min(ProductPrice.current_price))
            .join(Product, Product.id == ProductPrice.product_id)
            .where(
                Product.category == product.category,
                Product.id != product.id,
                ProductPrice.current_price >= 1.0,
            )
            .group_by(Product.id)
        )
        peer_lows = [float(val) for val in db.scalars(peer_stmt).all() if val is not None]

        discount_pts = min(15.0, (max_discount / 30.0) * 15.0)
        if peer_lows:
            peer_avg = sum(peer_lows) / len(peer_lows)
            ratio = cur / peer_avg if peer_avg > 0 else 1.0
            # Cheaper or aligned with peers scores higher (up to 20 pts)
            peer_pts = max(4.0, min(20.0, 20.0 * (1.35 - min(ratio, 1.35)) / 0.7))
        else:
            # No category peers to benchmark against -> conservative baseline (10/20)
            peer_pts = 10.0

        price_comp_score = round(min(35.0, discount_pts + peer_pts), 1)
        price_comp_exp = (
            f"Lowest store ₹{cur:,.0f} with {max_discount:.1f}% max discount "
            f"({'benchmarked against category peers' if peer_lows else 'no peer products in category yet'})."
        )
        if price_comp_score >= 26:
            strengths.append(f"Competitive pricing ({price_comp_score}/35)")
        elif price_comp_score < 16:
            weaknesses.append(f"Modest discount / higher peer price ratio ({price_comp_score}/35)")

    components.append(
        ScoreComponentItem(
            name="Price Competitiveness",
            score=price_comp_score,
            max_score=35.0,
            explanation=price_comp_exp,
            data_available=price_comp_avail,
        )
    )

    # ------------------------------------------------------------------
    # 2. Product Rating (20 points)
    # ------------------------------------------------------------------
    if product.rating is None:
        rating_score = 0.0
        rating_avail = False
        rating_exp = "Customer rating is unavailable; 0/20 awarded."
        weaknesses.append("Missing product rating")
    else:
        rating_avail = True
        # Bayesian confidence factor: full weight at >= 100 reviews, scaled down for very small counts
        vol_factor = min(1.0, max(0.35, (product.review_count or 0) / 100.0)) if product.review_count else 0.35
        rating_score = round((product.rating / 5.0) * 20.0 * vol_factor, 1)
        rating_exp = f"Rating {product.rating:.1f}/5 across {product.review_count} review(s) (confidence factor {vol_factor:.2f})."
        if rating_score >= 16:
            strengths.append(f"Strong customer rating ({product.rating:.1f}/5)")
        elif rating_score < 11:
            weaknesses.append("Lower rating or limited review sample size")

    components.append(
        ScoreComponentItem(
            name="Product Rating",
            score=rating_score,
            max_score=20.0,
            explanation=rating_exp,
            data_available=rating_avail,
        )
    )

    # ------------------------------------------------------------------
    # 3. Review Quality (15 points)
    # ------------------------------------------------------------------
    reviews = list(product.reviews or [])
    if reviews:
        review_avail = True
        avg_sent = sum(r.sentiment_score for r in reviews) / len(reviews)
        pos_ratio = sum(1 for r in reviews if (r.sentiment_label or "").strip().lower() == "positive") / len(reviews)
        coverage_factor = min(1.0, 0.6 + 0.15 * len(reviews))
        review_score = round(15.0 * (0.65 * avg_sent + 0.35 * pos_ratio) * coverage_factor, 1)
        review_exp = f"Computed from {len(reviews)} stored review(s): avg sentiment {avg_sent:.2f}, positive ratio {pos_ratio:.0%}."
        if review_score >= 11:
            strengths.append(f"Positive customer review sentiment ({int(pos_ratio * 100)}% positive)")
        elif review_score < 7.5:
            weaknesses.append("Mixed or negative review feedback")
    else:
        review_score = 0.0
        review_avail = False
        review_exp = "No detailed customer review records stored yet; 0/15 awarded."
        weaknesses.append("No detailed review text available for sentiment scoring")

    components.append(
        ScoreComponentItem(
            name="Review Quality",
            score=review_score,
            max_score=15.0,
            explanation=review_exp,
            data_available=review_avail,
        )
    )

    # ------------------------------------------------------------------
    # 4. Historical Price Position (20 points)
    # ------------------------------------------------------------------
    if intel is None or intel.history_point_count < 2 or intel.current_lowest_price is None:
        hist_score = 0.0
        hist_avail = False
        hist_exp = "Insufficient historical price snapshots (< 2 points); 0/20 awarded."
        weaknesses.append("Insufficient historical price data")
    else:
        hist_avail = True
        cur = intel.current_lowest_price
        h_min = intel.historical_min_price or cur
        h_max = intel.historical_max_price or cur

        if h_max > h_min:
            # 1.0 when at historical low, 0.0 when at historical high
            pos_ratio = max(0.0, min(1.0, (h_max - cur) / (h_max - h_min)))
            base_pts = pos_ratio * 16.0
        else:
            base_pts = 8.0

        trend_bonus = 4.0 if intel.trend_label in ("Strongly Decreasing", "Decreasing") else (
            2.0 if intel.trend_label == "Stable" else 0.0
        )
        hist_score = round(min(20.0, base_pts + trend_bonus), 1)
        hist_exp = (
            f"Current price vs range [₹{h_min:,.0f}–₹{h_max:,.0f}] with '{intel.trend_label}' trend."
        )
        if hist_score >= 15:
            strengths.append("Near recorded historical low price")
        elif hist_score < 9:
            weaknesses.append("Currently trading closer to historical high")

    components.append(
        ScoreComponentItem(
            name="Historical Price Position",
            score=hist_score,
            max_score=20.0,
            explanation=hist_exp,
            data_available=hist_avail,
        )
    )

    # ------------------------------------------------------------------
    # 5. Availability & Data Reliability (10 points)
    # ------------------------------------------------------------------
    in_stock = any("stock" in (p.availability or "").lower() for p in product.prices)
    stock_pts = 3.0 if in_stock else 0.0
    store_pts = 3.0 if len(product.prices) >= 2 else (1.5 if len(product.prices) == 1 else 0.0)
    spec_pts = 2.0 if len(product.specs_json or {}) >= 4 else (1.0 if product.specs_json else 0.0)
    live_pts = 2.0 if (not product.is_reference_seed and (intel and intel.verified_live_history_count > 0)) else 1.0 if product.prices else 0.0

    rel_score = round(min(10.0, stock_pts + store_pts + spec_pts + live_pts), 1)
    rel_exp = (
        f"{len(product.prices)} store(s), {len(product.specs_json or {})} spec fields, "
        f"{'in stock' if in_stock else 'stock unconfirmed'}."
    )
    if len(product.prices) >= 2:
        strengths.append(f"Available across {len(product.prices)} retailers")
    else:
        weaknesses.append("Limited multi-retailer price coverage")

    components.append(
        ScoreComponentItem(
            name="Availability & Data Reliability",
            score=rel_score,
            max_score=10.0,
            explanation=rel_exp,
            data_available=bool(product.prices or product.specs_json),
        )
    )

    total_score = round(sum(c.score for c in components), 1)
    total_score = max(0.0, min(100.0, total_score))

    # Data coverage percentage: how many of the 5 signals had actual data
    available_count = sum(1 for c in components if c.data_available)
    coverage_pct = round((available_count / len(components)) * 100.0, 1)
    if coverage_pct >= 80 and (intel and intel.verified_live_history_count > 0):
        confidence = "High"
    elif coverage_pct >= 60:
        confidence = "Medium"
    else:
        confidence = "Low"

    return SmartScoreResponse(
        product_id=product.id,
        product_title=product.title,
        total_score=total_score,
        grade=_grade_from_score(total_score),
        confidence=confidence,
        data_coverage_percent=coverage_pct,
        components=components,
        strengths=strengths,
        weaknesses=weaknesses,
        contains_reference_seed_data=bool(intel and intel.contains_reference_seed_data),
        calculated_at=datetime.now(timezone.utc),
    )
