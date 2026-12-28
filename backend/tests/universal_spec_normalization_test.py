from models.product import Product
from services.spec_service import (
    CATEGORY_SPEC_TEMPLATES,
    _build_sections_from_product,
    _extract_verified_map,
    _parse_ai_spec_payload,
)


def _attributes(response):
    return {
        item.key: item
        for section in response.sections
        for item in section.attributes
    }


def test_extracts_nested_feature_records_from_python_literal_string():
    raw = "{'features': [{'title': 'Display Size', 'value': '6.2-inch'}, {'title': 'Touch Screen', 'value': 'Yes'}, {'title': 'Display Resolution', 'value': '1080 x 2340 pixels'}, {'title': 'Display Technology', 'value': 'AMOLED'}]}"

    extracted = _extract_verified_map(raw)

    assert extracted == {
        "display_size": "6.2-inch",
        "touch_screen": "Yes",
        "display_resolution": "1080 x 2340 pixels",
        "display_technology": "AMOLED",
    }


def test_maps_samsung_feature_values_into_phone_fields():
    product = Product(
        id=1,
        title="Samsung Galaxy S25 5G 256GB",
        brand="Samsung",
        category="Smartphones",
        source_provider="flipkart",
        specs_json={
            "features": [
                {"title": "Display Size", "value": "6.2-inch"},
                {"title": "Touch Screen", "value": "Yes"},
                {"title": "Display Resolution", "value": "1080 x 2340 pixels"},
                {"title": "Display Technology", "value": "AMOLED"},
            ]
        },
    )

    response, _ = _build_sections_from_product(product)
    attributes = _attributes(response)

    assert attributes["display_size"].value == "6.2-inch"
    assert attributes["touch_screen"].value == "Yes"
    assert attributes["resolution"].value == "1080 x 2340 pixels"
    assert attributes["display_technology"].value == "AMOLED"
    assert all("{" not in item.value and "[object Object]" not in item.value for item in attributes.values())


def test_universal_templates_use_category_specific_fields():
    assert "Camera Specifications" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Smartphones"]]
    assert "RAM Type" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Laptops"]]
    assert "HDMI & USB Ports" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Televisions"]]
    assert "Number of Doors" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Refrigerators"]]
    assert "Spin Speed" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Washing machines"]]
    assert "Gender" in [field[1] for field in CATEGORY_SPEC_TEMPLATES["Shoes"]]


def test_requested_sample_products_resolve_to_their_own_categories():
    samples = [
        ("Samsung Galaxy S25 5G (12GB RAM, 256GB Storage)", "Washing machines", "Smartphones"),
        ("Apple iPhone 16 (128GB, Black)", "General", "Smartphones"),
        ("HP Pavilion 15 Laptop", "General", "Laptops"),
        ("LG 55-inch OLED 4K Smart TV", "General", "Televisions"),
        ("Samsung 350 L Double Door Refrigerator", "General", "Refrigerators"),
        ("LG 7 kg Front Load Washing Machine", "General", "Washing machines"),
        ("Nike Air Zoom Running Shoes", "General", "Shoes"),
        ("Bose QuietComfort Wireless Headphones", "General", "Headphones"),
    ]

    for index, (title, category, expected) in enumerate(samples, start=1):
        product = Product(
            id=index,
            title=title,
            brand=title.split()[0],
            category=category,
            source_provider="database",
            specs_json={},
        )
        response, _ = _build_sections_from_product(product)
        assert response.category == expected


def test_ai_specs_need_grounding_and_exact_variant_identity():
    parsed = {
        "matched_model": "Samsung Galaxy S25 5G 128GB",
        "specifications": {"processor": {"value": "Example chipset"}},
    }

    _, ungrounded, _, _ = _parse_ai_spec_payload(
        parsed,
        allowed_keys={"processor"},
        grounding_sources=[],
        expected_title="Samsung Galaxy S25 5G 256GB",
        expected_brand="Samsung",
    )
    _, wrong_variant, _, _ = _parse_ai_spec_payload(
        parsed,
        allowed_keys={"processor"},
        grounding_sources=[{"title": "Official specs", "url": "https://www.samsung.com/specs"}],
        expected_title="Samsung Galaxy S25 5G 256GB",
        expected_brand="Samsung",
    )

    assert ungrounded == {}
    assert wrong_variant == {}
