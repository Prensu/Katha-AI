import pytest

from app.core.errors import InvalidInputError
from app.services.theme_input import MAX_THEME_CHARS, validate_theme


def test_valid_theme_passes():
    cleaned, warnings = validate_theme("a robot learning to paint")
    assert cleaned == "a robot learning to paint"
    assert warnings == []


def test_whitespace_is_collapsed():
    cleaned, _ = validate_theme("  a robot\n\nlearning   to paint  ")
    assert cleaned == "a robot learning to paint"


def test_empty_theme_raises():
    with pytest.raises(InvalidInputError):
        validate_theme("   ")


def test_too_short_theme_raises():
    with pytest.raises(InvalidInputError):
        validate_theme("ab")


def test_too_long_theme_raises():
    with pytest.raises(InvalidInputError):
        validate_theme("x" * (MAX_THEME_CHARS + 1))


def test_long_theme_warns():
    _, warnings = validate_theme("a " * 90)  # long but under the max
    assert warnings
