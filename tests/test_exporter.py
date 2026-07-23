from app.schemas.story import Language, StoryPackage, StoryResult
from app.services.exporter import file_stem, to_markdown, to_text
from tests.test_schemas import VALID_PACKAGE


def _result() -> StoryResult:
    return StoryResult(
        package=StoryPackage.model_validate(VALID_PACKAGE),
        language=Language.english,
        word_count=42,
    )


def test_markdown_contains_all_sections():
    md = to_markdown(_result())
    assert "# The Colors of Rust" in md
    assert "## Main character" in md
    assert "## Story" in md
    assert "Purpose can be found" in md


def test_text_contains_title_and_moral():
    txt = to_text(_result())
    assert "The Colors of Rust" in txt
    assert "Moral:" in txt


def test_file_stem_is_safe():
    stem = file_stem(_result())
    assert stem == "the_colors_of_rust"
    assert " " not in stem
