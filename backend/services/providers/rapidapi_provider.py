"""RapidAPI Real-Time Product Search adapter."""

import hashlib
import logging
import re
from typing import Any, Optional
import httpx

from config.settings import Settings
from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)

logger = logging.getLogger("smart_shop.providers.rapidapi")


def _extract_num(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        v = float(val)
        return v if v > 0 else None
    s = str(val).strip()
    if not s:
        return None
    s = re.sub(r"(?i)\b(rs|inr|usd|eur|gbp)\.?\s*", "", s)
    s = re.sub(r"[₹$€£]", "", s)
    s = s.replace(",", "").replace("/-", "").strip()
    match = re.search(r"\d+(?:\.\d+)?", s)
    if match:
        try:
            v = float(match.group(0))
            return v if v > 0 else None
        except ValueError:
            return None
    return None


class RapidApiProductProvider(BaseProductProvider):
    """Adapter for RapidAPI Real-Time Product Search API."""

    name = "rapidapi"

    def __init__(self, settings: Settings, http_client: Optional[httpx.Client] = None) -> None:
        self.settings = settings
        self._client = http_client

    def is_configured(self) -> bool:
        return bool(self.settings.product_data_api_key.strip() and self.settings.product_api_host.strip())

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 20,
    ) -> ProviderSearchOutput:
        if not self.is_configured():
            return ProviderSearchOutput(
                provider_name=self.name,
                status="awaiting_api_configuration",
                products=[],
                notice="PRODUCT_DATA_API_KEY is not configured for RapidAPI.",
            )

        url = f"https://{self.settings.product_api_host.strip()}/search"
        headers = {
            "x-rapidapi-key": self.settings.product_data_api_key.strip(),
            "x-rapidapi-host": self.settings.product_api_host.strip(),
        }
        effective_q = f"{query} {category}".strip() if category and category.lower() != "all" else query
        params = {
            "q": effective_q or category or "smartphone",
            "country": self.settings.default_country,
            "language": "en",
            "limit": min(max(limit, 1), 30),
        }
        if min_price is not None:
            params["min_price"] = int(min_price)
        if max_price is not None:
            params["max_price"] = int(max_price)

        try:
            if self._client is not None:
                resp = self._client.get(url, headers=headers, params=params, timeout=12.0)
                resp.raise_for_status()
                payload = resp.json()
            else:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.get(url, headers=headers, params=params)
                    resp.raise_for_status()
                    payload = resp.json()
        except httpx.HTTPError as exc:
            logger.warning("RapidAPI product search failed: %s", type(exc).__name__)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"External RapidAPI request failed ({type(exc).__name__}).",
            )

        data_block = payload.get("data")
        raw_items = data_block.get("products", []) if isinstance(data_block, dict) else (data_block or [])
        normalized: list[NormalizedProduct] = []

        for item in raw_items[:limit]:
            title = (item.get("product_title") or "").strip()
            if not title:
                continue

            offer_raw = item.get("offer") or {}
            price = _extract_num(offer_raw.get("price") or item.get("typical_price_range", [None])[0])
            if price is None:
                continue

            orig = _extract_num(offer_raw.get("original_price"))
            discount = round(((orig - price) / orig) * 100, 1) if orig and orig > price else None
            store_name = (offer_raw.get("store_name") or "Online Retailer").strip()
            offer = NormalizedOffer(
                store_name=store_name,
                current_price=price,
                original_price=orig,
                discount_percent=discount,
                currency=self.settings.default_currency,
                delivery_info=offer_raw.get("shipping"),
                availability="In Stock",
                product_url=offer_raw.get("offer_page_url") or item.get("product_page_url") or "https://google.com",
                rating=_extract_num(item.get("product_rating")),
            )

            photos = item.get("product_photos") or []
            normalized.append(
                NormalizedProduct(
                    external_id=str(item.get("product_id") or hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]),
                    source_provider=self.name,
                    title=title,
                    brand=(title.split()[0] if title.split() else "Generic"),
                    category=category if category and category.lower() != "all" else "Other products",
                    description=item.get("product_description"),
                    image_url=photos[0] if photos else None,
                    specs_json=item.get("product_attributes") or {},
                    rating=_extract_num(item.get("product_rating")),
                    review_count=int(item.get("product_num_reviews") or 0),
                    offers=[offer],
                )
            )

        return ProviderSearchOutput(
            provider_name=self.name,
            status="connected",
            products=normalized,
        )
