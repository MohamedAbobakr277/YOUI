from typing import TypeVar
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from app.config.settings import get_settings

T = TypeVar("T", bound=BaseModel)


def _build_llm(model_name: str) -> ChatGoogleGenerativeAI:
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=settings.google_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    )


def get_chat_model(model_name: str | None = None):
    settings = get_settings()
    primary_name = model_name or settings.gemini_chat_model
    primary = _build_llm(primary_name)
    fallback_name = settings.gemini_fallback_model
    if fallback_name and fallback_name != primary_name:
        return primary.with_fallbacks([_build_llm(fallback_name)])
    return primary


def get_structured_model(schema: type[T], model_name: str | None = None):
    settings = get_settings()
    primary_name = model_name or settings.gemini_chat_model
    primary = _build_llm(primary_name).with_structured_output(schema)
    fallback_name = settings.gemini_fallback_model
    if fallback_name and fallback_name != primary_name:
        return primary.with_fallbacks([_build_llm(fallback_name).with_structured_output(schema)])
    return primary
