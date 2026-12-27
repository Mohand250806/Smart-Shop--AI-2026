"""Modular product data provider package."""

from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from services.providers.serpapi_provider import SerpApiProductProvider
from services.providers.rapidapi_provider import RapidApiProductProvider


def __getattr__(name: str):
    """Lazily expose SerpApiService and DataBlueService to prevent circular imports."""
    if name == "SerpApiService":
        from services.serpapi_service import SerpApiService
        return SerpApiService
    if name in ("DataBlueService", "DataBlueProductProvider"):
        from services.datablue_service import DataBlueService
        return DataBlueService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "BaseProductProvider",
    "NormalizedOffer",
    "NormalizedProduct",
    "ProviderSearchOutput",
    "SerpApiProductProvider",
    "RapidApiProductProvider",
    "SerpApiService",
    "DataBlueService",
    "DataBlueProductProvider",
]
