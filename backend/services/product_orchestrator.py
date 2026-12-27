"""Central Product Search Orchestrator for Dual Product Data APIs: SerpApi & DataBlue.

Data flow:
USER SEARCH -> FASTAPI SEARCH ROUTE -> PRODUCT SEARCH ORCHESTRATOR
    |-----------------------------------|
    |                                   |
    v                                   v
SERPAPI (Google Shopping)          DATABLUE (Product Data API)
Assigned Stores:                   Assigned Stores:
1. Croma                           1. Amazon
2. Reliance Digital                2. Flipkart
3. Vijay Sales                     3. AJIO
4. Myntra                          4. BigBasket
5. Meesho                          5. Zepto
6. Nykaa                           6. Blinkit
7. Tata CLiQ                       |
8. JioMart                         |
    |                              |
    |------------------------------|
                   |
                   v
         CONCURRENT EXECUTION
                   |
                   v
        PRODUCT DATA NORMALIZATION
                   |
                   v
       STORE ALLOCATION ENFORCEMENT
                   |
                   v
       PRODUCT MATCHING & DEDUPLICATION
                   |
                   v
         POSTGRESQL CACHE PERSISTENCE
                   |
                   v
         LOWEST PRICE ASCENDING SORT
                   |
                   v
           FRONTEND JSON RESPONSE
"""

import concurrent.futures
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set, Tuple
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from config.settings import Settings, get_settings
from models.product import Product
from schemas.product import (
    ParsedQueryInfo,
    ProductDetailResponse,
    ProductSearchResponse,
)
from services.catalog_service import (
    get_product_detail,
    search_database_products,
)
from services.providers.base import (
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from services.serpapi_service import SerpApiService
from services.datablue_service import DataBlueService
from services.search_nlp import parse_shopping_query
from utils.store_allowlist import (
    APPROVED_STORES,
    APPROVED_STORE_SET,
    DATABLUE_ASSIGNED_STORES,
    DATABLUE_STORE_SET,
    SERPAPI_ASSIGNED_STORES,
    SERPAPI_STORE_SET,
    is_approved_store,
    is_datablue_assigned_store,
    is_serpapi_assigned_store,
    normalize_approved_store,
)

logger = logging.getLogger("smart_shop.services.orchestrator")


def _extract_variant_key(title: str, brand: str) -> str:
    """
    Extract a unique variant key based on Brand, Core Model, Storage, Capacity, and Color.
    Ensures that identical products across SerpApi and DataBlue merge into a unified comparison,
    while distinct variants (e.g. S25 128GB vs 256GB, 253L vs 324L refrigerator) remain separate.
    """
    clean = (title or "").lower()

    # 1. Storage extraction (e.g. 32gb, 64gb, 128gb, 256gb, 512gb, 1tb)
    storage_match = re.search(r"\b(32\s*gb|64\s*gb|128\s*gb|256\s*gb|512\s*gb|1\s*tb|2\s*tb)\b", clean)
    storage = storage_match.group(1).replace(" ", "") if storage_match else ""

    # Capacity / Size extraction (e.g. 253L, 324L, 7kg, 8kg, 55inch, 65inch)
    capacity_match = re.search(r"\b(\d+\s*(?:l|litre|litres|kg|inch|cm))\b", clean)
    capacity = capacity_match.group(1).replace(" ", "") if capacity_match else ""

    # 2. Color extraction
    color_candidates = [
        "titanium black", "titanium gray", "titanium grey", "titanium violet", "titanium yellow",
        "natural titanium", "desert titanium", "white titanium", "black titanium",
        "phantom black", "phantom titanium", "midnight", "starlight", "space black",
        "space gray", "space grey", "silver", "gold", "blue", "green", "red", "purple",
        "white", "black", "navy", "mint", "yellow"
    ]
    color = ""
    for c in color_candidates:
        if re.search(rf"\b{re.escape(c)}\b", clean):
            color = c.replace(" ", "-").replace("grey", "gray")
            break

    # 3. Clean core product title
    core_clean = re.sub(r"\b\d+\s*(?:gb|tb)\s*(?:ram)?\b", " ", clean)
    core_clean = re.sub(r"\b\d+\s*(?:l|litre|litres|kg|inch|cm)\b", " ", core_clean)
    for c in color_candidates:
        core_clean = re.sub(rf"\b{re.escape(c)}\b", " ", core_clean)
    core_clean = re.sub(r"[^\w\s-]", " ", core_clean)

    stopwords = {
        "online", "best", "price", "buy", "at", "on", "in", "india", "free", "shipping",
        "delivery", "offer", "discount", "sale", "new", "deal", "cheap", "original",
        "genuine", "latest", "with", "for", "and", "5g", "4g", "lte", "smartphone",
        "mobile", "phone", "storage", "ram", "rom", "official", "warranty"
    }
    words = [w for w in core_clean.split() if w not in stopwords and len(w) > 1]
    core = "-".join(words[:4])
    clean_brand = (brand or "generic").lower()

    return f"{clean_brand}::{core}::{storage}::{capacity}::{color}".strip(":")


def _merge_product_offers(
    primary_prod: NormalizedProduct,
    secondary_prod: NormalizedProduct,
) -> NormalizedProduct:
    """
    Merge offers from two matching product listings, removing duplicate store offers.
    For the same retailer, retains the offer with the lower verified price and valid link.
    """
    existing_stores: Dict[str, NormalizedOffer] = {}
    for o in primary_prod.offers:
        c_store = normalize_approved_store(o.store_name, url=o.product_url)
        if c_store:
            existing_stores[c_store.lower()] = o

    for o in secondary_prod.offers:
        c_store = normalize_approved_store(o.store_name, url=o.product_url)
        if not c_store:
            continue
        key = c_store.lower()
        if key in existing_stores:
            # Duplicate retailer: keep lower price
            curr = existing_stores[key]
            if (o.current_price or 0) < (curr.current_price or 0):
                existing_stores[key] = o
        else:
            existing_stores[key] = o

    merged_offers = list(existing_stores.values())
    merged_offers.sort(key=lambda x: (x.current_price is None, x.current_price or 0.0))

    primary_prod.offers = merged_offers

    # Retain best image URL
    if not primary_prod.image_url and secondary_prod.image_url:
        primary_prod.image_url = secondary_prod.image_url

    # Merge specifications
    if secondary_prod.specs_json:
        if primary_prod.specs_json is None:
            primary_prod.specs_json = {}
        primary_prod.specs_json.update(secondary_prod.specs_json)

    primary_prod.source_provider = "dual"
    return primary_prod


class ProductOrchestrator:
    """
    Central Product Search Orchestrator.
    Coordinates concurrent search between SerpApi and DataBlue, normalizes responses,
    strictly enforces store allocation, removes duplicates while isolating variants,
    caches listings in PostgreSQL, and sorts results by lowest price.
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.serpapi_service = SerpApiService(self.settings)
        self.datablue_service = DataBlueService(self.settings)

    def search(
        self,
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
    ) -> ProductSearchResponse:
        """
        Execute concurrent dual-provider search across SerpApi and DataBlue
        with PostgreSQL caching and graceful failure resilience.
        """
        parsed = parse_shopping_query(q)
        eff_cat = category if (category and category.lower() != "all") else parsed.inferred_category
        eff_min = min_price if min_price is not None else parsed.inferred_min_price
        eff_max = max_price if max_price is not None else parsed.inferred_max_price
        eff_q = " ".join(parsed.keywords) if parsed.keywords else (q or "")

        now = datetime.now(timezone.utc)
        cache_window = getattr(self.settings, "offer_refresh_interval_minutes", 120)
        cutoff = now - timedelta(minutes=cache_window)

        # -------------------------------------------------------------------------
        # Step 1: Check PostgreSQL Cache for Recent Verified Listings
        # -------------------------------------------------------------------------
        cache_query = (q or "").strip()
        if cache_query:
            significant_kws = [kw for kw in parsed.keywords if len(kw) >= 3]
            if significant_kws:
                match_condition = or_(
                    Product.title.ilike(f"%{cache_query}%"),
                    and_(*[Product.title.ilike(f"%{kw}%") for kw in significant_kws]),
                )
            else:
                match_condition = Product.title.ilike(f"%{cache_query}%")

            cached_count = db.scalar(
                select(func.count(Product.id)).where(
                    match_condition,
                    Product.updated_at >= cutoff,
                )
            ) or 0
            # Require at least 2 fresh matching products before bypassing live providers
            # so a single stale/partial cached item cannot mask complete multi-store results.
            if cached_count >= 2:
                logger.info("Found %d fresh cached products in PostgreSQL for '%s'. Reusing cache.", cached_count, cache_query)
                cached_res = search_database_products(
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
                    override_notice=f"Displaying verified products from PostgreSQL database cache (last updated within {cache_window}m).",
                )
                if cached_res.total > 0:
                    return cached_res

        # -------------------------------------------------------------------------
        # Step 2: Concurrent API Search - SerpApi & DataBlue
        # -------------------------------------------------------------------------
        serpapi_products: List[NormalizedProduct] = []
        datablue_products: List[NormalizedProduct] = []
        serpapi_status = "disabled"
        datablue_status = "disabled"

        # Check which providers should be called based on requested store filter
        run_serpapi = getattr(self.settings, "serpapi_enabled", True)
        run_datablue = getattr(self.settings, "datablue_enabled", True)

        if store and store.strip().lower() != "all":
            canonical_store = normalize_approved_store(store.strip())
            if canonical_store in SERPAPI_STORE_SET:
                run_datablue = False
            elif canonical_store in DATABLUE_STORE_SET:
                run_serpapi = False

        def _call_serpapi() -> Tuple[str, List[NormalizedProduct]]:
            if not self.serpapi_service.is_configured():
                return "awaiting_api_configuration", []
            try:
                out = self.serpapi_service.search(
                    query=eff_q,
                    category=eff_cat,
                    min_price=eff_min,
                    max_price=eff_max,
                    limit=page_size,
                )
                return out.status, out.products
            except Exception as exc:
                logger.warning("SerpApi search error in orchestrator: %s", exc)
                return "error_fallback", []

        def _call_datablue() -> Tuple[str, List[NormalizedProduct]]:
            if not self.datablue_service.is_configured():
                return "awaiting_api_configuration", []
            try:
                out = self.datablue_service.search(
                    query=eff_q,
                    category=eff_cat,
                    store=store,
                    min_price=eff_min,
                    max_price=eff_max,
                    limit=page_size,
                )
                return out.status, out.products
            except Exception as exc:
                logger.warning("DataBlue search error in orchestrator: %s", exc)
                return "error_fallback", []

        # Execute concurrently where appropriate
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            future_serp = executor.submit(_call_serpapi) if run_serpapi else None
            future_db = executor.submit(_call_datablue) if run_datablue else None

            if future_serp:
                try:
                    serpapi_status, serpapi_products = future_serp.result()
                    logger.info("SerpApi completed with %d products (status: %s)", len(serpapi_products), serpapi_status)
                except Exception as exc:
                    logger.warning("SerpApi concurrent execution failed: %s", exc)
                    serpapi_status = "error_fallback"

            if future_db:
                try:
                    datablue_status, datablue_products = future_db.result()
                    logger.info("DataBlue completed with %d products (status: %s)", len(datablue_products), datablue_status)
                except Exception as exc:
                    logger.warning("DataBlue concurrent execution failed: %s", exc)
                    datablue_status = "error_fallback"

        # -------------------------------------------------------------------------
        # Step 3: Resilience Fallback & Honest Failure Reporting
        # -------------------------------------------------------------------------
        # When DataBlue returns 0 products (e.g. HTTP 402 insufficient credits, disabled, or failed)
        # AND SerpApi found 0 products from its 8 primary stores, rescue verified offers across all
        # 14 approved stores from SerpApi's google_immersive_product candidates without extra search calls.
        used_immersive_fallback = False
        if not serpapi_products and not datablue_products and run_serpapi and self.serpapi_service.is_configured():
            try:
                fallback_prods = self.serpapi_service.fetch_immersive_products(allow_all_approved=True)
                if fallback_prods:
                    serpapi_products = fallback_prods
                    used_immersive_fallback = True
                    logger.info(
                        "SerpApi immersive fallback rescued %d verified products (DataBlue status: %s).",
                        len(fallback_prods),
                        datablue_status,
                    )
            except Exception as exc:
                logger.warning("SerpApi immersive fallback failed: %s", type(exc).__name__)

        if not serpapi_products and not datablue_products:
            logger.info(
                "Neither provider returned live products (serpapi=%s, datablue=%s). Operating on PostgreSQL catalog.",
                serpapi_status,
                datablue_status,
            )
            diag_parts = []
            if datablue_status == "insufficient_credits":
                diag_parts.append("DataBlue API credits exhausted (HTTP 402)")
            elif datablue_status == "awaiting_api_configuration":
                diag_parts.append("DataBlue API key missing or invalid")
            elif datablue_status in ("rate_limited", "error_fallback"):
                diag_parts.append(f"DataBlue unavailable ({datablue_status})")
            if serpapi_status == "awaiting_api_configuration":
                diag_parts.append("SerpApi key missing or invalid")
            elif serpapi_status == "error_fallback":
                diag_parts.append("SerpApi request failed or quota reached")
            fallback_notice = (
                f"Live search unavailable ({'; '.join(diag_parts)}). Operating safely on verified PostgreSQL database catalog."
                if diag_parts
                else "Operating safely on verified PostgreSQL database catalog."
            )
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
                override_notice=fallback_notice,
            )

        # -------------------------------------------------------------------------
        # Step 4: Strict Store Allocation & Multi-Store Product Matching
        # -------------------------------------------------------------------------
        variant_catalog: Dict[str, NormalizedProduct] = {}

        # 4a. Ingest SerpApi products (primary: 8 assigned stores; fallback: all 14 approved when DataBlue unavailable)
        for prod in serpapi_products:
            if used_immersive_fallback:
                approved_offers = [
                    o for o in prod.offers
                    if is_approved_store(o.store_name, url=o.product_url)
                    and o.current_price is not None and o.current_price >= 1.0
                ]
            else:
                approved_offers = [
                    o for o in prod.offers
                    if is_serpapi_assigned_store(o.store_name, url=o.product_url)
                    and o.current_price is not None and o.current_price >= 1.0
                ]
            if not approved_offers:
                continue
            prod.offers = approved_offers
            v_key = _extract_variant_key(prod.title, prod.brand)
            if v_key in variant_catalog:
                variant_catalog[v_key] = _merge_product_offers(variant_catalog[v_key], prod)
            else:
                variant_catalog[v_key] = prod

        # 4b. Ingest DataBlue products (Assigned: Amazon, Flipkart, AJIO, BigBasket, Zepto, Blinkit)
        for prod in datablue_products:
            approved_offers = [
                o for o in prod.offers
                if is_datablue_assigned_store(o.store_name, url=o.product_url)
                and o.current_price is not None and o.current_price >= 1.0
            ]
            if not approved_offers:
                continue
            prod.offers = approved_offers
            v_key = _extract_variant_key(prod.title, prod.brand)
            if v_key in variant_catalog:
                variant_catalog[v_key] = _merge_product_offers(variant_catalog[v_key], prod)
            else:
                variant_catalog[v_key] = prod

        # -------------------------------------------------------------------------
        # Step 5: Persist Verified Snapshots into PostgreSQL Cache
        # -------------------------------------------------------------------------
        from services.product_service import upsert_external_product

        persisted_ids: List[int] = []
        for item in variant_catalog.values():
            prod_row = upsert_external_product(db, item)
            persisted_ids.append(prod_row.id)

        # -------------------------------------------------------------------------
        # Step 6: Filter by User Criteria & Verify Stores
        # -------------------------------------------------------------------------
        target_store = (
            normalize_approved_store(store.strip())
            if store and store.strip().lower() != "all"
            else None
        )

        summaries: List[ProductDetailResponse] = []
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

        # Fall back to database catalog if live providers yielded 0 matching products
        if not summaries:
            logger.info("External providers yielded 0 products after filtering. Falling back to database catalog.")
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
                override_notice="Operating safely on verified PostgreSQL database catalog.",
            )

        # -------------------------------------------------------------------------
        # Step 7: Lowest Price & Criteria Sorting (Lowest Verified Price First)
        # -------------------------------------------------------------------------
        if sort_by == "price_asc" or sort_by == "relevance":
            summaries.sort(key=lambda i: (i.lowest_price is None, i.lowest_price or 0.0))
        elif sort_by == "price_desc":
            summaries.sort(key=lambda i: (i.lowest_price is None, -(i.lowest_price or 0.0)))
        elif sort_by == "discount_desc":
            summaries.sort(key=lambda i: -(i.discount_percent or 0.0))
        elif sort_by == "rating_desc":
            summaries.sort(key=lambda i: -(i.rating or 0.0))

        # Providers used indicator
        contributed_providers = []
        if serpapi_products:
            contributed_providers.append("SerpApi (Google Shopping)")
        if datablue_products:
            contributed_providers.append("DataBlue API")
        if not contributed_providers:
            contributed_providers.append("PostgreSQL Cache")

        total_count = len(summaries)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paged_summaries = summaries[start_idx:end_idx]

        provider_label = " + ".join(contributed_providers)
        notice_text = f"Retrieved {total_count} verified products via {provider_label}."
        if datablue_status == "insufficient_credits":
            notice_text += " (Note: DataBlue credits exhausted — HTTP 402.)"

        return ProductSearchResponse(
            items=paged_summaries,
            total=total_count,
            page=page,
            page_size=page_size,
            provider_used="dual" if len(contributed_providers) > 1 else (contributed_providers[0].lower().split()[0]),
            provider_status="connected",
            notice=notice_text,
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
