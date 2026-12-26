"""Modular product data provider package."""

from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from services.providers.quickcommerce_provider import QuickCommerceProductProvider
from services.providers.serpapi_provider import SerpApiProductProvider
from services.providers.rapidapi_provider import RapidApiProductProvider
from services.serpapi_service import SerpApiService
from services.datablue_service import DataBlueService

# Alias for provider consistency
DataBlueProductProvider = DataBlueService

__all__ = [
    "BaseProductProvider",
    "NormalizedOffer",
    "NormalizedProduct",
    "ProviderSearchOutput",
    "QuickCommerceProductProvider",
    "SerpApiProductProvider",
    "RapidApiProductProvider",
    "SerpApiService",
    "DataBlueService",
    "DataBlueProductProvider",
]
