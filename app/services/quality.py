"""Deterministic post-generation checks — the equivalent of verdict.py.

The model provides the creativity; this module provides the policy. Word
counts and structure are checked in code so the app reports honestly when a
story misses the 300–500 word requirement instead of trusting the model.
"""

from app.schemas.story import StoryPackage

MIN_STORY_WORDS = 300
MAX_STORY_WORDS = 500


def count_words(text: str) -> int:
    """Whitespace word count — works for English and Devanagari Nepali."""
    return len(text.split())


def story_warnings(
    package: StoryPackage,
    *,
    check_length: bool = True,
) -> list[str]:
    """Return human-readable warnings about the generated story.

    `check_length` is False after "Continue the story" (the story is
    legitimately longer than 500 words) and after translation (Nepali word
    counts differ from the English original).
    """
    warnings: list[str] = []
    words = count_words(package.story)

    if check_length and words < MIN_STORY_WORDS:
        warnings.append(
            f"Story is {words} words — shorter than the required "
            f"{MIN_STORY_WORDS}. Regenerate or continue it."
        )
    elif check_length and words > MAX_STORY_WORDS:
        warnings.append(
            f"Story is {words} words — longer than the required "
            f"{MAX_STORY_WORDS}."
        )

    if len(package.story.split("\n\n")) < 2:
        warnings.append(
            "Story came back as a single paragraph — the beginning/middle/end "
            "structure may be weak."
        )
    return warnings
