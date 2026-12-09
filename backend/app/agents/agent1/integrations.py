from datetime import datetime, timezone
import logging
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.agents.agent1.state import YouIState
from app.exporters.erpnext_export import sync_spec_to_erpnext
from app.exporters.google_docs_export import export_to_google_docs
from app.exporters.markdown_export import format_spec_markdown
from app.repositories.specs import get_mongodb_resources, get_vector_store

logger = logging.getLogger("youi.integrations")


def prepare_final_output_node(state: YouIState) -> dict[str, Any]:
    spec = state.get("spec", {})
    judge_data = state.get("judgment", {})
    still_duplicate = bool(judge_data.get("is_duplicate", False))
    has_validation_issues = bool(state.get("validation_reasons"))
    status = "needs_review" if (still_duplicate or has_validation_issues) else "approved"

    doc_title, formatted_doc_text = format_spec_markdown(
        spec=spec,
        spec_id=state.get("spec_id", ""),
        status=status,
        attempt=state.get("attempt", 0),
    )

    return {
        "status": status,
        "doc_title": doc_title,
        "formatted_doc_text": formatted_doc_text,
        "final_output": formatted_doc_text,
    }


def persist_spec_node(state: YouIState) -> dict[str, Any]:
    spec = state.get("spec", {})
    spec_id = state.get("spec_id")
    if not spec_id or not spec:
        return {}

    resources = get_mongodb_resources()
    created_at = datetime.now(timezone.utc).isoformat()

    full_doc = {
        **spec,
        "authenticated": state.get("authenticated", False),
        "approval_status": "pending",
        "approved_at": None,
        "spec_id": spec_id,
        "schema_version": spec.get("schema_version", "1.0"),
        "user_id": state.get("user_id", ""),
        "conversation_id": state.get("conversation_id", ""),
        "project_name": spec.get("project_name", ""),
        "industry": spec.get("industry", ""),
        "status": state.get("status", "approved"),
        "validation_reasons": state.get("validation_reasons", []),
        "attempts_used": state.get("attempt", 0),
        "created_at": created_at,
        "doc_title": state.get("doc_title", ""),
        "fingerprint_text": state.get("fingerprint_text", ""),
        "formatted_doc_text": state.get("formatted_doc_text", ""),
        "pillars": spec.get("pillars", {}),
        "components_and_microinteractions": spec.get("components_and_microinteractions", []),
    }
    resources.specs_collection.update_one(
        {"spec_id": spec_id},
        {"$set": full_doc},
        upsert=True,
    )

    fingerprint_text = state.get("fingerprint_text", "")
    if fingerprint_text:
        splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=0)
        chunks = splitter.split_text(fingerprint_text)
        documents = [
            Document(
                page_content=chunk,
                metadata={
                    "spec_id": spec_id,
                    "project_name": spec.get("project_name", ""),
                    "industry": spec.get("industry", ""),
                    "status": state.get("status", "approved"),
                    "created_at": created_at,
                },
            )
            for chunk in chunks
        ]
        try:
            vector_store = get_vector_store(resources.vectors_collection)
            vector_store.add_documents(documents)
        except Exception as exc:
            logger.warning("[Integrations] Vector store insert failed: %s", exc)

    return {"status": state.get("status", "approved")}


def google_docs_node(state: YouIState) -> dict[str, Any]:
    doc_id = export_to_google_docs(
        doc_title=state.get("doc_title", "YouI Design Specification"),
        formatted_doc_text=state.get("formatted_doc_text", ""),
    )
    return {"google_doc_id": doc_id}


def erpnext_sync_node(state: YouIState) -> dict[str, Any]:
    spec = state.get("spec", {})
    project_name = sync_spec_to_erpnext(
        spec_id=state.get("spec_id", ""),
        project_name=spec.get("project_name", "Untitled"),
        status=state.get("status", "approved"),
        google_doc_id=state.get("google_doc_id", ""),
    )
    return {"erpnext_project_name": project_name}
