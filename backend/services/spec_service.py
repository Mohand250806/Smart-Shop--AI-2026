"""Universal Category-Specific Technical Specifications service with Gemini web-grounded retrieval.

Key guarantees:
- Verified PostgreSQL / retailer-feed values are NEVER overwritten by AI.
- Supports all product categories via rich templates plus dynamic AI specification groups.
- Uses Gemini Google Search grounding where available to verify exact model & variant specs.
- Deduplicates concurrent in-flight requests for the same product and caches results in specs_json.
- Never emits [object Object], raw JSON, Python dict strings, undefined, or null values.
"""

from datetime import datetime, timezone
import ast
import json
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from sqlalchemy.orm import Session, joinedload

from models.product import Product, ProductPrice
from schemas.product import (
    SpecAttributeItem,
    SpecSectionResponse,
    SpecSourceRef,
    StructuredSpecificationsResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import build_spec_completion_prompt
from services.ai.response_parser import extract_json_payload
from utils.product_filters import infer_canonical_category

SPEC_COMPLETION_VERSION = "specs-v2"
_ACCEPTED_CACHE_VERSIONS = ("specs-v2",)
_AUTO_FAILURE_COOLDOWN_SECONDS = 60.0

# Thread-safe in-flight request deduplication and short failure cooldown for auto-triggers
_PRODUCT_LOCKS_GUARD = threading.Lock()
_PRODUCT_LOCKS: Dict[int, threading.Lock] = {}
_AUTO_FAIL_TIMESTAMPS: Dict[int, float] = {}

INTERNAL_SPEC_KEYS = {
    "provider",
    "variant_key",
    "source_store",
    "source_engine",
    "source_provider",
    "serpapi_product_id",
    "external_id",
    "product_id",
    "_ai_spec_completion",
}

UNAVAILABLE_SENTINELS = {
    "",
    "n/a",
    "na",
    "none",
    "null",
    "undefined",
    "nan",
    "unknown",
    "not available",
    "unavailable",
    "not specified",
    "tbd",
    "-",
    "—",
}

# Tuple format: (canonical_key, display_label, section_name, tuple_of_alias_keys_in_raw_specs)
FieldDef = Tuple[str, str, str, Tuple[str, ...]]

CATEGORY_SPEC_TEMPLATES: Dict[str, List[FieldDef]] = {
    "Smartphones": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("available_colours", "Available Colours", "General", ("available_colours", "available_colors", "color", "colour", "colours", "colors")),
        ("display_size", "Display Size & Technology", "Display", ("display_size", "screen_size", "display_size_inches", "screen", "display")),
        ("display_technology", "Display Technology", "Display", ("display_technology", "panel", "display_type", "screen_technology")),
        ("touch_screen", "Touch Screen", "Display", ("touch_screen", "touchscreen", "touch_support")),
        ("resolution", "Resolution", "Display", ("resolution", "display_resolution", "screen_resolution")),
        ("refresh_rate", "Refresh Rate", "Display", ("refresh_rate", "screen_refresh_rate")),
        ("processor", "Processor", "Performance & OS", ("processor", "chipset", "soc", "cpu")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("storage", "Storage", "Memory & Storage", ("storage", "internal_storage", "rom")),
        ("rear_camera", "Camera Specifications", "Camera", ("rear_camera", "primary_camera", "primary_camera_setup", "camera_rear", "camera", "cameras", "camera_specs")),
        ("front_camera", "Front Camera", "Camera", ("front_camera", "secondary_camera", "selfie_camera", "camera_front")),
        ("battery", "Battery Capacity", "Battery & Charging", ("battery", "battery_capacity")),
        ("charging", "Charging Support", "Battery & Charging", ("charging", "fast_charging", "wired_fast_charging", "charging_support", "quick_charging")),
        ("operating_system", "Operating System", "Performance & OS", ("operating_system", "os", "software")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "network", "network_type", "wireless", "5g")),
        ("dimensions_weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "dimensions", "weight")),
    ],
    "Laptops": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("processor", "Processor & Generation", "Performance", ("processor", "cpu", "chip", "chipset")),
        ("processor_generation", "Processor Generation", "Performance", ("processor_generation", "cpu_generation", "generation")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("ram_type", "RAM Type", "Memory & Storage", ("ram_type", "memory_type")),
        ("storage", "SSD Capacity", "Memory & Storage", ("storage", "ssd", "ssd_capacity", "rom")),
        ("hdd", "HDD Capacity", "Memory & Storage", ("hdd", "hard_disk", "hard_drive")),
        ("graphics_card", "Graphics Card", "Performance", ("graphics_card", "gpu", "graphics")),
        ("display", "Display Size & Resolution", "Display", ("display", "screen_size", "resolution", "display_size")),
        ("refresh_rate", "Refresh Rate", "Display", ("refresh_rate", "screen_refresh_rate")),
        ("operating_system", "Operating System", "Software", ("operating_system", "os", "software")),
        ("battery", "Battery", "Battery & Power", ("battery", "battery_capacity", "battery_life")),
        ("connectivity", "Connectivity", "Connectivity & Ports", ("connectivity", "ports", "wifi", "bluetooth")),
        ("colour", "Colour", "General", ("colour", "color", "finish")),
        ("dimensions_weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "dimensions", "weight")),
    ],
    "Televisions": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("screen_size", "Screen Size", "Display", ("screen_size", "display_size")),
        ("display_technology", "Display Technology", "Display", ("display_technology", "panel", "display_type", "display")),
        ("resolution", "Resolution", "Display", ("resolution", "display_resolution")),
        ("refresh_rate", "Refresh Rate", "Display", ("refresh_rate",)),
        ("hdr_support", "HDR Support", "Display", ("hdr_support", "hdr")),
        ("operating_system", "Operating System", "Smart Features", ("operating_system", "os", "software", "platform")),
        ("audio_output", "Audio Output", "Audio", ("audio_output", "audio", "sound", "speakers")),
        ("hdmi_usb_ports", "HDMI & USB Ports", "Connectivity & Ports", ("hdmi_usb_ports", "ports", "hdmi", "usb")),
        ("connectivity", "Connectivity", "Connectivity & Ports", ("connectivity", "wifi", "bluetooth")),
    ],
    "Refrigerators": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("capacity", "Capacity", "Core Specs", ("capacity", "total_capacity")),
        ("door_type", "Type / Door Configuration", "Core Specs", ("door_type", "configuration", "type")),
        ("cooling_technology", "Cooling Technology", "Performance", ("cooling_technology", "cooling", "features")),
        ("defrost_type", "Defrosting Type", "Performance", ("defrost_type", "defrosting_type", "defrost")),
        ("energy_rating", "Energy Rating", "Efficiency", ("energy_rating", "star_rating")),
        ("compressor", "Compressor Type", "Performance", ("compressor", "compressor_type")),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions", "size")),
        ("warranty", "Warranty", "Warranty", ("warranty",)),
        ("number_of_doors", "Number of Doors", "Core Specs", ("number_of_doors", "doors", "door_count")),
        ("shelves", "Shelves", "Storage", ("shelves", "shelf_material", "number_of_shelves")),
        ("colour", "Colour", "General", ("colour", "color", "finish")),
    ],
    "Washing machines": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("capacity", "Capacity", "Core Specs", ("capacity", "wash_capacity")),
        ("machine_type", "Type", "Core Specs", ("machine_type", "type")),
        ("loading_type", "Loading Type", "Core Specs", ("loading_type", "load_type", "type")),
        ("energy_rating", "Energy Rating", "Efficiency", ("energy_rating", "star_rating", "energy")),
        ("spin_speed", "Spin Speed", "Performance", ("spin_speed", "max_spin_speed", "rpm")),
        ("wash_programs", "Wash Programs", "Features", ("wash_programs", "programs", "wash_modes")),
        ("motor_type", "Motor Type", "Performance", ("motor_type", "motor")),
        ("water_consumption", "Water Consumption", "Efficiency", ("water_consumption", "water_usage")),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions", "dimensions_weight", "size")),
        ("colour", "Colour", "General", ("colour", "color", "finish")),
    ],
    "Clothing": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model / Style", "General", ("model", "model_name", "style")),
        ("fabric_material", "Fabric / Material", "Material & Fit", ("fabric", "fabric_material", "material")),
        ("fit_type", "Fit Type", "Material & Fit", ("fit", "fit_type")),
        ("pattern", "Pattern / Design", "Design", ("pattern", "design")),
        ("colours", "Colours", "Design", ("colours", "colors", "colour", "color")),
        ("available_sizes", "Available Sizes", "Material & Fit", ("available_sizes", "sizes", "size")),
        ("care_instructions", "Care Instructions", "Care", ("care", "care_instructions", "wash_care")),
    ],
    "Shoes": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "style")),
        ("shoe_type", "Shoe Type", "Design", ("shoe_type", "type", "footwear_type")),
        ("material", "Material", "Design", ("material", "upper_material", "outer_material")),
        ("sole_material", "Sole Material", "Design", ("sole_material", "sole", "outsole", "midsole")),
        ("available_sizes", "Available Sizes", "Fit & Sizing", ("available_sizes", "sizes", "size")),
        ("colours", "Colours", "Design", ("colours", "colors", "color", "colour", "available_colours")),
        ("closure_type", "Closure Type", "Fit & Sizing", ("closure_type", "closure", "fastening")),
        ("intended_usage", "Intended Usage", "Usage", ("intended_usage", "usage", "activity", "sport")),
        ("gender", "Gender", "Fit & Sizing", ("gender", "target_gender")),
        ("fit", "Fit", "Fit & Sizing", ("fit", "fit_type", "width")),
    ],
    "Headphones": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("form_factor", "Form Factor", "Design", ("form_factor", "type", "style")),
        ("driver", "Driver Size", "Audio", ("driver", "driver_size")),
        ("noise_cancellation", "Noise Cancellation", "Audio", ("noise_cancellation", "anc")),
        ("battery", "Battery Life", "Battery & Charging", ("battery", "battery_life", "playback")),
        ("charging", "Charging Support", "Battery & Charging", ("charging", "fast_charging")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "bluetooth", "codecs")),
        ("weight", "Weight", "Dimensions & Weight", ("weight",)),
    ],
    "Earbuds": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("driver", "Driver Size", "Audio", ("driver", "driver_size")),
        ("noise_cancellation", "Noise Cancellation", "Audio", ("noise_cancellation", "anc")),
        ("battery", "Battery Life (with Case)", "Battery & Charging", ("battery", "battery_life", "playback")),
        ("charging", "Charging Support", "Battery & Charging", ("charging", "wireless_charging")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "bluetooth")),
        ("water_resistance", "Water Resistance", "Durability", ("water_resistance", "ip_rating")),
    ],
    "Smartwatches": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("display", "Display", "Display", ("display", "screen_size", "display_size")),
        ("battery", "Battery Life", "Battery & Power", ("battery", "battery_life")),
        ("sensors", "Health & Fitness Sensors", "Features", ("sensors", "health_features")),
        ("water_resistance", "Water Resistance", "Durability", ("water_resistance", "ip_rating")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "bluetooth", "gps", "lte")),
        ("compatibility", "Compatibility", "Software", ("compatibility", "os", "software")),
    ],
    "Cameras": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("sensor", "Sensor Type & Resolution", "Imaging", ("sensor", "resolution", "megapixels")),
        ("lens_mount", "Lens / Mount", "Imaging", ("lens_mount", "lens")),
        ("video", "Video Recording", "Video", ("video", "video_resolution")),
        ("iso_range", "ISO Range", "Imaging", ("iso_range", "iso")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "wifi", "bluetooth")),
        ("battery", "Battery", "Battery & Power", ("battery", "battery_life")),
        ("weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "weight", "dimensions")),
    ],
    "Tablets": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("display", "Display Size & Technology", "Display", ("display", "screen_size", "resolution")),
        ("processor", "Processor", "Performance", ("processor", "chipset", "cpu")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("storage", "Storage", "Memory & Storage", ("storage", "internal_storage")),
        ("camera", "Camera", "Camera", ("camera",)),
        ("battery", "Battery & Charging", "Battery & Charging", ("battery", "charging")),
        ("operating_system", "Operating System", "Software", ("operating_system", "os", "software")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "wifi", "cellular")),
    ],
    "Desktops": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("processor", "Processor", "Performance", ("processor", "cpu")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("storage", "Storage", "Memory & Storage", ("storage", "ssd")),
        ("graphics_card", "Graphics Card", "Performance", ("graphics_card", "gpu")),
        ("operating_system", "Operating System", "Software", ("operating_system", "os", "software")),
        ("connectivity", "Connectivity & Ports", "Connectivity", ("connectivity", "ports")),
        ("dimensions_weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "dimensions", "weight")),
    ],
    "Air conditioners": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("capacity", "Cooling Capacity (Ton)", "Core Specs", ("capacity", "tonnage")),
        ("ac_type", "AC Type", "Core Specs", ("ac_type", "type")),
        ("energy_rating", "Energy Rating", "Efficiency", ("energy_rating", "star_rating", "iseer")),
        ("compressor", "Compressor", "Performance", ("compressor", "inverter")),
        ("condenser", "Condenser Coil", "Build", ("condenser", "coil_material")),
        ("noise_level", "Noise Level", "Performance", ("noise_level",)),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions",)),
    ],
    "Books": [
        ("author", "Author", "Book Details", ("author",)),
        ("publisher", "Publisher", "Book Details", ("publisher",)),
        ("format", "Format", "Book Details", ("format", "binding")),
        ("pages", "Page Count", "Book Details", ("pages", "page_count")),
        ("language", "Language", "Book Details", ("language",)),
        ("isbn", "ISBN", "Book Details", ("isbn",)),
    ],
    "Furniture": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("material", "Material", "Build", ("material",)),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions", "size")),
        ("weight_capacity", "Weight Capacity", "Build", ("weight_capacity", "load_capacity")),
        ("colour", "Colour", "Design", ("colour", "color")),
        ("assembly", "Assembly", "Features", ("assembly",)),
        ("warranty", "Warranty", "Warranty", ("warranty",)),
    ],
    "Beauty products": [
        ("brand", "Brand", "General", ("brand",)),
        ("volume", "Net Volume / Weight", "General", ("volume", "net_weight", "size")),
        ("key_actives", "Key Ingredients", "Formulation", ("key_actives", "ingredients")),
        ("skin_type", "Suitable Skin/Hair Type", "Usage", ("skin_type", "hair_type")),
        ("usage", "Usage & Benefits", "Usage", ("usage", "benefits")),
    ],
    "Grocery products": [
        ("brand", "Brand", "General", ("brand",)),
        ("net_weight", "Net Weight / Volume", "General", ("net_weight", "weight", "volume")),
        ("dietary", "Dietary Info", "Nutrition", ("dietary", "type")),
        ("ingredients", "Ingredients", "Nutrition", ("ingredients",)),
        ("shelf_life", "Shelf Life", "Storage", ("shelf_life",)),
    ],
    "Sports products": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("material", "Material", "Build", ("material",)),
        ("weight", "Weight", "Dimensions & Weight", ("weight",)),
        ("balance", "Balance / Fit", "Performance", ("balance", "size", "fit")),
        ("intended_usage", "Intended Usage", "Usage", ("intended_usage", "usage", "sport")),
    ],
    "Automotive products": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("resolution", "Resolution / Rating", "Core Specs", ("resolution", "rating")),
        ("compatibility", "Compatibility", "Fit", ("compatibility",)),
        ("features", "Key Features", "Features", ("features", "fov", "storage")),
        ("warranty", "Warranty", "Warranty", ("warranty",)),
    ],
    "General": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("material", "Material / Build", "Build & Design", ("material", "build")),
        ("colour", "Colour / Finish", "Build & Design", ("colour", "color")),
        ("dimensions_weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "dimensions", "weight")),
        ("warranty", "Warranty", "Warranty", ("warranty",)),
    ],
}

SPEC_COMPLETION_SYSTEM_PROMPT = (
    "You are a factual technical specification researcher for SMARTSHOP AI. "
    "Retrieve and verify only missing specifications for the exact product title, brand, model, and variant supplied. "
    "Never mix specs from other models or variants, never invent uncertain numbers, never return raw JSON/dicts "
    "as field values, and always output \"Not Available\" for any field you cannot verify reliably."
)


def _get_product_lock(product_id: int) -> threading.Lock:
    with _PRODUCT_LOCKS_GUARD:
        lock = _PRODUCT_LOCKS.get(product_id)
        if lock is None:
            lock = threading.Lock()
            _PRODUCT_LOCKS[product_id] = lock
        return lock


def _safe_http_url(raw_url: Any) -> Optional[str]:
    if not raw_url or not isinstance(raw_url, str):
        return None
    s = raw_url.strip()
    try:
        parsed = urlparse(s)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return s[:1024]
    except Exception:
        return None
    return None


def _looks_like_raw_object_string(text: str) -> bool:
    s = text.strip()
    if "[object object]" in s.lower():
        return True
    if (s.startswith("{") and s.endswith("}") and (":" in s)) or (s.startswith("[{") and s.endswith("}]")):
        return True
    return False


def _clean_raw_value(val: Any) -> Optional[str]:
    if val is None or isinstance(val, dict):
        return None
    if isinstance(val, bool):
        return "Yes" if val else "No"
    if isinstance(val, list):
        items: List[str] = []
        for x in val:
            cleaned = _clean_raw_value(x)
            if cleaned:
                items.append(cleaned)
        if not items:
            return None
        joined = ", ".join(items)
        return joined[:320] if joined.lower() not in UNAVAILABLE_SENTINELS else None
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(val)).strip()
    if not text or text.lower() in UNAVAILABLE_SENTINELS or _looks_like_raw_object_string(text):
        return None
    return text[:320]


def _decode_structured_value(value: Any) -> Any:
    """Decode JSON and Python-literal container strings without evaluating code."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if len(text) < 2 or text[0] not in "{[":
        return value
    for parser in (json.loads, ast.literal_eval):
        try:
            decoded = parser(text)
            if isinstance(decoded, (dict, list, tuple)):
                return decoded
        except (ValueError, SyntaxError, TypeError, json.JSONDecodeError):
            continue
    return value


def _normalize_spec_key(key: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")


def _extract_verified_map(raw_specs: Any) -> Dict[str, str]:
    """Flatten provider/database specification shapes into verified key/value pairs.

    Supports nested sections, JSON/Python-literal strings, and feature arrays such as
    ``[{"title": "Display Size", "value": "6.2-inch"}]``. No object repr is emitted.
    """
    out: Dict[str, str] = {}
    root = _decode_structured_value(raw_specs)
    if not isinstance(root, dict):
        return out

    def add(key: Any, value: Any) -> None:
        norm = _normalize_spec_key(key)
        if not norm or norm in INTERNAL_SPEC_KEYS or norm.startswith("_"):
            return
        decoded = _decode_structured_value(value)
        if isinstance(decoded, (dict, list, tuple)):
            walk(decoded, norm)
            return
        cleaned = _clean_raw_value(decoded)
        if cleaned:
            if norm in out and cleaned.lower() not in out[norm].lower():
                out[norm] = f"{out[norm]}, {cleaned}"[:320]
            else:
                out.setdefault(norm, cleaned)

    def walk(node: Any, parent: str = "") -> None:
        node = _decode_structured_value(node)
        if isinstance(node, (list, tuple)):
            for item in node:
                item = _decode_structured_value(item)
                if isinstance(item, dict):
                    label = next((item.get(k) for k in ("title", "name", "key", "label", "attribute", "feature") if item.get(k) is not None), None)
                    value = next((item.get(k) for k in ("value", "description", "text") if item.get(k) is not None), None)
                    if label is not None and value is not None:
                        add(label, value)
                        continue
                    walk(item, parent)
                elif isinstance(item, (list, tuple)):
                    walk(item, parent)
                elif isinstance(item, str) and ":" in item:
                    label, value = item.split(":", 1)
                    if label.strip() and value.strip():
                        add(label, value)
                elif parent:
                    # Plain feature strings are descriptive content, not a value for the parent key.
                    text = _clean_raw_value(item)
                    if text and ":" in text:
                        label, value = text.split(":", 1)
                        if label.strip() and value.strip():
                            add(label, value)
            return
        if not isinstance(node, dict):
            return
        # A single attribute object may itself be {title/name, value}.
        label = next((node.get(k) for k in ("title", "name", "key", "label", "attribute") if node.get(k) is not None), None)
        value = next((node.get(k) for k in ("value", "description", "text") if node.get(k) is not None), None)
        if label is not None and value is not None:
            add(label, value)
            return
        for key, value in node.items():
            norm = _normalize_spec_key(key)
            if norm in INTERNAL_SPEC_KEYS or norm.startswith("_"):
                continue
            # Provider metadata containers are traversed, not shown as a raw field.
            if norm in {"features", "feature", "specifications", "specification", "attributes", "attribute", "technical_details", "technical_specs", "product_details", "details"}:
                walk(value, "features" if norm in {"features", "feature"} else "")
            elif isinstance(_decode_structured_value(value), (dict, list, tuple)):
                walk(value, norm)
            else:
                add(key, value)

    def walk_scalar_support(node: Any, parent: str = "") -> None:
        decoded = _decode_structured_value(node)
        if isinstance(decoded, str):
            text = decoded.strip()
            if parent == "features" and text and ":" not in text:
                add("features", text)
            elif parent in {"features", "feature", "highlights", "description"} and ":" in text:
                label, value = text.split(":", 1)
                if label.strip() and value.strip():
                    add(label, value)
            return
        if isinstance(decoded, (list, tuple)):
            for item in decoded:
                walk_scalar_support(item, parent)
        elif isinstance(decoded, dict):
            for key, value in decoded.items():
                walk_scalar_support(value, _normalize_spec_key(key))

    walk(root)
    walk_scalar_support(root)
    return out


def _extract_description_spec_pairs(description: Optional[str]) -> Dict[str, str]:
    """Read explicit ``Label: value`` lines from descriptions without treating prose as specs."""
    out: Dict[str, str] = {}
    if not isinstance(description, str):
        return out
    for line in re.split(r"[\r\n;]+", description):
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        label = label.strip(" -*\t")
        if not label or len(label) > 64 or re.search(r"[.!?]", label):
            continue
        key = _normalize_spec_key(label)
        cleaned = _clean_raw_value(value)
        if key and cleaned:
            out.setdefault(key, cleaned)
    return out


def _get_cached_ai_specs(
    raw_specs: Dict[str, Any],
    product_title: str,
) -> Tuple[Dict[str, Dict[str, Optional[str]]], List[Dict[str, Any]], List[Dict[str, str]], dict]:
    """Read cached AI-assisted spec completions matching this exact product title."""
    block = raw_specs.get("_ai_spec_completion") if isinstance(raw_specs, dict) else None
    if not isinstance(block, dict):
        return {}, [], [], {}
    if block.get("version") not in _ACCEPTED_CACHE_VERSIONS or block.get("title") != product_title:
        return {}, [], [], {}

    fields_raw = block.get("fields")
    cleaned_fields: Dict[str, Dict[str, Optional[str]]] = {}
    if isinstance(fields_raw, dict):
        for k, v in fields_raw.items():
            key_norm = str(k).strip().lower()
            if isinstance(v, dict):
                val = _clean_raw_value(v.get("value"))
                if val:
                    cleaned_fields[key_norm] = {
                        "value": val,
                        "source_label": _clean_raw_value(v.get("source_label")),
                        "source_url": _safe_http_url(v.get("source_url")),
                    }
            else:
                val = _clean_raw_value(v)
                if val:
                    cleaned_fields[key_norm] = {
                        "value": val,
                        "source_label": None,
                        "source_url": None,
                    }

    dynamic_raw = block.get("dynamic_specs") or []
    cleaned_dynamic: List[Dict[str, Any]] = []
    if isinstance(dynamic_raw, list):
        for item in dynamic_raw:
            if not isinstance(item, dict):
                continue
            val = _clean_raw_value(item.get("value"))
            lbl = _clean_raw_value(item.get("label"))
            sec = _clean_raw_value(item.get("section")) or "Additional Specifications"
            if val and lbl:
                cleaned_dynamic.append(
                    {
                        "section": sec[:80],
                        "label": lbl[:80],
                        "value": val,
                        "source_label": _clean_raw_value(item.get("source_label")),
                        "source_url": _safe_http_url(item.get("source_url")),
                    }
                )

    sources_raw = block.get("sources") or []
    cleaned_sources: List[Dict[str, str]] = []
    if isinstance(sources_raw, list):
        seen_urls = set()
        for src in sources_raw:
            if not isinstance(src, dict):
                continue
            title = _clean_raw_value(src.get("title"))
            url = _safe_http_url(src.get("url"))
            if url and url not in seen_urls:
                seen_urls.add(url)
                cleaned_sources.append(
                    {
                        "title": title or urlparse(url).netloc,
                        "url": url,
                        "source_type": str(src.get("source_type") or "web_grounded"),
                    }
                )

    return cleaned_fields, cleaned_dynamic, cleaned_sources, block


def _extract_model_from_title(product: Product) -> Optional[str]:
    """Return exact model display string from title without inventing specs."""
    title = (product.title or "").strip()
    if not title:
        return None
    base = re.split(r"\s+[|\-]\s+(?:buy|online|price)", title, flags=re.IGNORECASE)[0].strip()
    return base[:180] or None


def _build_sections_from_product(
    product: Product,
    ai_status: str = "not_requested",
    provider_used: str = "none",
    model_used: str = "none",
    cached: bool = False,
    notice: Optional[str] = None,
) -> Tuple[StructuredSpecificationsResponse, List[Dict[str, str]]]:
    """Construct category-specific organized spec sections and return missing fields list."""
    decoded_specs = _decode_structured_value(product.specs_json)
    raw_specs = decoded_specs if isinstance(decoded_specs, dict) else {}
    verified_map = _extract_verified_map(raw_specs)
    for key, value in _extract_description_spec_pairs(product.description).items():
        verified_map.setdefault(key, value)
    ai_map, dynamic_ai_specs, ai_sources, ai_meta = _get_cached_ai_specs(raw_specs, product.title)

    canon_cat = infer_canonical_category(product.title, product.category)
    template = CATEGORY_SPEC_TEMPLATES.get(canon_cat) or CATEGORY_SPEC_TEMPLATES["General"]

    consumed_keys = set()
    section_order: List[str] = []
    sections_dict: Dict[str, List[SpecAttributeItem]] = {}
    missing_fields: List[Dict[str, str]] = []

    verified_count = 0
    ai_assisted_count = 0
    unavailable_count = 0

    source_store_hint = _clean_raw_value(raw_specs.get("source_store")) or _clean_raw_value(product.source_provider) or "Database"
    source_url_hint = None
    try:
        source_url_hint = next(
            (
                _safe_http_url(price.product_url)
                for price in (product.prices or [])
                if price.product_url
                and price.store
                and price.store.name
                and price.store.name.lower() == source_store_hint.lower()
            ),
            None,
        )
        if not source_url_hint:
            source_url_hint = next(
                (_safe_http_url(price.product_url) for price in (product.prices or []) if price.product_url),
                None,
            )
    except Exception:
        source_url_hint = None

    for key, label, section_name, aliases in template:
        if section_name not in sections_dict:
            sections_dict[section_name] = []
            section_order.append(section_name)

        found_val: Optional[str] = None
        source = "unavailable"
        src_label: Optional[str] = None
        src_url: Optional[str] = None

        if key == "brand" and product.brand and product.brand.strip():
            found_val = product.brand.strip()
            source = "verified"
            src_label = "Product Catalog"
            consumed_keys.add("brand")
        elif key == "model":
            for al in aliases:
                if al in verified_map:
                    found_val = verified_map[al]
                    source = "verified"
                    src_label = source_store_hint
                    consumed_keys.add(al)
                    break
            if not found_val:
                title_model = _extract_model_from_title(product)
                if title_model:
                    found_val = title_model
                    source = "verified"
                    src_label = "Product Catalog"
        else:
            for al in aliases:
                if al in verified_map:
                    found_val = verified_map[al]
                    source = "verified"
                    src_label = source_store_hint
                    consumed_keys.add(al)
                    break

            if found_val is None and key in ai_map:
                entry = ai_map[key]
                found_val = entry.get("value")
                source = "ai_assisted"
                src_label = entry.get("source_label") or ("Web-Grounded AI" if entry.get("source_url") else "Gemini AI")
                src_url = entry.get("source_url")

        if found_val is None:
            missing_fields.append({"key": key, "label": label})
            unavailable_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(key=key, label=label, value="Not Available", source="unavailable")
            )
        elif source == "verified":
            verified_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(
                    key=key,
                    label=label,
                    value=found_val,
                    source="verified",
                    source_label=src_label,
                    source_url=source_url_hint,
                )
            )
        else:
            ai_assisted_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(
                    key=key,
                    label=label,
                    value=found_val,
                    source="ai_assisted",
                    source_label=src_label,
                    source_url=src_url,
                )
            )

    # Append additional verified DB attributes not covered by the template
    extra_items: List[SpecAttributeItem] = []
    for k_low, val in verified_map.items():
        if k_low in consumed_keys:
            continue
        pretty_label = k_low.replace("_", " ").title()
        extra_items.append(
            SpecAttributeItem(
                key=k_low,
                label=pretty_label,
                value=val,
                source="verified",
                source_label=source_store_hint,
            )
        )
        verified_count += 1

    if extra_items:
        extra_section_name = "Additional Verified Specifications"
        sections_dict[extra_section_name] = extra_items
        section_order.append(extra_section_name)

    # Append dynamic AI-assisted specs (never colliding with existing verified labels)
    existing_labels = {
        attr.label.lower()
        for attrs in sections_dict.values()
        for attr in attrs
    }
    for d in dynamic_ai_specs:
        lbl = d["label"]
        if lbl.lower() in existing_labels:
            continue
        sec_name = d["section"]
        if sec_name not in sections_dict:
            sections_dict[sec_name] = []
            section_order.append(sec_name)
        key_slug = re.sub(r"[^a-z0-9]+", "_", lbl.lower()).strip("_") or "spec"
        sections_dict[sec_name].append(
            SpecAttributeItem(
                key=f"dyn_{key_slug}",
                label=lbl,
                value=d["value"],
                source="ai_assisted",
                source_label=d.get("source_label") or ("Web-Grounded AI" if d.get("source_url") else "Gemini AI"),
                source_url=d.get("source_url"),
            )
        )
        existing_labels.add(lbl.lower())
        ai_assisted_count += 1

    sections = [
        SpecSectionResponse(section=sec_name, attributes=sections_dict[sec_name])
        for sec_name in section_order
        if sections_dict[sec_name]
    ]

    effective_status = ai_status
    effective_provider = provider_used
    effective_model = model_used
    effective_cached = cached
    web_grounded = bool(ai_meta.get("web_grounded", False)) if ai_meta else False
    matched_model = _clean_raw_value(ai_meta.get("matched_model")) if ai_meta else _extract_model_from_title(product)
    completed_at = None

    if ai_meta:
        if effective_status == "not_requested":
            effective_status = str(ai_meta.get("ai_status") or "connected")
            effective_provider = str(ai_meta.get("provider_used") or "gemini")
            effective_model = str(ai_meta.get("model_used") or "unknown")
            effective_cached = True
        if ai_meta.get("completed_at"):
            try:
                completed_at = datetime.fromisoformat(str(ai_meta["completed_at"]))
            except ValueError:
                completed_at = None

    has_current_cache = bool(ai_meta and ai_meta.get("version") == SPEC_COMPLETION_VERSION and ai_meta.get("ai_status") == "connected")
    needs_ai_completion = bool(missing_fields) and not has_current_cache

    source_refs = [
        SpecSourceRef(
            title=s["title"],
            url=s.get("url"),
            source_type=s.get("source_type") or "web_grounded",
        )
        for s in ai_sources
    ]

    return (
        StructuredSpecificationsResponse(
            product_id=product.id,
            product_title=product.title,
            category=canon_cat,
            model_variant_matched=matched_model,
            sections=sections,
            verified_count=verified_count,
            ai_assisted_count=ai_assisted_count,
            unavailable_count=unavailable_count,
            missing_field_keys=[m["key"] for m in missing_fields],
            needs_ai_completion=needs_ai_completion,
            ai_status=effective_status,
            provider_used=effective_provider,
            model_used=effective_model,
            web_grounded=web_grounded,
            sources=source_refs,
            cached=effective_cached,
            completed_at=completed_at,
            notice=notice,
        ),
        missing_fields,
    )


def get_structured_specifications(db: Session, product_id: int) -> Optional[StructuredSpecificationsResponse]:
    """Return organized category-specific specifications immediately (non-blocking) with cache status."""
    product = db.get(Product, product_id)
    if not product:
        return None
    resp, _ = _build_sections_from_product(product)
    return resp


def _parse_ai_spec_payload(
    parsed: Dict[str, Any],
    allowed_keys: set,
    grounding_sources: List[Dict[str, str]],
    expected_title: str = "",
    expected_brand: str = "",
) -> Tuple[Optional[str], Dict[str, Dict[str, Optional[str]]], List[Dict[str, Any]], List[Dict[str, str]]]:
    """Accept BOTH the rich web-grounded schema AND legacy flat key->value dicts."""
    matched_model = _clean_raw_value(parsed.get("matched_model"))
    accepted_fields: Dict[str, Dict[str, Optional[str]]] = {}
    dynamic_specs: List[Dict[str, Any]] = []
    sources: List[Dict[str, str]] = []
    seen_urls = set()

    # Model output without actual Google Search grounding is internal model knowledge,
    # not a reliable source for product specifications.
    grounded_urls = {
        url for item in (grounding_sources or [])
        if (url := _safe_http_url(item.get("url")))
    }
    if not grounded_urls:
        return matched_model, accepted_fields, dynamic_specs, sources

    # Require Gemini's reported identity to retain brand, model, and variant markers.
    # The search grounding may find correct sources for the wrong capacity/tier otherwise.
    if not _model_identity_matches(expected_title, expected_brand, matched_model):
        return matched_model, accepted_fields, dynamic_specs, sources

    # 1. Always prioritize verified URLs returned directly by Gemini grounding_metadata
    for gs in grounding_sources or []:
        url = _safe_http_url(gs.get("url"))
        if url and url not in seen_urls:
            seen_urls.add(url)
            sources.append(
                {
                    "title": _clean_raw_value(gs.get("title")) or urlparse(url).netloc,
                    "url": url,
                    "source_type": "web_grounded",
                }
            )

    # 2. Only merge prompt-reported URLs if they are valid https/http URLs
    raw_sources = parsed.get("sources")
    if isinstance(raw_sources, list):
        for rs in raw_sources:
            if not isinstance(rs, dict):
                continue
            url = _safe_http_url(rs.get("url"))
            if url and url in grounded_urls and url not in seen_urls:
                # Only treat URLs matching grounding metadata as web_grounded
                src_type = "web_grounded" if any(gs.get("url") == url for gs in (grounding_sources or [])) else "ai_model"
                if src_type == "web_grounded" or len(sources) < 8:
                    seen_urls.add(url)
                    sources.append(
                        {
                            "title": _clean_raw_value(rs.get("title")) or urlparse(url).netloc,
                            "url": url,
                            "source_type": src_type,
                        }
                    )

    default_source_label = sources[0]["title"] if sources else None
    default_source_url = sources[0]["url"] if sources else None

    # 3. Parse specifications map (new nested shape OR legacy flat shape)
    specs_dict = parsed.get("specifications") if isinstance(parsed.get("specifications"), dict) else parsed
    for raw_k, raw_v in specs_dict.items():
        k_norm = str(raw_k).strip().lower()
        if k_norm not in allowed_keys:
            # Strict guard: NEVER accept or overwrite verified/non-missing keys!
            continue
        if isinstance(raw_v, dict):
            cleaned_val = _clean_raw_value(raw_v.get("value"))
            if not cleaned_val:
                continue
            requested_url = _safe_http_url(raw_v.get("source_url"))
            src_url = requested_url if requested_url in grounded_urls else default_source_url
            src_lbl = _clean_raw_value(raw_v.get("source_label")) or default_source_label
            accepted_fields[k_norm] = {
                "value": cleaned_val,
                "source_label": src_lbl,
                "source_url": src_url,
            }
        else:
            cleaned_val = _clean_raw_value(raw_v)
            if cleaned_val:
                accepted_fields[k_norm] = {
                    "value": cleaned_val,
                    "source_label": default_source_label,
                    "source_url": default_source_url,
                }

    # 4. Parse dynamic category-specific specifications
    raw_dynamic = parsed.get("dynamic_specifications")
    if isinstance(raw_dynamic, list):
        for item in raw_dynamic[:8]:
            if not isinstance(item, dict):
                continue
            lbl = _clean_raw_value(item.get("label"))
            val = _clean_raw_value(item.get("value"))
            sec = _clean_raw_value(item.get("section")) or "Additional Specifications"
            if not lbl or not val:
                continue
            dynamic_specs.append(
                {
                    "section": sec[:80],
                    "label": lbl[:80],
                    "value": val,
                    "source_label": _clean_raw_value(item.get("source_label")) or default_source_label,
                    "source_url": (
                        _safe_http_url(item.get("source_url"))
                        if _safe_http_url(item.get("source_url")) in grounded_urls
                        else default_source_url
                    ),
                }
            )

    return matched_model, accepted_fields, dynamic_specs, sources


def _model_identity_matches(title: str, brand: str, matched_model: Optional[str]) -> bool:
    if not title or not matched_model:
        return False
    title_norm = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
    match_norm = re.sub(r"[^a-z0-9]+", " ", matched_model.lower()).strip()
    title_tokens = set(title_norm.split())
    match_tokens = set(match_norm.split())
    brand_tokens = {token for token in re.sub(r"[^a-z0-9]+", " ", (brand or "").lower()).split() if token}
    if brand_tokens and not brand_tokens.issubset(match_tokens):
        return False
    title_compact = re.sub(r"[^a-z0-9]", "", title.lower())
    match_compact = re.sub(r"[^a-z0-9]", "", matched_model.lower())
    model_markers = re.findall(r"\b[a-z]{0,5}\d+[a-z]{0,5}\b", title_norm)
    if not all(marker in match_compact for marker in model_markers):
        return False
    # Storage, memory, capacity, size and named tier markers are variant discriminators.
    variant_markers = re.findall(
        r"\b\d+(?:\.\d+)?\s?(?:gb|tb|mah|wh|inch|in|cm|mm|ton|kg|l)\b|\b(?:pro|max|ultra|plus|mini|fe|lite)\b",
        title_norm,
    )
    return all(re.sub(r"\s+", "", marker) in match_compact for marker in variant_markers)


def complete_missing_specifications(
    db: Session,
    product_id: int,
    force: bool = False,
    auto_triggered: bool = False,
    preferred_provider: Optional[str] = "gemini",
    ai_manager: Optional[AIManager] = None,
) -> Optional[StructuredSpecificationsResponse]:
    """Retrieve and cache missing category-specific specs via web-grounded Gemini AI.

    - Deduplicates concurrent in-flight requests per product_id.
    - NEVER overwrites verified PostgreSQL specifications.
    - Respects a short cooldown on failed auto-triggered requests.
    """
    lock = _get_product_lock(product_id)
    with lock:
        product = db.scalars(
            select_product := _select_product_with_prices(product_id)
        ).unique().first()
        if not product:
            return None

        # Short failure cooldown for automatic background fetches so outages never spam Gemini
        if auto_triggered and not force:
            last_fail = _AUTO_FAIL_TIMESTAMPS.get(product_id, 0.0)
            if last_fail and (time.monotonic() - last_fail) < _AUTO_FAILURE_COOLDOWN_SECONDS:
                resp, _ = _build_sections_from_product(
                    product,
                    ai_status="cooldown",
                    notice="Specification lookup was recently attempted; click Refresh Specs to retry.",
                )
                return resp

        raw_specs = dict(product.specs_json) if isinstance(product.specs_json, dict) else {}
        existing_ai_map, existing_dynamic, existing_sources, existing_ai_meta = _get_cached_ai_specs(
            raw_specs, product.title
        )

        # If force=True, ignore cached AI completions while keeping verified DB specs intact
        if force and "_ai_spec_completion" in raw_specs:
            temp_product = Product(
                id=product.id,
                title=product.title,
                brand=product.brand,
                category=product.category,
                source_provider=product.source_provider,
                specs_json={k: v for k, v in raw_specs.items() if k != "_ai_spec_completion"},
            )
            _, missing_fields = _build_sections_from_product(temp_product)
        else:
            curr_resp, missing_fields = _build_sections_from_product(product)
            if not missing_fields:
                return curr_resp
            if (
                not force
                and existing_ai_meta
                and existing_ai_meta.get("version") == SPEC_COMPLETION_VERSION
                and existing_ai_meta.get("ai_status") == "connected"
            ):
                curr_resp.cached = True
                return curr_resp

        if not missing_fields:
            resp, _ = _build_sections_from_product(product, ai_status="complete")
            return resp

        verified_map = _extract_verified_map(raw_specs)
        canon_cat = infer_canonical_category(product.title, product.category)

        store_context: List[Dict[str, str]] = []
        for pp in (product.prices or [])[:4]:
            if pp.store and pp.store.name:
                store_context.append({"store": pp.store.name, "url": pp.product_url or ""})

        mgr = ai_manager or get_ai_manager()
        prompt = build_spec_completion_prompt(
            product_title=product.title,
            brand=product.brand,
            category=canon_cat,
            verified_specs=verified_map,
            missing_fields=missing_fields,
            description=product.description,
            store_context=store_context,
        )

        ai_res = mgr.generate(
            AIRequest(
                messages=[AIMessage(role="user", content=prompt)],
                system_instruction=SPEC_COMPLETION_SYSTEM_PROMPT,
                max_tokens=1500,
                temperature=0.05,
                enable_web_search=True,
                timeout_seconds=22.0,
            ),
            preferred_provider=preferred_provider or "gemini",
        )

        if ai_res.status != "connected" or not ai_res.text or ai_res.provider_used != "gemini":
            _AUTO_FAIL_TIMESTAMPS[product_id] = time.monotonic()
            resp, _ = _build_sections_from_product(
                product,
                ai_status=ai_res.status if ai_res.provider_used == "gemini" else "gemini_unavailable",
                provider_used=ai_res.provider_used,
                model_used=ai_res.model_used,
                cached=False,
                notice=ai_res.error_reason
                or "Gemini web-grounded lookup is unavailable. Missing specifications remain marked Not Available.",
            )
            return resp

        parsed = extract_json_payload(ai_res.text)
        if not isinstance(parsed, dict):
            _AUTO_FAIL_TIMESTAMPS[product_id] = time.monotonic()
            resp, _ = _build_sections_from_product(
                product,
                ai_status="invalid_ai_json",
                provider_used=ai_res.provider_used,
                model_used=ai_res.model_used,
                cached=False,
                notice="AI returned malformed specification JSON. Existing verified specs were left unchanged.",
            )
            return resp

        _AUTO_FAIL_TIMESTAMPS.pop(product_id, None)
        allowed_keys = {m["key"] for m in missing_fields}
        matched_model, new_ai_fields, new_dynamic, new_sources = _parse_ai_spec_payload(
            parsed,
            allowed_keys=allowed_keys,
            grounding_sources=list(getattr(ai_res, "sources", None) or []),
            expected_title=product.title,
            expected_brand=product.brand,
        )
        if not _model_identity_matches(product.title, product.brand, matched_model):
            matched_model = None

        accepted_ai_fields: Dict[str, Dict[str, Optional[str]]] = {} if force else dict(existing_ai_map)
        accepted_ai_fields.update(new_ai_fields)
        merged_dynamic = new_dynamic if (force or new_dynamic) else existing_dynamic
        merged_sources = new_sources if (force or new_sources) else existing_sources
        is_grounded = bool(getattr(ai_res, "grounded", False))

        now = datetime.now(timezone.utc)
        updated_specs = dict(raw_specs)
        updated_specs["_ai_spec_completion"] = {
            "version": SPEC_COMPLETION_VERSION,
            "title": product.title,
            "matched_model": matched_model or _extract_model_from_title(product),
            "fields": accepted_ai_fields,
            "dynamic_specs": merged_dynamic,
            "sources": merged_sources,
            "web_grounded": is_grounded,
            "ai_status": "connected",
            "provider_used": ai_res.provider_used,
            "model_used": ai_res.model_used,
            "completed_at": now.isoformat(),
        }
        product.specs_json = updated_specs
        db.flush()

        ground_tag = " (web-grounded)" if is_grounded else ""
        resp, _ = _build_sections_from_product(
            product,
            ai_status="connected",
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            cached=False,
            notice=(
                f"Retrieved {len(accepted_ai_fields)} specification(s) via {ai_res.provider_used.capitalize()}{ground_tag}. "
                "Verified PostgreSQL specifications were preserved unchanged."
            )
            if accepted_ai_fields
            else "No additional specifications could be verified reliably for this exact variant.",
        )
        return resp


def _select_product_with_prices(product_id: int):
    from sqlalchemy import select

    return (
        select(Product)
        .options(joinedload(Product.prices).joinedload(ProductPrice.store))
        .where(Product.id == product_id)
    )
