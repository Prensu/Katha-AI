"""Prompt templates for structured story generation with JSON output."""

import json

from app.prompts.system_prompts import (
    EDITOR_SYSTEM_PROMPT,
    REPAIR_SYSTEM_PROMPT,
    STORYTELLER_SYSTEM_PROMPT,
    TRANSLATOR_SYSTEM_PROMPT,
)
from app.schemas.story import (
    Audience,
    EndingStyle,
    Genre,
    Language,
    StoryAction,
    StoryPackage,
    Tone,
)

FORMAT_INSTRUCTIONS = """Respond ONLY with a single valid JSON object. Do not wrap it in markdown code fences and do not add any commentary before or after it.

The JSON object must follow exactly this structure:
{
  "title": "<a creative story title>",
  "character": {
    "name": "<main character's name>",
    "age": "<age, e.g. '12' or 'a decades-old factory robot'>",
    "personality": "<one sentence>",
    "strength": "<one sentence>",
    "weakness": "<one sentence>",
    "goal": "<what the character wants>",
    "conflict": "<the main obstacle standing in the way>"
  },
  "story": "<the full story text. Separate paragraphs with \\n\\n>",
  "moral": "<a one-line moral or lesson>"
}

Rules:
- The story must be a complete narrative with a clear beginning, middle, and end — never just a description of a scene.
- Unless told otherwise, the story must be between 300 and 500 words.
- Every field (title, all character fields, story, moral) must be written in the requested language."""


ACTION_INSTRUCTIONS: dict[StoryAction, str] = {
    StoryAction.continue_story: (
        "Continue the story: append a new chapter of roughly 150–300 words "
        "describing what happens next. Keep every existing paragraph of the "
        "story exactly as it is and add the new chapter after it. Update the "
        "moral only if the new events change the lesson."
    ),
    StoryAction.change_ending: (
        "Rewrite ONLY the ending of the story. Keep the beginning and middle "
        "as they are, but replace the final part with a noticeably different "
        "resolution. Update the moral if the new ending changes the lesson."
    ),
    StoryAction.make_funnier: (
        "Rewrite the story to be noticeably funnier — add humour, comic "
        "timing, and playful details — while keeping the same characters, "
        "events, structure, and approximate length."
    ),
    StoryAction.make_suspenseful: (
        "Rewrite the story to be more suspenseful — add tension, stakes, and "
        "foreboding — while keeping the same characters, events, structure, "
        "and approximate length."
    ),
}


def build_story_messages(
    theme: str,
    *,
    language: Language,
    genre: Genre,
    tone: Tone,
    audience: Audience,
    ending: EndingStyle,
) -> list[dict[str, str]]:
    """Messages for generating a fresh story from a theme + controls."""
    user_prompt = (
        "Write a short story based on this brief.\n\n"
        f'Theme: "{theme}"\n'
        f"Genre: {genre.value}\n"
        f"Tone: {tone.value}\n"
        f"Audience: {audience.value}\n"
        f"Ending style: {ending.value}\n"
        f"Language: {language.value} — write every field in this language."
    )
    return [
        {
            "role": "system",
            "content": f"{STORYTELLER_SYSTEM_PROMPT}\n\n{FORMAT_INSTRUCTIONS}",
        },
        {"role": "user", "content": user_prompt},
    ]


def build_action_messages(
    package: StoryPackage,
    action: StoryAction,
    *,
    language: Language,
) -> list[dict[str, str]]:
    """Messages for continuing / revising the current story."""
    current = json.dumps(package.model_dump(), ensure_ascii=False, indent=2)
    length_note = (
        ""
        if action is StoryAction.continue_story
        else " Keep the story between 300 and 500 words."
    )
    user_prompt = (
        f"Here is the current story as JSON:\n\n{current}\n\n"
        f"Action: {ACTION_INSTRUCTIONS[action]}{length_note}\n"
        f"Language: {language.value} — keep every field in this language.\n"
        "Return the FULL updated story in the same JSON structure."
    )
    return [
        {
            "role": "system",
            "content": f"{EDITOR_SYSTEM_PROMPT}\n\n{FORMAT_INSTRUCTIONS}",
        },
        {"role": "user", "content": user_prompt},
    ]


def build_translation_messages(
    package: StoryPackage,
    *,
    target_language: Language,
) -> list[dict[str, str]]:
    """Messages for translating the whole story package."""
    current = json.dumps(package.model_dump(), ensure_ascii=False, indent=2)
    user_prompt = (
        f"Here is a story as JSON:\n\n{current}\n\n"
        f"Translate EVERY field (title, all character fields, story, moral) "
        f"into {target_language.value}. Keep character names recognisable "
        "(transliterate rather than replace them). Keep the same paragraph "
        "structure. Return the same JSON structure."
    )
    return [
        {
            "role": "system",
            "content": f"{TRANSLATOR_SYSTEM_PROMPT}\n\n{FORMAT_INSTRUCTIONS}",
        },
        {"role": "user", "content": user_prompt},
    ]


def build_repair_messages(broken_output: str) -> list[dict[str, str]]:
    """Ask the model to fix its own malformed JSON output."""
    return [
        {"role": "system", "content": f"{REPAIR_SYSTEM_PROMPT}\n\n{FORMAT_INSTRUCTIONS}"},
        {"role": "user", "content": f"Fix this into valid JSON:\n\n{broken_output}"},
    ]
