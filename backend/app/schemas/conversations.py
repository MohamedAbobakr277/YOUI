from typing import Any
from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str = "New Design Chat"


class ConversationRename(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


class ConversationMessageRequest(BaseModel):
    message: str = Field(..., min_length=1)
    user_override: bool = False


class MessageItem(BaseModel):
    id: str
    role: str
    content: str
    suggestions: list[str] = Field(default_factory=list)
    created_at: str


class ConversationSummary(BaseModel):
    id: str
    title: str
    phase: str = "asking"
    pillars_completed: int = 0
    is_spec_complete: bool = False
    spec_id: str | None = None
    updated_at: str
    created_at: str


class ConversationDetail(ConversationSummary):
    messages: list[MessageItem] = Field(default_factory=list)
    pillars_progress: list[bool] = Field(default_factory=lambda: [False, False, False, False, False])
    spec: dict[str, Any] | None = None
    formatted_doc_text: str | None = None
    spec_status: str | None = None
    google_doc_id: str | None = None
    google_doc_url: str | None = None
    erpnext_project_name: str | None = None
