"""Export a StoryResult as Markdown or plain text for download."""

from app.schemas.story import StoryResult


def to_markdown(result: StoryResult) -> str:
    """Render the story as a Markdown document."""
    c = result.package.character
    return (
        f"# {result.package.title}\n\n"
        f"*Language: {result.language.value} · {result.word_count} words*\n\n"
        "## Main character\n\n"
        f"- **Name:** {c.name}\n"
        f"- **Age:** {c.age}\n"
        f"- **Personality:** {c.personality}\n"
        f"- **Strength:** {c.strength}\n"
        f"- **Weakness:** {c.weakness}\n"
        f"- **Goal:** {c.goal}\n"
        f"- **Conflict:** {c.conflict}\n\n"
        "## Story\n\n"
        f"{result.package.story}\n\n"
        "## Moral\n\n"
        f"> {result.package.moral}\n"
    )


def to_text(result: StoryResult) -> str:
    """Render the story as plain text."""
    c = result.package.character
    return (
        f"{result.package.title}\n"
        f"{'=' * len(result.package.title)}\n\n"
        f"Main character: {c.name} ({c.age})\n"
        f"Personality: {c.personality}\n"
        f"Strength: {c.strength} | Weakness: {c.weakness}\n"
        f"Goal: {c.goal}\n"
        f"Conflict: {c.conflict}\n\n"
        f"{result.package.story}\n\n"
        f"Moral: {result.package.moral}\n"
    )


def file_stem(result: StoryResult) -> str:
    """A safe filename stem derived from the story title."""
    stem = "".join(
        ch if ch.isalnum() or ch in " -_" else "" for ch in result.package.title
    ).strip()
    return (stem or "story").replace(" ", "_").lower()[:60]
