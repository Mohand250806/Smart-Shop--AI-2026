"""Grounded product, pricing, score, and comparison context builder."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from chatbot.response_schema import (
    ChatHistoryItem,
    ComparisonCell,
    ComparisonRow,
    ComparisonTablePayload,
    CopilotProductCard,
    StoreOfferItem,
)
from services.catalog_service import (
    compare_products_by_ids,
    get_product_detail,
    search_database_products,
)
from services.price_intelligence_service import analyze_price_intelligence, generate_buy_advice
from services.product_service import universal_search
from services.scoring_service import calculate_smart_shopping_score
from services.search_nlp import parse_shopping_query
from utils.product_filters import (
    compute_model_variant_match_score,
    explicitly_requests_accessory,
    is_accessory_product,
    matches_requested_product_type,
)


@dataclass
class CopilotContextBundle:
    intent: str
    products: List[CopilotProductCard] = field(default_factory=list)
    comparison: Optional[ComparisonTablePayload] = None
    context_notes: List[str] = field(default_factory=list)
    data_source: str = "PostgreSQL & Live Store Providers"


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_inr(amount: Optional[float]) -> str:
    """Format an amount in Indian numbering system with INR symbol."""
    if amount is None:
        return "Unavailable"
    value = round(amount)
    s = str(int(value))
    if len(s) <= 3:
        return f"₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.insert(0, rest)
    return f"₹{','.join(parts)},{last3}"


def extract_comparison_targets(message: str) -> List[str]:
    """Extract individual model/product names from comparison queries.
    Handles 'which one is best X or Y', 'which is better X vs Y', 'compare X and Y', 'X vs Y', etc.
    """
    cleaned = re.sub(
        r"\b(which\s+(?:one\s+)?is\s+(?:the\s+)?(?:best|better)|compare\s+(?:between)?|comparison\s+between|difference\s+between|which\s+(?:should\s+i|to)\s+(?:buy|choose|get)|between)\b",
        " ",
        message or "",
        flags=re.IGNORECASE,
    ).strip()

    # Split by 'vs', 'versus', ' or ', ' and ', ','
    segments = [
        seg.strip()
        for seg in re.split(r"\b(?:vs\.?|versus|\bor\b|\band\b)\b|,", cleaned, flags=re.IGNORECASE)
        if len(seg.strip()) >= 2
    ]
    return segments


def _pick_best_product_for_target(items: List[Any], query_seg: str) -> Optional[Any]:
    """Select the most representative product for a comparison segment, prioritizing
    products with confirmed prices and penalizing unasked variants or accessories.
    """
    q_low = (query_seg or "").lower()
    wants_accessory = explicitly_requests_accessory(query_seg) is not None
    variants = ["plus", "pro", "max", "ultra", "fe", "mini", "lite", "edge", "16e", "17e", "se", "air"]
    asked_variants = [v for v in variants if re.search(r"\b" + v + r"\b", q_low)]

    candidates = []
    for it in items:
        if it.lowest_price is None or it.lowest_price <= 0:
            continue
        if not wants_accessory and is_accessory_product(it.title or "", getattr(it, "category", "") or ""):
            continue
        t_low = (it.title or "").lower()

        has_unasked = any(re.search(r"\b" + v + r"\b", t_low) for v in variants if v not in asked_variants)
        words = q_low.split()
        word_count = sum(1 for w in words if re.search(r"\b" + re.escape(w) + r"\b", t_low))
        exact_phrase = 1 if q_low in t_low else 0

        score = (exact_phrase * 12) + (word_count * 5) - (10 if has_unasked else 0)
        candidates.append((score, it))

    if not candidates:
        for it in items:
            if it.lowest_price is not None and it.lowest_price > 0:
                if not wants_accessory and is_accessory_product(it.title or "", getattr(it, "category", "") or ""):
                    continue
                return it
        return None

    candidates.sort(key=lambda x: -x[0])
    return candidates[0][1]


def detect_chat_intent(message: str) -> str:
    """Classify shopping copilot intent from user text."""
    lower = (message or "").strip().lower()

    if any(
        k in lower
        for k in (
            "compare",
            " vs ",
            " vs. ",
            "versus",
            "difference between",
            "which one",
            "which is better",
            "which is best",
            "which to buy",
            "which should i buy",
        )
    ):
        return "compare"

    # Also detect if multiple targets separated by ' or ' or ' vs ' are present
    targets = extract_comparison_targets(message)
    if len(targets) >= 2 and any(sep in lower for sep in (" or ", " vs ", " vs. ", " versus ")):
        return "compare"

    if any(
        k in lower
        for k in (
            "is this price good",
            "good price",
            "price good",
            "price drop",
            "should i wait",
            "buy now or wait",
            "worth buying",
            "price history",
            "30-day low",
            "30 day low",
        )
    ):
        return "price_check"

    parsed = parse_shopping_query(message)
    cleaned_alpha = re.sub(r"[^a-z0-9\s]", " ", lower).strip()
    cleaned_alpha = re.sub(r"\s+", " ", cleaned_alpha)
    non_search_greetings = {
        "hi", "hello", "hey", "hii", "hiii", "yo", "namaste",
        "good morning", "good afternoon", "good evening",
        "thanks", "thank you", "thx", "ok", "okay", "bye", "goodbye",
        "who are you", "what can you do", "help", "help me",
    }
    has_shopping_constraints = bool(
        parsed.inferred_max_price
        or parsed.inferred_min_price
        or parsed.inferred_brand
        or parsed.inferred_category
    )
    if cleaned_alpha in non_search_greetings:
        return "general"

    if not has_shopping_constraints and re.match(
        r"^(hi|hello|hey|hii|good morning|good afternoon|good evening)\b",
        cleaned_alpha,
    ):
        if any(
            phrase in cleaned_alpha
            for phrase in ("introduce yourself", "who are you", "what can you do", "how can you help", "smartshop")
        ) or len(cleaned_alpha.split()) <= 3:
            return "general"

    is_conceptual = lower.startswith(("what is ", "what does ", "how does ", "explain ", "why do ", "who are ", "what can you "))
    if is_conceptual and not has_shopping_constraints:
        return "general"

    return "product_search"


def extract_context_product_ids(conversation_history: List[ChatHistoryItem]) -> List[int]:
    """Retrieve the most recently discussed product IDs from conversation history."""
    for item in reversed(conversation_history):
        if item.product_ids:
            return [int(pid) for pid in item.product_ids if isinstance(pid, int) and pid > 0]
        if item.products:
            ids: List[int] = []
            for p in item.products:
                pid = p.get("id") if isinstance(p, dict) else None
                if isinstance(pid, int) and pid > 0 and not p.get("is_mock"):
                    ids.append(pid)
            if ids:
                return ids
    return []


def _determine_status_label(
    intel,
    advice,
    lowest_price: Optional[float],
    discount_percent: Optional[float],
) -> Optional[str]:
    """Return '30-Day Low', 'Best Deal', or 'Fair Price' strictly when confirmed by real data."""
    if lowest_price is None:
        return None

    # Confirm 30-Day Low ONLY from real recorded PriceHistory (not synthetic points)
    if intel and intel.history_point_count >= 2:
        now = datetime.now(timezone.utc)
        thirty_days_ago = now - timedelta(days=30)
        window_30 = next((w for w in (intel.window_changes or []) if w.days == 30 and w.available), None)
        min_price = intel.historical_min_price
        is_recent_verified = intel.verified_live_history_count >= 1 or not intel.contains_reference_seed_data
        if is_recent_verified and min_price is not None and lowest_price <= min_price * 1.01:
            if window_30 is not None or (
                intel.lowest_price_date and _ensure_utc(intel.lowest_price_date) >= thirty_days_ago
            ):
                return "30-Day Low"

    if advice and advice.recommendation == "BUY NOW":
        return "Best Deal"
    if discount_percent is not None and discount_percent >= 20.0:
        return "Best Deal"

    if advice and advice.recommendation == "GOOD DEAL":
        return "Fair Price"
    if intel and intel.history_point_count >= 2 and intel.percent_vs_average is not None and intel.percent_vs_average <= 2.0:
        return "Fair Price"
    if intel and intel.store_count >= 2:
        return "Fair Price"

    return None


INTERNAL_SPEC_KEYS = {
    "variant_key",
    "source_engine",
    "raw_specs",
    "product_id",
    "external_id",
    "serpapi_product_id",
    "source_provider",
}


def _clean_specs(specs_json: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Strip internal/empty metadata keys so only genuine user-facing specs are exposed."""
    if not isinstance(specs_json, dict):
        return {}
    cleaned: Dict[str, Any] = {}
    for key, val in specs_json.items():
        if not key or key.strip().lower() in INTERNAL_SPEC_KEYS:
            continue
        if val is None or val == "" or val == [] or val == {}:
            continue
        if isinstance(val, list):
            non_empty = [str(v).strip() for v in val if v not in (None, "")]
            if not non_empty:
                continue
            cleaned[key] = ", ".join(non_empty[:4])
        elif isinstance(val, dict):
            continue
        else:
            cleaned[key] = val
    return cleaned


def _format_price_intelligence_summary(intel, advice) -> Optional[str]:
    """Build a concise, factual summary of historical price position and buy timing."""
    if not intel:
        return None
    parts: List[str] = []
    if advice and advice.recommendation:
        if advice.supporting_reasons:
            parts.append(f"{advice.recommendation}: {advice.supporting_reasons[0]}")
        else:
            parts.append(advice.recommendation)
    if intel.history_point_count >= 2 and intel.historical_min_price is not None and intel.historical_avg_price is not None:
        parts.append(
            f"30/all-time range {format_inr(intel.historical_min_price)}–{format_inr(intel.historical_max_price)} "
            f"(avg {format_inr(intel.historical_avg_price)}, trend: {intel.trend_label})."
        )
    window_30 = next((w for w in (intel.window_changes or []) if w.days == 30 and w.available), None)
    if window_30 and window_30.change_percent is not None:
        direction = "down" if window_30.change_percent < 0 else "up"
        parts.append(f"30-day change: {direction} {abs(window_30.change_percent):.1f}%.")
    return " ".join(parts) if parts else None


def build_product_card(db: Session, product_id: int) -> Optional[CopilotProductCard]:
    """Assemble a verified CopilotProductCard from PostgreSQL + scoring + price intelligence."""
    detail = get_product_detail(db, product_id)
    if not detail:
        return None

    score_res = calculate_smart_shopping_score(db, product_id)
    smart_score: Optional[float] = None
    smart_score_label = "Score unavailable"
    if score_res and score_res.data_coverage_percent >= 40.0 and score_res.total_score > 0:
        smart_score = round(score_res.total_score / 10.0, 1)
        smart_score_label = f"{smart_score:.1f} / 10"

    intel = analyze_price_intelligence(db, product_id, include_ai=False)
    advice = generate_buy_advice(db, product_id, include_ai=False)

    # Deduplicate and sort store offers lowest -> highest
    seen_stores = set()
    store_offers: List[StoreOfferItem] = []
    sorted_prices = sorted(detail.prices or [], key=lambda p: p.current_price)
    for offer in sorted_prices:
        if offer.store_name in seen_stores:
            continue
        seen_stores.add(offer.store_name)
        store_offers.append(
            StoreOfferItem(
                store=offer.store_name,
                price=float(offer.current_price),
                availability=offer.availability or "Available",
                url=offer.product_url,
                is_best=bool(
                    offer.is_lowest
                    or (detail.lowest_price is not None and offer.current_price == detail.lowest_price)
                ),
                original_price=offer.original_price,
                discount_percent=offer.discount_percent,
            )
        )

    best_offer = store_offers[0] if store_offers else None
    lowest_price = best_offer.price if best_offer else detail.lowest_price
    original_price = best_offer.original_price if best_offer else None
    discount_pct = best_offer.discount_percent if best_offer else detail.discount_percent
    availability = best_offer.availability if best_offer else "Unavailable"

    status_label = _determine_status_label(intel, advice, lowest_price, discount_pct)
    price_insight = _format_price_intelligence_summary(intel, advice)
    clean_specs = _clean_specs(detail.specs_json)

    return CopilotProductCard(
        id=detail.id,
        title=detail.title,
        brand=detail.brand,
        category=detail.category,
        image_url=detail.image_url,
        smart_score=smart_score,
        smart_score_label=smart_score_label,
        lowest_price=lowest_price,
        original_price=original_price,
        discount_percent=discount_pct,
        currency=detail.currency or "INR",
        best_store=best_offer.store if best_offer else detail.lowest_store_name,
        availability=availability,
        status_label=status_label,
        product_url=best_offer.url if best_offer else detail.lowest_product_url,
        stores=store_offers,
        specs=clean_specs,
        price_insight=price_insight,
        is_mock=False,
    )


def build_comparison_table(db: Session, product_ids: List[int]) -> Optional[ComparisonTablePayload]:
    """Build a dark-mode ComparisonTablePayload strictly from verified DB product specs and scores."""
    cmp_data = compare_products_by_ids(db, product_ids[:4])
    if len(cmp_data.products) < 2:
        return None

    products = cmp_data.products
    scores_map: dict[int, Optional[float]] = {}
    for p in products:
        sc = calculate_smart_shopping_score(db, p.id)
        if sc and sc.data_coverage_percent >= 40.0 and sc.total_score > 0:
            scores_map[p.id] = round(sc.total_score / 10.0, 1)
        else:
            scores_map[p.id] = None

    valid_scores = [v for v in scores_map.values() if v is not None]
    best_score = max(valid_scores) if valid_scores else None

    cleaned_specs_by_id = {p.id: _clean_specs(p.specs_json) for p in products}
    spec_keys: List[str] = []
    reserved_keys = {"price", "best_store", "smart_shopping_score", "product"}
    for p in products:
        for k in cleaned_specs_by_id[p.id].keys():
            if k.lower() not in reserved_keys and k not in spec_keys:
                spec_keys.append(k)
    spec_keys = spec_keys[:5]

    columns: List[str] = ["Product", "Price", "Best Store"]
    columns.extend(k.replace("_", " ").strip().title() for k in spec_keys)
    columns.append("Smart Shopping Score")

    rows: List[ComparisonRow] = []
    for p in products:
        row_cells: List[ComparisonCell] = [
            ComparisonCell(text=p.title, is_mono=False, highlight=False),
            ComparisonCell(
                text=format_inr(p.lowest_price),
                is_mono=True,
                highlight=(cmp_data.best_price_product_id == p.id and p.lowest_price is not None),
            ),
            ComparisonCell(
                text=p.lowest_store_name or "Unavailable",
                is_mono=False,
                highlight=False,
            ),
        ]
        p_specs = cleaned_specs_by_id[p.id]
        for k in spec_keys:
            raw_val = p_specs.get(k)
            row_cells.append(
                ComparisonCell(
                    text=str(raw_val) if raw_val not in (None, "", []) else "—",
                    is_mono=False,
                    highlight=False,
                )
            )
        sc_val = scores_map[p.id]
        row_cells.append(
            ComparisonCell(
                text=f"{sc_val:.1f} / 10" if sc_val is not None else "Score unavailable",
                is_mono=True,
                highlight=(best_score is not None and sc_val == best_score),
            )
        )
        rows.append(
            ComparisonRow(
                label=p.title,
                values=row_cells,
                product_id=p.id,
                image_url=p.image_url,
                product_url=p.lowest_product_url,
            )
        )

    return ComparisonTablePayload(
        title="Verified Product Comparison",
        columns=columns,
        rows=rows,
    )


def gather_copilot_context(
    db: Session,
    message: str,
    conversation_history: List[ChatHistoryItem],
) -> CopilotContextBundle:
    """Resolve user shopping intent against real SMARTSHOP services & PostgreSQL data."""
    intent = detect_chat_intent(message)
    prior_ids = extract_context_product_ids(conversation_history)
    parsed = parse_shopping_query(message)

    # 1. Comparison intent
    if intent == "compare":
        target_ids: List[int] = []

        # Check if query specifies distinct comparison targets (e.g. 'Samsung S25 or iPhone 16')
        segments = extract_comparison_targets(message)
        if len(segments) >= 2:
            seen_ids = set()
            for seg in segments[:4]:
                db_res = search_database_products(db=db, q=seg, page_size=15)
                best_item = _pick_best_product_for_target(db_res.items, seg)
                if not best_item:
                    uni_res = universal_search(db=db, q=seg, sort_by="relevance", page_size=6)
                    best_item = _pick_best_product_for_target(uni_res.items, seg)
                if best_item and best_item.id not in seen_ids:
                    seen_ids.add(best_item.id)
                    target_ids.append(best_item.id)

        # If no explicit comparison segments, fall back to prior conversation IDs (e.g. 'Compare them')
        if len(target_ids) < 2 and prior_ids:
            target_ids = prior_ids[:4]

        # If still < 2 and user didn't name specific targets, run search on the full query
        if len(target_ids) < 2 and not segments:
            search_res = universal_search(
                db=db,
                q=message,
                sort_by="relevance",
                page_size=4,
            )
            target_ids = [item.id for item in search_res.items[:4]]

        cards = [c for pid in target_ids[:4] if (c := build_product_card(db, pid)) is not None]
        comparison = build_comparison_table(db, [c.id for c in cards]) if len(cards) >= 2 else None
        notes = []
        if comparison:
            for c in cards:
                notes.append(
                    f"{c.title}: {format_inr(c.lowest_price)} at {c.best_store or 'Unavailable'}, "
                    f"Score: {c.smart_score_label}"
                )
        else:
            notes.append("Fewer than 2 matching products were found in the catalog to compare.")
        return CopilotContextBundle(
            intent="compare",
            products=cards,
            comparison=comparison,
            context_notes=notes,
            data_source="PostgreSQL & Live Store Providers",
        )

    # 2. Price check / buy advice intent
    if intent == "price_check":
        target_ids = prior_ids[:3]
        if not target_ids:
            search_res = universal_search(db=db, q=message, sort_by="relevance", page_size=3)
            target_ids = [item.id for item in search_res.items[:3]]

        cards = [c for pid in target_ids if (c := build_product_card(db, pid)) is not None]
        notes = []
        for c in cards:
            if c.price_insight:
                notes.append(f"{c.title}: {c.price_insight}")
        return CopilotContextBundle(
            intent="price_check",
            products=cards,
            context_notes=notes,
            data_source="PostgreSQL Price Intelligence",
        )

    # 4. General non-product conversation
    if intent == "general":
        return CopilotContextBundle(
            intent="general",
            products=[],
            comparison=None,
            data_source="Gemini AI",
        )

    # 5. Product search / recommendation
    msg_low = message.lower()
    is_cheapest = any(w in msg_low for w in ["cheap", "cheapest", "lowest price", "least expensive", "lowest cost"])
    is_best_rating = any(w in msg_low for w in ["best", "top rated", "highest rated", "recommended"]) and not is_cheapest

    if is_cheapest or parsed.inferred_max_price:
        sort_mode = "price_asc"
    elif is_best_rating:
        sort_mode = "rating_desc"
    else:
        sort_mode = "relevance"

    search_res = universal_search(
        db=db,
        q=message,
        category=parsed.inferred_category,
        brand=parsed.inferred_brand,
        min_price=parsed.inferred_min_price,
        max_price=parsed.inferred_max_price,
        sort_by=sort_mode,
        page_size=8,
    )

    items = [
        i for i in (search_res.items or [])
        if matches_requested_product_type(
            i.title,
            i.category,
            raw_query=message,
            inferred_category=parsed.inferred_category,
            specs_json=i.specs_json,
        )
    ]
    if parsed.inferred_max_price is not None:
        items = [
            i for i in items
            if i.lowest_price is not None and i.lowest_price <= parsed.inferred_max_price
        ]
    if parsed.inferred_min_price is not None:
        items = [
            i for i in items
            if i.lowest_price is not None and i.lowest_price >= parsed.inferred_min_price
        ]

    # Rank relevant exact model/variant matches first, balancing specs/rating/price
    if sort_mode == "price_asc":
        items.sort(
            key=lambda i: (
                -compute_model_variant_match_score(i.title, message),
                i.lowest_price is None,
                i.lowest_price or 0.0,
            )
        )
    elif sort_mode == "rating_desc":
        items.sort(
            key=lambda i: (
                -compute_model_variant_match_score(i.title, message),
                -(i.rating or 0.0),
                i.lowest_price if i.lowest_price is not None else 1e12,
            )
        )
    else:
        items.sort(
            key=lambda i: (
                -compute_model_variant_match_score(i.title, message),
                -(i.store_count or 0),
                -(i.rating or 0.0),
            )
        )

    cards = [c for item in items[:4] if (c := build_product_card(db, item.id)) is not None]
    notes = []
    if not cards:
        notes.append(
            "No matching products were found in the verified catalog for the requested product type and budget. "
            "Do NOT recommend accessories, unrelated products, or invent specifications/prices."
        )
    elif search_res.notice:
        notes.append(search_res.notice)
    for c in cards:
        if len(c.stores) == 1:
            notes.append(f"{c.title}: Only 1 verified store offer ({c.stores[0].store}) is currently recorded.")

    return CopilotContextBundle(
        intent="product_search",
        products=cards,
        context_notes=notes,
        data_source=f"SMARTSHOP ({search_res.provider_used})",
    )
