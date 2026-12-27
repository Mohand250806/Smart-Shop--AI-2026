"""Shared strict product-type matching, accessory exclusion, and canonical variant key utilities.

Used across search NLP, database catalog search, dual-provider orchestrator,
recommendation engine, and Shopping Copilot context so category contamination
and variant-split duplicates cannot occur at any layer.
"""

import re
from typing import Dict, List, Optional, Set, Tuple

# Explicit accessory / peripheral types mapped to regex patterns that identify them
# in BOTH user queries (intentional accessory searches) and product titles.
ACCESSORY_TYPE_PATTERNS: Dict[str, re.Pattern] = {
    "mousepad": re.compile(r"\b(?:mouse\s*pads?|mousepads?|desk\s*mats?|gaming\s*mats?|speed\s*pads?)\b", re.IGNORECASE),
    "mouse": re.compile(r"\b(?:gaming\s+)?(?:mouse|mice)\b", re.IGNORECASE),
    "keyboard": re.compile(r"\b(?:gaming\s+|mechanical\s+)?keyboards?\b", re.IGNORECASE),
    "controller": re.compile(r"\b(?:game\s*controllers?|gaming\s+controllers?|controllers?|gamepads?|joysticks?)\b", re.IGNORECASE),
    "bag": re.compile(r"\b(?:backpacks?|laptop\s+bags?|messenger\s+bags?|tote\s+bags?|sleeves?|carry\s+bags?|briefcases?|pouches?|folios?|bags?)\b", re.IGNORECASE),
    "stand": re.compile(r"\b(?:laptop\s+stands?|phone\s+stands?|mobile\s+stands?|risers?|holders?|mounts?|tripods?|gimbals?|cooling\s+pads?|coolers?)\b", re.IGNORECASE),
    "case": re.compile(r"\b(?:back\s+covers?|phone\s+cases?|mobile\s+cases?|flip\s+covers?|silicone\s+cases?|clear\s+cases?|armor\s+cases?|bumper\s+cases?|laptop\s+covers?|keyboard\s+covers?|hard\s+shell\s+cases?|cases?|covers?)\b", re.IGNORECASE),
    "protector": re.compile(r"\b(?:tempered\s+glass|screen\s+protectors?|screen\s+guards?|lens\s+protectors?|privacy\s+filters?|skins?|decals?|stickers?)\b", re.IGNORECASE),
    "charger": re.compile(r"\b(?:chargers?|charging\s+adapters?|power\s+adapters?|wall\s+adapters?|travel\s+adapters?|magsafe\s+chargers?|wireless\s+chargers?|charging\s+cables?|data\s+cables?|usb\s+cables?|cables?|power\s+banks?|usb\s+hubs?|docking\s+stations?|docks?|dongles?)\b", re.IGNORECASE),
    "strap": re.compile(r"\b(?:watch\s+straps?|watch\s+bands?|replacement\s+straps?|replacement\s+bands?|ear\s*tips?|ear\s*pads?|headset\s+stands?)\b", re.IGNORECASE),
    "cleaning": re.compile(r"\b(?:cleaning\s+kits?|screen\s+cleaners?|dust\s+blowers?|microfiber\s+cloths?)\b", re.IGNORECASE),
    "chair": re.compile(r"\b(?:gaming\s+chairs?|office\s+chairs?|ergonomic\s+chairs?|chairs?)\b", re.IGNORECASE),
    "desk": re.compile(r"\b(?:gaming\s+desks?|laptop\s+tables?|study\s+tables?|bed\s+tables?|desks?)\b", re.IGNORECASE),
    "monitor": re.compile(r"\b(?:gaming\s+monitors?|monitors?)\b", re.IGNORECASE),
}

# Unambiguous strong accessory phrases that ALWAYS disqualify a listing from being
# a main smartphone/laptop/TV/appliance (unless the user explicitly searched for it).
_STRONG_ACCESSORY_RE = re.compile(
    r"\b("
    r"backpacks?|laptop\s+bags?|messenger\s+bags?|carry\s+bags?|briefcases?|sleeves?|pouches?|folios?|"
    r"laptop\s+stands?|mobile\s+stands?|phone\s+stands?|notebook\s+stands?|risers?|cooling\s+pads?|"
    r"laptop\s+tables?|bed\s+tables?|study\s+tables?|"
    r"mouse\s*pads?|mousepads?|desk\s*mats?|gaming\s*mats?|"
    r"gamepads?|joysticks?|gaming\s+controllers?|wireless\s+controllers?|usb\s+controllers?|ps5\s+controllers?|xbox\s+controllers?|"
    r"tempered\s+glass|screen\s+protectors?|screen\s+guards?|lens\s+protectors?|privacy\s+filters?|"
    r"back\s+covers?|flip\s+covers?|case\s+covers?|cover\s+cases?|phone\s+cases?|mobile\s+cases?|silicone\s+cases?|bumper\s+cases?|hard\s+cases?|protective\s+cases?|shockproof\s+cases?|leather\s+cases?|tpu\s+cases?|wallet\s+cases?|magsafe\s+cases?|transparent\s+cases?|matte\s+cases?|soft\s+cases?|clear\s+cases?|armor\s+cases?|hard\s+shell\s+cases?|laptop\s+covers?|laptop\s+skins?|keyboard\s+covers?|"
    r"decals?|stickers?|cleaning\s+kits?|screen\s+cleaners?|"
    r"usb\s+hubs?|docking\s+stations?|dongles?|charging\s+cables?|data\s+cables?|braided\s+cables?|"
    r"wall\s+chargers?|car\s+chargers?|fast\s+chargers?|travel\s+chargers?|wireless\s+chargers?|magsafe\s+chargers?|gan\s+chargers?|"
    r"charger\s+adapters?|charging\s+adapters?|power\s+adapters?|wall\s+adapters?|travel\s+adapters?|car\s+adapters?|usb\s+adapters?|power\s+bricks?|"
    r"power\s+banks?|charging\s+docks?|"
    r"watch\s+straps?|replacement\s+straps?|ear\s*tips?|ear\s*pads?|headset\s+stands?|"
    r"gaming\s+chairs?|office\s+chairs?|ergonomic\s+chairs?|gaming\s+desks?|desk\s+blotters?|writing\s+pads?|ring\s+lights?|tripods?|selfie\s+sticks?|"
    r"finger\s+sleeves?|mobile\s+triggers?|gaming\s+accessory\s+kits?|handheld\s+(?:game|gaming)\s+consoles?|retro\s+handheld|video\s+game\s+consoles?|game\s+consoles?|"
    r"washing\s+machine\s+covers?|washer\s+covers?|fridge\s+covers?|refrigerator\s+covers?|appliance\s+stands?|drain\s+hoses?|inlet\s+hoses?|"
    r"laptop\s+chargers?|replacement\s+battery|replacement\s+screen|replacement\s+keyboard|replacement\s+keycaps"
    r")\b",
    re.IGNORECASE,
)

# Standalone peripheral nouns that indicate a peripheral when NOT part of a laptop/PC bundle
_PERIPHERAL_NOUN_RE = re.compile(
    r"\b(gaming\s+mouse|wireless\s+mouse|wired\s+mouse|optical\s+mouse|bluetooth\s+mouse|usb\s+mouse|mouse|mice|"
    r"mechanical\s+keyboard|gaming\s+keyboard|wireless\s+keyboard|bluetooth\s+keyboard|keyboard|keyboard\s+(?:and|&|\+)\s+mouse\s+combo|controllers?|gamepads?)\b",
    re.IGNORECASE,
)

# Phrases indicating an item is an accessory *for* a main device (e.g. "Stand for MacBook", "Cover compatible with iPhone 17")
_FOR_DEVICE_RE = re.compile(
    r"\b(?:compatible\s+(?:with|for)|designed\s+for|suitable\s+for|fits|for)\s+"
    r"(?:all\s+)?(?:apple\s+|samsung\s+|hp\s+|dell\s+|lenovo\s+|asus\s+|acer\s+|msi\s+|macbook\s+|iphone\s+|galaxy\s+|oneplus\s+)?"
    r"(?:laptops?|notebooks?|macbooks?|iphones?|smartphones?|phones?|mobiles?|tablets?|ipads?|tvs?|televisions?|headphones?|earbuds?|consoles?|ps5|xbox|pc)\b",
    re.IGNORECASE,
)

_FREE_BUNDLE_GIFT_RE = re.compile(
    r"(?:\bwith\s+free\b|\bfree\b|\bincluded\b|\+\s*free\b|\bgift\b).{0,25}\b(?:bag|backpack|mouse|keyboard|stand|sleeve|case|cover|charger)\b",
    re.IGNORECASE,
)

_MAIN_LAPTOP_RE = re.compile(
    r"\b(?:laptops?|notebooks?|macbooks?|ultrabooks?|chromebooks?|thinkpads?|zenbooks?|vivobooks?|ideapads?|"
    r"(?:hp\s+)?pavilion|(?:hp\s+)?envy|hp\s+spectre|hp\s+omen|hp\s+victus|dell\s+inspiron|dell\s+latitude|dell\s+xps|dell\s+vostro|"
    r"inspiron|latitude|vostro|loq|legion|rog|tuf|nitro|predator|aspire|swift|katana|cyborg|stealth|alienware)\b",
    re.IGNORECASE,
)

_LAPTOP_HARDWARE_RE = re.compile(
    r"\b(?:intel\s+core|core\s+i[3579]|core\s+ultra|ryzen\s+[3579]|apple\s+m[1-5]|m[1-5]\s+(?:pro|max|chip)|snapdragon\s+x|"
    r"rtx\s*\d{4}|gtx\s*\d{4}|radeon\s*rx|ddr[45]|nvme\s+ssd|ssd|windows\s*1[01]|macos|dos|ubuntu|chrome\s*os|"
    r"1[3-8](?:\.\d)?\s*(?:inch|\"|-inch)|fhd|wuxga|oled\s+display|ips\s+display|\d{2,3}\s*wh|\d{2,3}gb\s*ram)\b",
    re.IGNORECASE,
)

_GAMING_LAPTOP_RE = re.compile(
    r"\b(?:gaming|rtx\s*\d{4}|gtx\s*\d{4}|radeon\s*rx\s*\d{4}|loq|legion|rog|strix|zephyrus|tuf|nitro|predator|helios|"
    r"omen|victus|katana|cyborg|stealth|raider|vector|alienware|144\s*hz|165\s*hz|240\s*hz|300\s*hz|hx\b|hs\b)\b",
    re.IGNORECASE,
)

_MAIN_PHONE_RE = re.compile(
    r"\b(?:smartphones?|mobile\s+phones?|phones?|mobiles?|iphones?|galaxy\s+[sazmf]\d+|pixel\s+\d+|oneplus\s+\w+|"
    r"redmi\s+\w+|poco\s+\w+|realme\s+\w+|vivo\s+\w+|oppo\s+\w+|iqoo\s+\w+|nothing\s+phone|moto(?:rola)?\s+\w+|"
    r"xiaomi\s+\d+|lava\s+\w+|nokia\s+\w+|honor\s+\w+|infinix\s+\w+|tecno\s+\w+)\b",
    re.IGNORECASE,
)

_PHONE_EXCLUDE_RE = re.compile(
    r"\b(?:smart\s*watch(?:es)?|earbuds?|airpods?|headphones?|neckbands?|speakers?|power\s*banks?|tablets?|ipads?|galaxy\s+tab|redmi\s+pad|oneplus\s+pad|laptops?|macbooks?|tvs?|televisions?|refrigerators?|fridges?|washing\s+machines?)\b",
    re.IGNORECASE,
)

_WASHING_MACHINE_RE = re.compile(
    r"\b(?:washing\s+machines?|washers?|front\s+load|top\s+load|semi[\s-]?automatic|fully[\s-]?automatic)\b",
    re.IGNORECASE,
)

_WASHING_MACHINE_EXCLUDE_RE = re.compile(
    r"\b(?:refrigerators?|fridges?|dishwashers?|microwaves?|air\s+conditioners?|ac\b|covers?|stands?|trolleys?|bases?|rollers?|hoses?|pipes?|detergents?|liquids?|powders?|tablets?|descalers?|lint\s+filters?|bags?|trays?|mats?|pressure\s+washers?|car\s+washers?|mini\s+washers?\s+toy|toy\s+washing)\b",
    re.IGNORECASE,
)

_REFRIGERATOR_RE = re.compile(
    r"\b(?:refrigerators?|fridges?|double\s+door|single\s+door|side[\s-]?by[\s-]?side|frost[\s-]?free|direct\s+cool|mini\s+fridge|convertible\s+freezer|deep\s+freezer)\b",
    re.IGNORECASE,
)

_REFRIGERATOR_EXCLUDE_RE = re.compile(
    r"\b(?:washing\s+machines?|washers?|dishwashers?|microwaves?|air\s+conditioners?|water\s+purifiers?|covers?|stands?|trolleys?|trays?|organizers?|baskets?|mats?|bottles?|magnets?|stickers?|deodorizers?|filters?|water\s+dispensers?|air\s+coolers?|toy\s+fridge)\b",
    re.IGNORECASE,
)

_TELEVISION_RE = re.compile(
    r"\b(?:televisions?|smart\s*tvs?|led\s*tvs?|oled\s*tvs?|qled\s*tvs?|mini[\s-]?led\s*tvs?|uhd\s*tvs?|4k\s*tvs?|google\s*tvs?|android\s*tvs?|\d{2}[\s-]*(?:inch|\")\s*(?:4k|uhd|fhd|hd|oled|qled|led|smart)?\s*tv)\b",
    re.IGNORECASE,
)

_TELEVISION_EXCLUDE_RE = re.compile(
    r"\b(?:wall\s+mounts?|tv\s+mounts?|tv\s+stands?|tv\s+units?|tv\s+cabinets?|remotes?|covers?|screen\s+guards?|screen\s+protectors?|cables?|hdmi\s+cables?|set[\s-]?top\s+box|fire\s+tv\s+stick|streaming\s+stick|soundbars?|speakers?)\b",
    re.IGNORECASE,
)

_HEADPHONE_RE = re.compile(
    r"\b(?:headphones?|headsets?|earphones?|earbuds?|neckbands?|airpods?|tws\b|over[\s-]?ear|on[\s-]?ear|in[\s-]?ear\s+(?:earphones?|earbuds?|monitors?|headphones?))\b",
    re.IGNORECASE,
)

_HEADPHONE_EXCLUDE_RE = re.compile(
    r"\b(?:cases?|covers?|pouches?|ear\s*tips?|ear\s*pads?|headset\s+stands?|headphone\s+stands?|cables?|adapters?|splitters?|smartphones?|phones?|mobiles?|laptops?|televisions?|refrigerators?|washing\s+machines?)\b",
    re.IGNORECASE,
)

# Refurbished / pre-owned / second-hand exclusion pattern (shared across all providers & search)
REFURBISHED_PRODUCT_RE = re.compile(
    r"\b(?:refurbished|refab|renewed|pre[\s-]?owned|second[\s-]?hand|open[\s-]?box|unboxed|used\s+condition|a\+\s+condition)\b",
    re.IGNORECASE,
)


def is_refurbished_product(title: str) -> bool:
    """Return True if a listing title indicates a refurbished, renewed, pre-owned, or used product."""
    return bool(REFURBISHED_PRODUCT_RE.search(title or ""))


_DESKTOP_RE = re.compile(
    r"\b(?:desktops?|all[\s-]?in[\s-]?one\s*(?:pc|desktop)?|mini\s+pc|gaming\s+pc|tower\s+pc|workstation\s+pc|imac|mac\s+mini|mac\s+studio)\b",
    re.IGNORECASE,
)

_TABLET_RE = re.compile(
    r"\b(?:ipads?|tablets?|galaxy\s+tab|redmi\s+pad|oneplus\s+pad|xiaomi\s+pad|lenovo\s+tab|realme\s+pad|honor\s+pad)\b",
    re.IGNORECASE,
)

_AC_RE = re.compile(
    r"\b(?:air\s+conditioners?|split\s+ac|window\s+ac|inverter\s+ac|portable\s+ac|\d(?:\.\d)?\s*ton\s+.*?\bac\b)\b",
    re.IGNORECASE,
)
_AC_EXCLUDE_RE = re.compile(
    r"\b(?:covers?|remotes?|stands?|brackets?|stabilizers?|air\s+coolers?|desk\s+coolers?|mini\s+coolers?|pipes?|filters?|cleaning)\b",
    re.IGNORECASE,
)

_EARBUDS_RE = re.compile(
    r"\b(?:earbuds?|airpods?|tws\b|true\s+wireless|galaxy\s+buds|pixel\s+buds|oneplus\s+buds|airdopes|in[\s-]?ear\s+wireless)\b",
    re.IGNORECASE,
)

_SMARTWATCH_RE = re.compile(
    r"\b(?:smart\s*watch(?:es)?|apple\s+watch|galaxy\s+watch|pixel\s+watch|fitness\s+(?:band|tracker)|watch\s+ultra|watch\s+series\s+\d+)\b",
    re.IGNORECASE,
)
_SMARTWATCH_EXCLUDE_RE = re.compile(
    r"\b(?:straps?|bands?|cases?|covers?|bumper|screen\s+(?:guards?|protectors?)|tempered\s+glass|chargers?|charging\s+cables?|docks?|stands?)\b",
    re.IGNORECASE,
)

_SHOES_RE = re.compile(
    r"\b(?:running\s+shoes?|walking\s+shoes?|sports?\s+shoes?|training\s+shoes?|casual\s+shoes?|formal\s+shoes?|basketball\s+shoes?|football\s+shoes?|sneakers?|loafers?|boots?|sandals?|slippers?|sliders?|shoes?)\b",
    re.IGNORECASE,
)
_SHOES_EXCLUDE_RE = re.compile(
    r"\b(?:laces?|shoe\s*laces?|socks?|insoles?|polish|cleaners?|brushes?|racks?|organizers?|bags?|boxes?|trees?|horns?|deodorizers?|protector\s+spray)\b",
    re.IGNORECASE,
)

_CLOTHING_RE = re.compile(
    r"\b(?:t[\s-]?shirts?|shirts?|jeans?|trousers?|pants?|kurtas?|kurtis?|sarees?|dresses?|hoodies?|sweatshirts?|jackets?|blazers?|shorts?|leggings?|joggers?|track\s*pants?|sweaters?|tops?|skirts?|clothing|apparel)\b",
    re.IGNORECASE,
)

_CAMERA_RE = re.compile(
    r"\b(?:dslr|mirrorless|digital\s+cameras?|action\s+cameras?|instant\s+cameras?|vlogging\s+cameras?|gopro|eos\s+r\d+|alpha\s+a\d+|z\d+\s+mirrorless|cameras?)\b",
    re.IGNORECASE,
)
_CAMERA_EXCLUDE_RE = re.compile(
    r"\b(?:phone|mobile|smartphone|iphone|galaxy|redmi|poco|oneplus|vivo|oppo|laptop|webcam|cctv|security\s+camera|dash\s*cam|tripods?|bags?|cases?|straps?|lenses?\s+cap|screen\s+protectors?|gimbals?|memory\s+cards?|sd\s+cards?|batteries|chargers?)\b",
    re.IGNORECASE,
)

_KITCHEN_RE = re.compile(
    r"\b(?:mixer\s+grinders?|air\s+fryers?|microwave\s+ovens?|microwaves?|induction\s+cooktops?|toasters?|electric\s+kettles?|kettles?|blenders?|coffee\s+makers?|espresso\s+machines?|rice\s+cookers?|juicers?|food\s+processors?|otg\s+ovens?|hand\s+mixers?|sandwich\s+makers?|pressure\s+cookers?|chimneys?|dishwashers?|water\s+purifiers?)\b",
    re.IGNORECASE,
)
_KITCHEN_EXCLUDE_RE = re.compile(
    r"\b(?:covers?|stands?|trolleys?|jars?\s+only|replacement\s+jars?|blades?\s+only|lids?\s+only|cleaning|mats?|rack)\b",
    re.IGNORECASE,
)

_CATEGORY_CANONICAL_MAP: Dict[str, str] = {
    "smartphone": "Smartphones",
    "smartphones": "Smartphones",
    "smart phone": "Smartphones",
    "smart phones": "Smartphones",
    "mobile": "Smartphones",
    "mobiles": "Smartphones",
    "mobile phone": "Smartphones",
    "mobile phones": "Smartphones",
    "phone": "Smartphones",
    "phones": "Smartphones",
    "handset": "Smartphones",
    "handsets": "Smartphones",
    "laptop": "Laptops",
    "laptops": "Laptops",
    "notebook": "Laptops",
    "notebooks": "Laptops",
    "ultrabook": "Laptops",
    "ultrabooks": "Laptops",
    "computers": "Laptops",
    "desktop": "Desktops",
    "desktops": "Desktops",
    "desktop computer": "Desktops",
    "desktop computers": "Desktops",
    "all in one pc": "Desktops",
    "mini pc": "Desktops",
    "gaming pc": "Desktops",
    "pc": "Desktops",
    "television": "Televisions",
    "televisions": "Televisions",
    "tv": "Televisions",
    "tvs": "Televisions",
    "smart tv": "Televisions",
    "smart tvs": "Televisions",
    "refrigerator": "Refrigerators",
    "refrigerators": "Refrigerators",
    "fridge": "Refrigerators",
    "fridges": "Refrigerators",
    "washing machine": "Washing machines",
    "washing machines": "Washing machines",
    "washer": "Washing machines",
    "washers": "Washing machines",
    "air conditioner": "Air conditioners",
    "air conditioners": "Air conditioners",
    "ac": "Air conditioners",
    "split ac": "Air conditioners",
    "window ac": "Air conditioners",
    "headphone": "Headphones",
    "headphones": "Headphones",
    "earphone": "Headphones",
    "earphones": "Headphones",
    "audio": "Headphones",
    "earbud": "Earbuds",
    "earbuds": "Earbuds",
    "tws": "Earbuds",
    "airpods": "Earbuds",
    "smartwatch": "Smartwatches",
    "smartwatches": "Smartwatches",
    "smart watch": "Smartwatches",
    "smart watches": "Smartwatches",
    "shoe": "Shoes",
    "shoes": "Shoes",
    "sneaker": "Shoes",
    "sneakers": "Shoes",
    "footwear": "Shoes",
    "clothing": "Clothing",
    "clothes": "Clothing",
    "apparel": "Clothing",
    "camera": "Cameras",
    "cameras": "Cameras",
    "dslr": "Cameras",
    "mirrorless": "Cameras",
    "kitchen appliance": "Kitchen appliances",
    "kitchen appliances": "Kitchen appliances",
    "kitchen": "Kitchen appliances",
    "home appliance": "Home Appliances",
    "home appliances": "Home Appliances",
    "appliances": "Home Appliances",
    "fashion": "Fashion products",
    "fashion product": "Fashion products",
    "fashion products": "Fashion products",
    "clothing": "Fashion products",
    "apparel": "Fashion products",
    "book": "Books",
    "books": "Books",
    "beauty": "Beauty products",
    "beauty product": "Beauty products",
    "beauty products": "Beauty products",
    "skincare": "Beauty products",
    "cosmetics": "Beauty products",
    "furniture": "Furniture",
    "grocery": "Grocery products",
    "groceries": "Grocery products",
    "grocery product": "Grocery products",
    "grocery products": "Grocery products",
    "sport": "Sports products",
    "sports": "Sports products",
    "sports product": "Sports products",
    "sports products": "Sports products",
    "fitness": "Sports products",
    "automotive": "Automotive products",
    "automotive product": "Automotive products",
    "automotive products": "Automotive products",
    "tablet": "Tablets",
    "tablets": "Tablets",
    "electronics": "Electronics",
    "general": "General",
}


def normalize_category_name(raw_category: Optional[str]) -> Optional[str]:
    """Normalize category casing, whitespace, pluralization, and aliases."""
    if not raw_category:
        return None
    cleaned = re.sub(r"\s+", " ", raw_category.strip()).lower()
    if not cleaned or cleaned == "all":
        return None
    return _CATEGORY_CANONICAL_MAP.get(cleaned, raw_category.strip())


def is_washing_machine_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True strictly for washing machines (never refrigerators, covers, stands, or hoses)."""
    t = title or ""
    if not t.strip():
        return False
    if _WASHING_MACHINE_EXCLUDE_RE.search(t):
        return False
    if _WASHING_MACHINE_RE.search(t):
        return True
    return False


def is_refrigerator_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True strictly for refrigerators/fridges (never washing machines, covers, or trays)."""
    t = title or ""
    if not t.strip():
        return False
    if _REFRIGERATOR_EXCLUDE_RE.search(t):
        return False
    if _REFRIGERATOR_RE.search(t):
        return True
    return False


def is_television_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True strictly for televisions (never mounts, remotes, stands, or cables)."""
    t = title or ""
    if not t.strip() or is_accessory_product(t, category):
        return False
    if _TELEVISION_EXCLUDE_RE.search(t):
        return False
    return bool(_TELEVISION_RE.search(t))


def is_headphone_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True strictly for headphones/earphones/earbuds (never cases, ear tips, or stands)."""
    t = title or ""
    if not t.strip() or is_accessory_product(t, category):
        return False
    if _HEADPHONE_EXCLUDE_RE.search(t):
        return False
    return bool(_HEADPHONE_RE.search(t))


def is_desktop_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or is_accessory_product(t, category):
        return False
    if re.search(r"\b(?:laptops?|notebooks?|macbooks?|chromebooks?|ultrabooks?)\b", t, re.IGNORECASE):
        return False
    return bool(_DESKTOP_RE.search(t))


def is_tablet_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or is_accessory_product(t, category):
        return False
    return bool(_TABLET_RE.search(t))


def is_air_conditioner_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or _AC_EXCLUDE_RE.search(t):
        return False
    return bool(_AC_RE.search(t))


def is_earbuds_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or is_accessory_product(t, category) or _HEADPHONE_EXCLUDE_RE.search(t):
        return False
    return bool(_EARBUDS_RE.search(t))


def is_smartwatch_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or _SMARTWATCH_EXCLUDE_RE.search(t):
        return False
    if re.search(r"\b(?:smartphones?|mobile\s+phones?|laptops?|iphones?)\b", t, re.IGNORECASE):
        return False
    return bool(_SMARTWATCH_RE.search(t))


def is_shoes_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or _SHOES_EXCLUDE_RE.search(t):
        return False
    return bool(_SHOES_RE.search(t))


def is_clothing_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or is_accessory_product(t, category):
        return False
    return bool(_CLOTHING_RE.search(t))


def is_camera_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or _CAMERA_EXCLUDE_RE.search(t):
        return False
    return bool(_CAMERA_RE.search(t))


def is_kitchen_appliance_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    t = title or ""
    if not t.strip() or _KITCHEN_EXCLUDE_RE.search(t):
        return False
    return bool(_KITCHEN_RE.search(t))


def infer_canonical_category(
    title: str,
    provider_category: Optional[str] = None,
    fallback_category: Optional[str] = None,
) -> str:
    """Classify a product by its *actual* title/type instead of blindly copying the user's filter."""
    t = (title or "").strip()
    norm_prov = normalize_category_name(provider_category)
    norm_fallback = normalize_category_name(fallback_category)

    # Strong device-type checks ALWAYS win over generic/wrong provider or search-filter labels
    if is_washing_machine_product(t):
        return "Washing machines"
    if is_refrigerator_product(t):
        return "Refrigerators"
    if is_air_conditioner_product(t):
        return "Air conditioners"
    if is_kitchen_appliance_product(t):
        return "Kitchen appliances"
    if is_television_product(t):
        return "Televisions"
    if is_smartwatch_product(t):
        return "Smartwatches"
    if is_earbuds_product(t):
        return "Earbuds"
    if is_headphone_product(t):
        return "Headphones"
    if is_camera_product(t):
        return "Cameras"
    if is_desktop_product(t):
        return "Desktops"
    if is_laptop_product(t):
        return "Laptops"
    if is_tablet_product(t):
        return "Tablets"
    if is_smartphone_product(t):
        return "Smartphones"
    if is_shoes_product(t):
        return "Shoes"
    if is_clothing_product(t):
        return "Clothing"
    if re.search(r"\b(?:gaming\s+chairs?|office\s+chairs?|ergonomic\s+chairs?|study\s+tables?|office\s+desks?)\b", t, re.IGNORECASE):
        return "Furniture"
    if re.search(r"\b(?:activity\s+book|worksheets?|paperback|hardcover|novel|textbook|colouring\s+book|coloring\s+book)\b", t, re.IGNORECASE):
        return "Books"
    if is_accessory_product(t):
        return "Accessories"

    if norm_prov and norm_prov not in ("General", "Electronics", "Home Appliances", "Handset"):
        return norm_prov
    if norm_fallback and norm_fallback not in ("All", "General"):
        # Never blindly stamp a strict main-device category onto an unrecognized item
        if norm_fallback in (
            "Laptops", "Desktops", "Smartphones", "Tablets", "Washing machines",
            "Refrigerators", "Air conditioners", "Kitchen appliances",
            "Televisions", "Headphones", "Earbuds", "Smartwatches", "Cameras",
            "Shoes", "Clothing",
        ):
            return norm_prov or "General"
        return norm_fallback
    return norm_prov or "General"

# Color list sorted longest-first so multi-word colors match before generic ones
VARIANT_COLORS: List[str] = [
    "titanium black", "titanium gray", "titanium grey", "titanium violet", "titanium yellow",
    "natural titanium", "desert titanium", "white titanium", "black titanium",
    "phantom black", "phantom titanium", "cosmic orange", "mist blue", "deep blue",
    "ultramarine", "glacier green", "cosmic silver", "heritage indigo", "ice blue",
    "sierra blue", "pacific blue", "alpine green", "space black", "space gray", "space grey",
    "midnight", "starlight", "graphite", "obsidian", "porcelain", "bay", "mint",
    "lavender", "sage", "teal", "coral", "cream", "bronze", "burgundy", "maroon",
    "silver", "gold", "blue", "green", "red", "purple", "pink", "white", "black",
    "navy", "yellow", "orange", "gray", "grey", "beige", "brown", "violet", "indigo",
]

# Device tier tokens that MUST be preserved so distinct models never merge
_TIER_TOKENS: Set[str] = {
    "pro", "max", "plus", "ultra", "air", "mini", "lite", "fe", "se", "edge",
    "fold", "flip", "slim", "neo", "turbo", "gt", "note", "prime", "play",
    "16e", "17e", "15e", "s", "x", "z",
}

_KNOWN_BRAND_WORDS: Set[str] = {
    "apple", "samsung", "oneplus", "xiaomi", "redmi", "poco", "realme", "vivo",
    "oppo", "iqoo", "google", "motorola", "moto", "nothing", "lava", "sony",
    "lg", "hp", "dell", "lenovo", "asus", "acer", "msi", "bosch", "nike",
    "adidas", "puma", "jbl", "bose", "boat", "noise", "minimalist", "yonex",
    "70mai", "generic",
}

_VARIANT_STOPWORDS: Set[str] = {
    "online", "best", "price", "buy", "at", "on", "in", "india", "free", "shipping",
    "delivery", "offer", "discount", "sale", "new", "deal", "cheap", "original",
    "genuine", "latest", "with", "for", "and", "the", "5g", "4g", "lte",
    "smartphone", "smart", "mobile", "phone", "cell", "unlocked", "dual", "sim",
    "storage", "internal", "ram", "rom", "official", "warranty", "indian", "unit",
    "edition", "series", "color", "colour", "gb", "tb", "chip", "processor", "display",
    "screen", "camera", "battery", "fast", "charging", "super", "retina", "xdr",
    "amoled", "oled", "ips", "fhd", "uhd", "hz", "inch", "cm", "mm",
}


def explicitly_requests_accessory(raw_query: Optional[str]) -> Optional[str]:
    """Return canonical accessory key if the user *intentionally* asked for an accessory/peripheral."""
    if not raw_query or not raw_query.strip():
        return None
    q = raw_query.strip().lower()

    # Check multi-word specific accessories first (mousepad before mouse!)
    check_order = [
        "mousepad",
        "controller",
        "mouse",
        "keyboard",
        "bag",
        "stand",
        "case",
        "protector",
        "charger",
        "strap",
        "cleaning",
        "chair",
        "desk",
        "monitor",
    ]
    for key in check_order:
        if ACCESSORY_TYPE_PATTERNS[key].search(q):
            # Guard: "gaming laptop with free bag" is a laptop query, NOT a bag query!
            if re.search(r"\b(?:gaming\s+)?(?:laptop|notebook|macbook|ultrabook|smartphone|phone|mobile|iphone)\b", q):
                if re.search(r"\bwith\b", q) and not re.search(
                    r"\b(?:for|compatible\s+with)\s+(?:my\s+|a\s+)?(?:laptop|notebook|macbook|iphone|phone|smartphone)", q
                ):
                    continue
            return key
    return None


def is_gaming_laptop_query(raw_query: Optional[str]) -> bool:
    """Return True when the user is specifically searching for a gaming laptop."""
    if not raw_query:
        return False
    q = raw_query.lower()
    if explicitly_requests_accessory(q) is not None:
        return False
    has_gaming = bool(re.search(r"\bgaming\b|\brtx\b|\bgtx\b", q))
    has_laptop = bool(re.search(r"\b(?:laptops?|notebooks?|ultrabooks?)\b", q))
    return has_gaming and has_laptop


def is_accessory_product(title: str, category: str = "") -> bool:
    """Return True if a product listing is an accessory, peripheral, or spare part."""
    raw_title = (title or "").strip()
    if not raw_title:
        return False
    cat_low = (category or "").strip().lower()

    # Remove trailing "with free bag/mouse" gift mentions before checking
    cleaned = _FREE_BUNDLE_GIFT_RE.sub(" ", raw_title)

    # Strong accessory terms always mark a product as an accessory
    if _STRONG_ACCESSORY_RE.search(cleaned):
        # Exception: real laptop mentioning "keyboard" or "standby" isn't in _STRONG_ACCESSORY_RE
        return True

    # "Stand for MacBook" / "Cover compatible with iPhone 17"
    if _FOR_DEVICE_RE.search(cleaned):
        # Only keep if it's clearly NOT a laptop/phone listing itself ("Smartphone for seniors")
        if not (_MAIN_LAPTOP_RE.search(cleaned) and _LAPTOP_HARDWARE_RE.search(cleaned)):
            # Check if title starts with/contains an accessory word before "for"
            prefix = re.split(r"\b(?:compatible\s+(?:with|for)|designed\s+for|suitable\s+for|fits|for)\b", cleaned, maxsplit=1)[0]
            if any(pat.search(prefix) for pat in ACCESSORY_TYPE_PATTERNS.values()):
                return True
            if re.search(r"\b(?:laptop|macbook|iphone|smartphone|mobile|phone)\b", cleaned, re.IGNORECASE):
                # e.g. "Zebronics X1 for Laptop" -> very unlikely to be a laptop unless it has laptop specs
                if not re.search(r"\b(?:ram|ssd|processor|ryzen|core\s+i[3579]|core\s+ultra|m[1-5]|5g|\d{2,3}\s*gb)\b", cleaned, re.IGNORECASE):
                    return True

    # Standalone peripherals (gaming mouse, mechanical keyboard, controller, gamepad)
    if _PERIPHERAL_NOUN_RE.search(cleaned):
        is_real_laptop = bool(_MAIN_LAPTOP_RE.search(cleaned) and _LAPTOP_HARDWARE_RE.search(cleaned))
        if not is_real_laptop:
            return True

    # Check category hints for accessories
    if any(tok in cat_low for tok in ("accessor", "peripheral", "cable", "case", "cover", "bag", "stationery")):
        return True

    return False


_LAPTOP_EXCLUDE_RE = re.compile(
    r"\b(?:smart\s*watch(?:es)?|earbuds?|airpods?|headphones?|neckbands?|speakers?|power\s*banks?|tablets?|ipads?|galaxy\s+tab|redmi\s+pad|oneplus\s+pad|tvs?|televisions?|refrigerators?|fridges?|washing\s+machines?)\b",
    re.IGNORECASE,
)


def is_laptop_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True if a product is genuinely a laptop / notebook / MacBook."""
    if is_accessory_product(title, category):
        return False
    t = title or ""
    # Never classify explicit smartphones ("Spectre Blue", "Gorilla Glass Victus+") or All-in-One/Desktop PCs as laptops!
    if re.search(r"\b(?:smartphones?|mobile\s+phones?|iphones?|galaxy\s+[sazmf]\d+|redmi\s+note|poco\s+\w+|pixel\s+\d+)\b", t, re.IGNORECASE):
        return False
    if _DESKTOP_RE.search(t) and not re.search(r"\b(?:laptops?|notebooks?|macbooks?|chromebooks?|ultrabooks?)\b", t, re.IGNORECASE):
        return False
    cat_low = (category or "").strip().lower()
    if cat_low in ("laptops", "laptop", "notebooks", "computers"):
        return True
    if _MAIN_LAPTOP_RE.search(t):
        # Require either laptop category or not being a phone/tablet/TV/appliance
        if not _LAPTOP_EXCLUDE_RE.search(t):
            return True
    # Fallback via structured specs
    if isinstance(specs_json, dict) and specs_json:
        keys = {str(k).lower() for k in specs_json.keys()}
        if "ram" in keys and ("processor" in keys or "ssd" in keys or "gpu" in keys) and "camera" not in keys:
            return True
    return False


def is_gaming_laptop_product(title: str, category: str = "", specs_json: Optional[dict] = None) -> bool:
    """Return True strictly for actual gaming laptops (never mice, controllers, pads, or non-laptops)."""
    if not is_laptop_product(title, category, specs_json):
        return False
    blob = title or ""
    if isinstance(specs_json, dict):
        blob = f"{blob} {' '.join(str(v) for v in specs_json.values())}"
    return bool(_GAMING_LAPTOP_RE.search(blob))


def is_smartphone_product(title: str, category: str = "") -> bool:
    """Return True strictly for smartphones / mobile phones (excluding cases, covers, tablets, watches, earbuds)."""
    if is_accessory_product(title, category):
        return False
    t = re.sub(r"\bworks\s+with\s+(?:airpods|galaxy\s+watch|apple\s+watch|pixel\s+watch|smartwatch)\b", " ", title or "", flags=re.IGNORECASE)
    if _PHONE_EXCLUDE_RE.search(t):
        return False
    cat_low = (category or "").strip().lower()
    if cat_low in ("smartphones", "mobiles", "mobile phones", "mobile", "smart phones", "handset", "handsets"):
        return True
    return bool(_MAIN_PHONE_RE.search(t))


def matches_requested_product_type(
    title: str,
    category: str = "",
    raw_query: Optional[str] = None,
    inferred_category: Optional[str] = None,
    specs_json: Optional[dict] = None,
) -> bool:
    """Strict gate ensuring retrieved products match the user's intended product type."""
    q = (raw_query or "").strip()
    if not q and not inferred_category:
        return True

    # 1. Explicit accessory / peripheral query (e.g. "gaming mouse under 2000", "laptop bag")
    requested_acc = explicitly_requests_accessory(q)
    if requested_acc is not None:
        pat = ACCESSORY_TYPE_PATTERNS[requested_acc]
        if requested_acc == "mouse":
            # Exclude mousepads when user asked specifically for a mouse
            if ACCESSORY_TYPE_PATTERNS["mousepad"].search(title or ""):
                return False
            # Also exclude laptops that only mention "with free mouse"
            if is_laptop_product(title, category, specs_json):
                return False
        if requested_acc in ("bag", "stand", "case", "protector", "charger", "keyboard", "controller"):
            if is_laptop_product(title, category, specs_json) or is_smartphone_product(title, category):
                # Avoid returning a laptop/phone itself when the user asked for its accessory
                if not re.search(rf"^\s*.*\b{re.escape(requested_acc)}\b", (title or "").split("(")[0], re.IGNORECASE):
                    return False
                if _LAPTOP_HARDWARE_RE.search(title or "") and requested_acc in ("bag", "stand", "charger", "keyboard"):
                    return False
        return bool(pat.search(title or ""))

    # 2. Gaming laptop query — strictly gaming laptops only!
    if is_gaming_laptop_query(q):
        return is_gaming_laptop_product(title, category, specs_json)

    # 3. Main-product category enforcement (normalized for aliases, spacing, and capitalization)
    eff_cat = (normalize_category_name(inferred_category) or "").strip().lower()
    if eff_cat == "laptops":
        return is_laptop_product(title, category, specs_json)
    if eff_cat == "desktops":
        return is_desktop_product(title, category, specs_json)
    if eff_cat == "tablets":
        return is_tablet_product(title, category, specs_json)
    if eff_cat == "smartphones":
        return is_smartphone_product(title, category)
    if eff_cat == "washing machines":
        return is_washing_machine_product(title, category, specs_json)
    if eff_cat == "refrigerators":
        return is_refrigerator_product(title, category, specs_json)
    if eff_cat == "air conditioners":
        return is_air_conditioner_product(title, category, specs_json)
    if eff_cat == "kitchen appliances":
        return is_kitchen_appliance_product(title, category, specs_json)
    if eff_cat == "televisions":
        return is_television_product(title, category, specs_json)
    if eff_cat == "earbuds":
        return is_earbuds_product(title, category, specs_json)
    if eff_cat == "headphones":
        return is_headphone_product(title, category, specs_json)
    if eff_cat == "smartwatches":
        return is_smartwatch_product(title, category, specs_json)
    if eff_cat == "shoes":
        return is_shoes_product(title, category, specs_json)
    if eff_cat == "clothing":
        return is_clothing_product(title, category, specs_json)
    if eff_cat == "cameras":
        return is_camera_product(title, category, specs_json)

    # 4. Catch main-product keywords even if inferred_category wasn't passed
    q_low = q.lower()
    if re.search(r"\b(?:washing\s+machines?|washers?)\b", q_low):
        return is_washing_machine_product(title, category, specs_json)
    if re.search(r"\b(?:refrigerators?|fridges?)\b", q_low):
        return is_refrigerator_product(title, category, specs_json)
    if re.search(r"\b(?:air\s+conditioners?|split\s+ac|window\s+ac)\b", q_low):
        return is_air_conditioner_product(title, category, specs_json)
    if re.search(r"\b(?:televisions?|smart\s+tvs?|bravia|oled\s+tv|qled\s+tv)\b", q_low):
        return is_television_product(title, category, specs_json)
    if re.search(r"\b(?:smart\s*watch(?:es)?)\b", q_low):
        return is_smartwatch_product(title, category, specs_json)
    if re.search(r"\b(?:earbuds?|airpods?|tws)\b", q_low):
        return is_earbuds_product(title, category, specs_json)
    if re.search(r"\b(?:headphones?|headsets?)\b", q_low):
        return is_headphone_product(title, category, specs_json)
    if re.search(r"\b(?:shoes?|sneakers?)\b", q_low):
        return is_shoes_product(title, category, specs_json)
    if re.search(r"\b(?:laptops?|notebooks?|macbooks?|ultrabooks?)\b", q_low):
        return is_laptop_product(title, category, specs_json)
    if re.search(r"\b(?:smartphones?|phones?|mobiles?|iphones?|galaxy\s+[sazmf]\d+|pixel\s+\d+|oneplus\s+\d+)\b", q_low):
        return is_smartphone_product(title, category)

    return True


def _extract_primary_ram(clean_title: str) -> str:
    """Extract explicit RAM size (e.g. '8GB RAM', '12GB+256GB', '16 GB/512 GB') so distinct RAM tiers never merge."""
    # Explicit "8GB RAM", "16 GB DDR5 RAM", "16GB Unified Memory"
    m = re.search(
        r"\b(2|3|4|6|8|12|16|18|24|32|36|48|64|96|128)\s*gb\s*(?:ddr[45]|lpddr\w*|unified)?\s*(?:ram|memory)\b",
        clean_title,
        flags=re.IGNORECASE,
    )
    if m:
        return f"ram{m.group(1)}gb"
    # Slash/plus pairs like "8GB+256GB", "12GB / 512GB", "6GB/128GB"
    pair = re.search(
        r"\b(3|4|6|8|12|16|24|32)\s*gb\s*[+/]\s*(32|64|128|256|512)\s*gb\b|\b(8|16|24|32|64)\s*gb\s*[+/]\s*([124])\s*tb\b",
        clean_title,
        flags=re.IGNORECASE,
    )
    if pair:
        ram_val = pair.group(1) or pair.group(3)
        return f"ram{ram_val}gb"
    return ""


def _extract_primary_storage(clean_title: str) -> str:
    """Extract primary ROM/SSD storage capacity while ignoring RAM sizes (e.g. '8GB RAM, 256GB')."""
    # Strip explicit RAM mentions so "8GB RAM, 256GB" or "32GB RAM 512GB SSD" never grabs RAM
    no_ram = re.sub(r"\b\d+\s*gb\s*(?:ddr[45]|lpddr\w*|unified)?\s*(?:ram|memory)\b", " ", clean_title, flags=re.IGNORECASE)
    matches = re.findall(r"\b(32|64|128|256|512)\s*gb\b|\b([124])\s*tb\b", no_ram, flags=re.IGNORECASE)
    candidates: List[Tuple[int, str]] = []
    for gb_val, tb_val in matches:
        if tb_val:
            candidates.append((int(tb_val) * 1024, f"{tb_val}tb"))
        elif gb_val:
            candidates.append((int(gb_val), f"{gb_val}gb"))
    if not candidates:
        return ""
    # Prefer the largest storage value (ROM/SSD is always >= RAM)
    candidates.sort(key=lambda pair: -pair[0])
    return candidates[0][1]


def compute_canonical_variant_key(title: str, brand: str = "") -> str:
    """Compute a deterministic cross-store variant key for exact variant matching & merging.

    - Merges identical variants across different store title formats:
      e.g. "Apple iPhone 17 (256 GB) - Black" == "iPhone 17 256GB Black"
           "Samsung Galaxy S25 5G (128GB, Phantom Black, 8GB RAM)" == "Samsung Galaxy S25 5G 8GB RAM 128 GB Phantom Black Smartphone"
    - Keeps distinct RAM, storage, model tier, capacity, and color variants strictly separated:
      e.g. 8GB/256GB != 12GB/256GB, 128GB != 256GB, iPhone 17 != iPhone 17 Pro, S25 != S25 Ultra, 253L != 324L
    """
    clean = (title or "").lower()
    clean_brand = (brand or "generic").strip().lower()

    # 1. RAM & Storage extraction (keeping RAM separate from ROM/SSD!)
    ram = _extract_primary_ram(clean)
    storage = _extract_primary_storage(clean)

    # 2. Capacity / size extraction (e.g. 253L, 324L, 7kg, 8kg, 55inch)
    capacity_match = re.search(r"\b(\d+(?:\.\d+)?\s*(?:l|litre|litres|kg|inch|cm))\b", clean)
    capacity = capacity_match.group(1).replace(" ", "").replace("litres", "l").replace("litre", "l") if capacity_match else ""

    # 3. Color extraction (word-boundary safe so 'redmi' != 'red' and 'bluetooth' != 'blue')
    color = ""
    for c in VARIANT_COLORS:
        if re.search(rf"\b{re.escape(c)}\b", clean):
            color = c.replace(" ", "-").replace("grey", "gray")
            break

    # 4. Normalize core title
    core_clean = re.sub(r"\b\d+\s*(?:gb|tb)\s*(?:ddr[45]|lpddr\w*|unified)?\s*(?:ram|rom|ssd|storage|memory)?\b", " ", clean)
    core_clean = re.sub(r"\b\d+(?:\.\d+)?\s*(?:l|litre|litres|kg|inch|cm)\b", " ", core_clean)
    for c in VARIANT_COLORS:
        core_clean = re.sub(rf"\b{re.escape(c)}\b", " ", core_clean)
    core_clean = re.sub(r"[^\w\s-]", " ", core_clean)

    # Infer brand from title when caller passed generic/empty
    raw_words = [w for w in core_clean.split() if w]
    if (not clean_brand or clean_brand == "generic") and raw_words:
        if raw_words[0] in _KNOWN_BRAND_WORDS:
            clean_brand = raw_words[0]
        elif raw_words[0] == "iphone" or raw_words[0] == "macbook" or raw_words[0] == "ipad":
            clean_brand = "apple"

    # Strip redundant leading brand token(s) so "Apple iPhone 17" and "iPhone 17" match identically
    filtered_words: List[str] = []
    for w in raw_words:
        if w in _VARIANT_STOPWORDS:
            continue
        if len(w) == 1 and w not in _TIER_TOKENS and not w.isdigit():
            continue
        if not filtered_words and w == clean_brand:
            continue
        filtered_words.append(w)

    # Keep up to 5 meaningful tokens to avoid truncating tier suffixes like "pro max" or "ultra"
    core = "-".join(filtered_words[:5])

    return f"{clean_brand}::{core}::{ram}::{storage}::{capacity}::{color}".strip(":")


def variant_keys_compatible(key_a: str, key_b: str) -> bool:
    """Return True if two canonical variant keys refer to the same variant.

    Strictly separates distinct RAM (ram8gb vs ram12gb), storage, capacity, tier, and color,
    while permitting a match when one store simply omitted the RAM token in its title.
    """
    if not key_a or not key_b:
        return False
    if key_a == key_b:
        return True
    parts_a = key_a.split("::")
    parts_b = key_b.split("::")
    if len(parts_a) < 4 or len(parts_b) < 4:
        return False
    # Pad to 6 slots: brand, core, ram, storage, capacity, color
    while len(parts_a) < 6:
        parts_a.append("")
    while len(parts_b) < 6:
        parts_b.append("")
    brand_a, core_a, ram_a, stor_a, cap_a, col_a = parts_a[:6]
    brand_b, core_b, ram_b, stor_b, cap_b, col_b = parts_b[:6]
    if (brand_a, core_a, stor_a, cap_a, col_a) != (brand_b, core_b, stor_b, cap_b, col_b):
        return False
    if ram_a and ram_b and ram_a != ram_b:
        return False
    return True


def extract_query_storage(raw_query: Optional[str]) -> Optional[str]:
    """Extract an explicitly requested storage size like '256gb' or '1tb' from a user query."""
    if not raw_query:
        return None
    m = re.search(r"\b(32|64|128|256|512)\s*gb\b|\b([124])\s*tb\b", raw_query.lower())
    if not m:
        return None
    if m.group(2):
        return f"{m.group(2)}tb"
    return f"{m.group(1)}gb"


def compute_model_variant_match_score(title: str, raw_query: Optional[str]) -> int:
    """Return a positive boost for exact model/tier/storage match and penalty for unasked tier variants.

    Example: for query "iPhone 17 256GB":
    - "Apple iPhone 17 (256GB, Black)" gets a high positive boost.
    - "Apple iPhone 17 Pro (256GB, Black)" is penalized for the unasked "pro" tier.
    - "Apple iPhone 17 (512GB, Black)" gets lower score than 256GB.
    """
    if not raw_query or not title:
        return 0
    q_low = raw_query.lower()
    t_low = title.lower()

    score = 0
    req_storage = extract_query_storage(q_low)
    title_storage = _extract_primary_storage(t_low)
    if req_storage:
        if title_storage == req_storage:
            score += 35
        elif title_storage and title_storage != req_storage:
            score -= 20

    # Check unasked tier words (pro, max, plus, ultra, air, mini, lite, fe, se, 16e, 17e)
    tier_checks = ("pro", "max", "plus", "ultra", "air", "mini", "lite", "fe", "se", "16e", "17e", "15e")
    asked_tiers = {tw for tw in tier_checks if re.search(rf"\b{tw}\b", q_low)}
    for tw in tier_checks:
        title_has = bool(re.search(rf"\b{tw}\b", t_low))
        if tw in asked_tiers and title_has:
            score += 20
        elif tw not in asked_tiers and title_has:
            score -= 25

    # Exact model phrase (excluding storage tokens)
    q_model = re.sub(r"\b(?:best|suggest|find|show|buy|under|below|price|the|me|a|an|\d+\s*(?:gb|tb)|₹?\s*[\d,]+k?)\b", " ", q_low)
    q_model = re.sub(r"\s+", " ", q_model).strip()
    if q_model and len(q_model) >= 4 and re.search(rf"\b{re.escape(q_model)}\b", t_low):
        score += 30

    return score
