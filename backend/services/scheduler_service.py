"""Opt-in, lock-guarded background job runner for price snapshots, alert evaluation & offer refresh."""

from datetime import datetime, timezone
import logging
import threading
import time
from typing import Callable, Optional
from sqlalchemy.orm import Session

from config.settings import Settings, get_settings
from database.session import SessionLocal
from schemas.workspace import SchedulerStatusResponse
from services.catalog_service import refresh_offers
from services.price_snapshot_service import capture_price_snapshots
from services.workspace_service import evaluate_price_alerts

logger = logging.getLogger("smart_shop.scheduler")


def run_scheduled_cycle(
    session_factory: Callable[[], Session] = SessionLocal,
    settings: Optional[Settings] = None,
    provider_override=None,
) -> dict:
    """Execute one lock-safe background maintenance pass with isolated DB session & retry guard."""
    cfg = settings or get_settings()
    attempts = 0
    last_exc: Optional[Exception] = None

    while attempts < 2:
        attempts += 1
        db = session_factory()
        try:
            snap_res = capture_price_snapshots(
                db=db,
                force=False,
                settings=cfg,
                provider_override=provider_override,
            )
            eval_res = evaluate_price_alerts(db=db, evaluate_all=True)
            offer_res = refresh_offers(db=db, provider_override=provider_override)
            db.commit()
            return {
                "status": "ok",
                "snapshots_created": snap_res.snapshots_created,
                "alerts_evaluated": eval_res.evaluated_count,
                "alerts_triggered": eval_res.triggered_count,
                "notifications_created": eval_res.notifications_created,
                "offers_status": offer_res.status,
                "offers_created": offer_res.offers_created,
            }
        except Exception as exc:
            db.rollback()
            last_exc = exc
            logger.warning(
                "Scheduled cycle attempt %d failed (%s); retrying=%s",
                attempts,
                type(exc).__name__,
                attempts < 2,
            )
            if attempts < 2:
                time.sleep(0.25)
        finally:
            db.close()

    return {
        "status": "error",
        "error": type(last_exc).__name__ if last_exc else "UnknownError",
    }


class BackgroundSchedulerManager:
    """Coordinates non-overlapping scheduled passes with clean startup/shutdown lifecycle."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.last_run_at: Optional[datetime] = None
        self.last_run_status: str = "idle"
        self.last_error: Optional[str] = None

    def run_once(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
        settings: Optional[Settings] = None,
        provider_override=None,
    ) -> dict:
        """Execute one cycle only if no previous cycle is still running."""
        if not self._lock.acquire(blocking=False):
            return {"status": "skipped_overlap"}
        try:
            res = run_scheduled_cycle(
                session_factory=session_factory,
                settings=settings,
                provider_override=provider_override,
            )
            self.last_run_at = datetime.now(timezone.utc)
            self.last_run_status = res.get("status", "ok")
            self.last_error = res.get("error")
            return res
        finally:
            self._lock.release()

    def _loop(self, interval_seconds: int) -> None:
        while not self._stop_event.wait(interval_seconds):
            self.run_once()

    def start(self, settings: Optional[Settings] = None) -> None:
        cfg = settings or get_settings()
        if not cfg.price_snapshot_scheduler_enabled:
            self.last_run_status = "disabled"
            logger.info("Background scheduler is disabled by configuration (PRICE_SNAPSHOT_SCHEDULER_ENABLED=false).")
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        interval_sec = max(60, int(cfg.background_job_interval_minutes) * 60)
        self._thread = threading.Thread(
            target=self._loop,
            args=(interval_sec,),
            name="smart-shop-scheduler",
            daemon=True,
        )
        self._thread.start()
        self.last_run_status = "scheduled"
        logger.info("Background scheduler started (interval=%ss).", interval_sec)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None

    def status(self, settings: Optional[Settings] = None) -> SchedulerStatusResponse:
        cfg = settings or get_settings()
        is_running = bool(cfg.price_snapshot_scheduler_enabled and self._thread and self._thread.is_alive())
        return SchedulerStatusResponse(
            enabled=cfg.price_snapshot_scheduler_enabled,
            running=is_running,
            interval_minutes=cfg.background_job_interval_minutes,
            offer_refresh_interval_minutes=cfg.offer_refresh_interval_minutes,
            last_run_at=self.last_run_at,
            last_run_status=self.last_run_status,
            last_error=self.last_error,
            notice=(
                "Background scheduler is actively polling at configured intervals."
                if is_running
                else "Background polling is disabled (PRICE_SNAPSHOT_SCHEDULER_ENABLED=false); "
                "manual snapshot capture, alert evaluation, and offer refresh remain available."
            ),
        )


scheduler_manager = BackgroundSchedulerManager()
