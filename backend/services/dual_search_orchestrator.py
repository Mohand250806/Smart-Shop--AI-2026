"""Dual Product Search Orchestrator adapter.

Exposes DualProductSearchOrchestrator which delegates to the central ProductOrchestrator
(SerpApi Google Shopping + DataBlue Product Data API).
Maintains full backward compatibility with existing tests and imports.
"""

from config.settings import Settings, get_settings
from services.product_orchestrator import (
    ProductOrchestrator,
    _extract_variant_key,
    _merge_product_offers,
)
from services.providers.base import (
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from services.serpapi_service import SerpApiService
from services.datablue_service import DataBlueService
from utils.store_allowlist import (
    APPROVED_STORES,
    is_approved_store,
    normalize_approved_store,
)


class DualProductSearchOrchestrator(ProductOrchestrator):
    """Dual search orchestrator for SerpApi and DataBlue."""
    pass


__all__ = [
    "DualProductSearchOrchestrator",
    "ProductOrchestrator",
    "_extract_variant_key",
    "_merge_product_offers",
]
