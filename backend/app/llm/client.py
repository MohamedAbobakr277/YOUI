from typing import TypeVar

import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from app.config.settings import get_settings

T = TypeVar("T", bound=BaseModel)


class GroqGenerationError(RuntimeError):
    pass


def generate_groq_page(messages: list[SystemMessage | HumanMessage]) -> str:
    key = get_settings().groq_api_key
    if not key:
        raise GroqGenerationError("Set GROQ_API_KEY before enabling Groq builds.")

    prompt = [
        {"role": "system" if isinstance(message, SystemMessage) else "user",
         "content": message.content}
        for message in messages
    ]
    if not prompt or prompt[0]["role"] != "system":
        prompt.insert(0, {"role": "system", "content": ""})
    rules = prompt[0]["content"]
    for budget_hint in (
        "Return a complete page in about 3000 tokens. Preserve all requested sections, copy "
        "and interactions. Use reusable local components and map repeated rows.",
        "The previous page exceeded the output budget. Rewrite the whole file in about 2000 "
        "tokens. Preserve all required sections, text and interactions. Factor out repeated "
        "markup and classes, and use simple SVG paths.",
    ):
        prompt[0]["content"] = f"{rules}\n{budget_hint}"
        source, finish_reason = _request_groq_page(key, prompt)
        if finish_reason != "length":
            if finish_reason != "stop" or not isinstance(source, str) or not source.strip():
                raise GroqGenerationError("Qwen did not return a complete page.")
            return source
    raise GroqGenerationError("Qwen returned two incomplete pages. No partial page was saved.")


def _request_groq_page(key, messages):
    try:
        response = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": "qwen/qwen3.8-27b",
                "messages": messages,
                "max_completion_tokens": 4096,
                "reasoning_effort": "none",
            },
            timeout=60,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 429:
            raise GroqGenerationError("Groq rate limit reached. Check your Groq quota before retrying.") from exc
        raise GroqGenerationError(f"Groq rejected the page request (HTTP {status}).") from exc
    except httpx.RequestError as exc:
        raise GroqGenerationError("Could not reach Groq to generate the page.") from exc

    try:
        choice = response.json()["choices"][0]
        source = choice["message"]["content"]
        finish_reason = choice["finish_reason"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GroqGenerationError("Groq returned an unexpected response.") from exc
    return source, finish_reason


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
