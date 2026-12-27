"""Natural-language query parser for universal shopping search."""

import re
from dataclasses import dataclass, field
from typing import List, Optional

from utils.product_filters import (
    explicitly_requests_accessory,
    extract_query_storage,
    is_gaming_laptop_query,
)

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
        "iphone", "pixel", "galaxy s", "galaxy a", "galaxy m", "galaxy f", "galaxy z",
        "oneplus", "redmi", "poco", "realme", "iqoo", "nothing phone",
    ],
    "Tablets": ["tablet", "tablets", "ipad", "galaxy tab", "redmi pad", "oneplus pad"],
    "Desktops": ["desktop", "desktops", "desktop computer", "all in one pc", "mini pc", "gaming pc"],
    "Laptops": ["laptop", "laptops", "notebook", "macbook", "ultrabook", "chromebook"],
    "Televisions": ["television", "televisions", "tv", "tvs", "smart tv", "oled tv", "qled tv", "bravia"],
    "Refrigerators": ["refrigerator", "refrigerators", "fridge", "fridges"],
    "Washing machines": ["washing machine", "washing machines", "washer", "washers"],
    "Air conditioners": ["air conditioner", "air conditioners", "split ac", "window ac", "inverter ac"],
    "Kitchen appliances": ["kitchen appliance", "kitchen appliances", "air fryer", "mixer grinder", "microwave", "induction cooktop", "coffee maker", "kettle", "toaster", "blender"],
    "Smartwatches": ["smartwatch", "smartwatches", "smart watch", "apple watch", "galaxy watch", "fitness band"],
    "Earbuds": ["earbuds", "airpods", "tws", "galaxy buds", "airdopes"],
    "Headphones": ["headphone", "headphones", "earphone", "earphones", "headset", "anc"],
    "Cameras": ["camera", "cameras", "dslr", "mirrorless", "gopro", "action camera"],
    "Shoes": ["running shoes", "walking shoes", "sports shoes", "shoes", "sneakers", "loafers", "sandals", "boots"],
    "Clothing": ["clothing", "t-shirt", "tshirt", "shirt", "jeans", "trousers", "kurta", "hoodie", "jacket", "dress", "saree"],
    "Fashion products": ["fashion", "apparel"],
    "Books": ["book", "books", "novel", "textbook"],
    "Beauty products": ["beauty", "serum", "skincare", "cosmetic", "cosmetics"],
    "Furniture": ["furniture", "chair", "desk", "sofa", "table"],
    "Grocery products": ["grocery", "groceries", "dal", "pantry", "rice", "snacks"],
    "Sports products": ["sports", "badminton", "racquet", "cricket", "fitness"],
    "Automotive products": ["automotive", "dashcam", "car", "bike", "helmet"],
}

KNOWN_BRANDS = [
    "OnePlus", "Samsung", "Apple", "Lenovo", "Sony", "LG", "Bosch", "Whirlpool", "IFB",
    "Voltas", "Daikin", "Blue Star", "Carrier", "Haier", "Godrej", "Panasonic", "Philips",
    "Bajaj", "Prestige", "Canon", "Nikon", "Fujifilm", "GoPro", "Sennheiser", "Marshall",
    "boAt", "Noise", "Fire-Boltt", "Amazfit", "Garmin", "Nike", "Adidas", "Puma", "Reebok",
    "Skechers", "O'Reilly Media", "Minimalist", "Green Soul", "Tata Sampann", "Yonex",
    "70mai", "Xiaomi", "Realme", "HP", "Dell", "Asus", "Acer", "MSI", "JBL", "Google",
    "Motorola", "Nothing", "Poco", "Redmi", "Vivo", "Oppo", "iQOO", "Lava", "TCL", "Hisense", "Vu",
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
    requested_accessory: Optional[str] = None
    is_gaming_laptop: bool = False
    inferred_storage: Optional[str] = None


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

    # Detect explicit accessory / peripheral intent BEFORE main-product categories
    # so "gaming mouse under 2000" or "laptop bag under 1500" is NOT forced into Laptops.
    requested_accessory = explicitly_requests_accessory(text)
    gaming_laptop_flag = is_gaming_laptop_query(text)
    inferred_storage = extract_query_storage(text)

    # Category inference (skip main-device category when user asked for an accessory)
    inferred_category: Optional[str] = None
    matched_alias_words: set[str] = set()
    if requested_accessory is None:
        if gaming_laptop_flag:
            inferred_category = "Laptops"
            matched_alias_words.update({"laptop", "laptops", "notebook", "notebooks"})
        else:
            for canonical, aliases in CATEGORY_ALIASES.items():
                for alias in aliases:
                    if re.search(rf"\b{re.escape(alias)}\b", lower):
                        inferred_category = canonical
                        # Keep specific model/brand tokens like "iphone", "pixel", "oneplus" as keywords!
                        if alias in {
                            "smartphone", "smartphones", "phone", "phones", "mobile", "mobiles", "5g phone",
                            "laptop", "laptops", "notebook", "ultrabook", "desktop", "desktops", "tablet", "tablets",
                            "television", "televisions", "tv", "tvs", "smart tv",
                            "refrigerator", "refrigerators", "fridge", "fridges",
                            "washing machine", "washing machines", "washer", "washers",
                            "air conditioner", "air conditioners", "kitchen appliance", "kitchen appliances",
                            "headphone", "headphones", "earphone", "earphones", "earbuds",
                            "smartwatch", "smartwatches", "smart watch", "camera", "cameras",
                            "shoes", "clothing", "fashion", "book", "books", "beauty", "furniture",
                            "grocery", "groceries", "sports", "automotive",
                        }:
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
    if inferred_brand is None and re.search(r"\b(?:iphone|macbook|ipad)\b", lower):
        inferred_brand = "Apple"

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
        requested_accessory=requested_accessory,
        is_gaming_laptop=gaming_laptop_flag,
        inferred_storage=inferred_storage,
    )
