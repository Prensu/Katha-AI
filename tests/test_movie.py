import shutil
import subprocess

import pytest
from streamlit.testing.v1 import AppTest

from app.services.film import EXAMPLE, probe
from app.services.movie import render
from tests.test_film import wav


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="needs ffprobe")
def test_long_recording():
    with pytest.raises(ValueError, match="Shorten"):
        render(EXAMPLE, wav(49))


@pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs FFmpeg"
)
def test_local_movie(tmp_path):
    filters = subprocess.check_output(["ffmpeg", "-filters"], stderr=subprocess.DEVNULL)
    if b"flite" not in filters or b" subtitles " not in filters:
        pytest.skip("requires flite and libass")
    data = render(EXAMPLE)
    assert probe(data) == 40000
    file = tmp_path / "demo.mp4"
    file.write_bytes(data)
    assert (
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,duration",
                "-of",
                "csv=p=0",
                str(file),
            ]
        ).strip()
        == b"h264,40.000000"
    )


def test_preview(monkeypatch):
    monkeypatch.setattr("app.ui.film.render", lambda *args: b"demo")
    app = AppTest.from_file("app/main.py").run()
    app.sidebar.radio[0].set_value("Short film").run()
    app.button[0].click().run()
    assert not app.exception
    assert len(app.get("download_button")) == 2
