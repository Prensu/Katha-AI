"""Thin wrapper around the Hugging Face Inference chat-completion API.

Adds:
- default generation parameters from Settings
- retries with exponential backoff for transient failures
- mapping of HTTP errors to friendly application errors
"""

import time
from typing import Any

from huggingface_hub import InferenceClient
from huggingface_hub.errors import HfHubHTTPError

from app.config import get_settings
from app.core.errors import (
    LLMAuthError,
    LLMError,
    LLMRateLimitError,
    LLMTimeoutError,
)

Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}


class LLMClient:
    """Chat-completion client for a Hugging Face hosted model."""

    def __init__(self, model: str | None = None) -> None:
        settings = get_settings()
        if not settings.hf_api_token:
            raise LLMAuthError(
                "HF_API_TOKEN is not set. Copy .env.example to .env and add "
                "your Hugging Face token."
            )
        self.model = model or settings.hf_model_repo_id
        self._settings = settings
        self._client = InferenceClient(
            model=self.model,
            api_key=settings.hf_api_token,
            timeout=settings.request_timeout_s,
        )

    def chat(
        self,
        messages: list[Message],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Send a chat completion request and return the assistant text."""
        settings = self._settings
        temperature = (
            settings.default_temperature if temperature is None else temperature
        )
        max_tokens = settings.default_max_tokens if max_tokens is None else max_tokens

        last_error: LLMError | None = None
        for attempt in range(settings.max_retries + 1):
            try:
                response: Any = self._client.chat_completion(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                content = response.choices[0].message.content
                if not content:
                    raise LLMError("The model returned an empty response.")
                return content.strip()
            except HfHubHTTPError as exc:
                status = getattr(
                    getattr(exc, "response", None), "status_code", None
                )
                if status in (401, 403):
                    # Not retryable — fail fast with a clear message.
                    raise LLMAuthError() from exc
                if status == 429:
                    last_error = LLMRateLimitError()
                elif status is not None and 500 <= status < 600:
                    last_error = LLMError(
                        f"Hugging Face server error ({status}). "
                        "The model may be warming up — retrying can help."
                    )
                else:
                    raise LLMError(f"Hugging Face API error: {exc}") from exc
            except TimeoutError:
                last_error = LLMTimeoutError()
            except LLMError:
                raise
            except Exception as exc:  # noqa: BLE001 — network hiccups, DNS, etc.
                last_error = LLMError(f"Unexpected error calling the model: {exc}")

            if attempt < settings.max_retries:
                time.sleep(2**attempt)  # 1s, 2s, 4s ... backoff

        raise last_error or LLMError()
