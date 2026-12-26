"""Safe JSON extraction and Pydantic response parsing for LLM outputs."""

import json
import re
from typing import Any, Dict, Optional, Type, TypeVar
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


def extract_json_payload(raw_text: str) -> Optional[Dict[str, Any]]:
    """Extract and parse a JSON object from raw LLM output (supports markdown fences)."""
    if not raw_text or not raw_text.strip():
        return None

    text = raw_text.strip()
    # Direct parse first
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Strip ```json ... ``` fences
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        try:
            parsed = json.loads(fence_match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: locate outermost {...} block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    return None


def parse_structured_model(raw_text: str, schema_model: Type[T]) -> Optional[T]:
    """Parse raw text into a Pydantic model, returning None if invalid."""
    data = extract_json_payload(raw_text)
    if not data:
        return None
    try:
        return schema_model.model_validate(data)
    except ValidationError:
        return None
