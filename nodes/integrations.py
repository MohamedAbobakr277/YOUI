from typing import Any
from state import YouIState


def prepare_final_output_node(state: YouIState) -> dict[str, Any]:
    return {
        "status": "pending_person_2",
        "final_output": state.get("draft_spec_text", ""),
    }


def persist_spec_node(state: YouIState) -> dict[str, Any]:
    return {}


def google_docs_node(state: YouIState) -> dict[str, Any]:
    return {
        "google_doc_id": "",
    }


def erpnext_sync_node(state: YouIState) -> dict[str, Any]:
    return {
        "erpnext_project_name": "",
    }
