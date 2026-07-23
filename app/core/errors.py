"""Application error hierarchy.

Every error carries a user-friendly message so the Streamlit UI can show
something readable instead of a raw traceback.
"""


class AppError(Exception):
    """Base class for all application errors."""

    default_message = "Something went wrong. Please try again."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)


class InvalidInputError(AppError):
    """The user-supplied theme failed validation."""

    default_message = "The submitted theme is invalid."


class LLMError(AppError):
    """Generic failure while calling the language model."""

    default_message = "The model request failed. Please try again."


class LLMAuthError(LLMError):
    """Authentication with the Hugging Face API failed."""

    default_message = (
        "Hugging Face authentication failed. Check that HF_API_TOKEN in your "
        ".env file is a valid token with Inference Providers permission."
    )


class LLMRateLimitError(LLMError):
    """The Hugging Face API returned a rate-limit response."""

    default_message = (
        "Rate limit reached on the Hugging Face API. Wait a moment and retry."
    )


class LLMTimeoutError(LLMError):
    """The request to the model timed out."""

    default_message = "The model took too long to respond. Please retry."


class InvalidModelOutputError(LLMError):
    """The model returned output that could not be parsed/validated as JSON."""

    default_message = (
        "The model returned output that is not valid JSON matching the schema."
    )


class TTSError(AppError):
    """Text-to-speech synthesis failed."""

    default_message = (
        "Narration failed. Text-to-speech needs an internet connection — "
        "check your network and try again."
    )
