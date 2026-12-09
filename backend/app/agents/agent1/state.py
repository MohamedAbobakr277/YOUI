from typing import Annotated, Any, NotRequired, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class YouIState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    authenticated: NotRequired[bool]
    user_id: NotRequired[str]
    conversation_id: NotRequired[str]
    user_override: NotRequired[bool]
    validation_reasons: NotRequired[list[str]]
    agent_output: NotRequired[str]
    is_spec_complete: NotRequired[bool]
    draft_spec_text: NotRequired[str]
    attempt: NotRequired[int]
    max_attempts: NotRequired[int]
    differentiation_hint: NotRequired[str]
    spec_id: NotRequired[str]
    spec: NotRequired[dict[str, Any]]
    fingerprint_text: NotRequired[str]
    candidates: NotRequired[list[dict[str, Any]]]
    candidate_count: NotRequired[int]
    judgment: NotRequired[dict[str, Any]]
    status: NotRequired[str]
    doc_title: NotRequired[str]
    formatted_doc_text: NotRequired[str]
    google_doc_id: NotRequired[str]
    erpnext_project_name: NotRequired[str]
    final_output: NotRequired[str]
