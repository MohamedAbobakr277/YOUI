from typing import Optional
from datetime import datetime, timedelta
from app.models.session import Session
from app.db.mongodb import get_mongodb_client


class SessionRepository:
    def __init__(self):
        self.collection_name = "sessions"

    async def get_collection(self):
        client = await get_mongodb_client()
        db = client[client.db_name]
        return db[self.collection_name]

    async def create(self, user_id: str, session_token: str, expires_in_minutes: int = 30) -> Session:
        collection = await self.get_collection()
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(minutes=expires_in_minutes)
        
        session_dict = {
            "user_id": user_id,
            "session_token": session_token,
            "created_at": created_at,
            "expires_at": expires_at,
            "is_active": True
        }
        result = await collection.insert_one(session_dict)
        session_dict["id"] = str(result.inserted_id)
        return Session(**session_dict)

    async def find_by_token(self, session_token: str) -> Optional[Session]:
        collection = await self.get_collection()
        session_doc = await collection.find_one({"session_token": session_token, "is_active": True})
        if session_doc:
            session_doc["id"] = str(session_doc["_id"])
            return Session(**session_doc)
        return None

    async def deactivate(self, session_token: str) -> bool:
        collection = await self.get_collection()
        result = await collection.update_one(
            {"session_token": session_token},
            {"$set": {"is_active": False}}
        )
        return result.modified_count > 0
