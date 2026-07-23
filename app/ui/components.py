"""Reusable Streamlit rendering components for KathaAI."""

import streamlit as st

from app.schemas.story import StoryResult
from app.services.quality import MAX_STORY_WORDS, MIN_STORY_WORDS


def render_story(result: StoryResult) -> None:
    """Render title, metrics, character card, story text, and moral."""
    st.header(f"\U0001F4D6 {result.package.title}")

    col_lang, col_words, col_target = st.columns(3)
    col_lang.metric("Language", result.language.value)
    col_words.metric("Word count", result.word_count)
    col_target.metric("Target", f"{MIN_STORY_WORDS}\u2013{MAX_STORY_WORDS} words")

    for warning in result.warnings:
        st.warning(warning)

    _render_character_card(result)

    st.markdown(result.package.story.replace("\n\n", "\n\n"))

    st.success(f"**Moral:** {result.package.moral}")


def _render_character_card(result: StoryResult) -> None:
    c = result.package.character
    with st.expander(f"\U0001F9D1 Character card — {c.name}", expanded=True):
        left, right = st.columns(2)
        with left:
            st.markdown(
                f"**Name:** {c.name}\n\n"
                f"**Age:** {c.age}\n\n"
                f"**Personality:** {c.personality}\n\n"
                f"**Goal:** {c.goal}"
            )
        with right:
            st.markdown(
                f"**Strength:** {c.strength}\n\n"
                f"**Weakness:** {c.weakness}\n\n"
                f"**Main conflict:** {c.conflict}"
            )
