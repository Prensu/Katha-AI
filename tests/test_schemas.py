import pytest
from pydantic import ValidationError

from app.schemas.story import CharacterProfile, StoryPackage

VALID_CHARACTER = {
    "name": "ARIA-7",
    "age": "a decommissioned factory robot",
    "personality": "Curious and gentle.",
    "strength": "Sees beauty in broken things.",
    "weakness": "Doubts that machines can create.",
    "goal": "To paint something true.",
    "conflict": "The scrapyard closes in three days.",
}

VALID_PACKAGE = {
    "title": "The Colors of Rust",
    "character": VALID_CHARACTER,
    "story": "Beginning.\n\nMiddle.\n\nEnd.",
    "moral": "Purpose can be found, not just assigned.",
}


def test_valid_package_parses():
    package = StoryPackage.model_validate(VALID_PACKAGE)
    assert package.character.name == "ARIA-7"


def test_missing_moral_fails():
    payload = {k: v for k, v in VALID_PACKAGE.items() if k != "moral"}
    with pytest.raises(ValidationError):
        StoryPackage.model_validate(payload)


def test_empty_title_fails():
    with pytest.raises(ValidationError):
        StoryPackage.model_validate({**VALID_PACKAGE, "title": ""})


def test_character_requires_all_fields():
    incomplete = {k: v for k, v in VALID_CHARACTER.items() if k != "conflict"}
    with pytest.raises(ValidationError):
        CharacterProfile.model_validate(incomplete)
