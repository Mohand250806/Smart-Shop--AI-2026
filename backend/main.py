"""SMART SHOP FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from config.settings import get_settings
from routes.ai import router as ai_router
from routes.auth import router as auth_router
from routes.chat import public_chat_router, router as chat_router
from routes.copilot import router as copilot_router
from routes.health import router as health_router
from routes.intelligence import router as intelligence_router
from routes.products import router as products_router
from routes.reviews import router as reviews_router
from routes.workspace import router as workspace_router
from services.scheduler_service import scheduler_manager
from utils.logging import setup_logging

settings = get_settings()
logger = setup_logging(debug=settings.debug)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle hooks."""
    logger.info("Starting %s API (%s)", settings.app_name, settings.app_env)
    scheduler_manager.start(settings)
    yield
    scheduler_manager.stop()
    logger.info("Shutting down %s API", settings.app_name)


app = FastAPI(
    title="SMART SHOP API",
    description="AI-Powered Universal Shopping Search and Comparison Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Return a safe error message if PostgreSQL is unreachable or raises a DB error."""
    logging.getLogger("smart_shop.db").error("Database error on %s: %s", request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Database service is currently unavailable or awaiting PostgreSQL configuration. "
                "Check DATABASE_URL in backend/.env."
            )
        },
    )


app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(products_router, prefix=settings.api_v1_prefix)
app.include_router(ai_router, prefix=settings.api_v1_prefix)
app.include_router(chat_router, prefix=settings.api_v1_prefix)
app.include_router(public_chat_router, prefix="/api")
app.include_router(public_chat_router, prefix=settings.api_v1_prefix)
app.include_router(copilot_router, prefix=settings.api_v1_prefix)
app.include_router(copilot_router, prefix="/api")
app.include_router(intelligence_router, prefix=settings.api_v1_prefix)
app.include_router(reviews_router, prefix=settings.api_v1_prefix)
app.include_router(workspace_router, prefix=settings.api_v1_prefix)


@app.get("/")
def root():
    """Root API summary."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
    }
