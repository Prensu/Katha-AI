"""JSON extraction + schema validation for raw model output.

Separated from the orchestrator so it can be unit-tested offline without
importing the Hugging Face client.
"""

import json
import re

from pydantic import ValidationError

from app.core.errors import InvalidModelOutputError
from app.schemas.story import StoryPackage

_JSON_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def extract_json_block(text: str) -> str:
    """Best-effort extraction of a JSON object from raw model output."""
    cleaned = _JSON_FENCE.sub("", text).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise InvalidModelOutputError(
            "The model output does not contain a JSON object."
        )
    return cleaned[start : end + 1]


def parse_story_package(raw: str) -> StoryPackage:
    """Parse raw model output into a validated StoryPackage."""
    block = extract_json_block(raw)
    try:
        payload = json.loads(block)
    except json.JSONDecodeError as exc:
        raise InvalidModelOutputError(
            f"Model output is not valid JSON: {exc}"
        ) from exc
    try:
        return StoryPackage.model_validate(payload)
    except ValidationError as exc:
        raise InvalidModelOutputError(
            f"Model JSON does not match the StoryPackage schema: {exc}"
        ) from exc
