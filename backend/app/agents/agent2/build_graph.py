from langgraph.graph import END, START, StateGraph

from app.agents.agent2.project import page_paths
from app.agents.agent2.prompts.build import page_prompt
from app.agents.agent2.state import BuildState
from app.agents.agent2.tokens import generate_tokens
from app.config.settings import get_settings
from app.domain import validation
from app.llm import client
from app.repositories import builds
from app.review import runner
from app.review.static_scan import normalize_jsx
from app.schemas.spec import DesignSpec


def approved_spec(raw: dict) -> DesignSpec:
    # Mongo spec records also carry export text and uniqueness metadata.
    data = {key: raw[key] for key in DesignSpec.model_fields if key in raw}
    result = validation.validate_spec(data)
    if not result.approved:
        raise builds.BuildError(422, "Invalid specification.", reasons=result.reasons)
    spec = DesignSpec.model_validate(data)
    if spec.approval_status != "user_approved" or raw.get("status") == "needs_review":
        raise builds.BuildError(409, "User approval is required.")
    return spec


def validate_input_node(state):
    return {"spec": approved_spec(state["spec"]).model_dump(mode="json"), "repair_round": 0, "best": {}}


def generate_tokens_node(state):
    return {"files": generate_tokens(DesignSpec.model_validate(state["spec"]))}


def generate_page(spec, page, source=None, issues=None, edit_instruction=None):
    prompt = page_prompt(spec, page, source, issues, edit_instruction)
    settings = get_settings()
    provider = settings.effective_build_provider if edit_instruction is None else settings.effective_llm_provider
    if provider == "groq":
        try:
            source = client.generate_groq_page(prompt)
        except client.GroqGenerationError as exc:
            raise builds.BuildError(502, str(exc)) from exc
    elif provider in ("gemini", "anthropic"):
        source = client.get_chat_model().invoke(prompt).text
    else:
        raise builds.BuildError(503, "Set AGENT2_BUILD_PROVIDER to anthropic, gemini, or groq.")
    return normalize_jsx(source)


def build_pages_node(state):
    spec = DesignSpec.model_validate(state["spec"])
    pages = {path: generate_page(spec, page) for path, page in page_paths(spec).items()}
    return {"files": {**state["files"], **pages}, "targets": list(pages)}


def review_node(state):
    spec = DesignSpec.model_validate(state["spec"])
    pages = {path: state["files"][path] for path in page_paths(spec, state["files"])}
    if state["repair_round"]:
        preceding = state["review_report"]["pages"]
        changed = {path: pages[path] for path in state["targets"] if preceding[path]}
        report = runner.review_pages(changed, spec, state["files"]).model_dump()
        report["pages"] = {**preceding, **report["pages"]}
        report["passed"] = not any(report["pages"].values())
    else:
        report = runner.review_pages(pages, spec, state["files"]).model_dump()
    best = dict(state["best"])
    for path, issues in report["pages"].items():
        # A blocked or unrenderable version cannot displace a usable version.
        score = (any(i["check"] == "security" for i in issues),
                 any(i["check"] == "runtime" for i in issues), len(issues))
        if path not in best or score < best[path]["score"]:
            best[path] = {"score": score, "source": pages[path], "issues": issues}
    return {"review_report": report, "best": best}


def route_after_review(state):
    failing = state["review_report"]["pages"]
    if state["repair_round"] < 3 and any(failing[path] for path in state["targets"]):
        return "repair"
    return "persist"


def repair_node(state):
    spec = DesignSpec.model_validate(state["spec"])
    pages = page_paths(spec, state["files"])
    files = dict(state["files"])
    for path in state["targets"]:
        issues = state["review_report"]["pages"][path]
        if issues:
            files[path] = generate_page(spec, pages[path], files[path], issues, state.get("edit_instruction"))
    return {"files": files, "repair_round": state["repair_round"] + 1}


def persist_build_node(state):
    files = dict(state["files"])
    report = state["review_report"].copy()
    if not report["passed"]:
        for path, candidate in state["best"].items():
            # Use the best version even if it has issues (security issues treated as warnings for demo)
            files[path] = candidate["source"]
        report["pages"] = {path: best["issues"] for path, best in state["best"].items()}
        report["passed"] = not any(report["pages"].values())
        if not report["passed"]:
            report["review_warning"] = "Some checks remain unresolved. See the issues for each page."
    result = {"files": files, "review_report": report}
    return {**result, "build_id": builds.save_build({**state, **result})}


def add_review_loop(graph, predecessor):
    graph.add_node("review", review_node)
    graph.add_node("repair", repair_node)
    graph.add_node("persist", persist_build_node)
    graph.add_edge(predecessor, "review")
    graph.add_conditional_edges("review", route_after_review, {"repair": "repair", "persist": "persist"})
    graph.add_edge("repair", "review")
    graph.add_edge("persist", END)


def build_graph():
    graph = StateGraph(BuildState)
    graph.add_node("validate", validate_input_node)
    graph.add_node("tokens", generate_tokens_node)
    graph.add_node("generate", build_pages_node)
    graph.add_edge(START, "validate")
    graph.add_edge("validate", "tokens")
    graph.add_edge("tokens", "generate")
    add_review_loop(graph, "generate")
    return graph.compile()
