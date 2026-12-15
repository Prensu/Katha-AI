"""Local short-film planning and narration checks. All timing is in milliseconds."""

import csv
import io
import json
import re
import subprocess
import tempfile
import textwrap
import zipfile
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from app.schemas.story import StoryResult

AUDIO_FORMATS = "wav,mp3,mov,mp4,m4a,3gp,3g2,mj2,ogg,flac,aac,matroska,webm"
SHOT_MS = 8000
COUNT = 5
TARGET = COUNT * SHOT_MS


@dataclass(frozen=True)
class Shot:
    camera: str
    action: str
    voice: str


@dataclass(frozen=True)
class Film:
    title: str
    character: str
    shots: tuple[Shot, ...]


EXAMPLE = Film(
    "The Second Pair",
    "Mira, a 28-year-old Nepali ridge guide with a single black braid, "
    "a saffron down jacket, charcoal gloves and a dented silver thermos "
    "clipped to her left hip. Her right boot leaves a crescent-shaped gap in the heel.",
    (
        Shot(
            "Wide tracking shot",
            "Follow Mira left to right across a blue Himalayan snowfield at dawn. "
            "She stops at a second trail. Tilt down to two parallel rows of prints.",
            "Above Langtang, I was walking alone. Then a second trail appeared beside mine.",
        ),
        Shot(
            "Overhead close-up",
            "Track along both trails to matching crescent gaps in the right heels. "
            "Mira kneels. A fresh print sinks into untouched snow ahead of her.",
            "Both right heels had the same nick. Even as I knelt, the other me kept walking.",
        ),
        Shot(
            "Low forward dolly",
            "Follow the forming prints toward a narrow snow bridge. Mira rises behind them. "
            "The invisible walker turns sharply left at the lip.",
            "At the snow bridge, the tracks turned left. I nearly went straight across.",
        ),
        Shot(
            "Handheld medium shot",
            "Pan left with Mira as she steps onto dark rock. The bridge collapses behind her. "
            "She looks down into the newly opened blue crevasse.",
            "I followed them onto rock. The bridge fell away without a sound.",
        ),
        Shot(
            "Over-the-shoulder reveal",
            "Peer past Mira into the fissure. Rack focus to an identical dented thermos "
            "frozen deep inside ancient ice. Her own swings into the foreground. Cut to black.",
            "Deep in the ice, I saw my thermos. The one still knocking against my hip.",
        ),
    ),
)


def from_story(result: StoryResult) -> Film:
    """Make an editable first cut in source order, without silently dropping prose."""
    story = result.package
    c = story.character
    beats = re.split(r"(?<=[.!?।])\s+", story.story.strip())
    if len(beats) < COUNT:
        beats = story.story.split()
    cameras = (
        "Establishing wide",
        "Tracking medium",
        "Close-up",
        "Handheld wide",
        "Slow pullback",
    )
    shots = []
    for i, camera in enumerate(cameras):
        start, end = i * len(beats) // COUNT, (i + 1) * len(beats) // COUNT
        voice = " ".join(beats[start:end])
        shots.append(Shot(camera, voice, voice))
    return Film(
        story.title, f"{c.name}, {c.age}. {c.personality} Goal: {c.goal}", tuple(shots)
    )


def probe(data: bytes) -> int:
    if not data or len(data) > 64 * 1024**2:
        raise ValueError("Choose a nonempty audio file up to 64 MiB.")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "take"
        path.write_bytes(data)
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file",
                    "-format_whitelist",
                    AUDIO_FORMATS,
                    "-select_streams",
                    "a:0",
                    "-show_entries",
                    "stream=duration,codec_type:format=duration",
                    "-of",
                    "json",
                    str(path),
                ],
                capture_output=True,
                check=True,
                timeout=12,
            )
            info = json.loads(result.stdout)
            stream = info["streams"][0]
            raw = stream.get("duration") or info["format"]["duration"]
            seconds = Decimal(raw)
            if not seconds.is_finite() or not 0 < seconds < 86400:
                raise ValueError
            return max(
                1, int((seconds * 1000).to_integral_value(rounding=ROUND_HALF_UP))
            )
        except FileNotFoundError as exc:
            raise ValueError(
                "Install FFmpeg and put ffprobe on PATH to check narration."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Audio check timed out. Try a shorter WAV file.") from exc
        except (
            subprocess.CalledProcessError,
            KeyError,
            IndexError,
            InvalidOperation,
            TypeError,
            ValueError,
        ) as exc:
            raise ValueError(
                "No readable audio duration. Try a WAV or MP3 recording."
            ) from exc


def stamp(ms: int) -> str:
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{millis:03}"


def timing(ms: int) -> str:
    lead = f"Recording {ms / 1000:.3f} s · target {TARGET / 1000:g} s. "
    if ms <= TARGET:
        return lead + f"Fits with {(TARGET - ms) / 1000:.3f} s to spare."
    return (
        lead + f"Trim {(ms - TARGET) / 1000:.3f} s total. "
        f"Audio beyond the cut: {stamp(TARGET)} – {stamp(ms)}. "
        f"To keep the ending, remove pauses or shorten each shot by about "
        f"{(ms - TARGET) / COUNT / 1000:.2f} s on average. No audio was changed."
    )


def pause_plan(data: bytes, duration: int) -> str:
    """Suggest cuts inside quiet intervals, preserving 200 ms at both ends."""
    if duration <= TARGET or duration > 600_000:
        return ""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "take"
        path.write_bytes(data)
        try:
            run = subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-hide_banner",
                    "-nostats",
                    "-protocol_whitelist",
                    "file",
                    "-format_whitelist",
                    AUDIO_FORMATS,
                    "-i",
                    str(path),
                    "-map",
                    "0:a:0",
                    "-t",
                    "600",
                    "-af",
                    "asetpts=PTS-STARTPTS,silencedetect=n=-50dB:d=0.6",
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                check=True,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
    spans = []
    start = None
    for kind, value in re.findall(
        r"silence_(start|end): ([0-9.]+)", run.stderr.decode(errors="replace")
    ):
        ms = round(float(value) * 1000)
        if kind == "start":
            start = ms + 200
        elif start is not None and start < ms - 200 <= duration:
            spans.append((start, ms - 200))
            start = None
    if not spans:
        return ""
    remaining = duration - TARGET
    cuts = ["Review these quiet sections before cutting (original timestamps):"]
    # Share the reduction across pauses, reallocating any shortfall.
    available = sorted(spans, key=lambda pair: pair[1] - pair[0])
    edits = []
    for i, (left, right) in enumerate(available):
        amount = min(right - left, remaining // (len(available) - i))
        if amount:
            begin = (left + right - amount) // 2
            edits.append((begin, begin + amount))
            remaining -= amount
    for begin, end in sorted(edits):
        cuts.append(f"- {stamp(begin)} – {stamp(end)} ({(end - begin) / 1000:.3f} s)")
    if remaining:
        cuts.append(f"Still shorten spoken lines by {remaining / 1000:.3f} s.")
    return "\n".join(cuts)


def export(film: Film, duration: int | None = None, pauses: str = "") -> bytes:
    if len(film.shots) != COUNT or not all(
        s.strip()
        for s in (
            film.title,
            film.character,
            *(v for shot in film.shots for v in (shot.camera, shot.action, shot.voice)),
        )
    ):
        raise ValueError("Complete the title, character and all five shots to export.")
    table = io.StringIO()
    writer = csv.writer(table)
    writer.writerow(["shot", "in", "out", "seconds", "camera", "action", "voice"])
    prompts, captions = [], []
    for i, shot in enumerate(film.shots):
        start = i * SHOT_MS
        a, b = stamp(start), stamp(start + SHOT_MS)
        cells = [shot.camera, shot.action, shot.voice]
        writer.writerow(
            [
                i + 1,
                a,
                b,
                SHOT_MS // 1000,
                *[
                    "'" + cell
                    if cell.lstrip().startswith(("=", "+", "-", "@"))
                    else cell
                    for cell in cells
                ],
            ]
        )
        prompts.append(
            f"{i + 1:02} · {a} – {b}\n{film.character}\n"
            f"Cinematic realism, 16:9, natural light, no text or dialogue. "
            f"{shot.camera}. {shot.action}"
        )
        groups = []
        for sentence in re.split(r"(?<=[.!?।])\s+", " ".join(shot.voice.split())):
            lines = textwrap.wrap(
                sentence, 42, break_long_words=False, break_on_hyphens=False
            )
            groups.extend("\n".join(lines[k : k + 2]) for k in range(0, len(lines), 2))
        if len(groups) > 8:
            raise ValueError(
                f"Shorten the voice in shot {i + 1} to allow at least one second per cue."
            )
        for j, group in enumerate(groups):
            left = start + SHOT_MS * j // len(groups)
            right = start + SHOT_MS * (j + 1) // len(groups)
            captions.append(
                f"{len(captions) + 1}\n{stamp(left)} --> {stamp(right)}\n{group}"
            )
    files = {
        "character.txt": film.character,
        "prompts.txt": film.title + "\n\n" + "\n\n".join(prompts),
        "voice.txt": "\n\n".join(s.voice for s in film.shots),
        "captions.srt": "\n\n".join(captions) + "\n",
        "shots.csv": table.getvalue().rstrip(),
    }
    if duration is not None:
        files["timing.txt"] = (timing(duration) + "\n\n" + pauses).rstrip()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content + "\n")
    return out.getvalue()
