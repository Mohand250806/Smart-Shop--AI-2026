"""Category-specific Technical Specifications builder and Gemini AI missing-spec completion service."""

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from models.product import Product
from schemas.product import (
    SpecAttributeItem,
    SpecSectionResponse,
    StructuredSpecificationsResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import build_spec_completion_prompt
from services.ai.response_parser import extract_json_payload
from utils.product_filters import infer_canonical_category

SPEC_COMPLETION_VERSION = "specs-v1"

# Keys stored in specs_json that represent internal metadata, never user-facing specs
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
        ("display", "Display Size & Technology", "Display", ("display", "display_size", "screen_size", "display_technology", "panel")),
        ("resolution", "Resolution", "Display", ("resolution", "display_resolution", "screen_resolution")),
        ("processor", "Processor", "Performance & OS", ("processor", "chipset", "soc", "cpu")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("storage", "Storage", "Memory & Storage", ("storage", "internal_storage", "rom")),
        ("camera", "Camera Specifications", "Camera", ("camera", "rear_camera", "cameras", "camera_specs")),
        ("battery", "Battery Capacity", "Battery & Charging", ("battery", "battery_capacity")),
        ("charging", "Charging Support", "Battery & Charging", ("charging", "fast_charging", "charging_support")),
        ("operating_system", "Operating System", "Performance & OS", ("operating_system", "os", "software")),
        ("connectivity", "Connectivity", "Connectivity", ("connectivity", "network", "wireless", "5g")),
        ("dimensions_weight", "Dimensions & Weight", "Dimensions & Weight", ("dimensions_weight", "dimensions", "weight")),
    ],
    "Laptops": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("processor", "Processor & Generation", "Performance", ("processor", "cpu", "chip", "processor_generation")),
        ("ram", "RAM", "Memory & Storage", ("ram", "memory")),
        ("storage", "SSD Capacity", "Memory & Storage", ("storage", "ssd", "ssd_capacity", "rom")),
        ("graphics_card", "Graphics Card", "Performance", ("graphics_card", "gpu", "graphics")),
        ("display", "Display Size & Resolution", "Display", ("display", "screen_size", "resolution", "display_size")),
        ("refresh_rate", "Refresh Rate", "Display", ("refresh_rate", "screen_refresh_rate")),
        ("operating_system", "Operating System", "Software", ("operating_system", "os", "software")),
        ("battery", "Battery", "Battery & Power", ("battery", "battery_capacity", "battery_life")),
        ("connectivity", "Connectivity", "Connectivity & Ports", ("connectivity", "ports", "wifi", "bluetooth")),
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
    "Washing machines": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name", "model_number")),
        ("capacity", "Capacity", "Core Specs", ("capacity", "wash_capacity")),
        ("loading_type", "Loading Type", "Core Specs", ("loading_type", "load_type", "type")),
        ("energy_rating", "Energy Rating", "Efficiency", ("energy_rating", "star_rating", "energy")),
        ("spin_speed", "Spin Speed", "Performance", ("spin_speed", "max_spin_speed", "rpm")),
        ("wash_programs", "Wash Programs", "Features", ("wash_programs", "programs", "wash_modes")),
        ("motor_type", "Motor Type", "Performance", ("motor_type", "motor")),
        ("water_consumption", "Water Consumption", "Efficiency", ("water_consumption", "water_usage")),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions", "dimensions_weight", "size")),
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
    ],
    "Refrigerators": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
        ("capacity", "Capacity", "Core Specs", ("capacity", "total_capacity")),
        ("door_type", "Door Type", "Core Specs", ("door_type", "configuration", "type")),
        ("energy_rating", "Energy Rating", "Efficiency", ("energy_rating", "star_rating")),
        ("compressor", "Compressor Type", "Performance", ("compressor", "compressor_type")),
        ("cooling_technology", "Cooling Technology", "Performance", ("cooling_technology", "defrost_type", "features")),
        ("dimensions", "Dimensions", "Dimensions & Weight", ("dimensions", "size")),
        ("warranty", "Warranty", "Warranty", ("warranty",)),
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
    "Headphones": [
        ("brand", "Brand", "General", ("brand",)),
        ("model", "Model", "General", ("model", "model_name")),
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
        ("model", "Model", "General", ("model", "model_name")),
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
}

SPEC_COMPLETION_SYSTEM_PROMPT = (
    "You are a factual technical specification specialist for SMARTSHOP AI. "
    "Complete only missing specifications for the exact product title, brand, and variant supplied. "
    "Never mix specs from other models or variants, never invent uncertain numbers, and always output "
    "\"Not Available\" for any field you cannot verify reliably."
)


def _clean_raw_value(val: Any) -> Optional[str]:
    if val is None or isinstance(val, dict):
        return None
    if isinstance(val, list):
        items = [str(x).strip() for x in val if x is not None and str(x).strip()]
        if not items:
            return None
        joined = ", ".join(items)
        return joined[:320] if joined.lower() not in UNAVAILABLE_SENTINELS else None
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(val)).strip()
    if not text or text.lower() in UNAVAILABLE_SENTINELS:
        return None
    return text[:320]


def _extract_verified_map(raw_specs: Dict[str, Any]) -> Dict[str, str]:
    """Return normalized lowercase key -> value map of verified non-metadata specs."""
    out: Dict[str, str] = {}
    for k, v in (raw_specs or {}).items():
        k_low = str(k).strip().lower()
        if k_low in INTERNAL_SPEC_KEYS or k_low.startswith("_"):
            continue
        cleaned = _clean_raw_value(v)
        if cleaned:
            out[k_low] = cleaned
    return out


def _get_cached_ai_specs(raw_specs: Dict[str, Any], product_title: str) -> Tuple[Dict[str, str], dict]:
    """Read cached AI-assisted spec completions matching this exact product title and template version."""
    block = raw_specs.get("_ai_spec_completion") if isinstance(raw_specs, dict) else None
    if not isinstance(block, dict):
        return {}, {}
    if block.get("version") != SPEC_COMPLETION_VERSION or block.get("title") != product_title:
        return {}, {}
    fields = block.get("fields")
    if not isinstance(fields, dict):
        return {}, block
    cleaned: Dict[str, str] = {}
    for k, v in fields.items():
        val = _clean_raw_value(v)
        if val:
            cleaned[str(k).strip().lower()] = val
    return cleaned, block


def _extract_model_from_title(product: Product) -> Optional[str]:
    """Return exact model display string from title without inventing specs."""
    title = (product.title or "").strip()
    if not title:
        return None
    # Strip trailing parenthetical store/promo text while keeping exact variant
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
    raw_specs = product.specs_json if isinstance(product.specs_json, dict) else {}
    verified_map = _extract_verified_map(raw_specs)
    ai_map, ai_meta = _get_cached_ai_specs(raw_specs, product.title)

    canon_cat = infer_canonical_category(product.title, product.category)
    template = CATEGORY_SPEC_TEMPLATES.get(canon_cat, [])

    # Keep track of raw keys consumed by the template so extra verified specs are not lost
    consumed_keys = set()
    section_order: List[str] = []
    sections_dict: Dict[str, List[SpecAttributeItem]] = {}
    missing_fields: List[Dict[str, str]] = []

    verified_count = 0
    ai_assisted_count = 0
    unavailable_count = 0

    for key, label, section_name, aliases in template:
        if section_name not in sections_dict:
            sections_dict[section_name] = []
            section_order.append(section_name)

        found_val: Optional[str] = None
        source = "unavailable"

        # 1. Verified product record brand/model directly from DB columns
        if key == "brand" and product.brand and product.brand.strip():
            found_val = product.brand.strip()
            source = "verified"
            consumed_keys.add("brand")
        elif key == "model":
            # Prefer explicit model key from specs_json, else exact title
            for al in aliases:
                if al in verified_map:
                    found_val = verified_map[al]
                    source = "verified"
                    consumed_keys.add(al)
                    break
            if not found_val:
                title_model = _extract_model_from_title(product)
                if title_model:
                    found_val = title_model
                    source = "verified"
        else:
            # 2. Check verified specs in PostgreSQL first (NEVER overwritten by AI!)
            for al in aliases:
                if al in verified_map:
                    found_val = verified_map[al]
                    source = "verified"
                    consumed_keys.add(al)
                    break

            # 3. Only if strictly missing from verified DB specs, check cached AI-assisted values
            if found_val is None and key in ai_map:
                found_val = ai_map[key]
                source = "ai_assisted"

        if found_val is None:
            missing_fields.append({"key": key, "label": label})
            unavailable_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(key=key, label=label, value="Not Available", source="unavailable")
            )
        elif source == "verified":
            verified_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(key=key, label=label, value=found_val, source="verified")
            )
        else:
            ai_assisted_count += 1
            sections_dict[section_name].append(
                SpecAttributeItem(key=key, label=label, value=found_val, source="ai_assisted")
            )

    # Append any additional verified DB attributes not covered by the template
    extra_items: List[SpecAttributeItem] = []
    for k_low, val in verified_map.items():
        if k_low in consumed_keys:
            continue
        pretty_label = k_low.replace("_", " ").title()
        extra_items.append(SpecAttributeItem(key=k_low, label=pretty_label, value=val, source="verified"))
        verified_count += 1

    if extra_items:
        extra_section_name = "Additional Verified Specifications"
        sections_dict[extra_section_name] = extra_items
        section_order.append(extra_section_name)

    sections = [
        SpecSectionResponse(section=sec_name, attributes=sections_dict[sec_name])
        for sec_name in section_order
        if sections_dict[sec_name]
    ]

    effective_status = ai_status
    effective_provider = provider_used
    effective_model = model_used
    effective_cached = cached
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

    return (
        StructuredSpecificationsResponse(
            product_id=product.id,
            product_title=product.title,
            category=canon_cat,
            sections=sections,
            verified_count=verified_count,
            ai_assisted_count=ai_assisted_count,
            unavailable_count=unavailable_count,
            missing_field_keys=[m["key"] for m in missing_fields],
            ai_status=effective_status,
            provider_used=effective_provider,
            model_used=effective_model,
            cached=effective_cached,
            completed_at=completed_at,
            notice=notice,
        ),
        missing_fields,
    )


def get_structured_specifications(db: Session, product_id: int) -> Optional[StructuredSpecificationsResponse]:
    """Return organized category-specific specifications from PostgreSQL + cached AI completions."""
    product = db.get(Product, product_id)
    if not product:
        return None
    resp, _ = _build_sections_from_product(product)
    return resp


def complete_missing_specifications(
    db: Session,
    product_id: int,
    force: bool = False,
    preferred_provider: Optional[str] = "gemini",
    ai_manager: Optional[AIManager] = None,
) -> Optional[StructuredSpecificationsResponse]:
    """Identify missing category-specific specs and request reliable completion from Gemini.

    NEVER overwrites verified PostgreSQL specifications with AI-generated values.
    Stores AI-assisted values separately under specs_json['_ai_spec_completion'].
    """
    product = db.get(Product, product_id)
    if not product:
        return None

    raw_specs = dict(product.specs_json) if isinstance(product.specs_json, dict) else {}
    existing_ai_map, existing_ai_meta = _get_cached_ai_specs(raw_specs, product.title)

    # Check current missing fields (if force=True, ignore existing AI cache while keeping verified DB specs)
    if force and "_ai_spec_completion" in raw_specs:
        temp_product = Product(
            id=product.id,
            title=product.title,
            brand=product.brand,
            category=product.category,
            specs_json={k: v for k, v in raw_specs.items() if k != "_ai_spec_completion"},
        )
        _, missing_fields = _build_sections_from_product(temp_product)
    else:
        curr_resp, missing_fields = _build_sections_from_product(product)
        if not missing_fields:
            return curr_resp
        if not force and existing_ai_meta and existing_ai_meta.get("ai_status") == "connected":
            curr_resp.cached = True
            return curr_resp

    if not missing_fields:
        resp, _ = _build_sections_from_product(product, ai_status="complete")
        return resp

    verified_map = _extract_verified_map(raw_specs)
    canon_cat = infer_canonical_category(product.title, product.category)

    mgr = ai_manager or get_ai_manager()
    prompt = build_spec_completion_prompt(
        product_title=product.title,
        brand=product.brand,
        category=canon_cat,
        verified_specs=verified_map,
        missing_fields=missing_fields,
    )

    ai_res = mgr.generate(
        AIRequest(
            messages=[AIMessage(role="user", content=prompt)],
            system_instruction=SPEC_COMPLETION_SYSTEM_PROMPT,
            max_tokens=900,
            temperature=0.05,
        ),
        preferred_provider=preferred_provider or "gemini",
    )

    if ai_res.status != "connected" or not ai_res.text:
        resp, _ = _build_sections_from_product(
            product,
            ai_status=ai_res.status,
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            cached=False,
            notice=ai_res.error_reason
            or "Gemini API is not configured. Missing specifications remain marked Not Available.",
        )
        return resp

    parsed = extract_json_payload(ai_res.text)
    if not isinstance(parsed, dict):
        resp, _ = _build_sections_from_product(
            product,
            ai_status="invalid_ai_json",
            provider_used=ai_res.provider_used,
            model_used=ai_res.model_used,
            cached=False,
            notice="AI returned malformed specification JSON. Existing verified specs were left unchanged.",
        )
        return resp

    allowed_keys = {m["key"] for m in missing_fields}
    accepted_ai_fields: Dict[str, str] = {} if force else dict(existing_ai_map)

    for raw_k, raw_v in parsed.items():
        k_norm = str(raw_k).strip().lower()
        if k_norm not in allowed_keys:
            # Strict guard: NEVER accept or overwrite verified/non-missing keys!
            continue
        cleaned = _clean_raw_value(raw_v)
        if cleaned is not None:
            accepted_ai_fields[k_norm] = cleaned

    now = datetime.now(timezone.utc)
    # Assign a NEW dict so SQLAlchemy tracks the JSON column mutation cleanly
    updated_specs = dict(raw_specs)
    updated_specs["_ai_spec_completion"] = {
        "version": SPEC_COMPLETION_VERSION,
        "title": product.title,
        "fields": accepted_ai_fields,
        "ai_status": "connected",
        "provider_used": ai_res.provider_used,
        "model_used": ai_res.model_used,
        "completed_at": now.isoformat(),
    }
    product.specs_json = updated_specs
    db.flush()

    resp, _ = _build_sections_from_product(
        product,
        ai_status="connected",
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        cached=False,
        notice=(
            f"Completed {len(accepted_ai_fields)} missing specification(s) via {ai_res.provider_used.capitalize()}. "
            "Verified PostgreSQL specifications were preserved unchanged."
        )
        if accepted_ai_fields
        else "No additional specifications could be verified reliably for this exact variant.",
    )
    return resp
