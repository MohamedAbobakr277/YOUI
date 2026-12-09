import json

from fastapi import APIRouter, Depends
from app.api.dependencies.user import optional_user
from app.repositories import builds
from app.api.dependencies.orchestrator import get_orchestrator
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.orchestrator import YouIOrchestrator

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    authenticated_user: str | None = Depends(optional_user),
    orchestrator: YouIOrchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    conversation_id = request.conversation_id or request.session_id
    if authenticated_user:
        builds.claim_conversation(conversation_id, authenticated_user)
    result = orchestrator.run_chat_turn(
        session_id=json.dumps([authenticated_user, conversation_id, request.session_id]) if authenticated_user else "legacy:" + request.session_id,
        message=request.message,
        user_id=authenticated_user or request.user_id,
        authenticated=bool(authenticated_user),
        conversation_id=conversation_id,
        user_override=request.user_override,
    )

    if authenticated_user and result.spec_id:
        builds.link_spec(conversation_id, authenticated_user, result.spec_id)
    return result


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
