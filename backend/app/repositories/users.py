from typing import Any

from bson import ObjectId
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.db.mongodb import get_users_collection
from app.models.user import UserDocument


class DuplicateEmailError(Exception):
    """Raised when attempting to register an already existing email address."""


class RepositoryError(RuntimeError):
    """Raised when a MongoDB repository operation fails unexpectedly."""


class UserRepository:
    """Async MongoDB repository for user persistence."""

    def __init__(self, collection: AsyncCollection[dict[str, Any]] | None = None) -> None:
        self._collection = collection

    @property
    def collection(self) -> AsyncCollection[dict[str, Any]]:
        return self._collection if self._collection is not None else get_users_collection()

    async def get_by_id(self, user_id: str) -> UserDocument | None:
        if not ObjectId.is_valid(user_id):
            return None
        try:
            doc = await self.collection.find_one({"_id": ObjectId(user_id)})
        except PyMongoError as exc:
            raise RepositoryError("Failed to query user by ID.") from exc
        return UserDocument.from_mongo(doc) if doc else None

    async def get_by_email(self, email: str) -> UserDocument | None:
        normalized_email = email.strip().lower()
        try:
            doc = await self.collection.find_one({"email": normalized_email})
        except PyMongoError as exc:
            raise RepositoryError("Failed to query user by email.") from exc
        return UserDocument.from_mongo(doc) if doc else None

    async def create_user(self, email: str, hashed_password: str) -> UserDocument:
        normalized_email = email.strip().lower()
        doc = UserDocument.new_mongo_doc(email=normalized_email, hashed_password=hashed_password)
        try:
            await self.collection.insert_one(doc)
        except DuplicateKeyError as exc:
            raise DuplicateEmailError("An account with this email already exists.") from exc
        except PyMongoError as exc:
            raise RepositoryError("Failed to persist user.") from exc
        return UserDocument.from_mongo(doc)
