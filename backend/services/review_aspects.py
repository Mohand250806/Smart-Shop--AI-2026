"""Universal category detection and aspect-based review taxonomy for SMARTSHOP AI.

Supports Smartphones, Laptops, Televisions, Refrigerators, Washing Machines, Clothing,
Footwear (Shoes), Headphones/Earbuds, Cameras, plus additional catalog categories and
dynamic aspect extraction for any other product type.
"""

from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Sequence, Tuple

from utils.product_filters import infer_canonical_category, normalize_category_name


@dataclass(frozen=True)
class AspectDefinition:
    key: str
    label: str
    keywords: Tuple[str, ...]
    # Short descriptive phrase used when composing natural-language summaries
    topic_phrase: str


CATEGORY_ASPECTS: Dict[str, Tuple[AspectDefinition, ...]] = {
    "Smartphones": (
        AspectDefinition("camera_quality", "Camera Quality", ("camera", "photo", "photos", "photography", "video", "selfie", "portrait", "night", "low light", "zoom", "megapixel", "ois", "dynamic range"), "camera quality"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "backup", "mah", "screen on time", "sot", "drain", "drains", "standby", "endurance", "full day"), "battery life"),
        AspectDefinition("display_quality", "Display Quality", ("display", "screen", "amoled", "oled", "brightness", "bright", "hz", "refresh rate", "resolution", "viewing", "sunlight", "vibrant", "sharp"), "display quality"),
        AspectDefinition("performance", "Performance", ("performance", "speed", "fast", "smooth", "snapdragon", "processor", "chipset", "ram", "multitasking", "lag", "lags", "laggy", "stutter", "responsive"), "overall performance"),
        AspectDefinition("gaming", "Gaming", ("gaming", "game", "games", "fps", "bgmi", "cod", "genshin", "frame", "frames", "graphics"), "gaming performance"),
        AspectDefinition("heating", "Heating", ("heat", "heating", "heats", "hot", "warm", "warmth", "overheat", "overheating", "thermal", "throttling", "temperature"), "thermal behavior and heating"),
        AspectDefinition("build_quality", "Build Quality", ("build", "design", "frame", "glass", "finish", "weight", "compact", "ergonomic", "hand feel", "sturdy", "fragile", "bulky", "heavy", "slim", "lightweight"), "build quality and design"),
        AspectDefinition("software_experience", "Software Experience", ("software", "os", "android", "ios", "one ui", "ui", "ux", "bloatware", "bloat", "ads", "bug", "bugs", "buggy", "update", "updates", "animation", "animations", "ai feature"), "software experience"),
        AspectDefinition("charging_speed", "Charging Speed", ("charge", "charging", "charger", "fast charge", "watt", "adapter", "brick", "power adapter", "0-100", "minutes"), "charging speed and adapter support"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "money", "expensive", "overpriced", "budget", "deal", "cost", "pricing", "affordable"), "value for money"),
    ),
    "Laptops": (
        AspectDefinition("processor_performance", "Processor Performance", ("processor", "cpu", "intel", "ryzen", "core", "apple m", "speed", "fast", "performance", "compile", "render", "benchmark"), "processor performance"),
        AspectDefinition("multitasking", "Multitasking", ("multitasking", "multitask", "tabs", "ram", "memory", "apps", "workflow", "productivity", "smooth", "lag", "hang", "freeze"), "multitasking capability"),
        AspectDefinition("gaming_performance", "Gaming Performance", ("gaming", "game", "games", "gpu", "rtx", "gtx", "graphics", "fps", "frame rate", "frame", "aaa"), "gaming performance"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "backup", "hours", "drain", "drains", "charger", "unplugged", "endurance", "charge"), "battery life"),
        AspectDefinition("display_quality", "Display Quality", ("display", "screen", "panel", "brightness", "color", "colour", "ips", "oled", "resolution", "fhd", "4k", "refresh", "hz", "viewing angle"), "display quality"),
        AspectDefinition("keyboard", "Keyboard", ("keyboard", "keys", "typing", "key travel", "backlit", "backlight", "numpad", "tactile"), "keyboard comfort"),
        AspectDefinition("trackpad", "Trackpad", ("trackpad", "touchpad", "cursor", "gesture", "gestures", "click"), "trackpad responsiveness"),
        AspectDefinition("heating", "Heating", ("heat", "heating", "heats", "hot", "warm", "overheat", "overheating", "thermal", "fan", "fans", "fan noise", "throttling"), "heating and fan noise"),
        AspectDefinition("build_quality", "Build Quality", ("build", "chassis", "metal", "aluminum", "plastic", "hinge", "flex", "sturdy", "durable", "finish", "body"), "build quality"),
        AspectDefinition("portability", "Portability", ("portable", "portability", "weight", "lightweight", "heavy", "bulky", "thin", "slim", "carry", "travel", "backpack"), "portability and weight"),
    ),
    "Televisions": (
        AspectDefinition("picture_quality", "Picture Quality", ("picture", "clarity", "sharp", "4k", "upscaling", "contrast", "black level", "black", "hdr", "dolby vision", "viewing angle", "panel"), "picture quality"),
        AspectDefinition("sound_quality", "Sound Quality", ("sound", "audio", "speaker", "speakers", "bass", "dolby atmos", "volume", "clarity", "loud", "dialogue", "soundbar"), "sound quality"),
        AspectDefinition("display_brightness", "Display Brightness", ("brightness", "bright", "nits", "dim", "glare", "reflection", "daylight", "bright room", "dark room"), "display brightness"),
        AspectDefinition("colour_accuracy", "Colour Accuracy", ("colour", "color", "colours", "colors", "accurate", "natural", "oversaturated", "vivid", "vibrant", "washed out", "calibration"), "colour accuracy"),
        AspectDefinition("smart_tv_performance", "Smart TV Performance", ("smart tv", "google tv", "android tv", "webos", "tizen", "os", "ui", "lag", "slow", "smooth", "app", "apps", "netflix", "youtube", "prime"), "smart TV interface and performance"),
        AspectDefinition("connectivity", "Connectivity", ("hdmi", "usb", "earc", "arc", "bluetooth", "wifi", "wi-fi", "port", "ports", "cast", "chromecast", "airplay", "optical"), "connectivity and port options"),
        AspectDefinition("remote_control", "Remote Control", ("remote", "voice remote", "button", "buttons", "mic", "pointer", "control"), "remote control usability"),
        AspectDefinition("installation_experience", "Installation Experience", ("install", "installation", "wall mount", "technician", "demo", "stand", "delivery", "setup", "service"), "installation experience"),
    ),
    "Refrigerators": (
        AspectDefinition("cooling_performance", "Cooling Performance", ("cool", "cooling", "cold", "chill", "freezer", "ice", "frost", "temperature", "fresh", "vegetables", "freshness", "uniform"), "cooling performance"),
        AspectDefinition("storage_capacity", "Storage Capacity", ("storage", "space", "spacious", "capacity", "litre", "liter", "litres", "shelves", "shelf", "bottle", "rack", "door bin", "family", "vegetable box"), "storage capacity and shelf layout"),
        AspectDefinition("energy_efficiency", "Energy Efficiency", ("energy", "electricity", "power", "bill", "inverter", "star", "efficient", "efficiency", "consumption", "units", "saving"), "energy efficiency"),
        AspectDefinition("noise_level", "Noise Level", ("noise", "noisy", "sound", "quiet", "silent", "hum", "humming", "vibration", "compressor", "loud"), "noise level"),
        AspectDefinition("build_quality", "Build Quality", ("build", "sturdy", "shelf", "shelves", "toughened glass", "door", "seal", "gasket", "handle", "finish", "body", "dent", "plastic"), "build quality"),
        AspectDefinition("design", "Design", ("design", "look", "looks", "color", "colour", "steel", "finish", "sleek", "modern", "stylish", "compact", "size"), "design and appearance"),
        AspectDefinition("installation_experience", "Installation Experience", ("install", "installation", "demo", "technician", "delivery", "setup", "service", "warranty"), "installation experience"),
    ),
    "Washing machines": (
        AspectDefinition("washing_performance", "Washing Performance", ("wash", "washing", "cycle", "cycles", "rinse", "detergent", "load", "heavy load", "drum", "front load", "top load", "quick wash"), "washing performance"),
        AspectDefinition("cleaning_quality", "Cleaning Quality", ("clean", "cleaning", "stain", "stains", "dirt", "collar", "fresh", "white", "whites", "hygiene", "steam", "spotless"), "cleaning quality"),
        AspectDefinition("noise_level", "Noise Level", ("noise", "noisy", "quiet", "silent", "vibration", "vibrates", "shake", "shaking", "loud", "sound", "motor", "hum"), "noise and vibration level"),
        AspectDefinition("spin_performance", "Spin Performance", ("spin", "rpm", "dry", "drying", "damp", "wet", "extract", "tangle", "wrinkle", "wrinkles"), "spin and drying performance"),
        AspectDefinition("water_consumption", "Water Consumption", ("water", "drain", "inlet", "consumption", "low water", "less water", "pressure", "fill"), "water consumption"),
        AspectDefinition("energy_efficiency", "Energy Efficiency", ("energy", "electricity", "power", "bill", "inverter", "star", "efficient", "consumption"), "energy efficiency"),
        AspectDefinition("ease_of_use", "Ease of Use", ("easy", "ease", "simple", "control", "controls", "panel", "button", "buttons", "dial", "program", "programs", "display", "child lock", "user friendly"), "ease of use"),
    ),
    "Clothing": (
        AspectDefinition("fabric_quality", "Fabric Quality", ("fabric", "cloth", "material", "cotton", "linen", "polyester", "soft", "breathable", "thick", "thin", "transparent", "see through", "lint", "pill", "pilling"), "fabric quality"),
        AspectDefinition("comfort", "Comfort", ("comfort", "comfortable", "soft", "skin", "itchy", "rough", "lightweight", "summer", "winter", "wear", "all day"), "wearing comfort"),
        AspectDefinition("fitting", "Fitting", ("fit", "fits", "fitting", "slim", "loose", "tight", "regular", "relaxed", "tailored", "shoulder", "length", "sleeve", "waist"), "fitting"),
        AspectDefinition("size_accuracy", "Size Accuracy", ("size", "sizing", "true to size", "runs small", "runs large", "bigger", "smaller", "chart", "medium", "large", "xl", "xxl"), "size accuracy"),
        AspectDefinition("colour_accuracy", "Colour Accuracy", ("colour", "color", "shade", "fade", "faded", "fading", "bleed", "picture", "shown", "different", "exact"), "colour accuracy"),
        AspectDefinition("stitching", "Stitching", ("stitch", "stitching", "seam", "seams", "thread", "threads", "hem", "button", "buttons", "zip", "zipper", "finish"), "stitching and finishing"),
        AspectDefinition("durability", "Durability", ("durable", "durability", "wash", "washes", "shrink", "shrunk", "lasts", "shape", "tear", "torn", "months", "wear"), "durability after washing"),
    ),
    "Shoes": (
        AspectDefinition("comfort", "Comfort", ("comfort", "comfortable", "cushion", "cushioned", "cushioning", "insole", "soft", "arch", "pain", "blister", "walk", "walking", "run", "running", "all day"), "comfort and cushioning"),
        AspectDefinition("size_accuracy", "Size Accuracy", ("size", "sizing", "fit", "fits", "fitting", "tight", "loose", "narrow", "wide", "true to size", "half size", "runs small", "runs large", "toe box", "uk"), "size accuracy and fit"),
        AspectDefinition("material_quality", "Material Quality", ("material", "mesh", "leather", "suede", "upper", "breathable", "stitch", "stitching", "glue", "fabric", "synthetic", "quality"), "material quality"),
        AspectDefinition("sole_quality", "Sole Quality", ("sole", "midsole", "outsole", "foam", "rubber", "eva", "bounce", "responsive", "hard", "stiff", "soft", "heel"), "sole quality"),
        AspectDefinition("grip", "Grip", ("grip", "traction", "slip", "slippery", "wet", "road", "trail", "floor", "skid", "surface"), "grip and traction"),
        AspectDefinition("durability", "Durability", ("durable", "durability", "wear", "tear", "peel", "peeling", "crease", "cracking", "last", "lasts", "months", "km", "miles", "sole came off"), "durability"),
        AspectDefinition("design", "Design", ("design", "look", "looks", "style", "stylish", "color", "colour", "colorway", "sleek", "clean", "appearance", "weight", "lightweight"), "design and appearance"),
    ),
    "Headphones": (
        AspectDefinition("sound_quality", "Sound Quality", ("sound", "audio", "clarity", "clear", "treble", "mids", "vocals", "balanced", "detail", "soundstage", "crisp", "distort", "distortion", "tinny"), "sound quality"),
        AspectDefinition("bass", "Bass", ("bass", "punchy", "deep", "sub bass", "low end", "thump", "boomy", "muddy"), "bass performance"),
        AspectDefinition("noise_cancellation", "Noise Cancellation", ("anc", "noise cancellation", "noise cancelling", "isolate", "isolation", "ambient", "transparency", "background noise", "traffic", "flight"), "active noise cancellation"),
        AspectDefinition("microphone_quality", "Microphone Quality", ("mic", "microphone", "call", "calls", "voice", "calling", "meeting", "meetings", "zoom", "wind", "muffled"), "microphone and call quality"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "backup", "hours", "charge", "charging", "fast charge", "case", "playback", "drain", "standby"), "battery life"),
        AspectDefinition("comfort", "Comfort", ("comfort", "comfortable", "fit", "ears", "ear cup", "ear pads", "cushion", "clamp", "clamping", "sweat", "pain", "lightweight", "heavy", "long sessions"), "wearing comfort"),
        AspectDefinition("connectivity", "Connectivity", ("bluetooth", "connect", "connection", "connectivity", "pairing", "multipoint", "range", "drop", "drops", "disconnect", "latency", "delay", "codec", "ldac", "aac"), "connectivity and pairing stability"),
    ),
    "Earbuds": (
        AspectDefinition("sound_quality", "Sound Quality", ("sound", "audio", "clarity", "clear", "treble", "mids", "vocals", "balanced", "detail", "crisp", "distortion", "tinny"), "sound quality"),
        AspectDefinition("bass", "Bass", ("bass", "punchy", "deep", "low end", "thump", "boomy", "muddy"), "bass performance"),
        AspectDefinition("noise_cancellation", "Noise Cancellation", ("anc", "noise cancellation", "noise cancelling", "isolation", "ambient", "transparency", "background noise"), "active noise cancellation"),
        AspectDefinition("microphone_quality", "Microphone Quality", ("mic", "microphone", "call", "calls", "voice", "calling", "meeting", "muffled", "wind"), "microphone and call quality"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "backup", "hours", "charge", "charging", "case", "playback", "drain", "wireless charging"), "battery life"),
        AspectDefinition("comfort", "Comfort", ("comfort", "comfortable", "fit", "ear tip", "eartip", "secure", "falls out", "pain", "lightweight", "workout", "gym"), "in-ear comfort and fit"),
        AspectDefinition("connectivity", "Connectivity", ("bluetooth", "connect", "connection", "connectivity", "pairing", "multipoint", "drop", "disconnect", "latency", "delay", "sync"), "connectivity and latency"),
    ),
    "Cameras": (
        AspectDefinition("image_quality", "Image Quality", ("image", "photo", "photos", "picture", "sharp", "sharpness", "detail", "dynamic range", "color", "colour", "raw", "jpeg", "sensor", "resolution"), "image quality"),
        AspectDefinition("video_quality", "Video Quality", ("video", "4k", "60fps", "stabilization", "ibis", "mic", "audio", "rolling shutter", "vlog", "vlogging", "cinema", "footage", "overheat", "overheating"), "video quality"),
        AspectDefinition("autofocus", "Autofocus", ("autofocus", "focus", "af", "eye af", "tracking", "subject tracking", "hunt", "hunting", "miss", "locked", "fast focus"), "autofocus performance"),
        AspectDefinition("low_light_performance", "Low-Light Performance", ("low light", "low-light", "night", "iso", "noise", "grain", "indoor", "dark", "shadow", "shadows"), "low-light performance"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "shots", "charge", "charging", "spare", "drain", "hours", "power", "usb charging"), "battery life"),
        AspectDefinition("ease_of_use", "Ease of Use", ("easy", "ease", "menu", "menus", "button", "buttons", "dial", "touchscreen", "beginner", "ergonomic", "grip", "intuitive", "learning"), "ease of use and ergonomics"),
        AspectDefinition("build_quality", "Build Quality", ("build", "weather", "sealed", "grip", "body", "metal", "plastic", "sturdy", "weight", "compact", "durable", "lens", "mount"), "build quality"),
    ),
    "Tablets": (
        AspectDefinition("display_quality", "Display Quality", ("display", "screen", "brightness", "resolution", "oled", "lcd", "hz", "viewing", "reading", "color", "colour"), "display quality"),
        AspectDefinition("performance", "Performance", ("performance", "speed", "fast", "smooth", "processor", "chip", "ram", "multitasking", "lag", "gaming"), "performance"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "backup", "hours", "charge", "charging", "drain", "standby"), "battery life"),
        AspectDefinition("sound_quality", "Sound Quality", ("sound", "audio", "speaker", "speakers", "stereo", "quad", "loud", "dolby"), "speaker and audio quality"),
        AspectDefinition("stylus_and_accessories", "Stylus & Productivity", ("pencil", "stylus", "pen", "note", "notes", "drawing", "keyboard", "split screen", "desktop"), "stylus and productivity experience"),
        AspectDefinition("build_quality", "Build Quality", ("build", "weight", "thin", "slim", "metal", "aluminum", "portable", "heavy", "sturdy"), "build quality and portability"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "expensive", "budget", "deal", "money"), "value for money"),
    ),
    "Smartwatches": (
        AspectDefinition("display_quality", "Display Quality", ("display", "screen", "amoled", "brightness", "sunlight", "always on", "bezel"), "display quality"),
        AspectDefinition("battery_life", "Battery Life", ("battery", "days", "hours", "charge", "charging", "drain", "backup"), "battery life"),
        AspectDefinition("fitness_tracking", "Fitness & Health Tracking", ("heart rate", "spo2", "sleep", "steps", "gps", "workout", "tracking", "accurate", "accuracy", "sensor", "calories"), "fitness and health tracking accuracy"),
        AspectDefinition("build_quality", "Build Quality", ("build", "strap", "band", "glass", "scratch", "waterproof", "water", "swim", "durable", "lightweight"), "build quality and comfort"),
        AspectDefinition("calling_and_connectivity", "Calls & Connectivity", ("call", "calls", "bluetooth", "notification", "notifications", "mic", "speaker", "sync", "app", "disconnect"), "calling and app connectivity"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "expensive", "budget", "money"), "value for money"),
    ),
    "Air conditioners": (
        AspectDefinition("cooling_performance", "Cooling Performance", ("cool", "cooling", "fast", "temperature", "summer", "heat", "room", "ton", "throw", "airflow"), "cooling performance"),
        AspectDefinition("energy_efficiency", "Energy Efficiency", ("energy", "electricity", "bill", "inverter", "star", "units", "consumption", "power"), "energy efficiency"),
        AspectDefinition("noise_level", "Noise Level", ("noise", "noisy", "quiet", "silent", "sound", "outdoor unit", "indoor unit", "loud", "sleep"), "noise level"),
        AspectDefinition("installation_experience", "Installation Experience", ("install", "installation", "technician", "pipe", "copper", "bracket", "service", "charge", "extra"), "installation experience"),
        AspectDefinition("build_quality", "Build Quality", ("build", "coil", "copper", "remote", "plastic", "sturdy", "swing", "filter"), "build quality and remote"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "expensive", "budget", "deal", "money"), "value for money"),
    ),
    "Books": (
        AspectDefinition("content_quality", "Content Quality", ("content", "story", "writing", "insight", "informative", "useful", "engaging", "boring", "plot", "practical", "advice", "chapters", "author"), "content and writing quality"),
        AspectDefinition("readability", "Readability", ("read", "readable", "easy", "simple", "language", "pacing", "flow", "beginner", "engaging", "clear", "confusing"), "readability"),
        AspectDefinition("print_and_paper_quality", "Print & Paper Quality", ("paper", "page", "pages", "print", "printing", "font", "binding", "cover", "hardcover", "paperback", "torn", "pirated", "original"), "print and paper quality"),
        AspectDefinition("delivery_and_packaging", "Delivery & Packaging", ("delivery", "packaging", "damaged", "bent", "condition", "box", "arrived", "sealed"), "delivery condition and packaging"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "expensive", "affordable", "money"), "value for money"),
    ),
    "General": (
        AspectDefinition("quality", "Product Quality", ("quality", "material", "finish", "solid", "cheap", "premium", "defective", "defect"), "product quality"),
        AspectDefinition("performance", "Performance", ("performance", "works", "work", "fast", "smooth", "effective", "efficient", "slow", "issue", "problem"), "overall performance"),
        AspectDefinition("ease_of_use", "Ease of Use", ("easy", "simple", "convenient", "setup", "install", "complicated", "confusing", "user friendly"), "ease of use"),
        AspectDefinition("durability", "Durability", ("durable", "durability", "last", "lasts", "months", "broken", "broke", "wear", "tear", "sturdy"), "durability"),
        AspectDefinition("delivery_and_packaging", "Delivery & Packaging", ("delivery", "packaging", "package", "box", "damaged", "arrived", "shipping", "missing"), "packaging and delivery"),
        AspectDefinition("value_for_money", "Value for Money", ("value", "price", "worth", "expensive", "overpriced", "budget", "deal", "money", "affordable"), "value for money"),
    ),
}

# Map aliases / messy database categories to taxonomy keys
_TAXONOMY_ALIASES: Dict[str, str] = {
    "smartphone": "Smartphones",
    "smartphones": "Smartphones",
    "handset": "Smartphones",
    "handsets": "Smartphones",
    "mobile": "Smartphones",
    "mobiles": "Smartphones",
    "laptop": "Laptops",
    "laptops": "Laptops",
    "notebook": "Laptops",
    "desktops": "Laptops",
    "television": "Televisions",
    "televisions": "Televisions",
    "tv": "Televisions",
    "refrigerator": "Refrigerators",
    "refrigerators": "Refrigerators",
    "fridge": "Refrigerators",
    "washing machine": "Washing machines",
    "washing machines": "Washing machines",
    "washer": "Washing machines",
    "clothing": "Clothing",
    "apparel": "Clothing",
    "fashion products": "Clothing",
    "fashion": "Clothing",
    "shoes": "Shoes",
    "footwear": "Shoes",
    "sneakers": "Shoes",
    "headphone": "Headphones",
    "headphones": "Headphones",
    "audio": "Headphones",
    "personalaudio": "Headphones",
    "earbuds": "Earbuds",
    "earbud": "Earbuds",
    "tws": "Earbuds",
    "camera": "Cameras",
    "cameras": "Cameras",
    "tablet": "Tablets",
    "tablets": "Tablets",
    "smartwatch": "Smartwatches",
    "smartwatches": "Smartwatches",
    "air conditioner": "Air conditioners",
    "air conditioners": "Air conditioners",
    "book": "Books",
    "books": "Books",
}

_STOPWORDS = {
    "this", "that", "with", "from", "have", "been", "very", "good", "great", "best",
    "nice", "also", "just", "only", "more", "some", "into", "than", "then", "they",
    "them", "their", "your", "when", "what", "which", "will", "would", "could", "should",
    "about", "after", "before", "really", "well", "product", "item", "bought", "ordered",
    "using", "used", "time", "days", "week", "month", "year", "like", "love", "hate",
    "bad", "poor", "worst", "okay", "fine", "much", "even", "make", "made", "does", "dont",
    "didnt", "isnt", "wasnt", "arent", "cannot", "cant", "there", "here", "over", "under",
    "still", "always", "never", "ever", "getting", "got", "take", "takes", "give", "gives",
    "feel", "feels", "felt", "looks", "look", "amazon", "flipkart", "store", "review",
}

_DYNAMIC_ASPECT_CANDIDATES: Dict[str, Tuple[str, str]] = {
    "packaging": ("Packaging", "packaging"),
    "delivery": ("Delivery Experience", "delivery experience"),
    "service": ("Customer Service", "customer service"),
    "warranty": ("Warranty Support", "warranty support"),
    "fragrance": ("Fragrance", "fragrance"),
    "scent": ("Fragrance", "fragrance"),
    "texture": ("Texture", "texture"),
    "absorption": ("Absorption", "skin absorption"),
    "skin": ("Skin Compatibility", "skin compatibility"),
    "taste": ("Taste", "taste"),
    "freshness": ("Freshness", "freshness"),
    "aroma": ("Aroma", "aroma"),
    "comfort": ("Comfort", "comfort"),
    "assembly": ("Assembly Experience", "assembly experience"),
    "finish": ("Finish & Appearance", "finish and appearance"),
    "noise": ("Noise Level", "noise level"),
    "power": ("Power & Efficiency", "power and efficiency"),
    "suction": ("Suction Power", "suction power"),
    "filtration": ("Filtration Quality", "filtration quality"),
    "blade": ("Blade Quality", "blade quality"),
    "motor": ("Motor Performance", "motor performance"),
    "jar": ("Jar & Build Quality", "jar and build quality"),
    "capacity": ("Capacity", "capacity"),
    "lighting": ("Lighting Quality", "lighting quality"),
    "brightness": ("Brightness", "brightness"),
    "range": ("Range & Connectivity", "range and connectivity"),
    "stability": ("Stability", "stability"),
}


def detect_review_category(
    product_title: str,
    raw_category: Optional[str] = None,
    specs: Optional[dict] = None,
) -> str:
    """Resolve a canonical, review-taxonomy category for any product."""
    title = (product_title or "").strip()
    inferred = infer_canonical_category(title, provider_category=raw_category)
    inferred_low = (inferred or "").strip().lower()

    if inferred in CATEGORY_ASPECTS and inferred != "General":
        return inferred
    if inferred_low in _TAXONOMY_ALIASES:
        target = _TAXONOMY_ALIASES[inferred_low]
        # Disambiguate Fashion products into Shoes vs Clothing using title keywords
        if target == "Clothing" and re.search(r"\b(shoes?|sneakers?|footwear|sandals?|boots?|loafers?|slippers?)\b", title, re.IGNORECASE):
            return "Shoes"
        return target

    norm_raw = (normalize_category_name(raw_category) or "").strip().lower()
    raw_compact = re.sub(r"\s+", "", (raw_category or "").strip().lower())
    if norm_raw in _TAXONOMY_ALIASES:
        return _TAXONOMY_ALIASES[norm_raw]
    if raw_compact in _TAXONOMY_ALIASES:
        return _TAXONOMY_ALIASES[raw_compact]

    # Secondary title check for non-electronics categories (e.g. shoes under Fashion, earbuds under Audio)
    if re.search(r"\b(earbuds?|airpods?|tws|true\s+wireless)\b", title, re.IGNORECASE):
        return "Earbuds"
    if re.search(r"\b(headphones?|headset|earphones?|neckband)\b", title, re.IGNORECASE):
        return "Headphones"
    if re.search(r"\b(shoes?|sneakers?|running\s+shoe|walking\s+shoe|sandals?|boots?)\b", title, re.IGNORECASE):
        return "Shoes"
    if re.search(r"\b(t-?shirt|shirt|jeans|kurta|kurti|dress|hoodie|jacket|trousers?|saree)\b", title, re.IGNORECASE):
        return "Clothing"
    if re.search(r"\b(camera|dslr|mirrorless|gopro|camcorder)\b", title, re.IGNORECASE):
        return "Cameras"
    if re.search(r"\b(refrigerator|fridge)\b", title, re.IGNORECASE):
        return "Refrigerators"
    if re.search(r"\b(washing\s+machine|washer|front\s+load|top\s+load)\b", title, re.IGNORECASE):
        return "Washing machines"
    if re.search(r"\b(smart\s*tv|television|bravia|oled\s*tv|qled\s*tv)\b", title, re.IGNORECASE):
        return "Televisions"

    # Keep human-readable custom category name if it's meaningful, else General
    cleaned_raw = (raw_category or "").strip()
    if cleaned_raw and cleaned_raw.lower() not in ("general", "all", "electronics", "other"):
        return cleaned_raw
    return inferred or "General"


def get_aspects_for_category(category: str) -> List[AspectDefinition]:
    """Return ordered AspectDefinition list for a detected product category."""
    if category in CATEGORY_ASPECTS:
        return list(CATEGORY_ASPECTS[category])
    low = (category or "").strip().lower()
    compact = re.sub(r"\s+", "", low)
    mapped = _TAXONOMY_ALIASES.get(low) or _TAXONOMY_ALIASES.get(compact)
    if mapped and mapped in CATEGORY_ASPECTS:
        return list(CATEGORY_ASPECTS[mapped])
    return list(CATEGORY_ASPECTS["General"])


def detect_dynamic_aspects_from_texts(
    texts: Sequence[str],
    existing_keys: Sequence[str],
    max_aspects: int = 4,
) -> List[AspectDefinition]:
    """Dynamically discover relevant recurring aspects from actual review text for unmapped categories."""
    existing_low = {k.lower() for k in existing_keys}
    hits: Dict[str, int] = {}

    for txt in texts:
        low = (txt or "").lower()
        for kw, (label, topic) in _DYNAMIC_ASPECT_CANDIDATES.items():
            key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
            if key in existing_low:
                continue
            if re.search(rf"\b{re.escape(kw)}\b", low):
                hits[kw] = hits.get(kw, 0) + 1

    ranked = sorted(hits.items(), key=lambda kv: kv[1], reverse=True)
    discovered: List[AspectDefinition] = []
    seen_labels = set()
    for kw, count in ranked:
        if count < 1:
            continue
        label, topic = _DYNAMIC_ASPECT_CANDIDATES[kw]
        if label.lower() in seen_labels:
            continue
        seen_labels.add(label.lower())
        key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
        # Include all synonymous keywords pointing to same label
        kws = tuple(k for k, (lbl, _) in _DYNAMIC_ASPECT_CANDIDATES.items() if lbl == label)
        discovered.append(AspectDefinition(key=key, label=label, keywords=kws, topic_phrase=topic))
        if len(discovered) >= max_aspects:
            break
    return discovered


def keyword_matches_text(keyword: str, text_lower: str) -> bool:
    """Match a keyword/phrase on word boundaries so 'ear' doesn't match 'year' or 'ui' inside 'build'."""
    kw = keyword.strip().lower()
    if not kw:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", text_lower))


def find_mentioned_aspects(text: str, aspect_defs: Sequence[AspectDefinition]) -> List[AspectDefinition]:
    """Return every AspectDefinition explicitly mentioned in the given review text."""
    low = (text or "").lower()
    if not low.strip():
        return []
    matched: List[AspectDefinition] = []
    for adef in aspect_defs:
        if any(keyword_matches_text(kw, low) for kw in adef.keywords):
            matched.append(adef)
    return matched
