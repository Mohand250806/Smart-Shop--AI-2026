"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    app_name: str = "SMART SHOP"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/smart_shop"

    secret_key: str = "smart-shop-dev-secret-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )

    ai_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_chat_model: str = "gemini-3.5-flash-lite"

    # OpenAI configuration dedicated exclusively to the AI Copilot
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    product_provider: str = "dual"  # dual | serpapi | datablue | database
    serpapi_enabled: bool = True
    serpapi_api_key: str = ""

    datablue_enabled: bool = True
    datablue_api_key: str = ""
    datablue_api_base_url: str = "https://api.datablue.dev/v1"
    datablue_default_pincode: str = "560001"
    datablue_default_lat: float = 12.9716
    datablue_default_lon: float = 77.5946
    datablue_request_timeout: float = 15.0

    # Deprecated / Legacy fallback provider settings preserved for safety
    quickcommerce_enabled: bool = False
    quickcommerce_api_key: str = ""
    quickcommerce_api_base_url: str = "https://api.quickcommerceapi.com"
    quickcommerce_default_lat: float = 12.9716
    quickcommerce_default_lon: float = 77.5946
    quickcommerce_default_pincode: str = "560001"
    quickcommerce_max_requests_per_day: int = 5
    quickcommerce_platforms: str = "BlinkIt,Zepto,BigBasket,JioMart,Amazon,Flipkart,Myntra,Ajio,Meesho,Nykaa"

    product_data_api_key: str = ""
    product_api_host: str = "real-time-product-search.p.rapidapi.com"
    default_country: str = "in"
    default_currency: str = "INR"

    youtube_api_key: str = ""
    youtube_cache_hours: int = 24
    review_analysis_version: str = "v1"

    # Rate Limiting & Price Snapshots
    rate_limit_requests_per_minute: int = 60
    price_snapshot_min_interval_minutes: int = 60
    price_snapshot_scheduler_enabled: bool = False
    background_job_interval_minutes: int = 60
    offer_refresh_interval_minutes: int = 120

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def integration_status(self) -> dict:
        """Return non-secret boolean status of configured external providers."""
        return {
            "ai_provider": self.ai_provider,
            "groq_configured": bool(self.groq_api_key.strip()),
            "groq_model": self.groq_model,
            "gemini_configured": bool(self.gemini_api_key.strip()),
            "gemini_model": self.gemini_model,
            "gemini_chat_model": (self.gemini_chat_model or self.gemini_model).strip(),
            "openai_configured": bool(self.openai_api_key.strip()),
            "openai_model": self.openai_model,
            "product_provider": self.product_provider,
            "serpapi_enabled": self.serpapi_enabled,
            "serpapi_configured": bool(self.serpapi_api_key.strip() or self.product_data_api_key.strip()),
            "datablue_enabled": self.datablue_enabled,
            "datablue_configured": bool(self.datablue_api_key.strip()),
            "quickcommerce_enabled": self.quickcommerce_enabled,
            "quickcommerce_configured": bool(self.quickcommerce_api_key.strip()),
            "quickcommerce_max_requests_per_day": self.quickcommerce_max_requests_per_day,
            "product_api_configured": bool(
                self.serpapi_api_key.strip()
                or self.datablue_api_key.strip()
                or self.product_data_api_key.strip()
                or self.quickcommerce_api_key.strip()
            ),
            "youtube_configured": bool(self.youtube_api_key.strip()),
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
