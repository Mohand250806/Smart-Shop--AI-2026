"""Strict allowlist and normalization utilities for the 14 approved stores.

Only the following 14 stores may appear anywhere in SmartShop AI:
1. Amazon
2. Flipkart
3. Croma
4. Reliance Digital
5. Vijay Sales
6. Myntra
7. AJIO
8. Meesho
9. Nykaa
10. Tata CLiQ
11. JioMart
12. BigBasket
13. Zepto
14. Blinkit
"""

import re
from typing import Any, Dict, Iterable, List, Optional, Set
from urllib.parse import parse_qs, urlparse

# Known refurbished, pre-owned, C2C, or unverified resale marketplaces that must NEVER be accepted
_BLOCKED_RESELLER_RE = re.compile(
    r"\b(?:cashify|ovantica|fonezone|vlebazaar|sahivalue|budli|xtracover|controlz|"
    r"olx|quikr|refurb|refurbished|refab|renewed|pre[\s-]?owned|second[\s-]?hand|open[\s-]?box)\b",
    re.IGNORECASE,
)


def _unwrap_redirect_url(url: str) -> str:
    """Extract the direct target merchant URL when wrapped in a Google /url?q= redirect."""
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower().split(":")[0]
        if host in ("www.google.com", "google.com", "www.google.co.in", "google.co.in") and parsed.path == "/url":
            qs = parse_qs(parsed.query)
            target = (qs.get("q") or qs.get("url") or [None])[0]
            if target and str(target).startswith(("http://", "https://")):
                return str(target)
    except Exception:
        pass
    return url

# Exact 14 approved canonical stores
APPROVED_STORES: List[str] = [
    "Amazon",
    "Flipkart",
    "Croma",
    "Reliance Digital",
    "Vijay Sales",
    "Myntra",
    "AJIO",
    "Meesho",
    "Nykaa",
    "Tata CLiQ",
    "JioMart",
    "BigBasket",
    "Zepto",
    "Blinkit",
]

APPROVED_STORE_SET: Set[str] = set(APPROVED_STORES)

# SerpApi assigned stores (8 stores)
SERPAPI_ASSIGNED_STORES: List[str] = [
    "Croma",
    "Reliance Digital",
    "Vijay Sales",
    "Myntra",
    "Meesho",
    "Nykaa",
    "Tata CLiQ",
    "JioMart",
]
SERPAPI_STORE_SET: Set[str] = set(SERPAPI_ASSIGNED_STORES)

# DataBlue assigned stores (6 stores)
DATABLUE_ASSIGNED_STORES: List[str] = [
    "Amazon",
    "Flipkart",
    "AJIO",
    "BigBasket",
    "Zepto",
    "Blinkit",
]
DATABLUE_STORE_SET: Set[str] = set(DATABLUE_ASSIGNED_STORES)

# Mapping of normalized token variations to canonical store name
STORE_TOKEN_MAP: Dict[str, str] = {
    # Amazon
    "amazon": "Amazon",
    "amazonin": "Amazon",
    "amazonindia": "Amazon",
    "amazoncom": "Amazon",
    # Flipkart
    "flipkart": "Flipkart",
    "flipkartcom": "Flipkart",
    "shopsy": "Flipkart",
    "shopsybyflipkart": "Flipkart",
    # Croma
    "croma": "Croma",
    "cromacom": "Croma",
    "cromain": "Croma",
    "cromaretail": "Croma",
    "tatacroma": "Croma",
    # Reliance Digital
    "reliancedigital": "Reliance Digital",
    "reliancedigitalin": "Reliance Digital",
    "reliancedigitalretail": "Reliance Digital",
    "reliancedigitalstore": "Reliance Digital",
    # Vijay Sales
    "vijaysales": "Vijay Sales",
    "vijaysalescom": "Vijay Sales",
    "vijaysalesindia": "Vijay Sales",
    # Myntra
    "myntra": "Myntra",
    "myntracom": "Myntra",
    # AJIO
    "ajio": "AJIO",
    "ajiocom": "AJIO",
    "ajioluxe": "AJIO",
    # Meesho
    "meesho": "Meesho",
    "meeshocom": "Meesho",
    # Nykaa
    "nykaa": "Nykaa",
    "nykaacom": "Nykaa",
    "nykaafashion": "Nykaa",
    "nykaabeauty": "Nykaa",
    "nykaaman": "Nykaa",
    # Tata CLiQ
    "tatacliq": "Tata CLiQ",
    "tatacliqcom": "Tata CLiQ",
    "tatacliqluxury": "Tata CLiQ",
    "tatacliqpalette": "Tata CLiQ",
    # JioMart
    "jiomart": "JioMart",
    "jiomartcom": "JioMart",
    "jiomartdigital": "JioMart",
    "jiomartelectronic": "JioMart",
    "jiomartelectronics": "JioMart",
    "jiomartgrocery": "JioMart",
    # BigBasket
    "bigbasket": "BigBasket",
    "bigbasketcom": "BigBasket",
    "bbdaily": "BigBasket",
    # Zepto
    "zepto": "Zepto",
    "zeptocom": "Zepto",
    "zeptonow": "Zepto",
    "zeptonowcom": "Zepto",
    # Blinkit
    "blinkit": "Blinkit",
    "blinkitcom": "Blinkit",
    "grofers": "Blinkit",
    "groferscom": "Blinkit",
}

# Domain mapping for URL-based identification
STORE_DOMAIN_MAP: Dict[str, str] = {
    "amazon.in": "Amazon",
    "amazon.com": "Amazon",
    "flipkart.com": "Flipkart",
    "shopsy.in": "Flipkart",
    "croma.com": "Croma",
    "croma.in": "Croma",
    "reliancedigital.in": "Reliance Digital",
    "vijaysales.com": "Vijay Sales",
    "myntra.com": "Myntra",
    "ajio.com": "AJIO",
    "meesho.com": "Meesho",
    "nykaa.com": "Nykaa",
    "nykaafashion.com": "Nykaa",
    "tatacliq.com": "Tata CLiQ",
    "jiomart.com": "JioMart",
    "bigbasket.com": "BigBasket",
    "zeptonow.com": "Zepto",
    "zepto.com": "Zepto",
    "blinkit.com": "Blinkit",
    "grofers.com": "Blinkit",
}

# Strict regex patterns for boundary-aware matching
STORE_PATTERNS = [
    (re.compile(r"\bamazon(?:\s*(?:india|\.in|in|com))?\b", re.IGNORECASE), "Amazon"),
    (re.compile(r"\b(?:flipkart(?:\.com)?|shopsy(?:\s*by\s*flipkart)?)\b", re.IGNORECASE), "Flipkart"),
    (re.compile(r"\bcroma(?:\.com)?\b", re.IGNORECASE), "Croma"),
    (re.compile(r"\breliance\s*digital(?:\.in)?\b", re.IGNORECASE), "Reliance Digital"),
    (re.compile(r"\bvijay\s*sales(?:\.com)?\b", re.IGNORECASE), "Vijay Sales"),
    (re.compile(r"\bmyntra(?:\.com)?\b", re.IGNORECASE), "Myntra"),
    (re.compile(r"\bajio(?:\.com|luxe)?\b", re.IGNORECASE), "AJIO"),
    (re.compile(r"\bmeesho(?:\.com)?\b", re.IGNORECASE), "Meesho"),
    (re.compile(r"\bnykaa(?:\.com|\s*(?:fashion|beauty|man))?\b", re.IGNORECASE), "Nykaa"),
    (re.compile(r"\btata\s*cliq(?:\.com|\s*luxury|\s*palette)?\b", re.IGNORECASE), "Tata CLiQ"),
    (re.compile(r"\bjio\s*mart(?:\.com|\s*electronics?|\s*grocery)?\b", re.IGNORECASE), "JioMart"),
    (re.compile(r"\b(?:big\s*basket(?:\.com)?|bbdaily)\b", re.IGNORECASE), "BigBasket"),
    (re.compile(r"\bzepto(?:\.com|now)?\b", re.IGNORECASE), "Zepto"),
    (re.compile(r"\b(?:blinkit(?:\.com)?|grofers(?:\.com)?)\b", re.IGNORECASE), "Blinkit"),
]


def normalize_approved_store(raw_name: Optional[str], url: Optional[str] = None) -> Optional[str]:
    """
    Match and normalize a store name to one of the 14 approved canonical stores.
    Returns the canonical store name (e.g. 'Amazon', 'Flipkart') if approved.
    Returns None if unapproved, unknown, or unrecognized.
    """
    source = (raw_name or "").strip()
    if not source and not url:
        return None

    clean_url = _unwrap_redirect_url(url) if url else None

    # 0. Explicitly reject known refurbished, pre-owned, and unverified resale marketplaces
    if source and _BLOCKED_RESELLER_RE.search(source):
        return None
    if clean_url and _BLOCKED_RESELLER_RE.search(clean_url):
        return None

    # 1. Clean token lookup (strip spaces and punctuation)
    token = re.sub(r"[^\w]", "", source.lower())
    if token in STORE_TOKEN_MAP:
        return STORE_TOKEN_MAP[token]

    # 2. Direct regex pattern lookup
    if source:
        for pattern, canonical in STORE_PATTERNS:
            if pattern.search(source):
                return canonical

    # 3. URL domain extraction fallback (direct host or exact subdomain only)
    if clean_url:
        try:
            parsed = urlparse(clean_url)
            netloc = parsed.netloc.lower()
            host = netloc.split(":")[0]
            for domain_suffix, canonical in STORE_DOMAIN_MAP.items():
                if host == domain_suffix or host.endswith("." + domain_suffix):
                    return canonical
        except Exception:
            pass

    return None


def is_approved_store(store_name: Optional[str], url: Optional[str] = None) -> bool:
    """Return True if the store is in the approved allowlist, False otherwise."""
    return normalize_approved_store(store_name, url=url) is not None


def is_serpapi_assigned_store(store_name: Optional[str], url: Optional[str] = None) -> bool:
    """Return True if the store is assigned to SerpApi (Croma, Reliance Digital, Vijay Sales, etc.)."""
    canonical = normalize_approved_store(store_name, url=url)
    return canonical in SERPAPI_STORE_SET if canonical else False


def is_datablue_assigned_store(store_name: Optional[str], url: Optional[str] = None) -> bool:
    """Return True if the store is assigned to DataBlue (Amazon, Flipkart, AJIO, BigBasket, Zepto, Blinkit)."""
    canonical = normalize_approved_store(store_name, url=url)
    return canonical in DATABLUE_STORE_SET if canonical else False
