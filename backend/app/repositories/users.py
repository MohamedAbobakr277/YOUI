from typing import Optional, Dict, Any
from datetime import datetime
from app.models.user import User, UserCreate
from app.db.mongodb import get_mongodb_client


class UserRepository:
    def __init__(self):
        self.collection_name = "users"

    async def get_collection(self):
        client = await get_mongodb_client()
        db = client[client.db_name]
        return db[self.collection_name]

    async def create(self, user_data: UserCreate, password_hash: str) -> Dict[str, Any]:
        collection = await self.get_collection()
        user_dict = {
            "email": user_data.email,
            "password_hash": password_hash,
            "created_at": datetime.utcnow(),
            "is_active": True
        }
        result = await collection.insert_one(user_dict)
        # Fetch the inserted document to get the full data
        inserted_doc = await collection.find_one({"_id": result.inserted_id})
        return inserted_doc

    async def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        collection = await self.get_collection()
        user_doc = await collection.find_one({"email": email})
        return user_doc

    async def find_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        collection = await self.get_collection()
        from bson import ObjectId
        user_doc = await collection.find_one({"_id": ObjectId(user_id)})
        return user_doc
