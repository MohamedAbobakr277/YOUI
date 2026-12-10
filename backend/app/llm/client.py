from typing import TypeVar

import httpx
from langchain_anthropic import ChatAnthropic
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


def active_provider(model_name: str | None = None) -> str:
    if model_name:
        lower = model_name.strip().lower()
        if lower.startswith("claude"):
            return "anthropic"
        if lower.startswith("gemini"):
            return "gemini"
    return get_settings().effective_llm_provider


def has_llm_credentials(provider: str | None = None) -> bool:
    settings = get_settings()
    resolved = provider or active_provider()
    if resolved == "anthropic":
        return bool(settings.anthropic_api_key)
    return bool(settings.google_api_key)


def _resolve_models(model_name: str | None, role: str) -> tuple[str, str, str]:
    settings = get_settings()
    provider = active_provider(model_name)
    if provider == "anthropic":
        role_map = {
            "chat": settings.anthropic_chat_model,
            "structurer": settings.anthropic_structurer_model,
            "judge": settings.anthropic_judge_model,
        }
        primary = model_name or role_map.get(role, settings.anthropic_chat_model)
        return provider, primary, settings.anthropic_fallback_model

    role_map = {
        "chat": settings.gemini_chat_model,
        "structurer": settings.gemini_structurer_model,
        "judge": settings.gemini_judge_model,
    }
    primary = model_name or role_map.get(role, settings.gemini_chat_model)
    return provider, primary, settings.gemini_fallback_model


def _build_llm(model_name: str, provider: str | None = None):
    settings = get_settings()
    resolved = provider or active_provider(model_name)
    if resolved == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is missing in environment variables.")
        return ChatAnthropic(
            model=model_name,
            anthropic_api_key=settings.anthropic_api_key,
            max_tokens=settings.anthropic_max_tokens,
            default_request_timeout=settings.anthropic_timeout_seconds,
            max_retries=settings.anthropic_max_retries,
        )

    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=settings.google_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    )


def get_chat_model(model_name: str | None = None, *, role: str = "chat"):
    provider, primary_name, fallback_name = _resolve_models(model_name, role)
    primary = _build_llm(primary_name, provider)
    if fallback_name and fallback_name != primary_name:
        return primary.with_fallbacks([_build_llm(fallback_name, provider)])
    return primary


def get_structured_model(schema: type[T], model_name: str | None = None, *, role: str = "chat"):
    provider, primary_name, fallback_name = _resolve_models(model_name, role)
    primary = _build_llm(primary_name, provider).with_structured_output(schema)
    if fallback_name and fallback_name != primary_name:
        return primary.with_fallbacks([_build_llm(fallback_name, provider).with_structured_output(schema)])
    return primary
