import json

import pytest

from app.core.errors import InvalidModelOutputError
from app.services.parsing import extract_json_block, parse_story_package
from tests.test_schemas import VALID_PACKAGE


def test_extract_plain_json():
    raw = json.dumps(VALID_PACKAGE)
    assert extract_json_block(raw) == raw


def test_extract_json_inside_fences():
    raw = f"```json\n{json.dumps(VALID_PACKAGE)}\n```"
    parsed = json.loads(extract_json_block(raw))
    assert parsed["title"] == "The Colors of Rust"


def test_extract_json_with_commentary():
    raw = f"Here is your story!\n{json.dumps(VALID_PACKAGE)}\nEnjoy!"
    parsed = json.loads(extract_json_block(raw))
    assert parsed["moral"]


def test_no_json_raises():
    with pytest.raises(InvalidModelOutputError):
        extract_json_block("Once upon a time there was no JSON.")


def test_parse_valid_package():
    package = parse_story_package(json.dumps(VALID_PACKAGE))
    assert package.character.goal


def test_parse_invalid_json_raises():
    with pytest.raises(InvalidModelOutputError):
        parse_story_package('{"title": "broken",')


def test_parse_schema_mismatch_raises():
    with pytest.raises(InvalidModelOutputError):
        parse_story_package(json.dumps({"title": "no character"}))
