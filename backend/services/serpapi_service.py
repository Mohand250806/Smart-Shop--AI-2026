"""SerpApi Google Shopping product data service.

Assigned stores:
1. Croma
2. Reliance Digital
3. Vijay Sales
4. Myntra
5. Meesho
6. Nykaa
7. Tata CLiQ
8. JioMart
"""

import hashlib
import logging
import re
from typing import Any, Dict, List, Optional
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
    APPROVED_STORE_SET,
    SERPAPI_ASSIGNED_STORES,
    SERPAPI_STORE_SET,
    is_serpapi_assigned_store,
    normalize_approved_store,
)

logger = logging.getLogger("smart_shop.services.serpapi")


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


class SerpApiService(BaseProductProvider):
    """
    Connects to SerpApi Google Shopping API and retrieves products
    filtered strictly to the 8 assigned SerpApi stores:
    Croma, Reliance Digital, Vijay Sales, Myntra, Meesho, Nykaa, Tata CLiQ, JioMart.
    """

    name = "serpapi"
    ENDPOINT = "https://serpapi.com/search.json"

    def __init__(self, settings: Optional[Settings] = None, http_client: Optional[httpx.Client] = None) -> None:
        self.settings = settings or get_settings()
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
        Execute Google Shopping search through SerpApi, extracting and normalizing products,
        and filtering strictly to the 8 assigned SerpApi stores.
        """
        if not getattr(self.settings, "serpapi_enabled", True):
            return ProviderSearchOutput(
                provider_name=self.name,
                status="disabled",
                products=[],
                notice="SerpApi provider is disabled in configuration.",
            )

        if not self.is_configured():
            return ProviderSearchOutput(
                provider_name=self.name,
                status="awaiting_api_configuration",
                products=[],
                notice="SERPAPI_API_KEY is not configured in backend/.env. Operating safely on database catalog.",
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

        # Filter by price range using Google Shopping tbs parameter if requested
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
                logger.warning("SerpApi authentication error: Invalid API key (HTTP %s)", status_code)
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="awaiting_api_configuration",
                    products=[],
                    notice="SerpApi authorization failed: SERPAPI_API_KEY is invalid or unauthorized.",
                )
            if status_code == 429:
                logger.warning("SerpApi search rate limit reached (HTTP 429)")
                return ProviderSearchOutput(
                    provider_name=self.name,
                    status="error_fallback",
                    products=[],
                    notice="SerpApi rate limit or monthly search quota reached.",
                )
            logger.warning("SerpApi HTTP error (%s): %s", status_code, exc)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"External SerpApi request failed (HTTP {status_code}).",
            )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            logger.warning("SerpApi network/timeout error: %s", type(exc).__name__)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"External SerpApi request timed out or network error ({type(exc).__name__}).",
            )
        except Exception as exc:
            logger.warning("SerpApi unexpected error: %s", exc)
            return ProviderSearchOutput(
                provider_name=self.name,
                status="error_fallback",
                products=[],
                notice=f"SerpApi error: {exc}",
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
        immersive_candidates: List[Dict[str, Any]] = []
        seen_candidate_titles = set()

        for row in shopping_results:
            title = (row.get("title") or "").strip()
            price = _extract_price(row.get("extracted_price") or row.get("price"))
            if not title or price is None or price <= 0:
                continue

            # Strictly exclude refurbished, renewed, and second-hand listings
            if row.get("second_hand_condition") or _USED_OR_REFURB_RE.search(title):
                continue

            # Save top unique multi-source listings for immersive seller-offer fallback
            tok = row.get("immersive_product_page_token")
            if tok and row.get("multiple_sources") and len(immersive_candidates) < 3:
                t_key = re.sub(r"\s+", " ", title.lower())
                if t_key not in seen_candidate_titles:
                    seen_candidate_titles.add(t_key)
                    immersive_candidates.append(
                        {
                            "token": tok,
                            "title": title,
                            "product_id": str(row.get("product_id") or _stable_id(title)),
                            "thumbnail": row.get("thumbnail"),
                            "rating": _extract_price(row.get("rating")),
                            "reviews": row.get("reviews"),
                            "category": category if category and category.lower() != "all" else "Electronics",
                        }
                    )

            old_price = _extract_price(row.get("extracted_old_price") or row.get("old_price"))
            discount = None
            if old_price and old_price > price:
                discount = round(((old_price - price) / old_price) * 100, 1)

            # Store extraction & domain mapping
            raw_source = row.get("source") or row.get("merchant", {}).get("name")
            offer_url = row.get("product_link") or row.get("link") or "https://shopping.google.com"

            # Strictly enforce SerpApi assigned store allocation:
            # 1. Croma, 2. Reliance Digital, 3. Vijay Sales, 4. Myntra,
            # 5. Meesho, 6. Nykaa, 7. Tata CLiQ, 8. JioMart
            canonical_store = normalize_approved_store(raw_source, url=offer_url)
            if not canonical_store or canonical_store not in SERPAPI_STORE_SET:
                # Exclude unassigned stores (e.g. Amazon/Flipkart which belong to DataBlue, or unapproved retailers)
                continue

            try:
                store_domain = urlparse(offer_url).netloc
            except Exception:
                store_domain = None

            brand = _guess_brand(title)
            variant_key = _extract_variant_key(title, brand)
            raw_ext_id = str(row.get("product_id") or row.get("position") or _stable_id(title))

            image_url = row.get("thumbnail") or (row.get("images", [None])[0] if isinstance(row.get("images"), list) else None)
            delivery_info = row.get("delivery") or row.get("shipping") or "Standard delivery"
            availability = "In Stock"

            rating = _extract_price(row.get("rating"))
            review_count = _parse_review_count(row.get("reviews"))

            extensions = row.get("extensions") or []
            specs_dict = {
                "highlights": extensions,
                "variant_key": variant_key,
                "source_engine": "google_shopping",
            }
            if row.get("snippet"):
                specs_dict["snippet"] = row.get("snippet")

            offer = NormalizedOffer(
                store_name=canonical_store,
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

            if variant_key in grouped_by_variant:
                existing = grouped_by_variant[variant_key]
                # Avoid duplicate offers for the exact same store
                existing_stores = [o.store_name.lower() for o in existing.offers]
                if canonical_store.lower() not in existing_stores:
                    existing.offers.append(offer)
                    existing.offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))
                else:
                    # Update if lower price
                    for idx, o in enumerate(existing.offers):
                        if o.store_name.lower() == canonical_store.lower():
                            if price < (o.current_price or 0):
                                existing.offers[idx] = offer
                            break
                    existing.offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))
                if not existing.image_url and image_url:
                    existing.image_url = image_url
            else:
                grouped_by_variant[variant_key] = NormalizedProduct(
                    external_id=raw_ext_id,
                    source_provider=self.name,
                    title=title,
                    brand=brand,
                    category=category if category and category.lower() != "all" else "Electronics",
                    description=row.get("snippet") or f"{title} available across verified Indian retailers.",
                    image_url=image_url,
                    specs_json=specs_dict,
                    rating=rating,
                    review_count=review_count,
                    offers=[offer],
                )

        if grouped_by_variant:
            return ProviderSearchOutput(
                provider_name=self.name,
                status="connected",
                products=list(grouped_by_variant.values()),
            )

        # Fallback: Google Shopping India often surfaces only 1 reseller name in `source`
        # (with `multiple_sources=True`) while direct approved-retailer offers live inside
        # `google_immersive_product`. Fetch up to 3 unique candidates to avoid returning 0 results.
        self._last_immersive_candidates = immersive_candidates
        fallback_products = self.fetch_immersive_products(
            candidates=immersive_candidates,
            allow_all_approved=False,
        )
        notice_msg = (
            None
            if fallback_products
            else f"SerpApi returned {len(shopping_results)} Google Shopping listings for '{effective_q}', "
                 f"none from assigned SerpApi retailers."
        )
        return ProviderSearchOutput(
            provider_name=self.name,
            status="connected",
            products=fallback_products,
            notice=notice_msg,
        )

    def fetch_immersive_products(
        self,
        candidates: Optional[List[Dict[str, Any]]] = None,
        allow_all_approved: bool = False,
    ) -> List[NormalizedProduct]:
        """Fetch genuine seller offers & specs via SerpApi google_immersive_product."""
        if not self.is_configured():
            return []
        cand_list = candidates if candidates is not None else getattr(self, "_last_immersive_candidates", [])
        if not cand_list:
            return []

        allowed_set = APPROVED_STORE_SET if allow_all_approved else SERPAPI_STORE_SET
        grouped: Dict[str, NormalizedProduct] = {}

        for cand in cand_list[:3]:
            token = cand.get("token")
            if not token:
                continue
            try:
                payload = self._get(
                    {
                        "engine": "google_immersive_product",
                        "page_token": token,
                        "api_key": self.api_key,
                    }
                )
            except Exception as exc:
                logger.warning("SerpApi immersive product lookup failed: %s", type(exc).__name__)
                continue

            pr = payload.get("product_results") or {}
            stores = pr.get("stores") or []
            if not stores:
                continue

            title = (pr.get("title") or cand.get("title") or "").strip()
            if not title or _USED_OR_REFURB_RE.search(title):
                continue
            brand = (pr.get("brand") or "").strip() or _guess_brand(title)
            variant_key = _extract_variant_key(title, brand)

            thumbnails = pr.get("thumbnails") or []
            image_url = (thumbnails[0] if isinstance(thumbnails, list) and thumbnails else None) or cand.get("thumbnail")

            rating = _extract_price(pr.get("rating") or cand.get("rating"))
            review_count = _parse_review_count(pr.get("reviews") or cand.get("reviews"))

            about = pr.get("about_the_product") or {}
            specs_dict: Dict[str, Any] = {
                "variant_key": variant_key,
                "source_engine": "google_immersive_product",
            }
            if isinstance(about, dict):
                if about.get("description"):
                    specs_dict["description"] = str(about["description"])[:600]
                if isinstance(about.get("features"), list) and about["features"]:
                    specs_dict["features"] = about["features"][:10]
            if pr.get("price_range"):
                specs_dict["price_range"] = str(pr["price_range"])

            offers: List[NormalizedOffer] = []
            seen_stores = set()
            for st in stores:
                raw_name = st.get("name")
                offer_url = st.get("link") or ""
                if not offer_url.startswith(("http://", "https://")):
                    continue
                canonical = normalize_approved_store(raw_name, url=offer_url)
                if not canonical or canonical not in allowed_set:
                    continue
                price = _extract_price(st.get("extracted_price") or st.get("price"))
                if not price or price <= 0:
                    continue
                orig_price = _extract_price(st.get("extracted_original_price") or st.get("original_price"))
                discount = None
                if orig_price and orig_price > price:
                    discount = round(((orig_price - price) / orig_price) * 100, 1)

                store_key = canonical.lower()
                if store_key in seen_stores:
                    continue
                seen_stores.add(store_key)

                try:
                    domain = urlparse(offer_url).netloc
                except Exception:
                    domain = None

                shipping = st.get("shipping") or st.get("delivery") or "Standard delivery"
                if isinstance(st.get("details_and_offers"), list) and st["details_and_offers"]:
                    shipping = str(st["details_and_offers"][0])[:160]

                offers.append(
                    NormalizedOffer(
                        store_name=canonical,
                        current_price=price,
                        original_price=orig_price,
                        discount_percent=discount,
                        currency=self.settings.default_currency,
                        delivery_info=shipping,
                        availability="In Stock",
                        product_url=offer_url,
                        rating=_extract_price(st.get("rating")) or rating,
                        store_domain=domain,
                    )
                )

            if not offers:
                continue
            offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))

            if variant_key in grouped:
                existing = grouped[variant_key]
                existing_store_names = {o.store_name.lower() for o in existing.offers}
                for off in offers:
                    if off.store_name.lower() not in existing_store_names:
                        existing.offers.append(off)
                        existing_store_names.add(off.store_name.lower())
                existing.offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))
                if not existing.image_url and image_url:
                    existing.image_url = image_url
            else:
                desc = (about.get("description") if isinstance(about, dict) else None) or f"{title} available across verified Indian retailers."
                grouped[variant_key] = NormalizedProduct(
                    external_id=str(cand.get("product_id") or _stable_id(title)),
                    source_provider=self.name,
                    title=title,
                    brand=brand,
                    category=cand.get("category") or "Electronics",
                    description=str(desc)[:1000],
                    image_url=image_url,
                    specs_json=specs_dict,
                    rating=rating,
                    review_count=review_count,
                    offers=offers,
                )

        return list(grouped.values())

    def fetch_product_offers(self, external_id: str) -> List[NormalizedOffer]:
        """Fetch full online seller offers for a Google Shopping product."""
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
            sellers = payload.get("sellers_results", {}).get("online_sellers", [])
            offers: List[NormalizedOffer] = []
            for item in sellers:
                raw_store = item.get("name")
                item_link = item.get("link") or "https://shopping.google.com"
                canonical_store = normalize_approved_store(raw_store, url=item_link)
                if not canonical_store or canonical_store not in SERPAPI_STORE_SET:
                    continue

                price = _extract_price(item.get("total_price") or item.get("base_price"))
                if not price or price <= 0:
                    continue

                offers.append(
                    NormalizedOffer(
                        store_name=canonical_store,
                        current_price=price,
                        product_url=item_link,
                        currency=self.settings.default_currency,
                        delivery_info=item.get("delivery"),
                        availability="In Stock",
                    )
                )
            offers.sort(key=lambda o: (o.current_price is None, o.current_price or 0.0))
            return offers
        except Exception as exc:
            logger.warning("Error fetching seller offers for %s: %s", external_id, exc)
            return []
