"""Abstract base contract and normalized DTOs for product data providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class NormalizedOffer:
    store_name: str
    current_price: float
    product_url: str
    currency: str = "INR"
    original_price: Optional[float] = None
    discount_percent: Optional[float] = None
    delivery_info: Optional[str] = None
    availability: str = "In Stock"
    rating: Optional[float] = None
    store_domain: Optional[str] = None


@dataclass
class NormalizedProduct:
    external_id: str
    source_provider: str
    title: str
    brand: str
    category: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    specs_json: Dict[str, Any] = field(default_factory=dict)
    rating: Optional[float] = None
    review_count: int = 0
    offers: List[NormalizedOffer] = field(default_factory=list)


@dataclass
class ProviderSearchOutput:
    provider_name: str
    status: str  # connected | awaiting_api_configuration | error_fallback
    products: List[NormalizedProduct] = field(default_factory=list)
    notice: Optional[str] = None


class BaseProductProvider(ABC):
    """Interface implemented by every external product search provider."""

    name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required environment credentials are present."""

    @abstractmethod
    def search(
        self,
        query: str,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 20,
    ) -> ProviderSearchOutput:
        """Execute search against the external provider and return normalized items."""

    def fetch_product_offers(self, external_id: str) -> List[NormalizedOffer]:
        """Optionally fetch expanded multi-store seller offers for a product."""
        return []
