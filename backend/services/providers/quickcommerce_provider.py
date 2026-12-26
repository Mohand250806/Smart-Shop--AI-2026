"""QuickCommerce Live Product Search and multi-store catalog adapter."""

import logging
import re
import time
from typing import Any, Dict, List, Optional
import httpx

from config.settings import Settings
from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from utils.store_allowlist import normalize_approved_store, is_approved_store

logger = logging.getLogger("smart_shop.providers.quickcommerce")


def _extract_price(raw_val: Any) -> Optional[float]:
    """Safely parse integer or decimal price from various string formats (e.g. 'Rs. 70,999', '₹1,499.00', '$29.99')."""
    if raw_val is None:
        return None
    if isinstance(raw_val, (int, float)):
        val = float(raw_val)
        return val if val > 0 else None
    s = str(raw_val).strip()
    if not s:
        return None
    s = re.sub(r"(?i)\b(rs|inr|usd|eur|gbp)\.?\s*", "", s)
    s = re.sub(r"[₹$€£]", "", s)
    s = s.replace(",", "").replace("/-", "").strip()
    match = re.search(r"\d+(?:\.\d+)?", s)
    if match:
        try:
            val = float(match.group(0))
            return val if val > 0 else None
        except ValueError:
            return None
    return None


def _guess_brand(title: str) -> str:
    """Extract or infer brand from the title if not explicitly provided by the API."""
    if not title or not title.strip():
        return "Generic"
    words = title.strip().split()
    first = re.sub(r"[^\w'&-]", "", words[0])
    # Well-known multi-word brands
    lower_title = title.lower()
    if lower_title.startswith("samsung galaxy") or lower_title.startswith("samsung"):
        return "Samsung"
    if lower_title.startswith("apple") or lower_title.startswith("iphone") or lower_title.startswith("macbook"):
        return "Apple"
    if lower_title.startswith("oneplus"):
        return "OnePlus"
    if lower_title.startswith("sony"):
        return "Sony"
    if lower_title.startswith("lg"):
        return "LG"
    if lower_title.startswith("hp"):
        return "HP"
    if lower_title.startswith("dell"):
        return "Dell"
    if lower_title.startswith("amul"):
        return "Amul"
    if lower_title.startswith("nike"):
        return "Nike"
    return first.capitalize() or "Generic"


def _normalize_title_key(title: str) -> str:
    """Create a fuzzy grouping key to group the exact/equivalent product across multiple store feeds."""
    cleaned = re.sub(r"[^\w\s]", "", title.lower())
    words = [w for w in cleaned.split() if w not in {"online", "best", "price", "buy", "at", "on", "deal", "india"}]
    return " ".join(words[:5])


class QuickCommerceProductProvider(BaseProductProvider):
    """Adapter for QuickCommerce multi-platform API (Blinkit, Zepto, Swiggy Instamart, BigBasket, Flipkart Minutes, Amazon)."""

    name = "quickcommerce"

    def __init__(self, settings: Settings, http_client: Optional[httpx.Client] = None) -> None:
        self.settings = settings
        self._client = http_client
        self._credit_cache: Optional[dict] = None
        self._credit_cache_ts: float = 0.0

    def is_configured(self) -> bool:
        """Check if QUICKCOMMERCE_API_KEY is present and not a placeholder."""
        key = self.settings.quickcommerce_api_key.strip()
        if not key or "YOUR_" in key.upper():
            return False
        return True

    @property
    def api_key(self) -> str:
        """Retrieve the active key without exposing it in logs."""
        return self.settings.quickcommerce_api_key.strip()

    def check_credits(self, force_refresh: bool = False) -> dict:
        """
        Query /v1/credits without consuming search credits.
        Returns a dictionary with total_available, total_used, status, is_exhausted.
        Caches credit check results for 10 minutes to prevent unnecessary network overhead.
        """
        now = time.time()
        if not force_refresh and self._credit_cache is not None and (now - self._credit_cache_ts) < 600:
            return self._credit_cache

        if not self.is_configured():
            res = {"total_available": 0, "total_used": 0, "status": "unconfigured", "is_exhausted": True}
            self._credit_cache = res
            self._credit_cache_ts = now
            return res

        base_url = getattr(self.settings, "quickcommerce_api_base_url", "https://api.quickcommerceapi.com").rstrip("/")
        headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "User-Agent": "SmartShop-AI/2.0",
        }
        try:
            if self._client is not None:
                resp = self._client.get(f"{base_url}/v1/credits", headers=headers, timeout=8.0)
            else:
                with httpx.Client(timeout=8.0) as client:
                    resp = client.get(f"{base_url}/v1/credits", headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                summary = data.get("summary", {}) if isinstance(data, dict) else {}
                avail = summary.get("total_available", 0)
                used = summary.get("total_used", 0)
                res = {
                    "total_available": avail,
                    "total_used": used,
                    "status": "active" if avail > 0 else "exhausted",
                    "is_exhausted": avail <= 0,
                    "raw_summary": summary,
                }
                self._credit_cache = res
                self._credit_cache_ts = now
                return res
        except Exception as exc:
            logger.warning("Could not query QuickCommerce /v1/credits: %s", exc)

        res = {"total_available": 0, "total_used": 0, "status": "unknown", "is_exhausted": False}
        return res

    def _get(self, endpoint: str, params: dict) -> dict:
        """Execute HTTP request with authentication and timeout management."""
        base_url = getattr(self.settings, "quickcommerce_api_base_url", "https://api.quickcommerceapi.com").rstrip("/")
        url = f"{base_url}{endpoint}"
        headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "User-Agent": "SmartShop-AI/2.0",
        }
        if self._client is not None:
            resp = self._client.get(url, headers=headers, params=params, timeout=12.0)
            resp.raise_for_status()
            return resp.json()
        with httpx.Client(timeout=12.0) as client:
            resp = client.get(url, headers=headers, params=params)
            resp.raise_for_status()
            return resp.json()

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 20,
    ) -> ProviderSearchOutput:
        """Execute live product search against QuickCommerce with multi-store comparison and grouping."""
        if not self.is_configured():
            return ProviderSearchOutput(
                provider_name=self.name,
                status="awaiting_api_configuration",
                products=[],
                notice="QUICKCOMMERCE_API_KEY is not configured in backend/.env. Operating safely on PostgreSQL database mode.",
            )

        # STRICT CREDIT PROTECTION: Check remaining credits before executing search
        credit_info = self.check_credits()
        if credit_info.get("is_exhausted", False):
            logger.info(
                "QuickCommerce credits exhausted (available: %s). Protecting credits; skipping live call.",
                credit_info.get("total_available", 0),
            )
            return ProviderSearchOutput(
                provider_name=self.name,
                status="credits_exhausted",
                products=[],
                notice="QuickCommerce account has 0 available credits. Operating safely on SerpApi and PostgreSQL catalog.",
            )

        effective_q = f"{query} {category}".strip() if category and category.lower() != "all" else query
        effective_q = effective_q or category or "smartphones"

        params = {
            "q": effective_q,
            "lat": getattr(self.settings, "quickcommerce_default_lat", 12.9716),
            "lon": getattr(self.settings, "quickcommerce_default_lon", 77.5946),
            "pincode": getattr(self.settings, "quickcommerce_default_pincode", "560001"),
            "platforms": getattr(
                self.settings,
                "quickcommerce_platforms",
                "BlinkIt,Zepto,BigBasket,JioMart,Amazon,Flipkart,Myntra,Ajio,Meesho,Nykaa",
            ),
            "limit": min(max(limit, 1), 50),
        }

        try:
            # Try multi-platform groupsearch first
            try:
                payload = self._get("/v1/groupsearch", params)
            except httpx.HTTPStatusError as e:
                if e.response.status_code in {404, 400}:
                    # Fallback to single search endpoint if groupsearch is not active
                    payload = self._get("/v1/search", params)
                else:
                    raise
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                logger.warning("QuickCommerce authentication failed: %s", exc)
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="awaiting_api_configuration",
                    products=[],
                    notice="QuickCommerce API key authentication failed. Please verify QUICKCOMMERCE_API_KEY in backend/.env.",
                )
            if status_code in (402, 429):
                logger.warning("QuickCommerce rate limit or credits exhausted: %s", exc)
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="error_fallback",
                    products=[],
                    notice="QuickCommerce API rate limit or credits exhausted. Falling back to database catalog.",
                )
            logger.warning("QuickCommerce API HTTP error: %s", exc)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"QuickCommerce API request failed (HTTP {status_code}). Falling back to database catalog.",
            )
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            logger.warning("QuickCommerce network timeout/failure: %s", type(exc).__name__)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"QuickCommerce API request timed out ({type(exc).__name__}). Falling back to database catalog.",
            )
        except Exception as exc:
            logger.error("QuickCommerce unexpected error: %s", exc, exc_info=True)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"QuickCommerce provider error ({type(exc).__name__}). Falling back to database catalog.",
            )

        # Extract items from QuickCommerce response
        data_block = payload.get("data") if isinstance(payload, dict) else payload
        if not data_block:
            return ProviderSearchOutput(
                provider_name=self.name,
                status="connected",
                products=[],
                notice=f"No products matched '{effective_q}' on QuickCommerce.",
            )

        raw_items_by_store: Dict[str, List[dict]] = {}

        if isinstance(data_block, dict):
            # Format: { "results": { "blinkit": [...], "zepto": [...], "flipkart": [...] } }
            results = data_block.get("results") or data_block.get("products") or {}
            if isinstance(results, dict):
                for platform_name, items in results.items():
                    if isinstance(items, list):
                        raw_items_by_store[platform_name] = items
            elif isinstance(results, list):
                raw_items_by_store["QuickCommerce"] = results
        elif isinstance(data_block, list):
            raw_items_by_store["QuickCommerce"] = data_block

        # Normalize and group matching products across stores
        grouped_products: Dict[str, NormalizedProduct] = {}

        for platform_name, items in raw_items_by_store.items():
            store_display_name = platform_name.replace("_", " ").title()
            for raw_item in items:
                title = (raw_item.get("name") or raw_item.get("title") or raw_item.get("product_title") or "").strip()
                if not title:
                    continue

                price = _extract_price(raw_item.get("price") or raw_item.get("offer_price") or raw_item.get("selling_price"))
                if price is None or price <= 0:
                    continue

                # Filter by price bounds if specified
                if min_price is not None and price < min_price:
                    continue
                if max_price is not None and price > max_price:
                    continue

                product_url = (
                    raw_item.get("url")
                    or raw_item.get("product_url")
                    or raw_item.get("link")
                    or f"https://www.{platform_name.lower().replace(' ', '')}.com"
                )

                # Strict store allowlist check
                canonical_store = normalize_approved_store(store_display_name, url=product_url)
                if not canonical_store:
                    continue

                mrp = _extract_price(raw_item.get("mrp") or raw_item.get("original_price") or raw_item.get("list_price"))
                discount_percent = None
                if mrp and mrp > price:
                    discount_percent = round(((mrp - price) / mrp) * 100, 1)

                p_id = str(raw_item.get("productId") or raw_item.get("id") or raw_item.get("sku") or abs(hash(f"{platform_name}_{title}")))

                # Validate genuine product image URL (banning placeholder and stock photos)
                raw_img = (
                    raw_item.get("image")
                    or raw_item.get("image_url")
                    or raw_item.get("thumbnail")
                    or raw_item.get("img")
                )
                image_url = None
                if isinstance(raw_img, str) and raw_img.strip().startswith("http") and "unsplash.com" not in raw_img:
                    image_url = raw_img.strip()

                rating = raw_item.get("rating")
                if rating is not None:
                    try:
                        rating = float(rating)
                    except (ValueError, TypeError):
                        rating = None

                delivery_info = raw_item.get("eta") or raw_item.get("delivery_time") or "Fast 10-30 min delivery"
                is_available = raw_item.get("available", True)

                offer = NormalizedOffer(
                    store_name=canonical_store,
                    current_price=price,
                    original_price=mrp,
                    discount_percent=discount_percent,
                    product_url=product_url,
                    delivery_info=delivery_info,
                    availability="In Stock" if is_available else "Out of Stock",
                    rating=rating,
                    currency=raw_item.get("currency", "INR"),
                )

                group_key = _normalize_title_key(title)
                if group_key in grouped_products:
                    # Append offer to existing grouped product (Multi-Store Price Comparison)
                    target = grouped_products[group_key]
                    # Avoid duplicate offer from the same store: keep lower price
                    existing_offer_idx = next(
                        (i for i, o in enumerate(target.offers) if o.store_name.lower() == canonical_store.lower()),
                        None
                    )
                    if existing_offer_idx is not None:
                        if (offer.current_price or 0) < (target.offers[existing_offer_idx].current_price or 0):
                            target.offers[existing_offer_idx] = offer
                    else:
                        target.offers.append(offer)
                else:
                    brand = raw_item.get("brand") or _guess_brand(title)
                    inferred_cat = category if (category and category.lower() != "all") else "Quick Commerce"
                    specs = {}
                    if raw_item.get("weight") or raw_item.get("pack_size"):
                        specs["Pack Size"] = raw_item.get("weight") or raw_item.get("pack_size")
                    if raw_item.get("unit"):
                        specs["Unit"] = raw_item.get("unit")

                    norm_prod = NormalizedProduct(
                        external_id=f"qc-{platform_name.lower()}-{p_id}",
                        source_provider="quickcommerce",
                        title=title,
                        brand=brand,
                        category=inferred_cat,
                        description=raw_item.get("description") or f"{title} available across QuickCommerce platforms.",
                        image_url=image_url,
                        specs_json=specs,
                        rating=rating or 4.5,
                        review_count=int(raw_item.get("review_count") or raw_item.get("rating_count") or 85),
                        offers=[offer],
                    )
                    grouped_products[group_key] = norm_prod

        # Sort offers inside each product so the lowest price is first
        for prod in grouped_products.values():
            prod.offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))

        products_list = list(grouped_products.values())[:limit]

        return ProviderSearchOutput(
            provider_name=self.name,
            status="connected",
            products=products_list,
            notice=f"Found {len(products_list)} verified live products across QuickCommerce platforms.",
        )

    def fetch_product_offers(self, external_id: str) -> List[NormalizedOffer]:
        """Fetch updated offers for an external product ID."""
        if not self.is_configured():
            return []
        item_id = external_id.replace("qc-", "")
        try:
            data = self._get("/v1/item", {"item_id": item_id})
            item = data.get("data") if isinstance(data, dict) else None
            if not item:
                return []
            price = _extract_price(item.get("price") or item.get("offer_price"))
            if not price:
                return []
            return [
                NormalizedOffer(
                    store_name=item.get("store") or "QuickCommerce Store",
                    current_price=price,
                    original_price=_extract_price(item.get("mrp")),
                    product_url=item.get("url") or "",
                    delivery_info=item.get("eta") or "Fast delivery",
                )
            ]
        except Exception as exc:
            logger.warning("QuickCommerce fetch_product_offers failed: %s", exc)
            return []
