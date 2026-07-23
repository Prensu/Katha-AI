"""Orchestrates: validate theme -> call LLM -> parse & validate JSON ->
one-shot self-repair on failure -> deterministic quality checks."""

from app.core.errors import InvalidModelOutputError
from app.core.llm_client import LLMClient
from app.prompts.templates import (
    build_action_messages,
    build_repair_messages,
    build_story_messages,
    build_translation_messages,
)
from app.schemas.story import (
    Audience,
    EndingStyle,
    Genre,
    Language,
    StoryAction,
    StoryPackage,
    StoryResult,
    Tone,
)
from app.services.parsing import parse_story_package
from app.services.quality import count_words, story_warnings
from app.services.theme_input import validate_theme


class StoryTeller:
    """High-level service used by the Streamlit UI and the CLI scripts."""

    def __init__(self, client: LLMClient | None = None) -> None:
        self._client = client or LLMClient()

    @property
    def model(self) -> str:
        return self._client.model

    def generate(
        self,
        theme: str,
        *,
        language: Language = Language.english,
        genre: Genre = Genre.fantasy,
        tone: Tone = Tone.inspirational,
        audience: Audience = Audience.children,
        ending: EndingStyle = EndingStyle.happy,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> StoryResult:
        """Generate a fresh structured story from a theme + controls."""
        cleaned, warnings = validate_theme(theme)
        messages = build_story_messages(
            cleaned,
            language=language,
            genre=genre,
            tone=tone,
            audience=audience,
            ending=ending,
        )
        raw = self._client.chat(
            messages, temperature=temperature, max_tokens=max_tokens
        )
        package = self._parse_with_repair(raw, max_tokens=max_tokens)
        return self._post_process(package, language, extra_warnings=warnings)

    def apply_action(
        self,
        result: StoryResult,
        action: StoryAction,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> StoryResult:
        """Continue / revise the current story while preserving continuity."""
        messages = build_action_messages(
            result.package, action, language=result.language
        )
        raw = self._client.chat(
            messages, temperature=temperature, max_tokens=max_tokens
        )
        package = self._parse_with_repair(raw, max_tokens=max_tokens)
        return self._post_process(
            package,
            result.language,
            check_length=action is not StoryAction.continue_story,
        )

    def translate(
        self,
        result: StoryResult,
        target_language: Language,
        *,
        max_tokens: int | None = None,
    ) -> StoryResult:
        """Translate the whole story package into the target language."""
        messages = build_translation_messages(
            result.package, target_language=target_language
        )
        # Low temperature: translation should be faithful, not creative.
        raw = self._client.chat(messages, temperature=0.2, max_tokens=max_tokens)
        package = self._parse_with_repair(raw, max_tokens=max_tokens)
        return self._post_process(package, target_language, check_length=False)

    # --- internals ---

    def _parse_with_repair(
        self, raw: str, *, max_tokens: int | None
    ) -> StoryPackage:
        try:
            return parse_story_package(raw)
        except InvalidModelOutputError:
            # One self-repair attempt: ask the model to fix its own JSON.
            repaired = self._client.chat(
                build_repair_messages(raw),
                temperature=0.0,
                max_tokens=max_tokens,
            )
            return parse_story_package(repaired)

    @staticmethod
    def _post_process(
        package: StoryPackage,
        language: Language,
        *,
        check_length: bool = True,
        extra_warnings: list[str] | None = None,
    ) -> StoryResult:
        warnings = list(extra_warnings or [])
        warnings.extend(story_warnings(package, check_length=check_length))
        return StoryResult(
            package=package,
            language=language,
            word_count=count_words(package.story),
            warnings=warnings,
        )
