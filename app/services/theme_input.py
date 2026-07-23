"""Theme validation — the story-generator equivalent of code_input.py.

Kept free of external dependencies so the offline tests can run anywhere.
"""

from app.core.errors import InvalidInputError

# Mirrored in Settings so the limits are also tunable via .env; these are the
# dependency-free defaults used by the service and the tests.
MIN_THEME_CHARS = 3
MAX_THEME_CHARS = 300


def validate_theme(
    theme: str,
    *,
    min_chars: int = MIN_THEME_CHARS,
    max_chars: int = MAX_THEME_CHARS,
) -> tuple[str, list[str]]:
    """Validate and normalise a theme. Returns (cleaned_theme, warnings)."""
    if theme is None or not theme.strip():
        raise InvalidInputError(
            'The theme is empty. Try something like "a robot learning to paint".'
        )

    cleaned = " ".join(theme.split())  # collapse whitespace/newlines

    if len(cleaned) < min_chars:
        raise InvalidInputError(
            f"The theme is too short ({len(cleaned)} characters). "
            f"Give the storyteller at least {min_chars} characters to work with."
        )
    if len(cleaned) > max_chars:
        raise InvalidInputError(
            f"The theme is too long ({len(cleaned)} characters, max {max_chars}). "
            "A theme is a spark, not a plot summary — shorten it."
        )

    warnings: list[str] = []
    if len(cleaned) > max_chars // 2:
        warnings.append(
            "Long theme — the model may treat parts of it as plot instructions."
        )
    return cleaned, warnings
