from fastapi import APIRouter, Depends

from app.api.dependencies.auth import require_active_user, verify_csrf_protection
from app.api.dependencies.orchestrator import get_orchestrator
from app.models.user import UserDocument
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.orchestrator import YouIOrchestrator

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_user: UserDocument = Depends(require_active_user),
    _: None = Depends(verify_csrf_protection),
    orchestrator: YouIOrchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    # Always derive user_id from the verified authenticated user; never trust request.user_id.
    return orchestrator.run_chat_turn(
        session_id=request.session_id,
        message=request.message,
        user_id=current_user.id,
        conversation_id=request.conversation_id or request.session_id,
        user_override=request.user_override,
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
