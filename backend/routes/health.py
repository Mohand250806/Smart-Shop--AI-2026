"""System health and integration status endpoints."""

from fastapi import APIRouter

from config.settings import get_settings
from database.session import check_database_connection

router = APIRouter(prefix="/health", tags=["System Health"])


@router.get("")
def health_check():
    """Return API status, PostgreSQL connection health, and provider status (no secrets)."""
    settings = get_settings()
    db_status = check_database_connection()
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database": db_status,
        "integrations": settings.integration_status(),
    }
