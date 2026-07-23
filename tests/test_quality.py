from app.schemas.story import StoryPackage
from app.services.quality import count_words, story_warnings
from tests.test_schemas import VALID_PACKAGE


def _package_with_story(story: str) -> StoryPackage:
    return StoryPackage.model_validate({**VALID_PACKAGE, "story": story})


def test_count_words_english():
    assert count_words("one two three") == 3


def test_count_words_nepali():
    assert count_words("\u0915\u0925\u093e \u0930\u093e\u092e\u094d\u0930\u094b \u091b") == 3


def test_short_story_warns():
    package = _package_with_story("word " * 100 + "\n\nend.")
    assert any("shorter" in w for w in story_warnings(package))


def test_long_story_warns():
    package = _package_with_story("word " * 600 + "\n\nend.")
    assert any("longer" in w for w in story_warnings(package))


def test_in_range_story_has_no_length_warning():
    story = ("word " * 200).strip() + "\n\n" + ("word " * 200).strip()
    package = _package_with_story(story)
    assert story_warnings(package) == []


def test_check_length_false_skips_word_count():
    package = _package_with_story("tiny.\n\nstory.")
    assert story_warnings(package, check_length=False) == []


def test_single_paragraph_warns():
    story = ("word " * 350).strip()  # in range but one paragraph
    package = _package_with_story(story)
    assert any("paragraph" in w for w in story_warnings(package))
