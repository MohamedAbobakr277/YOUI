from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from app.api.dependencies.auth import get_current_user_id
from app.api.dependencies.orchestrator import get_orchestrator
from app.exporters.google_docs_export import export_to_google_docs
from app.repositories import conversations as conv_repo
from app.schemas.conversations import (
    ConversationCreate,
    ConversationDetail,
    ConversationMessageRequest,
    ConversationRename,
    ConversationSummary,
)
from app.services import conversation_service
from app.services.orchestrator import YouIOrchestrator

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSummary])
def list_conversations(user_id: str = Depends(get_current_user_id)):
    return conversation_service.list_user_conversations(user_id)


@router.post("", response_model=ConversationDetail)
def create_conversation(
    request: ConversationCreate | None = None,
    user_id: str = Depends(get_current_user_id),
):
    title = request.title if request else "New Design Chat"
    conv = conversation_service.start_conversation(user_id=user_id, title=title)
    return {**conv, "messages": []}


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
):
    detail = conversation_service.get_conversation_detail(conversation_id, user_id)
    if not detail:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found."}},
        )
    return detail


@router.patch("/{conversation_id}", response_model=ConversationSummary)
def rename_conversation(
    conversation_id: str,
    request: ConversationRename,
    user_id: str = Depends(get_current_user_id),
):
    updated = conversation_service.rename_user_conversation(
        conversation_id=conversation_id,
        user_id=user_id,
        title=request.title,
    )
    if not updated:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found."}},
        )
    return updated


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict[str, bool]:
    deleted = conversation_service.delete_user_conversation(conversation_id, user_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found."}},
        )
    return {"deleted": True}


@router.post("/{conversation_id}/messages")
def stream_message(
    conversation_id: str,
    request: ConversationMessageRequest,
    user_id: str = Depends(get_current_user_id),
    orchestrator: YouIOrchestrator = Depends(get_orchestrator),
) -> StreamingResponse:
    return StreamingResponse(
        orchestrator.stream_chat_turn(
            conversation_id=conversation_id,
            user_id=user_id,
            message=request.message,
            user_override=request.user_override,
        ),
        media_type="application/x-ndjson",
    )


@router.post("/{conversation_id}/export/google-docs")
def export_conversation_to_google_docs(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict[str, str]:
    conv = conv_repo.get_conversation(conversation_id, user_id)
    if not conv or not conv.get("formatted_doc_text"):
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "SPEC_NOT_READY", "message": "No completed specification found for this chat."}},
        )

    if conv.get("google_doc_id"):
        doc_id = conv["google_doc_id"]
        return {
            "google_doc_id": doc_id,
            "google_doc_url": f"https://docs.google.com/document/d/{doc_id}/edit",
        }

    spec = conv.get("spec") or {}
    doc_title = f"{spec.get('project_name', conv.get('title', 'YouI'))} UI Design Specification"
    doc_id = export_to_google_docs(doc_title=doc_title, formatted_doc_text=conv["formatted_doc_text"])
    if not doc_id:
        raise HTTPException(
            status_code=502,
            detail={"error": {"code": "GOOGLE_DOCS_FAILED", "message": "Could not create Google Doc. Check OAuth credentials."}},
        )

    doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
    conv_repo.update_conversation(
        conversation_id,
        user_id,
        {"google_doc_id": doc_id, "google_doc_url": doc_url},
    )
    return {"google_doc_id": doc_id, "google_doc_url": doc_url}
