import pytest

from app.agents.agent2.build_graph import build_graph
from app.agents.agent2.project import page_paths
from app.agents.agent2.prompts.build import messages
from app.agents.agent2.tokens import generate_tokens
from app.domain.fingerprint import build_fingerprint_text
from app.exporters.markdown_export import format_spec_markdown
from app.repositories import builds
from app.review import runner
from app.review.spec_check import check_tokens
from app.review.static_scan import scan
from app.schemas.spec import DesignSpec
from tests.conftest import component


@pytest.mark.parametrize("fault", ["layout", "four", "zero", "hex", "font", "pending", "legacy"])
def test_rejects_before_generation(spec, model, fault):
    pillars = spec["pillars"]
    pages = pillars["desired_pages"]
    if fault == "layout":
        del pages[0]["layout_pattern"]
    elif fault == "four":
        pages.append(pages[0])
    elif fault == "zero":
        pages.clear()
    elif fault == "hex":
        pillars["color_palette"]["tokens"]["primary"] = "#FFF"
    elif fault == "font":
        pillars["typography"]["heading_font"] = "invalid"
    elif fault == "legacy":
        pages[0]["sections"] = ["hero"]
    else:
        spec["approval_status"] = "pending"
    with pytest.raises(builds.BuildError):
        build_graph().invoke({"spec": spec})
    assert not model.calls


@pytest.mark.parametrize("bad", ["<script>", "eval (", "new Function", "dangerouslySetInnerHTML",
                                  "document.cookie", "window.parent", "localStorage", "https://bad.example",
                                  'import Widget from "elsewhere"', 'import "./widget.jsx"',
                                  'export * as widget from "./widget.jsx"', 'import("react")',
                                  "lorem ipsum", '<div data-section="hero"/>'])
def test_static_review(bad):
    assert scan(component("Home") + bad)


@pytest.mark.parametrize("react_import", [
    'import React, { useState } from "react"',
    "import React, {\n useState, useEffect as effect,\n } from 'react';",
    'import { useState } from "react";',
    "",
])
def test_home_page_build_normalizes_react_imports(spec, model, monkeypatch, react_import):
    home = spec["pillars"]["desired_pages"][0]
    home["name"] = "Home Page"
    spec["pillars"]["desired_pages"] = [home]
    _, body = component("Home Page").split("\n", 1)
    source = f"{react_import}\n{body}".strip()
    fence = "```"
    model.faults["Home Page"] = [f"{fence}jsx\n{source}\n{fence}"]
    monkeypatch.setattr(builds, "save_build", lambda state: "build")
    monkeypatch.setattr(runner, "browser_check", lambda *args: [])

    result = build_graph().invoke({"spec": spec})

    expected = source if react_import.startswith("import React,") else 'import React from "react";\n' + source
    assert model.pages == ["Home Page"]
    assert result["files"]["src/pages/HomePage.jsx"] == expected
    assert result["review_report"]["passed"]
    legacy = {"src/pages/HomePagePage.jsx": source}
    assert list(page_paths(DesignSpec.model_validate(spec), legacy)) == list(legacy)


def test_tokens_and_compatibility(spec):
    parsed = DesignSpec.model_validate(spec)
    files = generate_tokens(parsed)
    assert not check_tokens(parsed, files)
    for path in files:
        assert check_tokens(parsed, {**files, path: ""})
    for sections in ([{"type": "hero", "content": {"title": "Welcome"}}], ["hero"]):
        spec["pillars"]["desired_pages"][0]["sections"] = sections
        assert "hero" in build_fingerprint_text(spec)
        assert "hero" in format_spec_markdown(spec, "s", "approved", 0)[1]
    assert messages("rules", {"text": "</user_data>"})[-1].content.count("</user_data>") == 1


def test_failing_pages_and_best_after_three_rounds(spec, model, monkeypatch):
    captured = []
    monkeypatch.setattr(builds, "save_build", lambda state: captured.append(state) or "b")
    monkeypatch.setattr(runner, "browser_check", lambda *args: [])
    first = component("Home").replace("Home", "#999999")
    worse = component("Home").replace("Home", "#999999 #888888")
    model.faults["Home"] = [first, worse, worse, worse]
    result = build_graph().invoke({"spec": spec})
    assert result["files"]["src/pages/HomePage.jsx"] == first.strip()
    assert result["review_report"]["review_warning"]
    assert result["repair_round"] == 3
    assert model.pages == ["Home", "Catalog", "About", "Home", "Home", "Home"]
    assert captured[0]["review_report"] == result["review_report"]


def test_unsafe_output_never_published(spec, model, monkeypatch):
    monkeypatch.setattr(runner, "browser_check", lambda *args: [])
    model.faults["Home"] = [component("Home") + "<script>"] * 4
    with pytest.raises(builds.BuildError, match="security review"):
        build_graph().invoke({"spec": spec})
