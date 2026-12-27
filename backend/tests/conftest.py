"""Pytest fixtures enforcing complete isolation from production Neon DB and external APIs."""

import os

# Enforce safe isolated defaults BEFORE importing database.session / config.settings / main
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["PRODUCT_PROVIDER"] = "database"
os.environ["SERPAPI_API_KEY"] = ""
os.environ["DATABLUE_API_KEY"] = ""
os.environ["PRODUCT_DATA_API_KEY"] = ""
os.environ["YOUTUBE_API_KEY"] = ""
os.environ["PRICE_SNAPSHOT_SCHEDULER_ENABLED"] = "false"
os.environ["AI_PROVIDER"] = "gemini"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from config.settings import get_settings

get_settings.cache_clear()

import database.session as db_session_mod
from database.seed_dev import seed_development_catalog
from database.session import Base, get_db
from main import app
import models  # noqa: F401
import services.gemini_copilot_service as copilot_service_mod

# After binding in-process SQLAlchemy engine to SQLite, expose an offline-only PostgreSQL URL
# for `alembic upgrade head --sql` subprocess DDL tests (never connects to Neon or any DB).
os.environ["DATABASE_URL"] = "postgresql+psycopg://offline:offline@127.0.0.1:5432/smart_shop_offline"
get_settings.cache_clear()


@pytest.fixture(autouse=True, scope="function")
def _guard_settings_cache():
    """Ensure every test starts with fresh isolated settings pointing to SQLite/database mode."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(scope="function")
def db_session():
    """Create an isolated in-memory SQLite test database with FK enforcement per test."""
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=test_engine)

    # Also redirect module-level SessionLocal/engine so services opening direct sessions stay isolated
    orig_engine = db_session_mod.engine
    orig_session_local = db_session_mod.SessionLocal
    orig_copilot_session_local = copilot_service_mod.SessionLocal
    db_session_mod.engine = test_engine
    db_session_mod.SessionLocal = TestingSessionLocal
    copilot_service_mod.SessionLocal = TestingSessionLocal

    session = TestingSessionLocal()
    try:
        seed_development_catalog(session)
        session.commit()
        yield session
    finally:
        session.close()
        db_session_mod.engine = orig_engine
        db_session_mod.SessionLocal = orig_session_local
        copilot_service_mod.SessionLocal = orig_copilot_session_local
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture(scope="function")
def client(db_session):
    """FastAPI TestClient with database dependency bound to the isolated test session."""

    def override_get_db():
        try:
            yield db_session
            db_session.commit()
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
