"""Database engine, PostgreSQL 18 compatible session management, and transaction helpers."""

from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from config.settings import get_settings

settings = get_settings()


def build_engine(database_url: str | None = None):
    """Create a SQLAlchemy engine configured cleanly for PostgreSQL or SQLite test URLs."""
    url = database_url or settings.database_url
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10
    return create_engine(url, **kwargs)


engine = build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency yielding a transactional DB session with rollback on failure."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def session_scope():
    """Context manager for scripts/background services requiring explicit transaction boundaries."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db(target_engine=None) -> None:
    """Create all schema tables for development/testing when migrations are not invoked."""
    import models  # noqa: F401 - ensures all ORM tables register on Base.metadata

    Base.metadata.create_all(bind=target_engine or engine)


def check_database_connection() -> dict:
    """Safely check PostgreSQL connectivity without exposing credentials."""
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version();")).scalar_one()
        return {"connected": True, "engine": str(version).split(",")[0]}
    except Exception as exc:
        return {"connected": False, "error": type(exc).__name__}
