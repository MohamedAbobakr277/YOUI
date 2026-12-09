import json
from typing import Any


def export_spec_json(spec_doc: dict[str, Any]) -> bytes:
    payload = {
        "schema_version": spec_doc.get("schema_version", "1.0"),
        "spec_id": spec_doc.get("spec_id", ""),
        "project_name": spec_doc.get("project_name", ""),
        "industry": spec_doc.get("industry", ""),
        "status": spec_doc.get("status", ""),
        "approval_status": spec_doc.get("approval_status", "pending"),
        "approved_at": spec_doc.get("approved_at"),
        "assumed_fields": spec_doc.get("assumed_fields", []),
        "user_insisted": spec_doc.get("user_insisted", []),
        "pillars": spec_doc.get("pillars", {}),
        "components_and_microinteractions": spec_doc.get("components_and_microinteractions", []),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, default=str).encode("utf-8")
