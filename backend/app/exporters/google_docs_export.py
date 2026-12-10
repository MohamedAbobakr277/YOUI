import logging
import os
from pathlib import Path
from app.config.settings import get_settings

logger = logging.getLogger("youi.exporters.google_docs")
REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve_repo_path(file_path: str) -> str:
    path = Path(file_path)
    if path.is_absolute() or path.exists():
        return str(path)
    return str(REPO_ROOT / path)


def export_to_google_docs(doc_title: str, formatted_doc_text: str) -> str:
    if not formatted_doc_text:
        return ""

    settings = get_settings()
    credentials_file = _resolve_repo_path(settings.google_oauth_credentials_file)
    token_file = _resolve_repo_path(settings.google_oauth_token_file)
    folder_id = settings.google_docs_folder_id

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build

        scopes = [
            "https://www.googleapis.com/auth/documents",
            "https://www.googleapis.com/auth/drive.file",
        ]

        creds = None
        if os.path.exists(token_file):
            creds = Credentials.from_authorized_user_file(token_file, scopes)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            elif os.path.exists(credentials_file):
                flow = InstalledAppFlow.from_client_secrets_file(credentials_file, scopes)
                creds = flow.run_local_server(port=0)
            else:
                logger.info("[Google Docs] OAuth credentials file not found. Skipping Google Docs.")
                return ""

            with open(token_file, "w") as token:
                token.write(creds.to_json())

        docs_service = build("docs", "v1", credentials=creds)
        drive_service = build("drive", "v3", credentials=creds)

        doc = docs_service.documents().create(body={"title": doc_title}).execute()
        doc_id = doc.get("documentId", "")

        docs_service.documents().batchUpdate(
            documentId=doc_id,
            body={
                "requests": [
                    {
                        "insertText": {
                            "location": {"index": 1},
                            "text": formatted_doc_text,
                        }
                    }
                ]
            },
        ).execute()

        if folder_id and folder_id != "default":
            drive_service.files().update(
                fileId=doc_id,
                addParents=folder_id,
                removeParents="root",
                fields="id, parents",
            ).execute()

        logger.debug("[Google Docs] Created: https://docs.google.com/document/d/%s/edit", doc_id)
        return doc_id

    except Exception as exc:
        logger.warning("[Google Docs] Integration failed: %s", exc)
        return ""
