from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str
    message: str
    user_id: str | None = None
    conversation_id: str | None = None
    user_override: bool = False


class ChatResponse(BaseModel):
    reply: str
    agent_output: str
    final_output: str | None = None
    is_spec_complete: bool = False
    spec_id: str | None = None
    status: str | None = None
    attempts: int = 0
    process_steps: list[str] = Field(default_factory=list)
    google_doc_id: str | None = None
    google_doc_url: str | None = None
    erpnext_project_name: str | None = None
