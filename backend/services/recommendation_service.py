"""Deterministic product recommendation ranking + AI explanation engine."""

import json
import re
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from models.product import Product, ProductPrice
from schemas.chat import (
    ProductRelatedRecommendationsResponse,
    RecommendationRequest,
    RecommendationResponse,
    RecommendedProductItem,
)
from schemas.product import ProductSummaryResponse
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import SHOPPING_SYSTEM_PROMPT
from services.ai.response_parser import extract_json_payload
from services.catalog_service import (
    CATEGORY_SEARCH_ALIASES,
    _STRICT_CANDIDATE_PARENT_CATEGORIES,
    _summarize_product,
)
from services.search_nlp import parse_shopping_query
from utils.product_filters import (
    compute_canonical_variant_key,
    infer_canonical_category,
    is_refurbished_product,
    matches_requested_product_type,
    normalize_category_name,
)
from utils.store_allowlist import is_approved_store


RECOMMENDATION_EXPLANATION_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "product_reasons": {
            "type": "object",
            "description": "Map of string product_id to short factual explanation.",
        },
        "limitations": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "product_reasons", "limitations"],
}


def infer_recommendation_type(text: str) -> str:
    """Infer recommendation strategy from a natural-language request."""
    lower = (text or "").lower()
    if any(k in lower for k in ("programming", "coding", "developer", "software")):
        return "programming"
    if any(k in lower for k in ("gaming", "rtx", "fps", "144hz")):
        return "gaming"
    if any(k in lower for k in ("student", "college", "study")):
        return "student"
    if any(k in lower for k in ("camera", "photography", "telephoto", "mp")):
        return "camera"
    if any(k in lower for k in ("battery", "mah", "long lasting", "fast charging")):
        return "battery"
    if any(k in lower for k in ("alternative", "instead of", "other brand")):
        return "alternative_brands"
    if any(k in lower for k in ("similar", "like this")):
        return "similar"
    if any(k in lower for k in ("under", "below", "budget", "within", "cheap")):
        return "budget"
    if any(k in lower for k in ("anc", "oled", "amoled", "5g", "noise cancelling", "convertible")):
        return "feature"
    return "value"


def _load_catalog_with_prices(
    db: Session,
    category: Optional[str] = None,
    brand: Optional[str] = None,
) -> List[Product]:
    stmt = select(Product).options(joinedload(Product.prices).joinedload(ProductPrice.store))
    if category:
        norm_cat = (normalize_category_name(category) or category).strip().lower()
        exact_cats = list(CATEGORY_SEARCH_ALIASES.get(norm_cat, [norm_cat]))
        candidate_cats = list(
            dict.fromkeys(exact_cats + _STRICT_CANDIDATE_PARENT_CATEGORIES.get(norm_cat, []))
        )
        stmt = stmt.where(func.lower(Product.category).in_(candidate_cats))
    if brand:
        stmt = stmt.where(func.lower(Product.brand) == brand.strip().lower())
    return list(db.scalars(stmt).unique().all())


def _extract_feature_tokens(product: Product) -> set[str]:
    """Extract meaningful technical spec and feature tokens for similarity comparison."""
    blob = _text_blob(product)
    tokens = set(re.findall(r"[a-z0-9]+", blob))
    # Keep high-signal hardware/feature tokens only
    signal_patterns = (
        r"\b(?:5g|4g|lte|oled|amoled|qled|mini\s*led|ltpo|ips|lcd|4k|uhd|fhd|hdr|dolby|"
        r"120hz|144hz|165hz|90hz|60hz|rtx|gtx|m1|m2|m3|m4|snapdragon|exynos|dimensity|"
        r"intel|ryzen|i3|i5|i7|i9|ssd|nvme|ddr4|ddr5|anc|ldac|multipoint|bluetooth|"
        r"front\s*load|top\s*load|inverter|frost\s*free|convertible|steam|heater|"
        r"running|training|walking|mesh|leather|waterproof|wireless|fast\s*charging|"
        r"telephoto|ois|ultrawide|webos|android\s*tv|google\s*tv|ios|macos|windows)\b"
    )
    matched = {m.group(0).replace(" ", "_") for m in re.finditer(signal_patterns, blob)}
    for k in ("ram", "storage", "capacity", "energy_rating", "spin_speed", "screen_size"):
        val = (product.specs_json or {}).get(k)
        if val:
            matched.add(f"{k}:{str(val).strip().lower()[:24]}")
    return matched | (tokens & {"iphone", "galaxy", "pixel", "oneplus", "macbook", "pavilion", "inspiron", "ideapad", "bravia", "pegasus"})


def _spec_overlap_score(product: Product, reference_product: Product) -> tuple[float, int]:
    """Return (0..22 score, shared feature count) between candidate and reference product."""
    ref_feats = _extract_feature_tokens(reference_product)
    cand_feats = _extract_feature_tokens(product)
    if not ref_feats or not cand_feats:
        return 0.0, 0
    shared = len(ref_feats & cand_feats)
    ratio = shared / max(len(ref_feats), 1)
    return round(min(22.0, ratio * 28.0 + min(shared, 4) * 1.5), 2), shared


def _text_blob(product: Product) -> str:
    return " ".join(
        [
            product.title or "",
            product.brand or "",
            product.category or "",
            product.description or "",
            json.dumps(product.specs_json or {}),
        ]
    ).lower()


def _extract_mah(product: Product) -> int:
    batt = str((product.specs_json or {}).get("battery", ""))
    match = re.search(r"(\d{4,5})\s*mah", batt.lower())
    return int(match.group(1)) if match else 0


def _score_candidate(
    product: Product,
    summary: ProductSummaryResponse,
    rec_type: str,
    keywords: List[str],
    reference_product: Optional[Product] = None,
    reference_price: Optional[float] = None,
) -> Tuple[float, List[str], List[str]]:
    """Deterministically rank a product and build factual reasons + limitations."""
    blob = _text_blob(product)
    reasons: List[str] = []
    limitations: List[str] = []
    score = 0.0

    rating = product.rating or 0.0
    score += rating * 12.0  # Max 60 pts baseline from verified customer ratings
    if rating >= 4.5:
        reasons.append(f"High customer rating ({rating:.1f}/5 across {product.review_count} reviews)")

    if summary.discount_percent and summary.discount_percent > 0:
        score += min(summary.discount_percent * 0.6, 15.0)
        reasons.append(f"{summary.discount_percent:.0f}% below listed original price")

    if summary.lowest_price is not None and summary.lowest_store_name:
        reasons.append(f"Lowest store price ₹{summary.lowest_price:,.0f} on {summary.lowest_store_name}")
    else:
        score -= 25.0
        limitations.append("No active retailer price recorded")

    # Keyword relevance boost
    matched_kw = [kw for kw in keywords if kw in blob]
    if matched_kw:
        score += len(matched_kw) * 14.0

    specs = product.specs_json or {}

    if rec_type == "programming":
        if product.category == "Laptops":
            score += 30.0
        if any(k in blob for k in ("16 gb", "16gb", "32 gb", "m3", "i5-13450hx", "ssd")):
            score += 25.0
            reasons.append("16GB RAM + fast SSD suited for IDEs, builds, and multitasking")
    elif rec_type == "gaming":
        if any(k in blob for k in ("rtx", "144hz", "120hz", "snapdragon 8", "oled")):
            score += 35.0
            reasons.append("High-refresh display / dedicated graphics or flagship SoC")
        if "170w" in blob or "heavy" in blob:
            limitations.append("Higher power draw / heavier charger during gaming")
    elif rec_type == "student":
        if product.category in ("Laptops", "Smartphones", "Books", "Headphones", "Furniture"):
            score += 18.0
        if summary.lowest_price and summary.lowest_price <= 80000:
            score += 15.0
            reasons.append("Practical student price-to-performance tier")
    elif rec_type == "camera":
        if product.category == "Smartphones":
            score += 25.0
        if any(k in blob for k in ("ois", "telephoto", "50mp")):
            score += 30.0
            reasons.append("OIS + telephoto camera hardware in verified specs")
    elif rec_type == "battery":
        mah = _extract_mah(product)
        if mah >= 5000:
            score += 35.0
            reasons.append(f"Large {mah}mAh battery capacity")
        elif product.category == "Headphones" and "30 hours" in blob:
            score += 25.0
            reasons.append("Up to 30 hours ANC battery endurance")
        if "25w" in blob:
            limitations.append("Moderate 25W wired charging speed")
    elif rec_type == "budget":
        if summary.lowest_price:
            score += max(0.0, 20.0 - (summary.lowest_price / 10000.0))
    elif rec_type == "feature":
        if matched_kw:
            reasons.append(f"Matches requested feature(s): {', '.join(matched_kw)}")
    elif rec_type in ("similar", "alternative_brands", "price_range", "recommended") and reference_product is not None:
        ref_cat = infer_canonical_category(reference_product.title, reference_product.category)
        cand_cat = infer_canonical_category(product.title, product.category)
        same_category = cand_cat.lower() == ref_cat.lower()
        same_brand = (product.brand or "").strip().lower() == (reference_product.brand or "").strip().lower()

        if same_category:
            score += 45.0
            reasons.append(f"Same category ({cand_cat})")

        # Price proximity scoring (important for relevant comparisons)
        if reference_price and summary.lowest_price:
            diff_ratio = abs(summary.lowest_price - reference_price) / max(reference_price, 1.0)
            if rec_type == "price_range":
                score += max(0.0, 45.0 * (1.0 - min(diff_ratio, 1.0)))
                if diff_ratio <= 0.35:
                    reasons.append(f"Within {int(round(diff_ratio * 100))}% of selected price")
            else:
                score += max(0.0, 25.0 * (1.0 - min(diff_ratio, 1.0)))
                if diff_ratio <= 0.30:
                    reasons.append("Similar price tier")

        # Brand relationship scoring
        if rec_type == "alternative_brands" and not same_brand:
            score += 32.0
            reasons.append(f"Alternative brand ({product.brand} vs {reference_product.brand})")
        elif rec_type == "similar" and same_brand:
            score += 12.0
            reasons.append(f"Same brand ({product.brand}) model")

        # Specs & feature overlap
        spec_pts, shared_count = _spec_overlap_score(product, reference_product)
        score += spec_pts
        if shared_count >= 2:
            reasons.append(f"Shares {shared_count} technical specs/features")

        # Trim rating dominance so relevance beats raw rating alone
        score -= rating * 6.0  # Net rating contribution becomes rating * 6 instead of * 12

    if not specs:
        limitations.append("Detailed hardware specifications are limited in catalog")

    return round(score, 2), reasons[:3], limitations[:2]


def generate_recommendations(
    db: Session,
    req: RecommendationRequest,
    ai_manager: Optional[AIManager] = None,
    use_ai: bool = True,
) -> RecommendationResponse:
    """Select and rank real database products deterministically, then explain via AI."""
    parsed = parse_shopping_query(req.query)
    eff_type = req.recommendation_type
    eff_category = req.category if (req.category and req.category.lower() != "all") else parsed.inferred_category
    eff_max_price = req.max_price if req.max_price is not None else parsed.inferred_max_price

    if eff_type == "programming" and not eff_category:
        eff_category = "Laptops"
    elif eff_type in ("camera", "battery") and not eff_category:
        eff_category = "Smartphones"

    ref_product: Optional[Product] = None
    ref_price: Optional[float] = None
    if req.product_id is not None:
        ref_product = db.scalars(
            select(Product)
            .options(joinedload(Product.prices).joinedload(ProductPrice.store))
            .where(Product.id == req.product_id)
        ).unique().first()
        if ref_product:
            ref_sum = _summarize_product(ref_product)
            ref_price = ref_sum.lowest_price
            if not eff_category:
                eff_category = ref_product.category

    sql_brand = (
        parsed.inferred_brand
        if (parsed.inferred_brand and eff_type != "alternative_brands")
        else None
    )
    all_products = _load_catalog_with_prices(db, category=eff_category, brand=sql_brand)

    candidates: List[Tuple[Product, ProductSummaryResponse]] = []
    for p in all_products:
        if ref_product and p.id == ref_product.id:
            continue
        if eff_type == "alternative_brands" and ref_product and p.brand.lower() == ref_product.brand.lower():
            continue
        if eff_category and p.category.lower() != eff_category.lower():
            continue
        if parsed.inferred_brand and p.brand.lower() != parsed.inferred_brand.lower() and eff_type != "alternative_brands":
            continue
        if req.query and not matches_requested_product_type(
            p.title, p.category, raw_query=req.query, inferred_category=eff_category, specs_json=p.specs_json
        ):
            continue

        summary = _summarize_product(p)
        if not summary.lowest_store_name or not is_approved_store(summary.lowest_store_name) or summary.lowest_price is None:
            continue
        if eff_max_price is not None:
            if summary.lowest_price is None or summary.lowest_price > eff_max_price:
                continue
        if parsed.inferred_min_price is not None:
            if summary.lowest_price is None or summary.lowest_price < parsed.inferred_min_price:
                continue
        candidates.append((p, summary))

    # For feature queries, require at least one keyword hit if keywords were supplied
    if eff_type == "feature" and parsed.keywords:
        feat_candidates = [
            (p, s)
            for p, s in candidates
            if any(kw in _text_blob(p) for kw in parsed.keywords)
        ]
        if feat_candidates:
            candidates = feat_candidates

    scored: List[RecommendedProductItem] = []
    for p, summary in candidates:
        sc, reasons, limits = _score_candidate(
            p,
            summary,
            rec_type=eff_type,
            keywords=parsed.keywords,
            reference_product=ref_product,
            reference_price=ref_price,
        )
        scored.append(
            RecommendedProductItem(
                product=summary,
                match_score=sc,
                reasons=reasons,
                limitations=limits,
            )
        )

    scored.sort(key=lambda item: (-item.match_score, item.product.lowest_price or 1e12))
    top_items = scored[: req.limit]

    global_limitations: List[str] = []
    if not top_items:
        msg = "No database products matched all requested constraints"
        if eff_category:
            msg += f" in category '{eff_category}'"
        if eff_max_price is not None:
            msg += f" within ₹{eff_max_price:,.0f}"
        msg += "."
        global_limitations.append(msg)
        return RecommendationResponse(
            recommendation_type=eff_type,
            summary=msg,
            insufficient_data=True,
            data_source="PostgreSQL Database Catalog",
            ai_status="insufficient_data",
            provider_used="none",
            model_used="none",
            items=[],
            limitations=global_limitations,
        )

    if not use_ai:
        return RecommendationResponse(
            recommendation_type=eff_type,
            summary=(
                f"Top {len(top_items)} {eff_type.replace('_', ' ')} recommendation(s) "
                "ranked from verified catalog data."
            ),
            insufficient_data=False,
            data_source="PostgreSQL Database Catalog",
            ai_status="skipped",
            provider_used="none",
            model_used="none",
            fallback_triggered=False,
            items=top_items,
            limitations=global_limitations,
        )

    # Explain ranked candidates using configured AIManager (Groq primary / Gemini fallback)
    mgr = ai_manager or get_ai_manager()
    ctx = [
        {
            "id": item.product.id,
            "title": item.product.title,
            "brand": item.product.brand,
            "category": item.product.category,
            "lowest_price": item.product.lowest_price,
            "lowest_store": item.product.lowest_store_name,
            "rating": item.product.rating,
            "specs": item.product.specs_json,
            "deterministic_reasons": item.reasons,
        }
        for item in top_items
    ]
    prompt = (
        f"Recommendation mode: {eff_type}\n"
        f"User criteria: {req.query or eff_category or 'Best value picks'}\n"
        f"Max budget: {eff_max_price}\n\n"
        f"Ranked Database Candidates (JSON):\n{json.dumps(ctx, ensure_ascii=False)}\n\n"
        f"Explain why each ranked product fits, noting trade-offs, strictly in JSON:\n"
        f"{json.dumps(RECOMMENDATION_EXPLANATION_SCHEMA)}"
    )
    ai_res = mgr.generate(
        AIRequest(
            messages=[AIMessage(role="user", content=prompt)],
            system_instruction=SHOPPING_SYSTEM_PROMPT,
            response_schema=RECOMMENDATION_EXPLANATION_SCHEMA,
            max_tokens=700,
        ),
        preferred_provider=req.preferred_provider,
    )

    summary_text = (
        f"Top {len(top_items)} {eff_type.replace('_', ' ')} recommendation(s) ranked from verified catalog data."
    )
    if ai_res.status == "connected":
        parsed_ai = ai_res.parsed_json or extract_json_payload(ai_res.text)
        if parsed_ai:
            summary_text = str(parsed_ai.get("summary") or summary_text)
            reason_map = parsed_ai.get("product_reasons") or {}
            if isinstance(reason_map, dict):
                for item in top_items:
                    extra_reason = reason_map.get(str(item.product.id))
                    if extra_reason and str(extra_reason) not in item.reasons:
                        item.reasons = [str(extra_reason), *item.reasons][:3]
            for lim in parsed_ai.get("limitations") or []:
                global_limitations.append(str(lim))
    else:
        global_limitations.append(
            "AI natural-language explanation is awaiting GROQ_API_KEY or GEMINI_API_KEY; showing deterministic database ranking."
        )

    return RecommendationResponse(
        recommendation_type=eff_type,
        summary=summary_text,
        insufficient_data=False,
        data_source="PostgreSQL Database Catalog",
        ai_status=ai_res.status,
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        fallback_triggered=ai_res.fallback_triggered,
        items=top_items,
        limitations=global_limitations,
    )


def _deduplicate_scored_items(items: List[RecommendedProductItem], target_v_key: str) -> List[RecommendedProductItem]:
    """Deduplicate recommended items by canonical variant key and product ID."""
    seen_ids: set[int] = set()
    seen_vkeys: set[str] = {target_v_key} if target_v_key and "::" in target_v_key else set()
    unique: List[RecommendedProductItem] = []
    for item in items:
        pid = item.product.id
        if pid in seen_ids:
            continue
        raw_vkey = (item.product.specs_json or {}).get("variant_key") if isinstance(item.product.specs_json, dict) else None
        v_key = str(raw_vkey).strip().lower() if raw_vkey else compute_canonical_variant_key(item.product.title, item.product.brand)
        if v_key and "::" in v_key and v_key in seen_vkeys:
            continue
        seen_ids.add(pid)
        if v_key and "::" in v_key:
            seen_vkeys.add(v_key)
        unique.append(item)
    return unique


def get_related_recommendations_for_product(
    db: Session,
    product_id: int,
    limit: int = 4,
) -> Optional[ProductRelatedRecommendationsResponse]:
    """Return dynamic, category-strict recommendations across 4 buckets for a selected product.

    Buckets:
    - recommended_products: best overall relevant picks
    - similar_products: closest technical/category matches (same or competing brand)
    - alternative_brands: competing brands in the same canonical product category
    - similar_price_range: same-category products within a close price band (±40%)
    """
    target = db.scalars(
        select(Product)
        .options(joinedload(Product.prices).joinedload(ProductPrice.store))
        .where(Product.id == product_id)
    ).unique().first()
    if not target:
        return None

    target_summary = _summarize_product(target)
    target_price = target_summary.lowest_price
    target_canon_cat = infer_canonical_category(target.title, target.category)
    target_v_key = compute_canonical_variant_key(target.title, target.brand)

    all_products = _load_catalog_with_prices(db, category=target_canon_cat)

    # Strict category, refurbished, and approved-store gating
    valid_candidates: List[Tuple[Product, ProductSummaryResponse]] = []
    for p in all_products:
        if p.id == target.id:
            continue
        if is_refurbished_product(p.title):
            continue
        cand_canon_cat = infer_canonical_category(p.title, p.category)
        if cand_canon_cat.lower() != target_canon_cat.lower():
            continue
        if not matches_requested_product_type(
            p.title,
            p.category,
            raw_query=None,
            inferred_category=target_canon_cat,
            specs_json=p.specs_json,
        ):
            continue
        summary = _summarize_product(p)
        if (
            not summary.lowest_store_name
            or not is_approved_store(summary.lowest_store_name)
            or summary.lowest_price is None
        ):
            continue
        valid_candidates.append((p, summary))

    recommended_items: List[RecommendedProductItem] = []
    similar_items: List[RecommendedProductItem] = []
    alt_brand_items: List[RecommendedProductItem] = []
    price_range_items: List[RecommendedProductItem] = []

    for p, summary in valid_candidates:
        sc_rec, r_rec, l_rec = _score_candidate(
            p, summary, "recommended", [], reference_product=target, reference_price=target_price
        )
        recommended_items.append(
            RecommendedProductItem(product=summary, match_score=sc_rec, reasons=r_rec, limitations=l_rec)
        )

        sc_sim, r_sim, l_sim = _score_candidate(
            p, summary, "similar", [], reference_product=target, reference_price=target_price
        )
        similar_items.append(
            RecommendedProductItem(product=summary, match_score=sc_sim, reasons=r_sim, limitations=l_sim)
        )

        if (p.brand or "").strip().lower() != (target.brand or "").strip().lower():
            sc_alt, r_alt, l_alt = _score_candidate(
                p, summary, "alternative_brands", [], reference_product=target, reference_price=target_price
            )
            alt_brand_items.append(
                RecommendedProductItem(product=summary, match_score=sc_alt, reasons=r_alt, limitations=l_alt)
            )

        if target_price and target_price > 0 and summary.lowest_price is not None:
            diff_ratio = abs(summary.lowest_price - target_price) / target_price
            if diff_ratio <= 0.45:
                sc_pr, r_pr, l_pr = _score_candidate(
                    p, summary, "price_range", [], reference_product=target, reference_price=target_price
                )
                price_range_items.append(
                    RecommendedProductItem(product=summary, match_score=sc_pr, reasons=r_pr, limitations=l_pr)
                )

    recommended_items.sort(key=lambda i: (-i.match_score, i.product.lowest_price or 1e12))
    similar_items.sort(key=lambda i: (-i.match_score, i.product.lowest_price or 1e12))
    alt_brand_items.sort(key=lambda i: (-i.match_score, i.product.lowest_price or 1e12))
    price_range_items.sort(key=lambda i: (-i.match_score, abs((i.product.lowest_price or 0.0) - (target_price or 0.0))))

    recommended_items = _deduplicate_scored_items(recommended_items, target_v_key)[:limit]
    similar_items = _deduplicate_scored_items(similar_items, target_v_key)[:limit]
    alt_brand_items = _deduplicate_scored_items(alt_brand_items, target_v_key)[:limit]
    price_range_items = _deduplicate_scored_items(price_range_items, target_v_key)[:limit]

    notice = None
    if not recommended_items:
        notice = (
            f"No other verified products in the '{target_canon_cat}' category are currently available "
            "in the catalog for comparison. Search more products to expand recommendations."
        )

    return ProductRelatedRecommendationsResponse(
        product_id=target.id,
        product_title=target.title,
        category=target_canon_cat,
        recommended_products=recommended_items,
        similar_products=similar_items,
        alternative_brands=alt_brand_items,
        similar_price_range=price_range_items,
        data_source="PostgreSQL Database Catalog",
        notice=notice,
    )
