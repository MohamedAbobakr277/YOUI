from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes from database drivers to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class UserDocument(BaseModel):
    """MongoDB document representation for an application user."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    email: str
    hashed_password: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "UserDocument":
        return cls(
            id=str(doc["_id"]),
            email=str(doc["email"]),
            hashed_password=str(doc["hashed_password"]),
            is_active=bool(doc.get("is_active", True)),
            created_at=ensure_utc(doc["created_at"]),
            updated_at=ensure_utc(doc["updated_at"]),
        )

    @staticmethod
    def new_mongo_doc(email: str, hashed_password: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "_id": ObjectId(),
            "email": email.strip().lower(),
            "hashed_password": hashed_password,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
