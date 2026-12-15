"""Streamlit short-film editor."""

import os
import subprocess

import streamlit as st

from app.schemas.story import StoryResult
from app.services.film import (
    EXAMPLE,
    TARGET,
    Film,
    Shot,
    export,
    from_story,
    pause_plan,
    probe,
    timing,
)
from app.services.movie import render


def render_film(result: StoryResult | None) -> None:
    st.header("Short film")
    st.caption("40 seconds  ·  5 shots × 8 seconds  ·  No generation credits")
    base = EXAMPLE
    if result:
        source = st.radio(
            "Start from", ["Himalayan example", "Current story"], horizontal=True
        )
        if source == "Current story":
            base = from_story(result)
            st.info(
                "The story is split in order. Rewrite each action as a visual and condense the voice lines."
            )
    title = st.text_input("Film title", base.title)
    character = st.text_area("Character shared by all prompts", base.character)
    shots = []
    for i, shot in enumerate(base.shots):
        with st.expander(
            f"Shot {i + 1}   ·   {8 * i:02}–{8 * i + 8:02} s", expanded=i == 0
        ):
            camera = st.text_input(f"Camera {i + 1}", shot.camera)
            action = st.text_area(f"Action {i + 1}", shot.action)
            voice = st.text_area(f"Voice {i + 1}", shot.voice)
            if len(voice.split()) > 20:
                st.warning(
                    "Over 20 words in eight seconds. Consider shortening this line."
                )
            shots.append(Shot(camera, action, voice))
    st.subheader("Check a recording")
    take = st.file_uploader(
        "Optional narration · up to 64 MiB",
        type=["mp3", "wav", "m4a", "aac", "ogg", "flac", "webm"],
    )
    duration = None
    pauses = ""
    if take:
        try:
            duration = probe(take.getvalue())
            (st.warning if duration > TARGET else st.success)(timing(duration))
            pauses = pause_plan(take.getvalue(), duration)
            if pauses:
                st.text(pauses)
            st.audio(take.getvalue(), format=take.type)
        except ValueError as exc:
            st.error(str(exc))
    st.caption(
        "Captions follow shot boundaries, without speech alignment. The ZIP excludes audio."
    )
    try:
        data = export(Film(title, character, tuple(shots)), duration, pauses)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.subheader("Make a movie")
    mode = st.selectbox("Visuals", ["Illustrated Himalayas", "Local Stable Diffusion"])
    if mode == "Illustrated Himalayas":
        st.caption(
            "Fixed scenes for The Second Pair. Voice edits update narration and captions. Choose Stable Diffusion for new visuals."
        )
    else:
        st.caption(
            "Uses your installed SD 1.x model to create five stills with camera motion. See SHORT_FILM.md for setup."
        )
    gpu = st.checkbox("Try NVIDIA NVENC with CPU fallback")
    audio = take.getvalue() if take else None
    film = Film(title, character, tuple(shots))
    key = (film, mode, audio)
    if st.button(
        "Generate short film",
        type="primary",
        disabled=bool(take and (duration is None or duration > TARGET)),
    ):
        try:
            if mode == "Local Stable Diffusion" and not os.environ.get("KATHA_MODEL"):
                raise ValueError(
                    "Set KATHA_MODEL before starting Streamlit. See SHORT_FILM.md."
                )
            with st.spinner("Rendering locally…"):
                st.session_state.movie = (key, render(film, audio, mode, gpu))
        except ValueError as exc:
            st.error(str(exc))
        except (OSError, subprocess.SubprocessError):
            st.error(
                "Render failed. Check FFmpeg, the local model setup and terminal output."
            )
    movie = st.session_state.get("movie")
    if movie and movie[0] == key:
        st.video(movie[1])
        st.download_button("Download MP4", movie[1], "short-film.mp4", "video/mp4")
    st.download_button(
        "Download short film kit (.zip)",
        data,
        "short-film.zip",
        "application/zip",
    )
