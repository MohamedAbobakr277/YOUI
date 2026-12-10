from datetime import datetime, timezone
import secrets
from typing import Any
from pymongo.collection import Collection
from app.repositories.specs import get_database


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conversations_collection() -> Collection[dict[str, Any]]:
    return get_database()["conversations"]


def get_messages_collection() -> Collection[dict[str, Any]]:
    return get_database()["messages"]


def create_conversation(user_id: str, title: str = "New Design Chat") -> dict[str, Any]:
    now = _now_iso()
    conv_id = f"conv_{int(datetime.now(timezone.utc).timestamp() * 1000)}_{secrets.token_hex(3)}"
    doc = {
        "id": conv_id,
        "user_id": user_id,
        "title": title.strip() or "New Design Chat",
        "phase": "asking",
        "pillars_completed": 0,
        "pillars_progress": [False, False, False, False, False],
        "is_spec_complete": False,
        "spec_id": None,
        "revision": 0,
        "build_id": None,
        "spec": None,
        "formatted_doc_text": None,
        "spec_status": None,
        "google_doc_id": None,
        "google_doc_url": None,
        "erpnext_project_name": None,
        "created_at": now,
        "updated_at": now,
    }
    get_conversations_collection().insert_one(doc)
    doc.pop("_id", None)
    return doc


def list_conversations(user_id: str) -> list[dict[str, Any]]:
    cursor = (
        get_conversations_collection()
        .find({"user_id": user_id}, {"_id": 0})
        .sort("updated_at", -1)
    )
    return list(cursor)


def get_conversation(conversation_id: str, user_id: str) -> dict[str, Any] | None:
    return get_conversations_collection().find_one(
        {"id": conversation_id, "user_id": user_id},
        {"_id": 0},
    )


def update_conversation(
    conversation_id: str,
    user_id: str,
    updates: dict[str, Any],
) -> dict[str, Any] | None:
    payload = {**updates, "updated_at": _now_iso()}
    get_conversations_collection().update_one(
        {"id": conversation_id, "user_id": user_id},
        {"$set": payload},
    )
    return get_conversation(conversation_id, user_id)


def delete_conversation(conversation_id: str, user_id: str) -> bool:
    result = get_conversations_collection().delete_one(
        {"id": conversation_id, "user_id": user_id}
    )
    if result.deleted_count > 0:
        get_messages_collection().delete_many(
            {"conversation_id": conversation_id, "user_id": user_id}
        )
        return True
    return False


def append_message(
    conversation_id: str,
    user_id: str,
    role: str,
    content: str,
    suggestions: list[str] | None = None,
) -> dict[str, Any]:
    now = _now_iso()
    msg_doc = {
        "id": f"msg_{int(datetime.now(timezone.utc).timestamp() * 1000)}_{secrets.token_hex(3)}",
        "conversation_id": conversation_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "suggestions": suggestions or [],
        "created_at": now,
    }
    get_messages_collection().insert_one(msg_doc)
    msg_doc.pop("_id", None)
    get_conversations_collection().update_one(
        {"id": conversation_id, "user_id": user_id},
        {"$set": {"updated_at": now}},
    )
    return msg_doc


def list_messages(conversation_id: str, user_id: str) -> list[dict[str, Any]]:
    cursor = (
        get_messages_collection()
        .find({"conversation_id": conversation_id, "user_id": user_id}, {"_id": 0})
        .sort("created_at", 1)
    )
    return list(cursor)
