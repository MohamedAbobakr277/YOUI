from datetime import datetime, timezone
from typing import Any, Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field

from app.models.user import ensure_utc


class SessionDocument(BaseModel):
    """MongoDB document representation for a server-side authentication session."""

    model_config = ConfigDict(populate_by_name=True)

    id: str | None = None
    session_id: str
    user_id: str
    jti: str
    status: Literal["active", "revoked"] = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    revoked_at: datetime | None = None

    def is_expired(self, now: datetime | None = None) -> bool:
        current_time = ensure_utc(now) if now is not None else datetime.now(timezone.utc)
        return ensure_utc(self.expires_at) <= current_time

    def is_valid(self, now: datetime | None = None) -> bool:
        return (
            self.status == "active"
            and self.revoked_at is None
            and not self.is_expired(now=now)
        )

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "SessionDocument":
        revoked_at = doc.get("revoked_at")
        return cls(
            id=str(doc["_id"]) if doc.get("_id") is not None else None,
            session_id=str(doc["session_id"]),
            user_id=str(doc["user_id"]),
            jti=str(doc["jti"]),
            status=doc.get("status", "active"),
            created_at=ensure_utc(doc["created_at"]),
            expires_at=ensure_utc(doc["expires_at"]),
            revoked_at=ensure_utc(revoked_at) if revoked_at is not None else None,
        )

    @staticmethod
    def new_mongo_doc(
        *,
        session_id: str,
        user_id: str,
        jti: str,
        created_at: datetime,
        expires_at: datetime,
    ) -> dict[str, Any]:
        return {
            "_id": ObjectId(),
            "session_id": session_id,
            "user_id": user_id,
            "jti": jti,
            "status": "active",
            "created_at": ensure_utc(created_at),
            "expires_at": ensure_utc(expires_at),
            "revoked_at": None,
        }
