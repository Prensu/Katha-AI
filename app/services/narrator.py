"""Text-to-speech narration via gTTS (Google Translate TTS voices).

Supports English and Nepali narration with an adjustable (slow) reading
speed. Returns MP3 bytes that Streamlit can play directly with st.audio.
"""

import io

from app.core.errors import TTSError
from app.schemas.story import Language

_LANG_CODES: dict[Language, str] = {
    Language.english: "en",
    Language.nepali: "ne",
}


def narrate(text: str, language: Language, *, slow: bool = False) -> bytes:
    """Synthesise `text` to MP3 bytes in the given language."""
    if not text.strip():
        raise TTSError("There is no story text to narrate yet.")
    try:
        from gtts import gTTS  # imported lazily so offline tests never need it

        buffer = io.BytesIO()
        gTTS(text=text, lang=_LANG_CODES[language], slow=slow).write_to_fp(buffer)
        return buffer.getvalue()
    except TTSError:
        raise
    except Exception as exc:  # noqa: BLE001 — network / gTTS API failures
        raise TTSError(f"Narration failed: {exc}") from exc
