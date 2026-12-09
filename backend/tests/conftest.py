import json
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage
from pymongo import MongoClient

from app.agents.agent2.edit_graph import GuardDecision, Patch
from app.llm import client
from app.repositories import builds
from app.schemas.spec import DesignSpec


@pytest.fixture
def spec():
    return DesignSpec.model_validate({
        "project_name": "Juniper", "industry": "Bookshop", "components_and_microinteractions": ["navigation"],
        "approval_status": "user_approved", "approved_at": datetime.now(timezone.utc),
        "pillars": {
            "brand_identity": {"vibe_keywords": ["quiet"], "visual_archetype": "editorial", "tone_of_voice": "warm"},
            "target_audience": {"primary_persona": "readers", "device_priority": "mobile"},
            "color_palette": {"mood": "calm", "theme_mode": "light", "tokens": {
                "background": "#FFFFFF", "surface": "#EEEEEE", "primary": "#153022",
                "accent": "#334455", "text_primary": "#101010"}},
            "typography": {"heading_font": "Georgia", "body_font": "Inter", "pairing_style": "contrast"},
            "call_to_action": {"primary_cta_text": "Browse books", "cta_style": "button", "placement_strategy": "hero"},
            "desired_pages": [{"name": name, "template": "editorial", "layout_pattern": "stack",
                               "sections": [{"type": "hero", "content": {"title": name}}]}
                              for name in ("Home", "Catalog", "About")],
        },
    }).model_dump(mode="json")


def component(title):
    return f'''import React from "react";
export default function Page() {{
  return <main className="bg-background text-text-primary font-body">
    <section data-section="hero"><h1>{title}</h1><p>Juniper</p><button>Browse books</button></section>
  </main>;
}}
'''


class ScriptedModel:
    def __init__(self):
        self.pages = []
        self.faults = {}
        self.patch = Patch()
        self.allowed = True
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        raw = messages[-1].content
        assert raw.startswith("<user_data>") and raw.endswith("</user_data>")
        data = json.loads(raw.removeprefix("<user_data>").removesuffix("</user_data>"))
        page = data["pillars"]["desired_pages"][0]["name"]
        self.pages.append(page)
        sources = self.faults.get(page, [])
        return AIMessage(content=sources.pop(0) if sources else component(page))

    def with_structured_output(self, schema):
        model = self

        class Structured:
            def invoke(self, messages):
                model.calls += 1
                assert messages[-1].content.count("</user_data>") == 1
                if schema is GuardDecision:
                    return GuardDecision(allowed=model.allowed, page_paths=["src/pages/HomePage.jsx"],
                                         token_names=["primary"])
                return model.patch

        return Structured()


@pytest.fixture
def model(monkeypatch):
    scripted = ScriptedModel()
    monkeypatch.setattr(client, "get_chat_model", lambda: scripted)
    return scripted


@pytest.fixture(scope="session")
def mongo():
    if shutil.which("mongod") is None:
        pytest.skip("MongoDB integration tests require mongod on PATH")
    with TemporaryDirectory() as directory:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        process = subprocess.Popen(["mongod", "--dbpath", directory, "--bind_ip", "127.0.0.1", "--port", str(port),
                                    "--wiredTigerCacheSizeGB", "0.25", "--logpath", str(Path(directory) / "mongo.log")])
        db_client = MongoClient(f"mongodb://127.0.0.1:{port}", serverSelectionTimeoutMS=15000)
        try:
            db_client.admin.command("ping")
            yield db_client
        finally:
            db_client.close()
            process.terminate()
            process.wait(timeout=20)


@pytest.fixture
def db(mongo, monkeypatch):
    database = mongo["test_" + uuid4().hex]
    monkeypatch.setattr(builds, "database", lambda: database)
    yield database
    mongo.drop_database(database.name)
