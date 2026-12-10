from typing import TypeVar
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from app.config.settings import get_settings

T = TypeVar("T", bound=BaseModel)


def get_chat_model(model_name: str | None = None) -> ChatGoogleGenerativeAI:
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")
    return ChatGoogleGenerativeAI(
        model=model_name or settings.gemini_chat_model,
        google_api_key=settings.google_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    )


def get_structured_model(schema: type[T], model_name: str | None = None):
    return get_chat_model(model_name=model_name).with_structured_output(schema)
