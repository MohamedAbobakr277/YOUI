from datetime import datetime, timezone
from typing import Any

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from app.db.mongodb import get_sessions_collection
from app.models.session import SessionDocument
from app.models.user import ensure_utc
from app.repositories.users import RepositoryError


class SessionRepository:
    """Async MongoDB repository for authentication session lifecycle management."""

    def __init__(self, collection: AsyncCollection[dict[str, Any]] | None = None) -> None:
        self._collection = collection

    @property
    def collection(self) -> AsyncCollection[dict[str, Any]]:
        return self._collection if self._collection is not None else get_sessions_collection()

    async def create_session(
        self,
        *,
        session_id: str,
        user_id: str,
        jti: str,
        created_at: datetime,
        expires_at: datetime,
    ) -> SessionDocument:
        doc = SessionDocument.new_mongo_doc(
            session_id=session_id,
            user_id=user_id,
            jti=jti,
            created_at=created_at,
            expires_at=expires_at,
        )
        try:
            await self.collection.insert_one(doc)
        except PyMongoError as exc:
            raise RepositoryError("Failed to create authentication session.") from exc
        return SessionDocument.from_mongo(doc)

    async def get_by_session_id(self, session_id: str) -> SessionDocument | None:
        try:
            doc = await self.collection.find_one({"session_id": session_id})
        except PyMongoError as exc:
            raise RepositoryError("Failed to fetch authentication session.") from exc
        return SessionDocument.from_mongo(doc) if doc else None

    async def revoke_session(
        self,
        session_id: str,
        revoked_at: datetime | None = None,
    ) -> bool:
        timestamp = ensure_utc(revoked_at) if revoked_at is not None else datetime.now(timezone.utc)
        try:
            result = await self.collection.update_one(
                {"session_id": session_id, "status": "active"},
                {"$set": {"status": "revoked", "revoked_at": timestamp}},
            )
        except PyMongoError as exc:
            raise RepositoryError("Failed to revoke authentication session.") from exc
        return result.modified_count > 0
