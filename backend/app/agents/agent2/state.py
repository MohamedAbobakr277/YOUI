from typing import Any, TypedDict


class BuildState(TypedDict, total=False):
    spec: dict[str, Any]
    spec_id: str
    user_id: str
    conversation_id: str
    expected_head: str | None
    revision: int
    parent_version: str | None
    version: int
    files: dict[str, str]
    targets: list[str]
    repair_round: int
    review_report: dict
    best: dict
    build_id: str


class EditState(BuildState, total=False):
    edit_instruction: str
    token_targets: list[str]
