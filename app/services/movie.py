"""Offline 720p animatic with optional local Stable Diffusion stills."""

import io
import random
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from app.services.film import AUDIO_FORMATS, TARGET, Film, export, probe


def scene(i, t):
    rng = random.Random(37 + i)
    im = Image.new("RGB", (960, 540))
    d = ImageDraw.Draw(im)
    for y in range(540):
        k = min(1, y / 320)
        d.line(
            (0, y, 960, y),
            fill=(int(18 + 223 * k), int(45 + 150 * k), int(80 + 76 * k)),
        )
    d.ellipse((680, 90, 770, 180), fill="#fff4d3")
    for j, col in enumerate(["#8996ae", "#506788", "#213f5a"]):
        for x in range(-180, 1200, 180):
            a = x - int(t * (j + 1) * 17)
            h = rng.randint(45, 175) + j * 65
            d.polygon([(a - 275, 380), (a, h), (a + 270, 380)], fill=col)
            d.polygon(
                [
                    (a, h),
                    (a + 270, 380),
                    (a + 72, h + 128),
                    (a + 90, h + 185),
                    (a + 14, h + 69),
                ],
                fill="#f9dfcb" if j < 2 else "#8faec1",
            )
    d.polygon([(0, 315), (960, 275), (960, 540), (0, 540)], fill="#d2e4ec")
    if i in (2, 3):
        d.polygon([(0, 430), (960, 305), (960, 365), (0, 540)], fill="#092238")
        fall = max(0, t - 0.35) ** 2 * 1300 if i == 3 else 0
        for a in range(4):
            x = 444 + a * 50
            y = 360 + fall * (1 + a * 0.3)
            d.polygon(
                [(x, y), (x + 51, y - 6), (x + 76, y + 106), (x + 25, y + 117)],
                fill="#9eb9cc" if a % 2 else "#bfd7e5",
            )
    if i == 1:
        d.rectangle((0, 0, 960, 540), fill="#bdd5e4")
    if i < 3:
        for n in range(12):
            x = 160 + n * 57 - int(t * 70)
            y = 449 - 13 * n + (-8 if n % 2 else 8)
            if i == 2:
                x = 570 - 28 * n
                y = 510 - 11 * n + (6 if n % 2 else -6)
            for row in range(1 if i == 2 else 2):
                if row and n > 3 + 9 * t:
                    continue
                b = y - row * (135 if i == 1 else 51)
                w = 19 if i == 1 else 8
                d.ellipse((x - w, b - w * 0.55, x + w, b + w * 0.55), fill="#587a98")
                if n % 2:
                    d.ellipse(
                        (x - w - 3, b - w * 0.4, x - w * 0.5, b + w * 0.4),
                        fill="#bdd5e4",
                    )

    def flask(x, y, s):
        d.rounded_rectangle(
            (x, y, x + 20 * s, y + 56 * s),
            4 * s,
            fill="#829cad",
            outline="#092238",
            width=2 * s,
        )
        d.rectangle((x + 4 * s, y + 6 * s, x + 8 * s, y + 49 * s), fill="#e7f6fc")
        d.rectangle((x, y, x + 20 * s, y + 9 * s), fill="#254360")
        d.polygon(
            [
                (x + 20 * s, y + 20 * s),
                (x + 13 * s, y + 24 * s),
                (x + 20 * s, y + 30 * s),
            ],
            fill="#405974",
        )

    if i == 4:
        d.rectangle((0, 0, 960, 540), fill="#0a243b")
        for n in range(26):
            x = rng.randrange(960)
            d.polygon(
                [(x, 0), (x + rng.randrange(80), 0), (x - 135, 540)],
                fill=rng.choice(["#164664", "#21647b", "#378497"]),
            )
        flask(520, 140, 4)
        for n in range(16):
            x = rng.randrange(960)
            d.line(
                [(x, 0), (x - 130, 260), (x - 95, 280), (x - 220, 540)], fill="#77baca"
            )
        flask(225, 30 + int(60 * t), 7)
    elif i != 1:
        x = int([245 + 125 * t, 0, 555 - 158 * t, 374 - 95 * t, 0][i])
        y = [380, 0, 501 - 100 * t, 404, 0][i]
        ink = "#12273b"
        for k in (-1, 1):
            d.line((x + k * 7, y - 48, x + k * 13, y), ink, 12)
        d.rounded_rectangle(
            (x - 24, y - 102, x + 24, y - 42), 14, fill="#e58321", outline=ink, width=3
        )
        d.ellipse((x - 18, y - 127, x + 18, y - 91), fill=ink)
        d.line((x, y - 102, x - 9, y - 73, x - 4, y - 67), ink, 8)
        flask(x - 30, y - 68, 1)
    for _ in range(165):
        x = (rng.randrange(960) + t * 170) % 960
        y = (rng.randrange(540) + t * 290) % 540
        d.ellipse((x, y, x + 2, y + 2), fill="white")
    return im


def render(film: Film, audio=None, mode="Illustrated Himalayas", nvenc=False):
    kit = export(film)
    if audio is not None and probe(audio) > TARGET:
        raise ValueError("Shorten the recording to 40 seconds before rendering.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        def run(*args):
            p = subprocess.run(
                ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *args],
                cwd=root,
                check=False,
                capture_output=True,
                timeout=180,
            )
            if p.returncode:
                raise ValueError(p.stderr.decode(errors="replace")[-600:])

        (root / "subs.srt").write_bytes(
            zipfile.ZipFile(io.BytesIO(kit)).read("captions.srt")
        )
        if audio is not None:
            (root / "take").write_bytes(audio)
            run(
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                AUDIO_FORMATS,
                "-i",
                "take",
                "-vn",
                "-af",
                "apad",
                "-t",
                "40",
                "voice.wav",
            )
        else:
            for i, shot in enumerate(film.shots):
                if any(ord(c) > 127 and c.isalpha() for c in shot.voice):
                    raise ValueError(
                        "Local Flite speaks English. Upload a recording for other languages."
                    )
                (root / "line.txt").write_text(shot.voice)
                run(
                    "-f", "lavfi", "-i", "flite=textfile=line.txt:voice=slt", "line.wav"
                )
                ms = probe((root / "line.wav").read_bytes())
                if ms > 8000:
                    raise ValueError(
                        f"Shorten shot {i + 1}: voice lasts {ms / 1000:.1f} seconds."
                    )
                run(
                    "-i",
                    "line.wav",
                    "-af",
                    f"atempo={max(0.75, ms / 7500)},apad",
                    "-t",
                    "8",
                    f"v{i}.wav",
                )
            (root / "list").write_text("".join(f"file v{i}.wav\n" for i in range(5)))
            run("-f", "concat", "-i", "list", "voice.wav")
        if mode == "Local Stable Diffusion":
            import json

            prompts = [
                f"{s.action} {film.character} {s.camera}, cinematic photograph"
                for s in film.shots
            ]
            (root / "prompts.json").write_text(json.dumps(prompts))
            subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("local_art.py").resolve()),
                ],
                cwd=root,
                check=True,
                timeout=1800,
            )
        for i in range(5):
            if mode == "Local Stable Diffusion":
                still = ImageOps.fit(
                    Image.open(root / f"{i}.png").convert("RGB"), (1440, 810)
                )
            for n in range(96):
                t = n / 95
                if mode == "Local Stable Diffusion":
                    x = int(t * 160)
                    frame = still.crop((x, 45, x + 1280, 765)).resize((960, 540))
                else:
                    frame = scene(i, t)
                frame.save(root / f"f{i * 96 + n:04}.jpg", quality=93)
        music = "aevalsrc=0.03*(sin(2*PI*110*t)+sin(2*PI*164.81*t)+sin(2*PI*220.4*t))*(0.6-0.4*cos(PI*t/4)):d=40"
        args = [
            "-framerate",
            "12",
            "-i",
            "f%04d.jpg",
            "-i",
            "voice.wav",
            "-f",
            "lavfi",
            "-i",
            music,
            "-filter_complex",
            "[2:a]afade=t=out:st=37:d=3[m];[1:a][m]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]",
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-vf",
            "scale=1280:720,subtitles=subs.srt:force_style='FontSize=18,Outline=1,MarginV=10',format=yuv420p",
            "-t",
            "40",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
        ]
        if nvenc:
            try:
                run(*args, "-c:v", "h264_nvenc", "-cq", "18", "out.mp4")
                return (root / "out.mp4").read_bytes()
            except ValueError:
                pass
        run(*args, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "out.mp4")
        return (root / "out.mp4").read_bytes()
