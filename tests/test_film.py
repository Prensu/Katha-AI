import csv
import io
import shutil
import wave
import zipfile
from dataclasses import replace

import pytest
from streamlit.testing.v1 import AppTest

from app.services.film import EXAMPLE, export, from_story, probe, timing
from tests.test_exporter import _result


def wav(seconds):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", "NONE"))
        f.writeframes(bytes(seconds * 16000))
    return buf.getvalue()


def test_kit():
    with zipfile.ZipFile(io.BytesIO(export(EXAMPLE, 49000))) as z:
        files = {name: z.read(name).decode() for name in z.namelist()}
    assert len(files) == 6
    assert files["prompts.txt"].count(files["character.txt"].strip()) == 5
    rows = list(csv.DictReader(io.StringIO(files["shots.csv"])))
    assert len(rows) == 5
    assert [r["action"] for r in rows] == [s.action for s in EXAMPLE.shots]
    cues = files["captions.srt"].strip().split("\n\n")
    assert len(cues) == 10
    words = []
    for i, cue in enumerate(cues):
        n, span, text = cue.split("\n", 2)
        assert int(n) == i + 1
        assert span == f"00:00:{4 * i:02},000 --> 00:00:{4 * i + 4:02},000"
        words.extend(text.split())
    assert words == files["voice.txt"].split()
    assert "Trim 9.000 s" in files["timing.txt"]


def test_story_and_validation():
    result = _result()
    result.package.story = "एक। दुई। तीन। चार। पाँच।"
    film = from_story(result)
    assert " ".join(s.voice for s in film.shots) == result.package.story
    assert (
        "पाँच" in zipfile.ZipFile(io.BytesIO(export(film))).read("captions.srt").decode()
    )
    with pytest.raises(ValueError):
        export(replace(film, shots=film.shots[:-1]))


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="requires ffprobe")
def test_probe_and_upload():
    for seconds in [32, 40, 49]:
        assert probe(wav(seconds)) == seconds * 1000
    assert "Fits" in timing(40000)
    assert "8.000 s to spare" in timing(32000)
    with pytest.raises(ValueError):
        probe(b"broken")
    app = AppTest.from_file("app/main.py").run()
    app.sidebar.radio[0].set_value("Short film").run()
    app.get("file_uploader")[0].upload("take.wav", wav(49), "audio/wav").run()
    assert not app.exception and not app.error
    assert any("Trim 9.000 s" in w.value for w in app.warning)
    assert len(app.get("download_button")) == 1


def test_missing_probe(monkeypatch):
    monkeypatch.setenv("PATH", "")
    with pytest.raises(ValueError, match="Install FFmpeg"):
        probe(wav(1))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg")
def test_silence_suggestion():
    from app.services.film import pause_plan

    assert "9.000 s" in pause_plan(wav(49), 49000)
    assert not pause_plan(wav(40), 40000)
