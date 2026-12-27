"""DataBlue product data service.

Official API Integration for DataBlue (https://datablue.dev).
Assigned stores:
1. Amazon
2. Flipkart
3. AJIO
4. BigBasket
5. Zepto
6. Blinkit
"""

import concurrent.futures
import hashlib
import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
import httpx

from config.settings import Settings, get_settings
from services.providers.base import (
    BaseProductProvider,
    NormalizedOffer,
    NormalizedProduct,
    ProviderSearchOutput,
)
from utils.store_allowlist import (
    DATABLUE_ASSIGNED_STORES,
    DATABLUE_STORE_SET,
    is_datablue_assigned_store,
    normalize_approved_store,
)

logger = logging.getLogger("smart_shop.services.datablue")

# Specific keyword markers to identify grocery and fashion queries
GROCERY_KEYWORDS = {
    "milk", "bread", "butter", "cheese", "paneer", "curd", "yogurt", "egg", "eggs",
    "rice", "atta", "flour", "dal", "oil", "ghee", "sugar", "salt", "tea", "coffee",
    "biscuit", "biscuits", "snack", "snacks", "chips", "chocolate", "grocery", "groceries",
    "vegetable", "vegetables", "fruit", "fruits", "onion", "potato", "tomato", "apple",
    "banana", "soap", "shampoo", "detergent", "toothpaste", "noodle", "noodles", "maggi",
}

FASHION_KEYWORDS = {
    "shirt", "shirts", "t-shirt", "tshirt", "t-shirts", "jeans", "trousers", "pants",
    "dress", "dresses", "kurta", "kurtas", "saree", "sarees", "shoes", "sneakers",
    "jacket", "jackets", "hoodie", "hoodies", "sweatshirt", "top", "tops", "skirt",
    "footwear", "sandals", "fashion", "apparel", "clothing",
}


def _extract_price(raw_val: Any) -> Optional[float]:
    """Safely parse integer or decimal price from various string formats (e.g. 'Rs. 70,999', '₹70,999.00', '$1,199', 499)."""
    if raw_val is None:
        return None
    if isinstance(raw_val, (int, float)):
        val = float(raw_val)
        return val if val > 0 else None
    s = str(raw_val).strip()
    if not s:
        return None
    # Strip currency words and symbols before parsing digits and decimals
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


def _guess_brand(title: str, raw_brand: Optional[str] = None) -> str:
    """Extract or infer brand from title or API metadata."""
    if raw_brand and raw_brand.strip():
        cleaned = re.sub(r"[^\w'&-]", "", raw_brand.strip())
        if cleaned:
            return cleaned.capitalize()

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
    Extract a unique variant key based on Brand, Core Model, Storage, Capacity/Size, and Color.
    Ensures that identical product variants across stores group together into a comparison,
    while distinct variants (e.g. S25 128GB vs 256GB, 253L vs 324L refrigerator) stay separate.
    """
    clean = title.lower()

    # 1. Storage / Capacity extraction
    storage_match = re.search(r"\b(32\s*gb|64\s*gb|128\s*gb|256\s*gb|512\s*gb|1\s*tb|2\s*tb)\b", clean)
    storage = storage_match.group(1).replace(" ", "") if storage_match else ""

    capacity_match = re.search(r"\b(\d+\s*(?:l|litre|litres|kg|inch|cm))\b", clean)
    capacity = capacity_match.group(1).replace(" ", "") if capacity_match else ""

    # 2. Color extraction
    color_candidates = [
        "titanium black", "titanium gray", "titanium grey", "titanium violet", "titanium yellow",
        "natural titanium", "desert titanium", "white titanium", "black titanium",
        "phantom black", "midnight", "starlight", "space black", "space gray", "space grey",
        "silver", "gold", "blue", "green", "red", "purple", "white", "black", "navy", "mint", "yellow"
    ]
    color = ""
    for c in color_candidates:
        if re.search(rf"\b{re.escape(c)}\b", clean):
            color = c.replace(" ", "-").replace("grey", "gray")
            break

    # 3. Clean core product title
    core_clean = re.sub(r"\b\d+\s*(?:gb|tb)\s*(?:ram)?\b", " ", clean)
    core_clean = re.sub(r"\b\d+\s*(?:l|litre|litres|kg|inch|cm)\b", " ", core_clean)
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

    return f"{brand.lower()}::{core}::{storage}::{capacity}::{color}".strip(":")


class DataBlueService(BaseProductProvider):
    """
    Connects to DataBlue API (https://datablue.dev) using its official endpoints
    and retrieves products strictly from its 6 assigned stores:
    Amazon, Flipkart, AJIO, BigBasket, Zepto, Blinkit.
    """

    name = "datablue"

    # Official DataBlue endpoints per platform
    ENDPOINTS: Dict[str, str] = {
        "Amazon": "/data/amazon/products",
        "Flipkart": "/data/flipkart/products",
        "AJIO": "/data/ajio/products",
        "BigBasket": "/data/bigbasket/products",
        "Zepto": "/data/zepto/products",
        "Blinkit": "/data/blinkit/products",
    }

    def __init__(self, settings: Optional[Settings] = None, http_client: Optional[httpx.Client] = None) -> None:
        self.settings = settings or get_settings()
        self._client = http_client
        self.base_url = (
            getattr(self.settings, "datablue_api_base_url", "https://api.datablue.dev/v1")
            .rstrip("/")
        )

    @property
    def api_key(self) -> str:
        """Retrieve the configured DataBlue API key without exposing it."""
        key = getattr(self.settings, "datablue_api_key", "").strip()
        if not key or "YOUR_" in key.upper():
            return ""
        return key

    def is_configured(self) -> bool:
        """Return True if a non-empty, non-placeholder DataBlue key is configured."""
        return bool(self.api_key)

    def _post(self, path: str, payload: dict, timeout: Optional[float] = None) -> dict:
        """Execute POST request against DataBlue API with Bearer token authentication."""
        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "SmartShop-AI/2.0",
        }
        req_timeout = timeout or getattr(self.settings, "datablue_request_timeout", 15.0)

        if self._client is not None:
            resp = self._client.post(url, headers=headers, json=payload, timeout=req_timeout)
            resp.raise_for_status()
            return resp.json()

        with httpx.Client(timeout=req_timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()

    def _fetch_store_products(
        self,
        store_name: str,
        endpoint: str,
        query: str,
        limit: int = 10,
        category: Optional[str] = None,
    ) -> Tuple[List[NormalizedProduct], Optional[str]]:
        """Fetch and parse products from a single DataBlue store endpoint.

        Returns (products, error_kind) where error_kind is None on success/empty 200,
        or one of 'insufficient_credits', 'auth_error', 'rate_limited', 'http_error', 'network_error'.
        """
        pincode = getattr(self.settings, "datablue_default_pincode", "560001")

        # Prepare official payload matching DataBlue specifications
        payload: Dict[str, Any] = {
            "query": query,
            "num_results": limit,
        }
        if store_name == "Amazon":
            payload["postal_code"] = pincode
        elif store_name in ("BigBasket", "Zepto", "Blinkit"):
            payload["pincode"] = pincode
        elif store_name == "AJIO":
            payload["maxResults"] = limit

        try:
            res_json = self._post(endpoint, payload)
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            if code == 402:
                logger.warning("DataBlue %s insufficient credits (HTTP 402)", store_name)
                return [], "insufficient_credits"
            if code in (401, 403):
                logger.warning("DataBlue %s authentication failed (HTTP %s)", store_name, code)
                return [], "auth_error"
            if code == 429:
                logger.warning("DataBlue rate limit reached for %s (HTTP 429)", store_name)
                return [], "rate_limited"
            if code == 404:
                logger.info("DataBlue endpoint %s returned 404. Handled gracefully.", endpoint)
                return [], "http_error"
            logger.warning("DataBlue %s HTTP error %s", store_name, code)
            return [], "http_error"
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            logger.warning("DataBlue %s network/timeout error: %s", store_name, type(exc).__name__)
            return [], "network_error"
        except Exception as exc:
            logger.warning("DataBlue %s unexpected error: %s", store_name, type(exc).__name__)
            return [], "http_error"

        # Extract items list from DataBlue response structure
        # Official response may contain "products": [...], or "data": [...], or "items": [...]
        raw_items = []
        if isinstance(res_json, dict):
            raw_items = (
                res_json.get("products")
                or res_json.get("data")
                or res_json.get("items")
                or []
            )
            # If the response itself is a single product object
            if not raw_items and res_json.get("title") and res_json.get("price"):
                raw_items = [res_json]
        elif isinstance(res_json, list):
            raw_items = res_json

        parsed_products: List[NormalizedProduct] = []

        for item in raw_items:
            if not isinstance(item, dict):
                continue

            title = (item.get("title") or item.get("name") or item.get("product_name") or "").strip()
            price = _extract_price(
                item.get("price_value")
                or item.get("selling_price_value")
                or item.get("final_price_value")
                or item.get("price")
                or item.get("selling_price")
                or item.get("final_price")
                or item.get("current_price")
            )
            if not title or price is None or price <= 0:
                continue

            orig_price = _extract_price(
                item.get("original_price_value")
                or item.get("mrp_value")
                or item.get("strike_price_value")
                or item.get("mrp")
                or item.get("original_price")
                or item.get("retail_price")
                or item.get("strike_price")
            )

            # Discount calculation / extraction
            discount = None
            if item.get("discount_percent") is not None:
                discount = _extract_price(item.get("discount_percent"))
            elif item.get("discount") is not None:
                discount = _extract_price(item.get("discount"))
            elif orig_price and orig_price > price:
                discount = round(((orig_price - price) / orig_price) * 100, 1)

            # Image resolution
            image_url = (
                item.get("image_url")
                or item.get("image")
                or item.get("thumbnail")
                or (item.get("images")[0] if isinstance(item.get("images"), list) and item.get("images") else None)
            )

            # Product URL
            prod_url = (
                item.get("url")
                or item.get("product_url")
                or item.get("link")
                or f"https://www.{store_name.lower().replace(' ', '')}.com"
            )

            # Canonical store name verification
            canonical_store = normalize_approved_store(store_name, url=prod_url) or store_name
            if canonical_store not in DATABLUE_STORE_SET:
                continue

            # Rating and review count
            rating = _extract_price(item.get("rating") or item.get("stars") or item.get("customer_rating"))
            raw_rc = item.get("review_count") or item.get("reviews") or item.get("total_reviews") or item.get("rating_count")
            review_count = _parse_review_count(raw_rc)

            # Availability
            stock_flag = item.get("availability")
            if stock_flag is None:
                stock_flag = item.get("stock")
            if stock_flag is None:
                stock_flag = item.get("in_stock")

            if stock_flag is False:
                availability = "Out of Stock"
            elif isinstance(stock_flag, str):
                availability = stock_flag
            else:
                availability = "In Stock"

            # Brand & variant key
            brand = _guess_brand(title, raw_brand=item.get("brand"))
            variant_key = _extract_variant_key(title, brand)

            # Identifier (asin, pid, product_id, or deterministic hash)
            ext_id = str(
                item.get("pid")
                or item.get("asin")
                or item.get("product_id")
                or item.get("id")
                or _stable_id(f"{canonical_store}:{title}")
            )

            # Delivery info
            delivery_info = (
                item.get("delivery_estimate")
                or item.get("delivery_time")
                or item.get("delivery_info")
                or ("10-15 mins" if canonical_store in ("Blinkit", "Zepto") else "Standard Delivery")
            )

            try:
                domain = urlparse(prod_url).netloc
            except Exception:
                domain = None

            offer = NormalizedOffer(
                store_name=canonical_store,
                current_price=price,
                original_price=orig_price,
                discount_percent=discount,
                currency=self.settings.default_currency,
                delivery_info=delivery_info,
                availability=availability,
                product_url=prod_url,
                rating=rating,
                store_domain=domain,
            )

            parsed_products.append(
                NormalizedProduct(
                    external_id=f"db-{ext_id}",
                    source_provider=self.name,
                    title=title,
                    brand=brand,
                    category=(category if category and category.lower() != "all" else None) or item.get("category") or "General",
                    description=item.get("description") or f"{title} from {canonical_store}.",
                    image_url=image_url,
                    specs_json={
                        "variant_key": variant_key,
                        "source_store": canonical_store,
                        "provider": self.name,
                    },
                    rating=rating,
                    review_count=review_count,
                    offers=[offer],
                )
            )

        return parsed_products, None

    def _determine_target_stores(self, query: str, category: Optional[str] = None) -> List[str]:
        """
        Determine which DataBlue stores should be queried based on query keywords and category.
        Avoids making unnecessary API requests to preserve rate limits and user credits.
        """
        q_lower = query.lower()
        cat_lower = (category or "").lower()

        is_grocery = (
            cat_lower in ("grocery", "groceries", "daily essentials")
            or any(w in q_lower for w in GROCERY_KEYWORDS)
        )
        is_fashion = (
            cat_lower in ("fashion", "clothing", "apparel", "footwear")
            or any(w in q_lower for w in FASHION_KEYWORDS)
        )

        stores: List[str] = []

        if is_grocery:
            # For grocery queries, prioritize quick commerce & grocery platforms
            stores = ["Blinkit", "Zepto", "BigBasket", "Amazon", "Flipkart"]
        elif is_fashion:
            # For fashion queries, include AJIO, Amazon, Flipkart
            stores = ["Amazon", "Flipkart", "AJIO"]
        else:
            # General tech, appliances, smartphones, laptops: Amazon & Flipkart
            stores = ["Amazon", "Flipkart"]

        return stores

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        store: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 20,
    ) -> ProviderSearchOutput:
        """
        Execute product search through DataBlue API across its assigned stores.
        Executes store requests concurrently where appropriate.
        """
        if not getattr(self.settings, "datablue_enabled", True):
            return ProviderSearchOutput(
                provider_name=self.name,
                status="disabled",
                products=[],
                notice="DataBlue provider is disabled in configuration.",
            )

        if not self.is_configured():
            return ProviderSearchOutput(
                provider_name=self.name,
                status="awaiting_api_configuration",
                products=[],
                notice="DATABLUE_API_KEY is not configured in backend/.env. Operating safely on database catalog.",
            )

        clean_query = query.strip()
        if not clean_query:
            return ProviderSearchOutput(
                provider_name=self.name,
                status="connected",
                products=[],
                notice="Empty search query provided.",
            )

        # If user explicitly requested a specific store
        if store and store.strip().lower() != "all":
            canonical_requested = normalize_approved_store(store.strip())
            if canonical_requested in DATABLUE_STORE_SET:
                target_stores = [canonical_requested]
            else:
                # Requested store is not assigned to DataBlue (e.g. Croma -> SerpApi)
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="connected",
                    products=[],
                    notice=f"Store '{store}' is not assigned to DataBlue.",
                )
        else:
            target_stores = self._determine_target_stores(clean_query, category)

        all_products: List[NormalizedProduct] = []
        error_kinds: List[str] = []

        # Execute store requests concurrently to minimize search latency
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(target_stores)) as executor:
            future_to_store = {
                executor.submit(
                    self._fetch_store_products,
                    store_name=st,
                    endpoint=self.ENDPOINTS[st],
                    query=clean_query,
                    limit=limit,
                    category=category,
                ): st
                for st in target_stores
                if st in self.ENDPOINTS
            }

            for future in concurrent.futures.as_completed(future_to_store):
                st = future_to_store[future]
                try:
                    prods, err_kind = future.result()
                    if err_kind:
                        error_kinds.append(err_kind)
                    all_products.extend(prods)
                    logger.info("DataBlue store '%s' returned %d products for query '%s'", st, len(prods), clean_query)
                except Exception as exc:
                    error_kinds.append("http_error")
                    logger.warning("DataBlue store '%s' search failed: %s", st, type(exc).__name__)

        # Surface billing/auth/rate-limit failures honestly when no store succeeded
        if not all_products and len(error_kinds) >= len(target_stores) and error_kinds:
            if "insufficient_credits" in error_kinds:
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="insufficient_credits",
                    products=[],
                    notice="DataBlue API returned HTTP 402: Insufficient credits. Upgrade or recharge PAYG credits on datablue.dev.",
                )
            if "auth_error" in error_kinds:
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="awaiting_api_configuration",
                    products=[],
                    notice="DataBlue authentication failed (HTTP 401/403). Verify DATABLUE_API_KEY in environment settings.",
                )
            if "rate_limited" in error_kinds:
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="rate_limited",
                    products=[],
                    notice="DataBlue rate limit reached (HTTP 429).",
                )
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice="DataBlue API requests failed or timed out across target stores.",
            )

        # Apply price filters if requested
        if min_price is not None or max_price is not None:
            filtered = []
            for p in all_products:
                matching_offers = [
                    o for o in p.offers
                    if (min_price is None or o.current_price >= min_price)
                    and (max_price is None or o.current_price <= max_price)
                ]
                if matching_offers:
                    p.offers = matching_offers
                    filtered.append(p)
            all_products = filtered

        return ProviderSearchOutput(
            provider_name=self.name,
            status="connected",
            products=all_products,
            notice=f"DataBlue retrieved {len(all_products)} products across {len(target_stores)} stores.",
        )

    def fetch_product_offers(self, external_id: str) -> List[NormalizedOffer]:
        """Optionally fetch additional offers for a product identifier."""
        return []
