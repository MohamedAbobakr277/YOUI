from fastapi import APIRouter, Depends
from app.api.dependencies.orchestrator import get_orchestrator
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.orchestrator import YouIOrchestrator

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    orchestrator: YouIOrchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    return orchestrator.run_chat_turn(
        session_id=request.session_id,
        message=request.message,
        user_id=request.user_id,
        conversation_id=request.conversation_id or request.session_id,
        user_override=request.user_override,
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
