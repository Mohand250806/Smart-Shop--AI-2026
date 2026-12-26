"""Natural-language query parser for universal shopping search."""

import re
from dataclasses import dataclass, field
from typing import List, Optional

STOP_WORDS = {
    "a", "an", "and", "are", "best", "buy", "cheap", "compare", "deal", "deals",
    "find", "for", "good", "in", "is", "me", "of", "on", "or", "please", "price",
    "product", "products", "recommend", "search", "show", "suggest", "the", "to",
    "top", "with", "under", "below", "less", "than", "max", "within", "above",
    "over", "more", "min", "between", "rs", "inr", "rupees", "stars", "star",
    "rating", "rated",
}

CATEGORY_ALIASES = {
    "Smartphones": [
        "smartphone", "smartphones", "phone", "phones", "mobile", "mobiles", "5g phone",
    ],
    "Laptops": ["laptop", "laptops", "notebook", "macbook", "ultrabook"],
    "Televisions": ["television", "televisions", "tv", "tvs", "smart tv", "oled tv"],
    "Refrigerators": ["refrigerator", "refrigerators", "fridge", "fridges"],
    "Washing machines": ["washing machine", "washing machines", "washer", "washers"],
    "Headphones": ["headphone", "headphones", "earphone", "earphones", "earbuds", "anc"],
    "Fashion products": ["fashion", "shoes", "sneakers", "running shoes", "apparel", "clothing"],
    "Books": ["book", "books", "novel", "textbook"],
    "Beauty products": ["beauty", "serum", "skincare", "cosmetic", "cosmetics"],
    "Furniture": ["furniture", "chair", "desk", "sofa", "table"],
    "Grocery products": ["grocery", "groceries", "dal", "pantry", "rice", "snacks"],
    "Sports products": ["sports", "badminton", "racquet", "cricket", "fitness"],
    "Automotive products": ["automotive", "dashcam", "car", "bike", "helmet"],
}

KNOWN_BRANDS = [
    "OnePlus", "Samsung", "Apple", "Lenovo", "Sony", "LG", "Bosch",
    "Nike", "O'Reilly Media", "Minimalist", "Green Soul", "Tata Sampann",
    "Yonex", "70mai", "Xiaomi", "Realme", "HP", "Dell", "Asus", "JBL",
]


@dataclass
class ParsedSearchQuery:
    raw_query: str
    keywords: List[str] = field(default_factory=list)
    inferred_category: Optional[str] = None
    inferred_brand: Optional[str] = None
    inferred_min_price: Optional[float] = None
    inferred_max_price: Optional[float] = None
    inferred_min_rating: Optional[float] = None


def _parse_money_token(num_str: str, suffix: str | None) -> float:
    value = float(num_str.replace(",", ""))
    if suffix and suffix.lower() == "k":
        value *= 1000.0
    elif suffix and suffix.lower() in {"l", "lac", "lakh"}:
        value *= 100000.0
    return value


def parse_shopping_query(raw_query: Optional[str]) -> ParsedSearchQuery:
    """Extract price ceilings/floors, rating thresholds, categories, brands, and clean keywords."""
    if not raw_query or not raw_query.strip():
        return ParsedSearchQuery(raw_query="")

    text = raw_query.strip()
    lower = text.lower()
    cleaned = lower

    min_price: Optional[float] = None
    max_price: Optional[float] = None
    min_rating: Optional[float] = None

    # Between X and Y
    between_match = re.search(
        r"between\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k)?\s*(?:and|to|-)\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k)?",
        lower,
    )
    if between_match:
        min_price = _parse_money_token(between_match.group(1), between_match.group(2))
        max_price = _parse_money_token(between_match.group(3), between_match.group(4))
        cleaned = cleaned.replace(between_match.group(0), " ")

    # Max price: under/below/within/max/less than X
    max_match = re.search(
        r"(?:under|below|within|max|up\s*to|less\s*than)\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k|lac|lakh)?",
        cleaned,
    )
    if max_match:
        max_price = _parse_money_token(max_match.group(1), max_match.group(2))
        cleaned = cleaned.replace(max_match.group(0), " ")

    # Min price: above/over/min/more than X (avoid matching "4+ rating")
    min_match = re.search(
        r"(?:above|over|min|more\s*than)\s*(?:₹|rs\.?|inr)?\s*([\d,]{3,}(?:\.\d+)?)\s*(k|lac|lakh)?",
        cleaned,
    )
    if min_match:
        min_price = _parse_money_token(min_match.group(1), min_match.group(2))
        cleaned = cleaned.replace(min_match.group(0), " ")

    # Rating threshold: e.g. "4.5+ stars" or "rating above 4"
    rating_match = re.search(r"(\d(?:\.\d)?)\s*\+\s*(?:stars?|rating)?|rating\s*(?:above|>=?)\s*(\d(?:\.\d)?)", cleaned)
    if rating_match:
        val_str = rating_match.group(1) or rating_match.group(2)
        val = float(val_str)
        if 0 <= val <= 5:
            min_rating = val
        cleaned = cleaned.replace(rating_match.group(0), " ")

    # Category inference
    inferred_category: Optional[str] = None
    matched_alias_words: set[str] = set()
    for canonical, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", lower):
                inferred_category = canonical
                matched_alias_words.update(alias.split())
                break
        if inferred_category:
            break

    # Brand inference
    inferred_brand: Optional[str] = None
    for brand in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(brand.lower())}\b", lower):
            inferred_brand = brand
            break

    # Tokenize remaining words into meaningful search keywords
    tokens = re.findall(r"[a-z0-9]+", cleaned)
    keywords: List[str] = []
    for tok in tokens:
        if tok in STOP_WORDS:
            continue
        if inferred_category and tok in matched_alias_words:
            # Keep specific terms like "macbook", "oled", "anc", "dashcam"
            if tok in {"macbook", "oled", "anc", "dashcam", "badminton", "racquet", "serum", "dal"}:
                keywords.append(tok)
            continue
        if tok not in keywords:
            keywords.append(tok)

    return ParsedSearchQuery(
        raw_query=text,
        keywords=keywords,
        inferred_category=inferred_category,
        inferred_brand=inferred_brand,
        inferred_min_price=min_price,
        inferred_max_price=max_price,
        inferred_min_rating=min_rating,
    )
