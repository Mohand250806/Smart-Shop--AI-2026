"""SerpApi Google Shopping product data adapter with multi-store comparison and variant grouping."""

import hashlib
import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import httpx

from config.settings import Settings
from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from utils.store_allowlist import normalize_approved_store, APPROVED_STORES

logger = logging.getLogger("smart_shop.providers.serpapi")


def _extract_price(raw_val: Any) -> Optional[float]:
    """Safely parse integer or decimal price from various string formats (e.g. 'Rs. 70,999', '₹70,999.00', '$1,199')."""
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
    lower_title = title.lower()
    if lower_title.startswith("samsung galaxy") or lower_title.startswith("samsung"):
        return "Samsung"
    if lower_title.startswith("apple") or lower_title.startswith("iphone") or lower_title.startswith("macbook") or lower_title.startswith("ipad"):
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
    if lower_title.startswith("asus"):
        return "Asus"
    if lower_title.startswith("lenovo"):
        return "Lenovo"
    if lower_title.startswith("nike"):
        return "Nike"
    if lower_title.startswith("adidas"):
        return "Adidas"
    if lower_title.startswith("puma"):
        return "Puma"
    if lower_title.startswith("xiaomi") or lower_title.startswith("redmi"):
        return "Xiaomi"
    if lower_title.startswith("google") or lower_title.startswith("pixel"):
        return "Google"

    first_word = title.strip().split()[0]
    cleaned_first = re.sub(r"[^\w'&-]", "", first_word)
    return cleaned_first.capitalize() if cleaned_first else "Generic"


def _clean_store_name(raw_source: str, url: Optional[str] = None) -> Optional[str]:
    """
    Normalize store names into approved canonical retailers.
    Returns canonical store name if approved; None if unapproved/unrecognized.
    """
    return normalize_approved_store(raw_source, url=url)


_USED_OR_REFURB_RE = re.compile(
    r"\b(refurbished|renewed|pre[\s-]?owned|second[\s-]?hand|open[\s-]?box|unboxed|used\s+condition)\b",
    re.IGNORECASE,
)


def _stable_id(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def _parse_review_count(raw_reviews: Any) -> int:
    if raw_reviews is None:
        return 0
    if isinstance(raw_reviews, (int, float)):
        return max(0, int(raw_reviews))
    digits = re.sub(r"[^\d]", "", str(raw_reviews))
    return int(digits) if digits else 0


def _extract_variant_key(title: str, brand: str) -> str:
    """
    Extract a unique variant key based on Brand, Core Model, Storage, and Color.
    Ensures that identical variants across multiple retailers group together into a comparison,
    while different storage sizes (e.g. 128GB vs 256GB) or models stay as distinct products.
    """
    clean = title.lower()

    # 1. Storage extraction (e.g. 64gb, 128gb, 256gb, 512gb, 1tb)
    storage_match = re.search(r"\b(32\s*gb|64\s*gb|128\s*gb|256\s*gb|512\s*gb|1\s*tb|2\s*tb)\b", clean)
    storage = storage_match.group(1).replace(" ", "") if storage_match else ""

    # 2. Color extraction
    color_candidates = [
        "titanium black", "titanium gray", "titanium grey", "titanium violet", "titanium yellow",
        "natural titanium", "desert titanium", "white titanium", "black titanium",
        "phantom black", "midnight", "starlight", "space black", "space gray", "space grey",
        "silver", "gold", "blue", "green", "red", "purple", "white", "black"
    ]
    color = ""
    for c in color_candidates:
        if re.search(rf"\b{re.escape(c)}\b", clean):
            color = c.replace(" ", "-").replace("grey", "gray")
            break

    # 3. Clean core product title without storage, ram, color, or ecommerce fluff
    core_clean = re.sub(r"\b\d+\s*(?:gb|tb)\s*(?:ram)?\b", " ", clean)
    for c in color_candidates:
        core_clean = re.sub(rf"\b{re.escape(c)}\b", " ", core_clean)
    core_clean = re.sub(r"[^\w\s-]", " ", core_clean)

    stopwords = {
        "online", "best", "price", "buy", "at", "on", "in", "india", "free", "shipping",
        "delivery", "offer", "discount", "sale", "new", "deal", "cheap", "original",
        "genuine", "latest", "with", "for", "and", "5g", "4g", "lte", "smartphone",
        "mobile", "phone", "storage", "ram", "rom", "official", "warranty"
    }
    words = [w for w in core_clean.split() if w not in stopwords and len(w) > 1]
    core = "-".join(words[:4])

    return f"{brand.lower()}::{core}::{storage}::{color}".strip(":")


class SerpApiProductProvider(BaseProductProvider):
    """
    Adapter for SerpApi Google Shopping engine.
    Retrieves live multi-store product listings, normalizes pricing,
    groups identical product variants across competing retailers, and supports
    full seller comparison lookups.
    """

    name = "serpapi"
    ENDPOINT = "https://serpapi.com/search.json"

    def __init__(self, settings: Settings, http_client: Optional[httpx.Client] = None) -> None:
        self.settings = settings
        self._client = http_client

    @property
    def api_key(self) -> str:
        """Retrieve the configured SerpApi key without exposing it."""
        key = getattr(self.settings, "serpapi_api_key", "").strip()
        if not key or "YOUR_" in key.upper():
            fallback = getattr(self.settings, "product_data_api_key", "").strip()
            if fallback and "YOUR_" not in fallback.upper():
                return fallback
            return ""
        return key

    def is_configured(self) -> bool:
        """Check if a valid, non-placeholder API key is available."""
        return bool(self.api_key)

    def _get(self, params: dict) -> dict:
        """Execute HTTP request with authentication and error handling."""
        headers = {
            "Accept": "application/json",
            "User-Agent": "SmartShop-AI/2.0",
        }
        if self._client is not None:
            resp = self._client.get(self.ENDPOINT, headers=headers, params=params, timeout=15.0)
            resp.raise_for_status()
            return resp.json()
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(self.ENDPOINT, headers=headers, params=params)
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
        """
        Execute Google Shopping search through SerpApi, normalizing all product attributes
        and grouping matching listings from multiple retailers into a unified multi-store comparison.
        """
        if not self.is_configured():
            return ProviderSearchOutput(
                provider_name=self.name,
                status="awaiting_api_configuration",
                products=[],
                notice="SERPAPI_API_KEY is not configured in backend/.env. Operating safely on PostgreSQL database catalog.",
            )

        effective_q = f"{query} {category}".strip() if category and category.lower() != "all" else query
        effective_q = effective_q or category or "smartphones"

        country = getattr(self.settings, "default_country", "in")
        params = {
            "engine": "google_shopping",
            "q": effective_q,
            "gl": country,
            "hl": "en",
            "num": 40,
            "api_key": self.api_key,
        }

        # Filter by price range using Google Shopping tbs parameters if requested
        if min_price is not None and max_price is not None:
            params["tbs"] = f"mr:1,price:1,ppr_min:{int(min_price)},ppr_max:{int(max_price)}"
        elif min_price is not None:
            params["tbs"] = f"mr:1,price:1,ppr_min:{int(min_price)}"
        elif max_price is not None:
            params["tbs"] = f"mr:1,price:1,ppr_max:{int(max_price)}"

        try:
            payload = self._get(params)
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                logger.warning("SerpApi authentication error: SERPAPI_API_KEY rejected (HTTP %s)", status_code)
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="auth_error",
                    products=[],
                    notice=f"SerpApi authentication failed (HTTP {status_code}): configured SERPAPI_API_KEY was rejected or is invalid. Operating on PostgreSQL database catalog.",
                )
            if status_code == 429:
                logger.warning("SerpApi search rate limit reached (HTTP 429)")
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="rate_limited",
                    products=[],
                    notice="SerpApi rate limit or monthly search quota reached (HTTP 429). Operating safely on PostgreSQL database catalog.",
                )
            logger.warning("SerpApi HTTP error (%s): %s", status_code, exc)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"External SerpApi request failed (HTTP {status_code}). Operating on database catalog.",
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            logger.warning("SerpApi network/timeout error: %s", type(exc).__name__)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"External SerpApi request timed out or network error ({type(exc).__name__}). Operating on database catalog.",
            )

        shopping_results = payload.get("shopping_results") or []
        if not shopping_results:
            return ProviderSearchOutput(
                provider_name=self.name,
                status="connected",
                products=[],
                notice=f"No products found on Google Shopping for '{effective_q}'.",
            )

        grouped_by_variant: Dict[str, NormalizedProduct] = {}

        for row in shopping_results:
            title = (row.get("title") or "").strip()
            price = _extract_price(row.get("extracted_price") or row.get("price"))
            if not title or price is None or price <= 0:
                continue

            # Strictly exclude refurbished, renewed, and second-hand listings
            if row.get("second_hand_condition") or _USED_OR_REFURB_RE.search(title):
                continue

            old_price = _extract_price(row.get("extracted_old_price") or row.get("old_price"))
            discount = None
            if old_price and old_price > price:
                discount = round(((old_price - price) / old_price) * 100, 1)

            # Store extraction & domain mapping with strict allowlist
            raw_source = row.get("source") or row.get("merchant", {}).get("name")
            offer_url = row.get("product_link") or row.get("link") or "https://shopping.google.com"
            store_name = _clean_store_name(raw_source, offer_url)
            if not store_name:
                # Strictly exclude unapproved/unrecognized retailer listings
                continue

            # Domain extraction
            try:
                store_domain = urlparse(offer_url).netloc
            except Exception:
                store_domain = None

            brand = _guess_brand(title)
            variant_key = _extract_variant_key(title, brand)

            # Unique Google Shopping identifier
            raw_ext_id = str(row.get("product_id") or row.get("position") or _stable_id(title))

            # Image resolution
            image_url = row.get("thumbnail") or row.get("images", [None])[0]

            # Delivery & availability
            delivery_info = row.get("delivery") or row.get("shipping") or "Standard delivery"
            availability = "In Stock"

            # Rating & reviews
            rating = _extract_price(row.get("rating"))
            review_count = _parse_review_count(row.get("reviews"))

            # Highlights & specifications
            extensions = row.get("extensions") or []
            specs_dict = {
                "highlights": extensions,
                "variant_key": variant_key,
                "source_engine": "google_shopping",
            }
            for field in ("features", "specifications", "attributes", "product_attributes", "technical_details"):
                if row.get(field):
                    specs_dict[field] = row[field]
            if row.get("snippet"):
                specs_dict["snippet"] = row.get("snippet")

            offer = NormalizedOffer(
                store_name=store_name,
                current_price=price,
                original_price=old_price,
                discount_percent=discount,
                currency=self.settings.default_currency,
                delivery_info=delivery_info,
                availability=availability,
                product_url=offer_url,
                rating=rating,
                store_domain=store_domain,
            )

            # Multi-Store Comparison Grouping:
            # If a product with the same variant key already exists, merge the offer
            if variant_key in grouped_by_variant:
                existing = grouped_by_variant[variant_key]
                # Avoid duplicate store listings for the exact same store
                if not any(o.store_name.lower() == store_name.lower() for o in existing.offers):
                    existing.offers.append(offer)
                    # Sort offers by lowest price
                    existing.offers.sort(key=lambda o: o.current_price)
                # Keep better image or specs if missing
                if not existing.image_url and image_url:
                    existing.image_url = image_url
            else:
                grouped_by_variant[variant_key] = NormalizedProduct(
                    external_id=raw_ext_id,
                    source_provider=self.name,
                    title=title,
                    brand=brand,
                    category=category if category and category.lower() != "all" else "Electronics",
                    description=row.get("snippet") or f"{title} available across multiple verified Indian shopping stores.",
                    image_url=image_url,
                    specs_json=specs_dict,
                    rating=rating,
                    review_count=review_count,
                    offers=[offer],
                )

        return ProviderSearchOutput(
            provider_name=self.name,
            status="connected",
            products=list(grouped_by_variant.values()),
        )

    def fetch_product_offers(self, external_id: str) -> List[NormalizedOffer]:
        """
        Fetch full online seller offers for a Google Shopping product using engine=google_product.
        Returns live price comparisons across all sellers listed on Google Shopping.
        """
        if not self.is_configured() or not external_id:
            return []

        country = getattr(self.settings, "default_country", "in")
        params = {
            "engine": "google_product",
            "product_id": external_id,
            "offers": "1",
            "gl": country,
            "hl": "en",
            "api_key": self.api_key,
        }
        try:
            payload = self._get(params)
        except Exception as exc:
            logger.warning("SerpApi google_product offers fetch failed: %s", type(exc).__name__)
            return []

        sellers = (payload.get("sellers_results") or {}).get("online_sellers") or []
        offers: List[NormalizedOffer] = []
        seen_stores = set()

        for s in sellers:
            base_price = _extract_price(s.get("base_price") or s.get("total_price"))
            if base_price is None or base_price <= 0:
                continue

            raw_name = s.get("name")
            offer_url = s.get("link") or "https://shopping.google.com"
            store_name = _clean_store_name(raw_name, offer_url)
            if not store_name:
                continue

            if store_name.lower() in seen_stores:
                continue
            seen_stores.add(store_name.lower())

            try:
                domain = urlparse(offer_url).netloc
            except Exception:
                domain = None

            offers.append(
                NormalizedOffer(
                    store_name=store_name,
                    current_price=base_price,
                    currency=self.settings.default_currency,
                    delivery_info=s.get("details_and_offers") or s.get("additional_price", {}).get("shipping") or "Free delivery",
                    availability="In Stock",
                    product_url=offer_url,
                    rating=_extract_price(s.get("rating")),
                    store_domain=domain,
                )
            )

        offers.sort(key=lambda o: o.current_price)
        return offers
