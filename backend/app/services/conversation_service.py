from typing import Any
from app.repositories import conversations as conv_repo


def list_user_conversations(user_id: str) -> list[dict[str, Any]]:
    return conv_repo.list_conversations(user_id)


def start_conversation(user_id: str, title: str = "New Design Chat") -> dict[str, Any]:
    return conv_repo.create_conversation(user_id=user_id, title=title)


def get_conversation_detail(conversation_id: str, user_id: str) -> dict[str, Any] | None:
    conv = conv_repo.get_conversation(conversation_id, user_id)
    if not conv:
        return None
    messages = conv_repo.list_messages(conversation_id, user_id)
    return {**conv, "messages": messages}


def rename_user_conversation(
    conversation_id: str,
    user_id: str,
    title: str,
) -> dict[str, Any] | None:
    existing = conv_repo.get_conversation(conversation_id, user_id)
    if not existing:
        return None
    return conv_repo.update_conversation(
        conversation_id=conversation_id,
        user_id=user_id,
        updates={"title": title.strip()},
    )


def delete_user_conversation(conversation_id: str, user_id: str) -> bool:
    return conv_repo.delete_conversation(conversation_id, user_id)
