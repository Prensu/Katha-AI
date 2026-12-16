"""Application settings loaded from environment variables / the .env file."""

from functools import lru_cache

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration. Every field can be overridden via .env.

    Environment variable names are case-insensitive, e.g. `HF_API_TOKEN`
    maps to `hf_api_token`.
    """

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Hugging Face ---
    hf_api_token: str = Field(default="", repr=False, exclude=True)
    hf_model_repo_id: str = "openai/gpt-oss-120b"

    @field_validator("hf_api_token")
    @classmethod
    def normalize_token(cls, value: str) -> str:
        token = value.strip()
        return "" if token == "your_hugging_face_token_here" else token

    # --- Generation defaults (high temperature = creative stories) ---
    default_temperature: float = 0.9
    default_max_tokens: int = 2048

    # --- Input validation ---
    min_theme_chars: int = 3
    max_theme_chars: int = 300

    # --- HTTP behaviour ---
    request_timeout_s: int = 180
    max_retries: int = 2


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
