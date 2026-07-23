"""Pydantic schemas that validate the structured JSON output of the LLM."""

from enum import Enum

from pydantic import BaseModel, Field


class Language(str, Enum):
    english = "English"
    nepali = "Nepali"


class Genre(str, Enum):
    fantasy = "Fantasy"
    sci_fi = "Sci-Fi"
    adventure = "Adventure"
    comedy = "Comedy"
    horror = "Horror"
    romance = "Romance"
    real_world = "Real World / Emotional"


class Tone(str, Enum):
    funny = "Funny"
    emotional = "Emotional"
    mysterious = "Mysterious"
    inspirational = "Inspirational"


class Audience(str, Enum):
    children = "Children"
    teenagers = "Teenagers"
    adults = "Adults"


class EndingStyle(str, Enum):
    happy = "Happy"
    sad = "Sad"
    surprising = "Surprising"
    open_ended = "Open-ended"


class StoryAction(str, Enum):
    """Post-generation actions the reader can apply to the current story."""

    continue_story = "Continue the story"
    change_ending = "Change the ending"
    make_funnier = "Make it funnier"
    make_suspenseful = "Make it more suspenseful"


class CharacterProfile(BaseModel):
    """Structured character card — richer than a one-line description."""

    name: str = Field(..., min_length=1)
    age: str = Field(..., min_length=1)  # free text: "12", "a decades-old robot"
    personality: str = Field(..., min_length=1)
    strength: str = Field(..., min_length=1)
    weakness: str = Field(..., min_length=1)
    goal: str = Field(..., min_length=1)
    conflict: str = Field(..., min_length=1)


class StoryPackage(BaseModel):
    """The full structured story returned by the model."""

    title: str = Field(..., min_length=1)
    character: CharacterProfile
    story: str = Field(..., min_length=1)
    moral: str = Field(..., min_length=1)


class StoryResult(BaseModel):
    """Final result after post-processing (word-count + structure checks)."""

    package: StoryPackage
    language: Language
    word_count: int = 0
    warnings: list[str] = Field(default_factory=list)
