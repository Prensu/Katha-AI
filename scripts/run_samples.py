"""Run the 3 required test themes and write experiments/results.md.

Usage (needs HF_API_TOKEN in .env):
    uv run python scripts/run_samples.py
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.schemas.story import (  # noqa: E402
    Audience,
    EndingStyle,
    Genre,
    Language,
    Tone,
)
from app.services.storyteller import StoryTeller  # noqa: E402

# Three very different themes — proves range, not the same story reskinned.
SAMPLES = [
    {
        "label": "Science fiction",
        "theme": "a robot learning to paint",
        "language": Language.english,
        "genre": Genre.sci_fi,
        "tone": Tone.inspirational,
        "audience": Audience.teenagers,
        "ending": EndingStyle.happy,
    },
    {
        "label": "Fantasy",
        "theme": "a young girl who finds a door at the top of Swayambhunath",
        "language": Language.english,
        "genre": Genre.fantasy,
        "tone": Tone.mysterious,
        "audience": Audience.children,
        "ending": EndingStyle.surprising,
    },
    {
        "label": "Real-world / emotional (Nepali)",
        "theme": "a grandmother in Kathmandu teaching her grandson to make momo before he moves abroad",
        "language": Language.nepali,
        "genre": Genre.real_world,
        "tone": Tone.emotional,
        "audience": Audience.adults,
        "ending": EndingStyle.open_ended,
    },
]


def main() -> None:
    teller = StoryTeller()
    lines = [
        "# Example runs — 3 required test themes",
        "",
        f"Model: `{teller.model}`",
        "",
    ]

    for sample in SAMPLES:
        print(f"Generating: {sample['label']} — {sample['theme']!r} ...")
        result = teller.generate(
            sample["theme"],
            language=sample["language"],
            genre=sample["genre"],
            tone=sample["tone"],
            audience=sample["audience"],
            ending=sample["ending"],
        )
        c = result.package.character
        lines += [
            f"## {sample['label']} — \"{sample['theme']}\"",
            "",
            "| Field | Value |",
            "|---|---|",
            f"| Language | {result.language.value} |",
            f"| Genre / Tone | {sample['genre'].value} / {sample['tone'].value} |",
            f"| Audience / Ending | {sample['audience'].value} / {sample['ending'].value} |",
            f"| Title | {result.package.title} |",
            f"| Character | {c.name} ({c.age}) |",
            f"| Word count | {result.word_count} |",
            f"| Warnings | {'; '.join(result.warnings) or 'none'} |",
            "",
            f"**Moral:** {result.package.moral}",
            "",
            "<details><summary>Full story</summary>",
            "",
            result.package.story,
            "",
            "</details>",
            "",
        ]

    out = _ROOT / "experiments" / "results.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
