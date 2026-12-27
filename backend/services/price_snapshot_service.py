"""Price snapshot recording, duplicate suppression, and provider-safe refresh service."""

from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from config.settings import Settings, get_settings
from models.product import PriceHistory, Product, ProductPrice
from schemas.intelligence import PriceSnapshotResponse
from services.product_service import get_external_provider, upsert_external_product
from services.providers.base import BaseProductProvider, NormalizedProduct


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def record_price_history_if_needed(
    db: Session,
    product_id: int,
    store_id: int,
    current_price: float,
    original_price: Optional[float],
    currency: str,
    source_provider: str,
    is_reference_seed: bool = False,
    min_interval_minutes: Optional[int] = None,
    force: bool = False,
    now: Optional[datetime] = None,
) -> bool:
    """Insert a PriceHistory row unless an identical price snapshot was recorded recently."""
    if current_price < 0:
        return False

    cfg = get_settings()
    interval = (
        min_interval_minutes
        if min_interval_minutes is not None
        else cfg.price_snapshot_min_interval_minutes
    )
    ts_now = _ensure_utc(now) or datetime.now(timezone.utc)

    latest = db.scalar(
        select(PriceHistory)
        .where(
            PriceHistory.product_id == product_id,
            PriceHistory.store_id == store_id,
        )
        .order_by(desc(PriceHistory.recorded_at), desc(PriceHistory.id))
        .limit(1)
    )

    if latest and not force:
        latest_ts = _ensure_utc(latest.recorded_at)
        same_price = abs(latest.price - current_price) < 0.01
        same_orig = (
            (latest.original_price is None and original_price is None)
            or (
                latest.original_price is not None
                and original_price is not None
                and abs(latest.original_price - original_price) < 0.01
            )
        )
        within_window = latest_ts is not None and (ts_now - latest_ts) < timedelta(minutes=interval)
        if same_price and same_orig and within_window:
            return False

    db.add(
        PriceHistory(
            product_id=product_id,
            store_id=store_id,
            price=current_price,
            original_price=original_price,
            currency=currency,
            source_provider=source_provider,
            is_reference_seed=is_reference_seed,
            recorded_at=ts_now,
        )
    )
    db.flush()
    return True


def _upsert_and_count_snapshots(
    db: Session,
    item: NormalizedProduct,
    interval: int,
    force: bool,
) -> tuple[int, int]:
    """Persist normalized offers and return exact (created, skipped_duplicates) counts."""
    valid_offers = sum(1 for o in item.offers if o.current_price is not None and o.current_price >= 0)
    before = int(
        db.scalar(
            select(func.count(PriceHistory.id)).where(
                PriceHistory.source_provider == item.source_provider
            )
        )
        or 0
    )
    upsert_external_product(db, item, record_history=True, min_interval_minutes=interval, force=force)
    after = int(
        db.scalar(
            select(func.count(PriceHistory.id)).where(
                PriceHistory.source_provider == item.source_provider
            )
        )
        or 0
    )
    created = max(0, after - before)
    skipped = max(0, valid_offers - created)
    return created, skipped


def capture_price_snapshots(
    db: Session,
    product_id: Optional[int] = None,
    query: Optional[str] = None,
    force: bool = False,
    settings: Optional[Settings] = None,
    provider_override: Optional[BaseProductProvider] = None,
) -> PriceSnapshotResponse:
    """Capture deduplicated price snapshots from configured external provider or DB offers."""
    cfg = settings or get_settings()
    provider = provider_override or get_external_provider(cfg)
    interval = cfg.price_snapshot_min_interval_minutes

    snapshots_created = 0
    skipped_duplicates = 0
    products_checked = 0
    errors: list[str] = []

    # 1. External provider snapshot capture (if selected & configured)
    if provider is not None and provider.is_configured():
        if product_id is not None:
            product = db.scalars(
                select(Product)
                .options(joinedload(Product.prices))
                .where(Product.id == product_id)
            ).unique().first()
            if not product:
                return PriceSnapshotResponse(
                    status="not_found",
                    provider_used=provider.name,
                    products_checked=0,
                    snapshots_created=0,
                    skipped_duplicates=0,
                    errors=[f"Product {product_id} not found."],
                    scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
                )

            products_checked = 1
            if product.external_id and not product.is_reference_seed:
                live_offers = provider.fetch_product_offers(product.external_id)
                if not live_offers:
                    return PriceSnapshotResponse(
                        status="provider_empty_preserved",
                        provider_used=provider.name,
                        products_checked=1,
                        snapshots_created=0,
                        skipped_duplicates=0,
                        errors=["External provider returned no live offers; existing records preserved."],
                        notice="Failed or empty external responses never overwrite stored history.",
                        scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
                    )
                for offer in live_offers:
                    if offer.current_price is None or offer.current_price < 0:
                        continue
                    persisted = upsert_external_product(
                        db,
                        NormalizedProduct(
                            external_id=product.external_id,
                            source_provider=provider.name,
                            title=product.title,
                            brand=product.brand,
                            category=product.category,
                            offers=[offer],
                        ),
                        record_history=False,
                    )
                    # Find resolved store_id from updated ProductPrice using canonical store name
                    from models.store import Store
                    from utils.store_allowlist import normalize_approved_store
                    canonical_store = normalize_approved_store(offer.store_name, url=offer.product_url) or offer.store_name
                    store_obj = db.scalar(select(Store).where(func.lower(Store.name) == canonical_store.lower()).limit(1))
                    pp = (
                        db.scalar(
                            select(ProductPrice)
                            .where(ProductPrice.product_id == persisted.id, ProductPrice.store_id == store_obj.id)
                            .limit(1)
                        )
                        if store_obj
                        else None
                    )
                    if pp:
                        created = record_price_history_if_needed(
                            db=db,
                            product_id=persisted.id,
                            store_id=pp.store_id,
                            current_price=offer.current_price,
                            original_price=offer.original_price,
                            currency=offer.currency,
                            source_provider=provider.name,
                            is_reference_seed=False,
                            min_interval_minutes=interval,
                            force=force,
                        )
                        if created:
                            snapshots_created += 1
                        else:
                            skipped_duplicates += 1
            else:
                # Search by product title when no external_id exists yet
                ext_out = provider.search(query=product.title, limit=5)
                if ext_out.status != "connected" or not ext_out.products:
                    return PriceSnapshotResponse(
                        status="provider_error_preserved",
                        provider_used=provider.name,
                        products_checked=1,
                        snapshots_created=0,
                        skipped_duplicates=0,
                        errors=[ext_out.notice or "External provider returned no matches; existing history preserved."],
                        scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
                    )
                for item in ext_out.products:
                    created, skipped = _upsert_and_count_snapshots(db, item, interval, force)
                    snapshots_created += created
                    skipped_duplicates += skipped
            return PriceSnapshotResponse(
                status="ok",
                provider_used=provider.name,
                products_checked=products_checked,
                snapshots_created=snapshots_created,
                skipped_duplicates=skipped_duplicates,
                errors=errors,
                scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
            )

        # Query-based live discovery snapshot
        ext_out = provider.search(query=query or "smartphone", limit=10)
        if ext_out.status != "connected":
            return PriceSnapshotResponse(
                status="provider_error_preserved",
                provider_used=provider.name,
                products_checked=0,
                snapshots_created=0,
                skipped_duplicates=0,
                errors=[ext_out.notice or "External provider request failed; existing history preserved."],
                scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
            )

        for item in ext_out.products:
            products_checked += 1
            created, skipped = _upsert_and_count_snapshots(db, item, interval, force)
            snapshots_created += created
            skipped_duplicates += skipped

        return PriceSnapshotResponse(
            status="ok",
            provider_used=provider.name,
            products_checked=products_checked,
            snapshots_created=snapshots_created,
            skipped_duplicates=skipped_duplicates,
            errors=errors,
            scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
        )

    # 2. Database mode snapshot pass (records deduplicated snapshots from stored ProductPrice rows)
    stmt = select(Product).options(joinedload(Product.prices))
    if product_id is not None:
        stmt = stmt.where(Product.id == product_id)
    elif query and query.strip():
        stmt = stmt.where(Product.title.ilike(f"%{query.strip()}%"))

    products = list(db.scalars(stmt).unique().all())
    for prod in products:
        products_checked += 1
        for pp in prod.prices:
            if pp.current_price is None or pp.current_price < 0:
                continue
            created = record_price_history_if_needed(
                db=db,
                product_id=prod.id,
                store_id=pp.store_id,
                current_price=pp.current_price,
                original_price=pp.original_price,
                currency=pp.currency,
                source_provider=prod.source_provider,
                is_reference_seed=prod.is_reference_seed,
                min_interval_minutes=interval,
                force=force,
            )
            if created:
                snapshots_created += 1
            else:
                skipped_duplicates += 1

    return PriceSnapshotResponse(
        status="ok",
        provider_used="database",
        products_checked=products_checked,
        snapshots_created=snapshots_created,
        skipped_duplicates=skipped_duplicates,
        errors=errors,
        notice=(
            "Snapshots recorded from stored database retailer prices. "
            "Configure PRODUCT_PROVIDER and PRODUCT_DATA_API_KEY for live retailer polling."
        ),
        scheduler_enabled=cfg.price_snapshot_scheduler_enabled,
    )
