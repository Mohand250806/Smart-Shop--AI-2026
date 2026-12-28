"""Database-backed repository/service layer for products, stores, prices, and offers."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import List, Optional
from urllib.parse import urlparse
from sqlalchemy import String, asc, cast, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from config.settings import get_settings
from models.product import Offer, PriceHistory, Product, ProductPrice
from models.store import Store
from schemas.product import (
    MultiProductCompareResponse,
    OfferCategorySummary,
    OfferRefreshResponse,
    OfferResponse,
    ParsedQueryInfo,
    PriceHistoryPoint,
    ProductDetailResponse,
    ProductPriceResponse,
    ProductSearchResponse,
    ProductSummaryResponse,
    ProductVariantResponse,
    StoreComparisonResponse,
)
from services.search_nlp import ParsedSearchQuery, parse_shopping_query
from utils.product_filters import (
    compute_canonical_variant_key,
    compute_model_variant_match_score,
    is_refurbished_product,
    matches_requested_product_type,
    normalize_category_name,
)
from utils.store_allowlist import normalize_approved_store, is_approved_store, APPROVED_STORES


CANONICAL_OFFER_CATEGORIES: List[str] = [
    "Electronics",
    "Smartphones",
    "Laptops",
    "Home Appliances",
    "Fashion",
    "Books",
    "Beauty",
    "Furniture",
    "Sports",
    "Grocery",
]

OFFER_CATEGORY_ALIASES = {
    "home appliances": ("home appliances", "televisions", "refrigerators", "washing machines"),
    "electronics": ("electronics", "headphones", "audio", "cameras"),
    "fashion": ("fashion", "fashion products"),
    "beauty": ("beauty", "beauty products"),
    "sports": ("sports", "sports products"),
    "grocery": ("grocery", "grocery products"),
}

CATEGORY_SEARCH_ALIASES = {
    "mobiles": ["smartphones", "mobiles", "mobile phones", "mobile", "smart phones", "handset", "handsets"],
    "smartphones": ["smartphones", "mobiles", "mobile phones", "mobile", "smart phones", "handset", "handsets"],
    "electronics": ["electronics", "televisions", "headphones", "audio", "cameras"],
    "laptops": ["laptops", "laptop", "computers", "notebooks"],
    "desktops": ["desktops", "desktop", "desktop computers", "all in one pc", "mini pc", "gaming pc"],
    "tablets": ["tablets", "tablet", "ipad", "ipads"],
    "fashion": ["fashion", "fashion products", "clothing", "apparel"],
    "fashion products": ["fashion", "fashion products", "clothing", "apparel"],
    "shoes": ["shoes", "shoe", "sneakers", "footwear", "fashion products", "fashion"],
    "clothing": ["clothing", "clothes", "apparel", "fashion products", "fashion"],
    "home appliances": ["home appliances", "refrigerators", "washing machines", "air conditioners", "kitchen appliances", "appliances"],
    "refrigerators": ["refrigerators", "refrigerator", "fridge", "fridges"],
    "washing machines": ["washing machines", "washing machine", "washer", "washers"],
    "air conditioners": ["air conditioners", "air conditioner", "ac", "split ac", "window ac"],
    "kitchen appliances": ["kitchen appliances", "kitchen appliance", "kitchen"],
    "televisions": ["televisions", "television", "tv", "tvs", "smart tv"],
    "headphones": ["headphones", "headphone", "earphones", "audio"],
    "earbuds": ["earbuds", "earbud", "tws", "airpods", "headphones", "audio"],
    "smartwatches": ["smartwatches", "smartwatch", "smart watch", "smart watches", "wearables"],
    "cameras": ["cameras", "camera", "dslr", "mirrorless"],
    "furniture": ["furniture", "tables", "chairs", "desks"],
    "beauty": ["beauty", "beauty products", "cosmetics", "skincare"],
    "beauty products": ["beauty", "beauty products", "cosmetics", "skincare"],
    "books": ["books", "novels", "literature"],
    "sports": ["sports", "sports products", "fitness", "gym"],
    "sports products": ["sports", "sports products", "fitness", "gym"],
    "grocery": ["grocery", "grocery products", "food", "snacks"],
    "grocery products": ["grocery", "grocery products", "food", "snacks"],
    "toys & baby": ["toys & baby", "toys", "baby", "other products"],
    "toys": ["toys & baby", "toys", "baby", "other products"],
    "automotive": ["automotive", "automotive products", "car accessories"],
    "automotive products": ["automotive", "automotive products", "car accessories"],
}

# Parent/broad DB buckets that may contain legacy mislabeled items of a strict child category.
# Any row pulled via these candidate buckets MUST pass matches_requested_product_type().
_STRICT_CANDIDATE_PARENT_CATEGORIES = {
    "washing machines": ["home appliances", "appliances", "electronics", "general"],
    "refrigerators": ["home appliances", "appliances", "electronics", "general"],
    "air conditioners": ["home appliances", "appliances", "electronics", "general"],
    "kitchen appliances": ["home appliances", "appliances", "electronics", "general"],
    "televisions": ["electronics", "home appliances", "general"],
    "headphones": ["electronics", "audio", "general"],
    "earbuds": ["electronics", "audio", "headphones", "general"],
    "smartwatches": ["electronics", "wearables", "general"],
    "cameras": ["electronics", "general"],
    "smartphones": ["handset", "handsets", "electronics", "general"],
    "tablets": ["electronics", "general"],
    "desktops": ["electronics", "computers", "general"],
    "laptops": ["electronics", "computers", "general"],
    "shoes": ["fashion", "fashion products", "footwear", "sports products", "general"],
    "clothing": ["fashion", "fashion products", "apparel", "general"],
}


def sanitize_http_url(url: Optional[str]) -> Optional[str]:
    """Allow only safe http/https URLs; return None for invalid or dangerous schemes."""
    if not url or not isinstance(url, str):
        return None
    cleaned = url.strip()
    try:
        parsed = urlparse(cleaned)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return cleaned[:1024]
    except ValueError:
        return None
    return None


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_offer_hash(title: str, retailer: Optional[str], offer_url: str) -> str:
    norm = f"{title.strip().lower()}||{(retailer or '').strip().lower()}||{offer_url.strip()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def _summarize_product(product: Product) -> ProductSummaryResponse:
    """Build a summary view with lowest/highest available store prices strictly from approved stores."""
    approved_prices = []
    for p in product.prices:
        raw_name = p.store.name if p.store else None
        canonical = normalize_approved_store(raw_name, url=p.product_url)
        if canonical and p.current_price is not None and p.current_price >= 1.0:
            approved_prices.append((p, canonical))

    approved_prices.sort(key=lambda pair: pair[0].current_price)
    lowest_pair = approved_prices[0] if approved_prices else None
    highest_pair = approved_prices[-1] if approved_prices else None

    lowest = lowest_pair[0] if lowest_pair else None
    highest = highest_pair[0] if highest_pair else None
    lowest_store_name = lowest_pair[1] if lowest_pair else None

    raw_specs = product.specs_json or {}
    clean_specs = (
        {k: v for k, v in raw_specs.items() if not str(k).startswith("_")}
        if isinstance(raw_specs, dict)
        else {}
    )

    return ProductSummaryResponse(
        id=product.id,
        external_id=product.external_id,
        source_provider=product.source_provider,
        title=product.title,
        slug=product.slug,
        brand=product.brand,
        category=product.category,
        description=product.description,
        image_url=product.image_url,
        specs_json=clean_specs,
        rating=product.rating,
        review_count=product.review_count,
        is_reference_seed=product.is_reference_seed,
        lowest_price=lowest.current_price if lowest else None,
        highest_price=highest.current_price if highest else None,
        currency=lowest.currency if lowest else "INR",
        store_count=len(approved_prices),
        lowest_store_name=lowest_store_name,
        lowest_product_url=sanitize_http_url(lowest.product_url) if lowest else None,
        discount_percent=lowest.discount_percent if lowest else None,
    )


def _compute_relevance_score(item: ProductSummaryResponse, keywords: List[str], raw_q: str) -> tuple:
    """Rank products by exact model/variant match, title/brand/category/specs match, then rating & reviews."""
    title_l = item.title.lower()
    brand_l = item.brand.lower()
    cat_l = item.category.lower()
    specs_l = json.dumps(item.specs_json or {}).lower()
    desc_l = (item.description or "").lower()

    score = compute_model_variant_match_score(item.title, raw_q)
    if raw_q and raw_q.lower() in title_l:
        score += 50
    for kw in keywords:
        if re.search(rf"\b{re.escape(kw)}\b", title_l):
            score += 22
        elif kw in title_l:
            score += 14
        if kw in brand_l:
            score += 15
        if kw in cat_l:
            score += 10
        if kw in specs_l or kw in desc_l:
            score += 6

    return (-score, -(item.rating or 0.0), -item.review_count)


def _deduplicate_exact_variant_summaries(products: List[Product]) -> List[ProductSummaryResponse]:
    """Build ProductSummaryResponse items while consolidating duplicate DB rows that represent
    the *exact same* canonical product variant across different stores.

    Never merges distinct storage sizes, model tiers, capacities, or colors, and never
    invents merchant offers or prices.
    """
    by_variant: dict[str, tuple[Product, dict[str, tuple[ProductPrice, str]]]] = {}
    ordered_keys: List[str] = []

    for prod in products:
        approved_prices: List[tuple[ProductPrice, str]] = []
        for p in prod.prices:
            raw_name = p.store.name if p.store else None
            canonical = normalize_approved_store(raw_name, url=p.product_url)
            if canonical and p.current_price is not None and p.current_price >= 1.0:
                approved_prices.append((p, canonical))
        if not approved_prices:
            continue

        stored_key = (prod.specs_json or {}).get("variant_key") if isinstance(prod.specs_json, dict) else None
        v_key = str(stored_key).strip().lower() if stored_key else compute_canonical_variant_key(prod.title, prod.brand)

        # Only merge rows with a sufficiently specific key (must include model + non-empty key)
        if not v_key or v_key.count("::") < 1:
            v_key = f"id::{prod.id}"

        if v_key not in by_variant:
            store_map: dict[str, tuple[ProductPrice, str]] = {}
            for p, canonical in approved_prices:
                sk = canonical.lower()
                if sk not in store_map or p.current_price < store_map[sk][0].current_price:
                    store_map[sk] = (p, canonical)
            by_variant[v_key] = (prod, store_map)
            ordered_keys.append(v_key)
        else:
            primary_prod, store_map = by_variant[v_key]
            for p, canonical in approved_prices:
                sk = canonical.lower()
                if sk not in store_map or p.current_price < store_map[sk][0].current_price:
                    store_map[sk] = (p, canonical)
            # Prefer richer record (more specs / image / rating) as primary metadata
            if (not primary_prod.image_url and prod.image_url) or (
                len(prod.specs_json or {}) > len(primary_prod.specs_json or {})
            ):
                by_variant[v_key] = (prod, store_map)

    summaries: List[ProductSummaryResponse] = []
    for key in ordered_keys:
        prod, store_map = by_variant[key]
        approved_prices = sorted(store_map.values(), key=lambda pair: pair[0].current_price)
        lowest, lowest_store_name = approved_prices[0]
        highest, _ = approved_prices[-1]
        summaries.append(
            ProductSummaryResponse(
                id=prod.id,
                external_id=prod.external_id,
                source_provider=prod.source_provider,
                title=prod.title,
                slug=prod.slug,
                brand=prod.brand,
                category=prod.category,
                description=prod.description,
                image_url=prod.image_url,
                specs_json=prod.specs_json or {},
                rating=prod.rating,
                review_count=prod.review_count,
                is_reference_seed=prod.is_reference_seed,
                lowest_price=lowest.current_price,
                highest_price=highest.current_price,
                currency=lowest.currency,
                store_count=len(approved_prices),
                lowest_store_name=lowest_store_name,
                lowest_product_url=sanitize_http_url(lowest.product_url),
                discount_percent=lowest.discount_percent,
            )
        )
    return summaries


def _normalize_unit_spacing(text: str) -> str:
    """Collapse spaces between numbers and storage/capacity units (e.g. '256 GB' -> '256gb')."""
    return re.sub(r"\b(\d+)\s*(gb|tb|mb|mah|hz|kg|l)\b", r"\1\2", (text or "").lower())


def search_database_products(
    db: Session,
    q: Optional[str] = None,
    category: Optional[str] = None,
    brand: Optional[str] = None,
    store: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    sort_by: str = "relevance",
    page: int = 1,
    page_size: int = 20,
    parsed: Optional[ParsedSearchQuery] = None,
    provider_used: str = "database",
    provider_status: str = "connected",
    override_notice: Optional[str] = None,
) -> ProductSearchResponse:
    """Query PostgreSQL products with NL query understanding, filtering, and sorting."""
    parsed_q = parsed or parse_shopping_query(q)

    # Explicit UI filters take priority over NL-inferred filters (normalize aliases/casing/spaces)
    raw_eff_category = category if (category and category.strip().lower() != "all") else parsed_q.inferred_category
    eff_category = normalize_category_name(raw_eff_category)
    eff_brand = brand if (brand and brand.strip().lower() != "all") else parsed_q.inferred_brand
    eff_min_price = min_price if min_price is not None else parsed_q.inferred_min_price
    eff_max_price = max_price if max_price is not None else parsed_q.inferred_max_price
    eff_min_rating = min_rating if min_rating is not None else parsed_q.inferred_min_rating

    stmt = select(Product).options(joinedload(Product.prices).joinedload(ProductPrice.store))

    if eff_category:
        norm_cat = eff_category.strip().lower()
        exact_cats = list(CATEGORY_SEARCH_ALIASES.get(norm_cat, [norm_cat]))
        # Include legacy broad parent buckets ONLY as candidates — every row is strictly
        # validated by matches_requested_product_type() below before being returned.
        candidate_cats = list(dict.fromkeys(exact_cats + _STRICT_CANDIDATE_PARENT_CATEGORIES.get(norm_cat, [])))
        stmt = stmt.where(
            or_(
                func.lower(Product.category).in_(candidate_cats),
                func.lower(Product.category).ilike(f"%{norm_cat}%"),
            )
        )

    if eff_brand:
        stmt = stmt.where(func.lower(Product.brand) == eff_brand.strip().lower())

    if eff_min_rating is not None:
        stmt = stmt.where(Product.rating >= eff_min_rating)

    if parsed_q.keywords:
        kw_clauses = []
        search_kws = [kw for kw in parsed_q.keywords if not (parsed_q.is_gaming_laptop and kw.lower() == "gaming")]
        for kw in search_kws[:6]:
            patterns = [f"%{kw}%"]
            unit_m = re.match(r"^(\d+)(gb|tb|mb|mah|hz|kg)$", kw.lower())
            if unit_m:
                patterns.append(f"%{unit_m.group(1)} {unit_m.group(2)}%")
            for pattern in patterns:
                kw_clauses.extend(
                    [
                        Product.title.ilike(pattern),
                        Product.brand.ilike(pattern),
                        Product.category.ilike(pattern),
                        Product.description.ilike(pattern),
                        cast(Product.specs_json, String).ilike(pattern),
                    ]
                )
        if kw_clauses:
            stmt = stmt.where(or_(*kw_clauses))

    products = list(db.scalars(stmt).unique().all())

    # Requirement 2 & 4: Keep only brand-new products with at least one approved store listing
    approved_products: List[Product] = []
    for prod in products:
        if is_refurbished_product(prod.title):
            continue
        has_approved = any(
            normalize_approved_store(p.store.name if p.store else None, url=p.product_url) is not None
            for p in prod.prices
        )
        if has_approved:
            approved_products.append(prod)
    products = approved_products

    # Store filter (only approved stores permitted)
    if store and store.strip().lower() != "all":
        target_store = normalize_approved_store(store.strip())
        if target_store:
            store_filtered: List[Product] = []
            for prod in products:
                if any(
                    normalize_approved_store(p.store.name if p.store else None, url=p.product_url) == target_store
                    for p in prod.prices
                ):
                    store_filtered.append(prod)
            products = store_filtered
        else:
            products = []

    # Apply natural-language keyword matching primarily against title/brand/category
    # (prevents noisy description mentions or "16 GB RAM" from matching model numbers like "iPhone 16").
    # For gaming-laptop queries, skip requiring literal word "gaming" in title since is_gaming_laptop_product()
    # strictly checks RTX/GTX/LOQ/Legion/ROG/TUF/Nitro/Predator/Omen/Victus/144Hz/HX/HS.
    effective_match_kws = [
        _normalize_unit_spacing(kw)
        for kw in parsed_q.keywords
        if not (parsed_q.is_gaming_laptop and kw.lower() == "gaming")
    ]
    if effective_match_kws:
        norm_keywords = effective_match_kws
        kw_filtered: List[Product] = []

        def _kw_matches(kw: str, primary_text: str, full_text: str) -> bool:
            if kw.isdigit():
                # Standalone numeric model token ("16", "15", "25"): must not match "16 gb" or "15 inch"!
                pat = rf"(?<!\w){re.escape(kw)}(?!\s*(?:gb|tb|mb|mah|mp|hz|w|kg|l|cm|mm|inch|\"|star|yrs?|years?|months?))\b"
                return bool(re.search(pat, primary_text))
            pat = rf"\b{re.escape(kw)}\b" if len(kw) <= 3 else re.escape(kw)
            if re.search(pat, primary_text):
                return True
            # Allow spec keywords (e.g. rtx, amoled, snapdragon, ssd, 5g) to match specs_json
            if len(kw) >= 2 and re.search(rf"\b{re.escape(kw)}\b", full_text):
                return kw in {"rtx", "gtx", "ssd", "hdd", "ddr4", "ddr5", "amoled", "oled", "qled", "5g", "anc", "tws", "ips", "fhd", "uhd", "4k", "hdr", "snapdragon", "dimensity", "exynos", "ryzen", "intel", "m1", "m2", "m3", "m4", "inverter", "frost", "wifi", "bluetooth", "144hz", "120hz", "165hz"}
            return False

        for prod in products:
            primary_hay = _normalize_unit_spacing(" ".join([prod.title or "", prod.brand or "", prod.category or ""]))
            full_hay = _normalize_unit_spacing(f"{primary_hay} {json.dumps(prod.specs_json or {})}")
            if all(_kw_matches(kw, primary_hay, full_hay) for kw in norm_keywords):
                kw_filtered.append(prod)
        # Only relax multi-word AND to OR when NOT asking for a strict gaming-laptop, accessory,
        # brand-locked query, or specific model/variant number.
        has_model_number = any(re.search(r"\d", kw) for kw in norm_keywords)
        if (
            not kw_filtered
            and len(norm_keywords) > 1
            and not parsed_q.is_gaming_laptop
            and not parsed_q.requested_accessory
            and not has_model_number
            and not eff_brand
        ):
            for prod in products:
                primary_hay = _normalize_unit_spacing(" ".join([prod.title or "", prod.brand or "", prod.category or ""]))
                full_hay = _normalize_unit_spacing(f"{primary_hay} {json.dumps(prod.specs_json or {})}")
                if any(_kw_matches(kw, primary_hay, full_hay) for kw in norm_keywords):
                    kw_filtered.append(prod)
        products = kw_filtered

    # Strict product-type & accessory gate (prevents laptop bags/stands on laptop searches,
    # mice/controllers on gaming laptop searches, and cases/chargers on phone searches).
    if q or eff_category:
        products = [
            prod for prod in products
            if matches_requested_product_type(
                prod.title,
                prod.category,
                raw_query=q,
                inferred_category=eff_category,
                specs_json=prod.specs_json,
            )
        ]

    # Filter by lowest available approved store price
    if eff_min_price is not None or eff_max_price is not None:
        price_filtered: List[Product] = []
        for prod in products:
            approved_prices = [
                p.current_price for p in prod.prices
                if normalize_approved_store(p.store.name if p.store else None, url=p.product_url) is not None
                and p.current_price is not None and p.current_price >= 1.0
            ]
            if not approved_prices:
                continue
            low_price = min(approved_prices)
            if eff_min_price is not None and low_price < eff_min_price:
                continue
            if eff_max_price is not None and low_price > eff_max_price:
                continue
            price_filtered.append(prod)
        products = price_filtered

    summaries = _deduplicate_exact_variant_summaries(products)

    if sort_by == "price_asc":
        summaries.sort(key=lambda item: (item.lowest_price is None, item.lowest_price or 0.0))
    elif sort_by == "price_desc":
        summaries.sort(key=lambda item: (item.lowest_price is None, -(item.lowest_price or 0.0)))
    elif sort_by == "rating_desc":
        summaries.sort(key=lambda item: -(item.rating or 0.0))
    elif sort_by == "discount_desc":
        summaries.sort(key=lambda item: (item.discount_percent is None or item.discount_percent <= 0, -(item.discount_percent or 0.0)))
    else:
        summaries.sort(key=lambda item: _compute_relevance_score(item, parsed_q.keywords, parsed_q.raw_query))

    total = len(summaries)
    start = (page - 1) * page_size
    end = start + page_size
    paged_items = summaries[start:end]

    notice = override_notice
    if total == 0 and eff_category and not notice:
        notice = (
            f"No matching products found in the '{eff_category}' category. "
            "Try another category or broader filters."
        )
    elif total == 0 and not notice:
        notice = (
            "No products matched your filters in the database catalog. "
            "Try broader keywords or configure an external product data provider."
        )

    parsed_info = (
        ParsedQueryInfo(
            raw_query=parsed_q.raw_query,
            keywords=parsed_q.keywords,
            inferred_category=parsed_q.inferred_category,
            inferred_brand=parsed_q.inferred_brand,
            inferred_min_price=parsed_q.inferred_min_price,
            inferred_max_price=parsed_q.inferred_max_price,
            inferred_min_rating=parsed_q.inferred_min_rating,
        )
        if parsed_q.raw_query
        else None
    )

    return ProductSearchResponse(
        items=paged_items,
        total=total,
        page=page,
        page_size=page_size,
        provider_used=provider_used,
        provider_status=provider_status,
        notice=notice,
        parsed_query=parsed_info,
    )


def get_product_detail(db: Session, product_id: int) -> Optional[ProductDetailResponse]:
    """Retrieve full product details with lowest-to-highest store comparison and price history."""
    stmt = (
        select(Product)
        .options(
            joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(Product.price_history).joinedload(PriceHistory.store),
        )
        .where(Product.id == product_id)
    )
    product = db.scalars(stmt).unique().first()
    if not product:
        return None

    summary = _summarize_product(product)

    # Filter to only the 14 approved stores
    approved_prices = []
    for p in product.prices:
        raw_name = p.store.name if p.store else None
        canonical = normalize_approved_store(raw_name, url=p.product_url)
        if canonical:
            approved_prices.append((p, canonical))

    approved_prices.sort(key=lambda pair: pair[0].current_price)
    lowest_val = approved_prices[0][0].current_price if approved_prices else None

    # Universal category variants removed per user requirement
    variants: List[ProductVariantResponse] = []
    active_variant_id = None
    category_attrs: List[str] = []

    price_items = []
    for idx, (p, canonical) in enumerate(approved_prices):
        cond = "Brand New"
        shipping = p.delivery_info or "Standard Delivery"
        is_lowest_price = (lowest_val is not None and p.current_price == lowest_val)

        price_items.append(
            ProductPriceResponse(
                id=p.id,
                store_id=p.store_id,
                store_name=canonical,
                store_slug=canonical.lower().replace(" ", "-"),
                store_domain=p.store.domain if p.store else None,
                current_price=p.current_price,
                original_price=p.original_price,
                discount_percent=p.discount_percent,
                currency=p.currency,
                delivery_info=shipping,
                shipping_info=shipping,
                availability=p.availability or "In Stock",
                condition=cond,
                product_url=sanitize_http_url(p.product_url) or "https://www.google.com",
                rating=p.rating,
                is_lowest=is_lowest_price,
                last_checked_at=p.last_checked_at,
                variant_id=active_variant_id,
                variant_sku=f"SKU-{product.id}-BASE",
                match_type="exact",
                match_difference=None,
            )
        )

    history_sorted = sorted(product.price_history, key=lambda h: h.recorded_at)
    history_items = []
    for h in history_sorted:
        raw_name = h.store.name if h.store else None
        canonical = normalize_approved_store(raw_name)
        if canonical:
            history_items.append(
                PriceHistoryPoint(
                    id=h.id,
                    store_id=h.store_id,
                    store_name=canonical,
                    price=h.price,
                    original_price=h.original_price,
                    currency=h.currency,
                    recorded_at=h.recorded_at,
                    variant_id=active_variant_id,
                )
            )

    summary_data = summary.model_dump()
    summary_data.pop("variants", None)

    return ProductDetailResponse(
        **summary_data,
        prices=price_items,
        price_history=history_items,
        variants=variants,
        active_variant_id=active_variant_id,
        category_attributes=category_attrs,
    )


def get_store_price_comparison(db: Session, product_id: int) -> Optional[StoreComparisonResponse]:
    """Return sorted retailer offers highlighting lowest price and price spread."""
    detail = get_product_detail(db, product_id)
    if not detail:
        return None
    low = detail.lowest_price
    high = detail.highest_price
    savings = round(high - low, 2) if (low is not None and high is not None and high > low) else 0.0
    return StoreComparisonResponse(
        product_id=detail.id,
        product_title=detail.title,
        currency=detail.currency,
        lowest_price=low,
        highest_price=high,
        savings_vs_highest=savings,
        lowest_store_name=detail.lowest_store_name,
        store_count=len(detail.prices),
        prices=detail.prices,
    )


def compare_products_by_ids(db: Session, product_ids: List[int]) -> MultiProductCompareResponse:
    """Return side-by-side comparison payload for up to 4 products."""
    unique_ids = list(dict.fromkeys(product_ids))[:4]
    details: List[ProductDetailResponse] = []
    for pid in unique_ids:
        detail = get_product_detail(db, pid)
        if detail:
            details.append(detail)

    spec_keys: List[str] = []
    for d in details:
        for k in (d.specs_json or {}).keys():
            if not str(k).startswith("_") and k not in spec_keys:
                spec_keys.append(k)

    priced = [d for d in details if d.lowest_price is not None]
    best_price_id = min(priced, key=lambda d: d.lowest_price).id if priced else None

    rated = [d for d in details if d.rating is not None]
    best_rating_id = max(rated, key=lambda d: d.rating).id if rated else None

    return MultiProductCompareResponse(
        products=details,
        spec_keys=spec_keys,
        best_price_product_id=best_price_id,
        best_rating_product_id=best_rating_id,
    )


def list_categories(db: Session) -> List[str]:
    """Return distinct product categories sorted alphabetically."""
    rows = db.scalars(select(Product.category).distinct().order_by(asc(Product.category))).all()
    return list(rows)


def list_brands(db: Session, category: Optional[str] = None) -> List[str]:
    """Return distinct valid product brands optionally scoped to a category."""
    stmt = select(Product.brand).distinct()
    if category and category.strip().lower() != "all":
        norm_cat = (normalize_category_name(category) or category).strip().lower()
        matched_cats = CATEGORY_SEARCH_ALIASES.get(norm_cat, [norm_cat])
        stmt = stmt.where(func.lower(Product.category).in_(matched_cats))
    rows = db.scalars(stmt.order_by(asc(Product.brand))).all()

    cleaned: List[str] = []
    seen = set()
    noise_pattern = re.compile(r"^\d+(\.\d+)?(k|mm|cm|m|g|kg|ml|l|w|v|gb|tb|mah|hz|oz|in)?$", re.IGNORECASE)
    for raw in rows:
        name = str(raw or "").strip()
        if not name or len(name) < 2:
            continue
        if noise_pattern.match(name):
            continue
        if not any(ch.isalpha() for ch in name):
            continue
        key = name.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(name)

    return sorted(cleaned, key=lambda x: x.lower())


def list_stores(db: Session) -> List[Store]:
    """Return strictly the 14 approved stores in canonical order."""
    all_db_stores = list(db.scalars(select(Store)).all())
    canonical_map = {}
    for s in all_db_stores:
        canonical = normalize_approved_store(s.name)
        if canonical and canonical not in canonical_map:
            canonical_map[canonical] = s

    result: List[Store] = []
    for idx, name in enumerate(APPROVED_STORES, start=1):
        if name in canonical_map:
            s = canonical_map[name]
            s.name = name
            if getattr(s, "trust_score", None) is None:
                s.trust_score = 4.5
            result.append(s)
        else:
            slug = name.lower().replace(" ", "-")
            result.append(
                Store(
                    id=1000 + idx,
                    name=name,
                    slug=slug,
                    domain=f"{slug}.com",
                    trust_score=4.8,
                    is_verified=True,
                )
            )
    return result


def _offer_to_response(o: Offer, now: datetime) -> OfferResponse:
    valid_until = _ensure_utc(o.valid_until)
    is_expired = valid_until is not None and valid_until < now
    is_expiring_soon = (
        not is_expired
        and valid_until is not None
        and valid_until <= now + timedelta(days=7)
    )
    safe_url = sanitize_http_url(o.offer_url) or "https://www.amazon.in"
    disc_pct = o.discount_percent
    if disc_pct is None and o.original_price and o.offer_price and o.original_price > o.offer_price:
        disc_pct = round(((o.original_price - o.offer_price) / o.original_price) * 100.0, 1)

    return OfferResponse(
        id=o.id,
        store_id=o.store_id,
        store_name=o.store.name if o.store else o.retailer_name,
        retailer_name=o.retailer_name or (o.store.name if o.store else None),
        product_id=o.product_id,
        product_name=o.product_name or (o.product.title if o.product else None),
        title=o.title,
        description=o.description,
        event_name=o.event_name,
        category=o.category,
        coupon_code=o.coupon_code,
        coupon_verified=bool(getattr(o, "coupon_verified", False)),
        discount_text=o.discount_text,
        original_price=o.original_price,
        offer_price=o.offer_price,
        discount_percent=disc_pct,
        min_spend=o.min_spend,
        valid_from=o.valid_from,
        valid_until=o.valid_until,
        is_expired=is_expired,
        is_expiring_soon=is_expiring_soon,
        offer_url=safe_url,
        source_provider=o.source_provider,
        is_reference_seed=bool(getattr(o, "is_reference_seed", False)),
        is_verified=o.is_verified,
        last_verified_at=getattr(o, "last_verified_at", o.created_at),
    )


def list_offers(
    db: Session,
    event_name: Optional[str] = None,
    category: Optional[str] = None,
    retailer: Optional[str] = None,
    sort_by: str = "discount_desc",
    include_expired: bool = True,
) -> List[OfferResponse]:
    """Return offers filtered by event, category, and retailer, sorted without inventing discounts."""
    now = datetime.now(timezone.utc)
    stmt = (
        select(Offer)
        .options(joinedload(Offer.store), joinedload(Offer.product))
        .where(Offer.is_verified.is_(True))
    )
    if event_name and event_name.strip().lower() != "all":
        stmt = stmt.where(Offer.event_name.ilike(f"%{event_name.strip()}%"))

    offers = list(db.scalars(stmt).unique().all())
    responses = [_offer_to_response(o, now) for o in offers]

    # Filter to only approved stores (checking store name, retailer name, and offer URL domain)
    responses = [
        r for r in responses
        if is_approved_store(r.store_name, url=r.offer_url)
        or is_approved_store(r.retailer_name, url=r.offer_url)
    ]

    if not include_expired:
        responses = [r for r in responses if not r.is_expired]

    if category and category.strip().lower() != "all":
        low_cat = category.strip().lower()
        accepted = OFFER_CATEGORY_ALIASES.get(low_cat, (low_cat,))
        responses = [r for r in responses if (r.category or "").strip().lower() in accepted]

    if retailer and retailer.strip().lower() != "all":
        low_ret = retailer.strip().lower()
        responses = [
            r
            for r in responses
            if low_ret in (r.store_name or "").lower() or low_ret in (r.retailer_name or "").lower()
        ]

    if sort_by == "expiring_soon":
        far_future = datetime.max.replace(tzinfo=timezone.utc)
        responses.sort(
            key=lambda r: (
                r.is_expired,
                _ensure_utc(r.valid_until) or far_future,
                -(r.discount_percent or 0.0),
            )
        )
    elif sort_by == "newest":
        responses.sort(
            key=lambda r: (_ensure_utc(r.last_verified_at) or datetime.min.replace(tzinfo=timezone.utc), r.id),
            reverse=True,
        )
    else:  # discount_desc default
        responses.sort(
            key=lambda r: (
                not r.is_expired,
                r.discount_percent if r.discount_percent is not None else -1.0,
                r.id,
            ),
            reverse=True,
        )
    return responses


def get_offer_detail(db: Session, offer_id: int) -> Optional[OfferResponse]:
    """Return a single offer detail including expiry and coupon verification status."""
    offer = db.scalars(
        select(Offer)
        .options(joinedload(Offer.store), joinedload(Offer.product))
        .where(Offer.id == offer_id)
    ).unique().first()
    if not offer:
        return None
    return _offer_to_response(offer, datetime.now(timezone.utc))


def get_offer_categories(db: Session) -> List[OfferCategorySummary]:
    """Return standard offer categories paired with active unexpired offer counts."""
    active_offers = list_offers(db, include_expired=False)
    summaries: List[OfferCategorySummary] = []
    for cat in CANONICAL_OFFER_CATEGORIES:
        accepted = OFFER_CATEGORY_ALIASES.get(cat.lower(), (cat.lower(),))
        cnt = sum(1 for o in active_offers if (o.category or "").strip().lower() in accepted)
        summaries.append(OfferCategorySummary(category=cat, active_count=cnt))
    return summaries


def refresh_offers(
    db: Session,
    query: Optional[str] = None,
    provider_override=None,
) -> OfferRefreshResponse:
    """Refresh offers safely from configured external product provider; preserve existing rows on failure."""
    from services.product_service import get_external_provider, upsert_external_product

    cfg = get_settings()
    provider = provider_override or get_external_provider(cfg)
    if provider is None or not provider.is_configured():
        return OfferRefreshResponse(
            status="awaiting_api_configuration",
            provider_used=provider.name if provider else "database",
            offers_created=0,
            skipped_duplicates=0,
            notice=(
                "Live offer refresh awaits external provider configuration (PRODUCT_PROVIDER + PRODUCT_DATA_API_KEY). "
                "Existing stored offers remain intact."
            ),
        )

    out = provider.search(query=query or "deals discounts electronics", limit=12)
    if out.status != "connected":
        return OfferRefreshResponse(
            status="provider_error_preserved",
            provider_used=provider.name,
            offers_created=0,
            skipped_duplicates=0,
            notice=out.notice or "External provider failed during offer refresh; existing offers were preserved.",
        )

    existing_hashes = {
        h for h in db.scalars(select(Offer.offer_hash).where(Offer.offer_hash.is_not(None))).all() if h
    }
    now = datetime.now(timezone.utc)
    created = 0
    skipped = 0

    for item in out.products:
        saved_product = upsert_external_product(db, item, record_history=False)
        for offer in item.offers:
            safe_url = sanitize_http_url(offer.product_url)
            if not safe_url or offer.current_price is None:
                continue
            disc = offer.discount_percent
            if disc is None and offer.original_price and offer.original_price > offer.current_price:
                disc = round(((offer.original_price - offer.current_price) / offer.original_price) * 100.0, 1)
            if not disc or disc < 5.0:
                continue

            o_title = f"{item.title} — {disc:.0f}% Off at {offer.store_name}"[:240]
            o_hash = compute_offer_hash(o_title, offer.store_name, safe_url)
            if o_hash in existing_hashes:
                skipped += 1
                continue

            store_obj = db.scalar(select(Store).where(func.lower(Store.name) == offer.store_name.lower()))
            db.add(
                Offer(
                    store_id=store_obj.id if store_obj else None,
                    retailer_name=offer.store_name[:120],
                    product_id=saved_product.id,
                    product_name=saved_product.title[:240],
                    title=o_title,
                    description=f"Provider-reported price drop on {item.title} ({offer.availability}).",
                    event_name="Live Retailer Deal",
                    category=item.category,
                    coupon_code=None,
                    coupon_verified=False,
                    discount_text=f"{disc:.0f}% Off",
                    original_price=offer.original_price,
                    offer_price=offer.current_price,
                    discount_percent=disc,
                    offer_url=safe_url,
                    offer_hash=o_hash,
                    source_provider=item.source_provider,
                    is_reference_seed=False,
                    is_verified=True,
                    last_verified_at=now,
                )
            )
            existing_hashes.add(o_hash)
            created += 1

    db.flush()
    return OfferRefreshResponse(
        status="ok",
        provider_used=provider.name,
        offers_created=created,
        skipped_duplicates=skipped,
    )
