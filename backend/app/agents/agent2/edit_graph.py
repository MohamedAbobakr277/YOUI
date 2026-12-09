from langgraph.graph import START, StateGraph
from pydantic import BaseModel, Field

from app.agents.agent2.build_graph import add_review_loop, approved_spec, validate_input_node
from app.agents.agent2.project import page_paths
from app.agents.agent2.prompts.edit import edit_prompt, guard_prompt
from app.agents.agent2.state import EditState
from app.agents.agent2.tokens import generate_tokens
from app.llm import client
from app.repositories.builds import BuildError
from app.review.static_scan import normalize_jsx
from app.schemas.spec import DesignSpec


class GuardDecision(BaseModel):
    allowed: bool
    page_paths: list[str] = Field(description="Existing JSX files directly targeted by the instruction.")
    token_names: list[str] = Field(description="Global color or font tokens directly targeted by the instruction.")


class FileEdit(BaseModel):
    path: str
    source: str


class TokenEdit(BaseModel):
    name: str
    value: str


class Patch(BaseModel):
    modified_files: list[FileEdit] = Field(default_factory=list)
    token_changes: list[TokenEdit] = Field(default_factory=list)


def guard_node(state):
    paths = page_paths(DesignSpec.model_validate(state["spec"]), state["files"])
    decision = client.get_chat_model().with_structured_output(GuardDecision).invoke(
        guard_prompt(state["edit_instruction"], {path: page.name for path, page in paths.items()}))
    if not decision.allowed:
        raise BuildError(422, "The requested change is outside the supported UI editing scope.")
    return {"targets": decision.page_paths, "token_targets": decision.token_names}


def patch_node(state):
    patch = client.get_chat_model().with_structured_output(Patch).invoke(edit_prompt(state))
    spec = DesignSpec.model_validate(state["spec"])
    pages = page_paths(spec, state["files"])
    replacements = {}
    for edit in patch.modified_files:
        if edit.path not in state["targets"] or edit.path not in pages or edit.path in replacements:
            raise BuildError(422, "Invalid edit target.")
        replacements[edit.path] = normalize_jsx(edit.source)
    tokens = spec.pillars.color_palette.tokens
    for change in patch.token_changes:
        if change.name not in state["token_targets"]:
            raise BuildError(422, "Token was outside the scope of the edit.")
        if change.name in type(tokens).model_fields:
            setattr(tokens, change.name, change.value)
        elif change.name in ("heading_font", "body_font"):
            setattr(spec.pillars.typography, change.name, change.value)
        else:
            raise BuildError(422, "Unknown design token.")
    # The version owns its effective design tokens. The original approved spec stays in Mongo.
    data = spec.model_dump(mode="json")
    approved_spec(data)
    files = {**state["files"], **generate_tokens(spec), **replacements}
    if files == state["files"]:
        raise BuildError(422, "The instruction produced no changes.")
    targets = list(pages) if patch.token_changes else list(replacements)
    return {"spec": data, "files": files, "targets": targets}


def edit_graph():
    graph = StateGraph(EditState)
    graph.add_node("validate", validate_input_node)
    graph.add_node("guard", guard_node)
    graph.add_node("patch", patch_node)
    graph.add_edge(START, "validate")
    graph.add_edge("validate", "guard")
    graph.add_edge("guard", "patch")
    add_review_loop(graph, "patch")
    return graph.compile()
