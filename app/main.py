"""Streamlit frontend for KathaAI (Week 8 Capstone · Project 8).

Run from the project root:
    uv run streamlit run app/main.py
"""

import sys
from pathlib import Path

# Make `import app.*` work no matter how Streamlit launches this script.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st

from app.config import get_settings
from app.core.errors import AppError
from app.schemas.story import (
    Audience,
    EndingStyle,
    Genre,
    Language,
    StoryAction,
    StoryResult,
    Tone,
)
from app.services.exporter import file_stem, to_markdown, to_text
from app.services.narrator import narrate
from app.services.storyteller import StoryTeller
from app.ui.components import render_story
from app.ui.film import render_film

st.set_page_config(
    page_title="KathaAI — Story Generator",
    page_icon="\U0001F4D6",
    layout="wide",
)

settings = get_settings()


@st.cache_resource
def get_storyteller() -> StoryTeller:
    return StoryTeller()


st.title("\U0001F4D6 KathaAI")


if st.sidebar.radio("Workspace", ["Story", "Short film"]) == "Short film":
    render_film(st.session_state.get("result"))
    st.stop()

with st.sidebar:
    st.header("\U0001F39B\uFE0F Story controls")
    language = Language(st.selectbox("Language", [l.value for l in Language]))
    genre = Genre(st.selectbox("Genre", [g.value for g in Genre]))
    tone = Tone(st.selectbox("Tone", [t.value for t in Tone]))
    audience = Audience(st.selectbox("Audience", [a.value for a in Audience]))
    ending = EndingStyle(st.selectbox("Ending", [e.value for e in EndingStyle]))

    st.divider()
    st.header("\u2699\uFE0F Generation settings")
    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.2,
        value=settings.default_temperature,
        step=0.05,
        help="Higher = more creative and varied stories.",
    )
    max_tokens = st.slider(
        "Max tokens",
        min_value=512,
        max_value=8192,
        value=settings.default_max_tokens,
        step=128,
        help="If the story JSON gets cut off, increase this.",
    )
    st.divider()
    st.caption("Hugging Face Inference")
    st.markdown(f"**Model:** `{settings.hf_model_repo_id}`")
    if not settings.hf_api_token:
        st.error(
            "Set HF_API_TOKEN in the project .env file or in Streamlit "
            "Secrets at the top level, then restart the app."
        )

theme = st.text_input(
    "Story theme",
    placeholder='e.g. "a robot learning to paint"',
    help="A theme is a spark, not a plot summary.",
)

if st.button("\u2728 Generate story", type="primary", disabled=not settings.hf_api_token):
    try:
        with st.spinner("Writing your story..."):
            st.session_state["result"] = get_storyteller().generate(
                theme,
                language=language,
                genre=genre,
                tone=tone,
                audience=audience,
                ending=ending,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        st.session_state.pop("audio", None)
    except AppError as exc:
        st.error(str(exc))

result: StoryResult | None = st.session_state.get("result")

if result is not None:
    render_story(result)

    st.divider()
    st.subheader("\U0001F501 Story actions")
    action_cols = st.columns(len(StoryAction))
    for col, action in zip(action_cols, StoryAction):
        if col.button(action.value, key=f"action_{action.name}"):
            try:
                with st.spinner(f"{action.value}..."):
                    st.session_state["result"] = get_storyteller().apply_action(
                        result,
                        action,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                st.session_state.pop("audio", None)
                st.rerun()
            except AppError as exc:
                st.error(str(exc))

    other = (
        Language.nepali if result.language is Language.english else Language.english
    )
    if st.button(f"\U0001F310 Translate to {other.value}"):
        try:
            with st.spinner(f"Translating to {other.value}..."):
                st.session_state["result"] = get_storyteller().translate(
                    result, other, max_tokens=max_tokens
                )
            st.session_state.pop("audio", None)
            st.rerun()
        except AppError as exc:
            st.error(str(exc))

    st.divider()
    narrate_col, download_col = st.columns(2)

    with narrate_col:
        st.subheader("\U0001F50A Listen to the story")
        slow = st.toggle("Slow narration (for language learners)")
        if st.button("Generate narration"):
            try:
                with st.spinner("Synthesising narration..."):
                    st.session_state["audio"] = narrate(
                        result.package.story, result.language, slow=slow
                    )
            except AppError as exc:
                st.error(str(exc))
        if st.session_state.get("audio"):
            st.audio(st.session_state["audio"], format="audio/mp3")

    with download_col:
        st.subheader("\U0001F4BE Download")
        stem = file_stem(result)
        st.download_button(
            "Markdown (.md)",
            to_markdown(result),
            file_name=f"{stem}.md",
            mime="text/markdown",
        )
        st.download_button(
            "Plain text (.txt)",
            to_text(result),
            file_name=f"{stem}.txt",
            mime="text/plain",
        )
