import httpx
import pytest
from anthropic import APIStatusError
from fastapi.testclient import TestClient
from langchain_anthropic import ChatAnthropic
from langchain_core.runnables.fallbacks import RunnableWithFallbacks
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.agents.agent2.build_graph import generate_page
from app.config.settings import get_settings
from app.llm import client
from app.main import api, app
from app.repositories import specs
from app.schemas.spec import DesignSpec


class DummySchema(BaseModel):
    name: str


@pytest.fixture(autouse=True)
def reset_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_anthropic_provider_selected_from_env(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("AGENT2_BUILD_PROVIDER", "claude")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_CHAT_MODEL", "claude-sonnet-4-6")
    monkeypatch.setenv("ANTHROPIC_FALLBACK_MODEL", "claude-haiku-4-5-20251001")

    settings = get_settings()
    assert settings.effective_llm_provider == "anthropic"
    assert settings.effective_build_provider == "anthropic"
    assert client.has_llm_credentials() is True

    chat = client.get_chat_model()
    assert isinstance(chat, RunnableWithFallbacks)
    assert isinstance(chat.runnable, ChatAnthropic)
    assert chat.runnable.model == "claude-sonnet-4-6"

    structured_structurer = client.get_structured_model(DesignSpec, role="structurer")
    assert structured_structurer is not None

    structured_chat = client.get_structured_model(DesignSpec, role="chat")
    assert isinstance(structured_chat, RunnableWithFallbacks)


def test_gemini_provider_still_supported(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "")

    chat = client.get_chat_model()
    assert isinstance(chat, ChatGoogleGenerativeAI)

    structured = client.get_structured_model(DummySchema)
    assert structured is not None


def test_mongodb_resources_allows_missing_google_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setattr(specs, "get_mongo_client", lambda: {"youi": {"design_specs": "s", "design_specs_vectors": "v"}})

    resources = specs.get_mongodb_resources()
    assert resources.vector_store is None


def test_anthropic_error_handler_returns_clear_credit_message(monkeypatch):
    def fake_build_page(*args, **kwargs):
        request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        response = httpx.Response(
            400,
            request=request,
            json={"type": "error", "error": {"type": "invalid_request_error", "message": "Your credit balance is too low to access the Anthropic API."}},
        )
        raise APIStatusError(
            "Credit balance too low",
            response=response,
            body=response.json(),
        )

    from app.api.dependencies.user import current_user

    api.dependency_overrides[current_user] = lambda: "test-user"
    monkeypatch.setattr("app.services.orchestrator.YouIOrchestrator.run_build", fake_build_page)
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            res = test_client.post("/conversations/c/builds")
            assert res.status_code == 402
            assert "credit balance is too low" in res.json()["detail"].lower()
    finally:
        api.dependency_overrides.clear()


def test_agent2_generate_page_accepts_anthropic_provider(monkeypatch, spec):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("AGENT2_BUILD_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
    get_settings.cache_clear()

    class FakeModel:
        def invoke(self, messages):
            class Reply:
                text = 'import React from "react";\nexport default function Page() { return <main />; }'

            return Reply()

    monkeypatch.setattr(client, "get_chat_model", lambda: FakeModel())
    parsed = DesignSpec.model_validate(spec)
    output = generate_page(parsed, parsed.pillars.desired_pages[0])
    assert "export default function Page" in output
