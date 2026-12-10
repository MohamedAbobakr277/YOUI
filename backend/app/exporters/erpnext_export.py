import logging
import httpx
from app.config.settings import get_settings

logger = logging.getLogger("youi.exporters.erpnext")


def sync_spec_to_erpnext(
    spec_id: str,
    project_name: str,
    status: str,
    google_doc_id: str = "",
) -> str:
    settings = get_settings()
    base_url = settings.erpnext_base_url
    api_key = settings.erpnext_api_key
    api_secret = settings.erpnext_api_secret

    if not api_key or not api_secret:
        logger.info("[ERPNext] API credentials not set. Skipping ERPNext sync.")
        return ""

    google_doc_url = (
        f"https://docs.google.com/document/d/{google_doc_id}/edit"
        if google_doc_id
        else ""
    )
    headers = {
        "Authorization": f"token {api_key}:{api_secret}",
        "Content-Type": "application/json",
    }

    erpnext_project_name = ""

    try:
        with httpx.Client(timeout=15) as client:
            short_id = spec_id.split("_")[-1] if spec_id else ""
            erp_project_title = (
                f"YouI \u2014 {project_name} ({short_id})"
                if short_id
                else f"YouI \u2014 {project_name}"
            )
            resp_project = client.post(
                f"{base_url}/api/resource/Project",
                headers=headers,
                json={
                    "project_name": erp_project_title,
                    "status": "Open",
                    "description": f"YouI Spec ID: {spec_id} | Status: {status}",
                },
            )
            resp_project.raise_for_status()
            erpnext_project_name = resp_project.json().get("data", {}).get("name", "")
            logger.debug("[ERPNext] Project created: %s", erpnext_project_name)

            if erpnext_project_name:
                resp_comment = client.post(
                    f"{base_url}/api/resource/Comment",
                    headers=headers,
                    json={
                        "comment_type": "Info",
                        "reference_doctype": "Project",
                        "reference_name": erpnext_project_name,
                        "content": (
                            f"<b>YouI Spec ID:</b> {spec_id}<br>"
                            f"<b>Status:</b> {status}<br>"
                            f"<b>Google Doc:</b> <a href='{google_doc_url}'>{google_doc_url}</a>"
                        ),
                    },
                )
                resp_comment.raise_for_status()

            if erpnext_project_name and google_doc_url:
                resp_file = client.post(
                    f"{base_url}/api/resource/File",
                    headers=headers,
                    json={
                        "file_url": google_doc_url,
                        "file_name": f"{project_name}_spec.gdoc",
                        "attached_to_doctype": "Project",
                        "attached_to_name": erpnext_project_name,
                        "is_private": 0,
                    },
                )
                resp_file.raise_for_status()

    except Exception as exc:
        logger.warning("[ERPNext] Sync failed: %s", exc)

    return erpnext_project_name
