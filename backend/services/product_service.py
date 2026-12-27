"""Product provider orchestration, snapshot persistence, and live price refresh."""

import re
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import Settings, get_settings
from models.product import PriceHistory, Product, ProductPrice
from models.store import Store
from schemas.product import (
    ParsedQueryInfo,
    ProductSearchResponse,
    ProviderInfoResponse,
    StoreComparisonResponse,
)
from services.catalog_service import (
    get_product_detail,
    get_store_price_comparison,
    search_database_products,
)
from services.providers import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    RapidApiProductProvider,
    SerpApiProductProvider,
    SerpApiService,
    DataBlueService,
)
from services.search_nlp import parse_shopping_query
from utils.product_filters import (
    compute_canonical_variant_key,
    infer_canonical_category,
    is_refurbished_product,
    matches_requested_product_type,
    normalize_category_name,
)
from utils.store_allowlist import normalize_approved_store, is_approved_store, APPROVED_STORES


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:280] or "item"


def get_external_provider(settings: Optional[Settings] = None) -> Optional[BaseProductProvider]:
    """Instantiate the configured external provider adapter, or None in database mode.

    In dual mode, returns the first enabled and configured live provider (SerpApi preferred,
    then DataBlue) so single-provider maintenance tasks (snapshots, offer refresh, price refresh)
    continue working instead of silently returning awaiting_api_configuration.
    """
    cfg = settings or get_settings()
    provider_key = cfg.product_provider.strip().lower()
    if provider_key in ("datablue", "datablue_service"):
        return DataBlueService(cfg)
    if provider_key in ("serpapi", "serpapi_service"):
        return SerpApiService(cfg)
    if provider_key == "rapidapi":
        return RapidApiProductProvider(cfg)
    if provider_key == "dual":
        if getattr(cfg, "serpapi_enabled", True):
            serp = SerpApiService(cfg)
            if serp.is_configured():
                return serp
        if getattr(cfg, "datablue_enabled", True):
            datablue = DataBlueService(cfg)
            if datablue.is_configured():
                return datablue
    return None


def get_provider_status_info(settings: Optional[Settings] = None) -> ProviderInfoResponse:
    """Return safe, non-secret status of all product providers."""
    cfg = settings or get_settings()
    serp = SerpApiService(cfg)
    datablue = DataBlueService(cfg)
    rapid = RapidApiProductProvider(cfg)
    active = cfg.product_provider.strip().lower() or "dual"
    return ProviderInfoResponse(
        active_provider=active,
        external_api_configured=serp.is_configured() or datablue.is_configured(),
        available_providers=[
            {
                "name": "dual",
                "label": "Dual Provider (SerpApi + DataBlue)",
                "configured": serp.is_configured() or datablue.is_configured(),
            },
            {"name": "serpapi", "label": "SerpApi Google Shopping", "configured": serp.is_configured()},
            {"name": "datablue", "label": "DataBlue Product Data API", "configured": datablue.is_configured()},
            {"name": "database", "label": "PostgreSQL Database Catalog", "configured": True},
        ],
    )


def _get_or_create_store(db: Session, offer: NormalizedOffer) -> Store:
    canonical = normalize_approved_store(offer.store_name, url=offer.product_url) or offer.store_name
    slug = _slugify(canonical)
    store = db.scalar(select(Store).where(Store.slug == slug))
    if not store:
        store = Store(
            name=canonical[:120],
            slug=slug[:120],
            domain=offer.store_domain,
            is_verified=True,
        )
        db.add(store)
        db.flush()
    return store


def upsert_external_product(
    db: Session,
    item: NormalizedProduct,
    record_history: bool = True,
    min_interval_minutes: Optional[int] = None,
    force: bool = False,
) -> Product:
    """Persist an external provider discovery and its store price snapshots into PostgreSQL."""
    from datetime import timedelta
    from sqlalchemy import desc

    now = datetime.now(timezone.utc)
    interval = (
        min_interval_minutes
        if min_interval_minutes is not None
        else get_settings().price_snapshot_min_interval_minutes
    )
    v_key = compute_canonical_variant_key(item.title, item.brand)
    merged_specs = dict(item.specs_json or {})
    merged_specs.setdefault("variant_key", v_key)

    product = db.scalar(
        select(Product).where(
            Product.source_provider == item.source_provider,
            Product.external_id == item.external_id,
        )
    )
    # Cross-store / cross-provider canonical variant merge:
    # When external_id differs (e.g. Amazon ASIN vs Flipkart PID vs SerpApi product_id),
    # merge offers into an existing non-seed product ONLY if the canonical variant key matches
    # (same brand, model, tier, storage/capacity, and color).
    if not product and v_key and "::" in v_key:
        same_brand_rows = list(
            db.scalars(
                select(Product).where(
                    Product.is_reference_seed.is_(False),
                    Product.brand.ilike(item.brand[:120]),
                )
            ).all()
        )
        for cand in same_brand_rows:
            cand_key = (cand.specs_json or {}).get("variant_key") if isinstance(cand.specs_json, dict) else None
            if not cand_key:
                cand_key = compute_canonical_variant_key(cand.title, cand.brand)
            if cand_key == v_key:
                product = cand
                break

    base_slug = _slugify(f"{item.source_provider}-{item.external_id}-{item.title[:48]}")

    if not product:
        import hashlib
        existing_slug = db.scalar(select(Product.id).where(Product.slug == base_slug).limit(1))
        final_slug = base_slug
        if existing_slug is not None:
            suffix = hashlib.sha256(f"{item.source_provider}:{item.external_id}:{item.title}".encode("utf-8")).hexdigest()[:8]
            final_slug = f"{base_slug[:270]}-{suffix}"
        product = Product(
            external_id=item.external_id,
            source_provider=item.source_provider,
            title=item.title[:300],
            slug=final_slug,
            brand=item.brand[:120],
            category=item.category[:80],
            description=item.description,
            image_url=item.image_url,
            specs_json=merged_specs,
            rating=item.rating,
            review_count=item.review_count,
            is_reference_seed=False,
        )
        db.add(product)
        db.flush()
    else:
        product.rating = item.rating if item.rating is not None else product.rating
        product.review_count = max(product.review_count or 0, item.review_count or 0)
        if item.image_url and not product.image_url:
            product.image_url = item.image_url
        if isinstance(product.specs_json, dict):
            updated_specs = dict(product.specs_json)
            for k, v in merged_specs.items():
                if k not in updated_specs or not updated_specs[k]:
                    updated_specs[k] = v
            product.specs_json = updated_specs
        else:
            product.specs_json = merged_specs
        product.updated_at = now
        db.flush()

    seen_store_ids = set()
    for offer in item.offers:
        canonical_store = normalize_approved_store(offer.store_name, url=offer.product_url)
        if not canonical_store:
            # Strictly exclude unapproved stores from persisting
            continue
        offer.store_name = canonical_store
        store = _get_or_create_store(db, offer)
        if store.id in seen_store_ids:
            continue
        seen_store_ids.add(store.id)
        existing_price = db.scalar(
            select(ProductPrice).where(
                ProductPrice.product_id == product.id,
                ProductPrice.store_id == store.id,
            )
        )
        if existing_price:
            existing_price.current_price = offer.current_price
            existing_price.original_price = offer.original_price
            existing_price.discount_percent = offer.discount_percent
            existing_price.delivery_info = offer.delivery_info
            existing_price.availability = offer.availability
            existing_price.product_url = offer.product_url
            existing_price.last_checked_at = now
        else:
            db.add(
                ProductPrice(
                    product_id=product.id,
                    store_id=store.id,
                    current_price=offer.current_price,
                    original_price=offer.original_price,
                    discount_percent=offer.discount_percent,
                    currency=offer.currency,
                    delivery_info=offer.delivery_info,
                    availability=offer.availability,
                    product_url=offer.product_url,
                    rating=offer.rating,
                    last_checked_at=now,
                )
            )
        if record_history and offer.current_price is not None and offer.current_price >= 0:
            latest = db.scalar(
                select(PriceHistory)
                .where(PriceHistory.product_id == product.id, PriceHistory.store_id == store.id)
                .order_by(desc(PriceHistory.recorded_at), desc(PriceHistory.id))
                .limit(1)
            )
            should_insert = True
            if latest and not force:
                latest_ts = (
                    latest.recorded_at.replace(tzinfo=timezone.utc)
                    if latest.recorded_at.tzinfo is None
                    else latest.recorded_at.astimezone(timezone.utc)
                )
                same_price = abs(latest.price - offer.current_price) < 0.01
                within_window = (now - latest_ts) < timedelta(minutes=interval)
                if same_price and within_window:
                    should_insert = False
            if should_insert:
                db.add(
                    PriceHistory(
                        product_id=product.id,
                        store_id=store.id,
                        price=offer.current_price,
                        original_price=offer.original_price,
                        currency=offer.currency,
                        source_provider=item.source_provider,
                        is_reference_seed=False,
                        recorded_at=now,
                    )
                )
    db.flush()
    return product


def universal_search(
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
    settings: Optional[Settings] = None,
    provider_override: Optional[BaseProductProvider] = None,
) -> ProductSearchResponse:
    """Execute search via configured provider (database or live external provider with DB fallback)."""
    cfg = settings or get_settings()
    parsed = parse_shopping_query(q)

    # Route to Central Product Orchestrator when configured for dual providers
    if provider_override is None and cfg.product_provider.strip().lower() == "dual":
        from services.product_orchestrator import ProductOrchestrator
        orchestrator = ProductOrchestrator(cfg)
        return orchestrator.search(
            db=db,
            q=q,
            category=category,
            brand=brand,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
        )

    provider = provider_override or get_external_provider(cfg)

    if provider is None:
        return search_database_products(
            db=db,
            q=q,
            category=category,
            brand=brand,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
            parsed=parsed,
            provider_used="database",
            provider_status="connected",
        )

    if not provider.is_configured():
        return search_database_products(
            db=db,
            q=q,
            category=category,
            brand=brand,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
            parsed=parsed,
            provider_used="database",
            provider_status="awaiting_api_configuration",
            override_notice=(
                f"External provider '{provider.name}' is selected but "
                + (
                    "SERPAPI_API_KEY"
                    if provider.name == "serpapi"
                    else "DATABLUE_API_KEY"
                    if provider.name == "datablue"
                    else "PRODUCT_DATA_API_KEY"
                )
                + " is unset or awaiting key entry in backend/.env. Operating safely on PostgreSQL database catalog."
            ),
        )

    raw_eff_cat = category if (category and category.lower() != "all") else parsed.inferred_category
    eff_cat = normalize_category_name(raw_eff_cat)
    eff_min = min_price if min_price is not None else parsed.inferred_min_price
    eff_max = max_price if max_price is not None else parsed.inferred_max_price
    eff_q = " ".join(parsed.keywords) if parsed.keywords else (q or "").strip()

    # Check PostgreSQL cache for recently synchronized results from this provider
    from datetime import timedelta
    from sqlalchemy import func
    now = datetime.now(timezone.utc)
    cache_window = getattr(cfg, "offer_refresh_interval_minutes", 120)
    cutoff = now - timedelta(minutes=cache_window)

    if eff_q:
        recent_cached_count = db.scalar(
            select(func.count(Product.id)).where(
                Product.source_provider == provider.name,
                Product.title.ilike(f"%{eff_q}%"),
                Product.updated_at >= cutoff,
            )
        ) or 0
        if recent_cached_count >= 2:
            cached_search = search_database_products(
                db=db,
                q=q,
                category=category,
                brand=brand,
                store=store,
                min_price=min_price,
                max_price=max_price,
                min_rating=min_rating,
                sort_by=sort_by,
                page=page,
                page_size=page_size,
                parsed=parsed,
                provider_used=provider.name,
                provider_status="connected",
                override_notice=f"Displaying verified {provider.name.upper()} listings from database cache (last updated within {cache_window}m).",
            )
            if cached_search.total > 0:
                return cached_search

    ext_out = provider.search(
        query=eff_q or (eff_cat or ""),
        category=eff_cat,
        min_price=eff_min,
        max_price=eff_max,
        limit=page_size,
    )

    if ext_out.status != "connected":
        return search_database_products(
            db=db,
            q=q,
            category=category,
            brand=brand,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
            parsed=parsed,
            provider_used="database",
            provider_status=ext_out.status,
            override_notice=ext_out.notice,
        )

    persisted_ids: list[int] = []
    for item in ext_out.products:
        if is_refurbished_product(item.title):
            continue
        if not matches_requested_product_type(
            item.title, item.category, raw_query=q, inferred_category=eff_cat, specs_json=item.specs_json
        ):
            continue
        item.category = infer_canonical_category(item.title, item.category, eff_cat)
        prod = upsert_external_product(db, item)
        persisted_ids.append(prod.id)

    # Summarize persisted snapshots cleanly from DB, strictly enforcing approved stores
    target_store = normalize_approved_store(store.strip()) if store and store.strip().lower() != "all" else None
    summaries = []
    for pid in persisted_ids:
        detail = get_product_detail(db, pid)
        if not detail:
            continue
        if not detail.lowest_store_name or not is_approved_store(detail.lowest_store_name):
            continue
        if target_store:
            store_match = (detail.lowest_store_name == target_store) or any(
                p.store_name == target_store for p in (detail.prices or [])
            )
            if not store_match:
                continue
        if brand and brand.lower() != "all" and detail.brand.lower() != brand.lower():
            continue
        if min_rating is not None and (detail.rating is None or detail.rating < min_rating):
            continue
        if eff_min is not None and detail.lowest_price is not None and detail.lowest_price < eff_min:
            continue
        if eff_max is not None and detail.lowest_price is not None and detail.lowest_price > eff_max:
            continue
        summaries.append(detail)

    if not summaries:
        return search_database_products(
            db=db,
            q=q,
            category=category,
            brand=brand,
            store=store,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
            parsed=parsed,
            provider_used="database",
            provider_status="connected",
            override_notice=f"No {provider.name.upper()} listings matched query filters. Displaying verified catalog products.",
        )

    if sort_by == "price_asc":
        summaries.sort(key=lambda i: (i.lowest_price is None, i.lowest_price or 0.0))
    elif sort_by == "price_desc":
        summaries.sort(key=lambda i: (i.lowest_price is None, -(i.lowest_price or 0.0)))
    elif sort_by == "discount_desc":
        summaries.sort(key=lambda i: -(i.discount_percent or 0.0))
    elif sort_by == "rating_desc":
        summaries.sort(key=lambda i: -(i.rating or 0.0))

    return ProductSearchResponse(
        items=summaries,
        total=len(summaries),
        page=1,
        page_size=page_size,
        provider_used=ext_out.provider_name,
        provider_status="connected",
        notice=ext_out.notice,
        parsed_query=ParsedQueryInfo(
            raw_query=parsed.raw_query,
            keywords=parsed.keywords,
            inferred_category=parsed.inferred_category,
            inferred_brand=parsed.inferred_brand,
            inferred_min_price=parsed.inferred_min_price,
            inferred_max_price=parsed.inferred_max_price,
            inferred_min_rating=parsed.inferred_min_rating,
        )
        if parsed.raw_query
        else None,
    )


def refresh_and_compare_stores(
    db: Session,
    product_id: int,
    refresh: bool = False,
    settings: Optional[Settings] = None,
    provider_override: Optional[BaseProductProvider] = None,
) -> Optional[StoreComparisonResponse]:
    """Return multi-store price comparison, optionally refreshing offers via external provider."""
    detail = get_product_detail(db, product_id)
    if not detail:
        return None

    if refresh and detail.external_id and not detail.is_reference_seed:
        cfg = settings or get_settings()
        provider = provider_override or get_external_provider(cfg)
        if provider and provider.is_configured():
            live_offers = provider.fetch_product_offers(detail.external_id)
            if live_offers:
                upsert_external_product(
                    db,
                    NormalizedProduct(
                        external_id=detail.external_id,
                        source_provider=detail.source_provider,
                        title=detail.title,
                        brand=detail.brand,
                        category=detail.category,
                        offers=live_offers,
                    ),
                )

    return get_store_price_comparison(db, product_id)
