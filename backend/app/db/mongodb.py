from motor.motor_asyncio import AsyncIOMotorClient
from app.config.settings import get_settings

_client = None


async def get_mongodb_client():
    global _client
    if _client is None:
        settings = get_settings()
        _client = AsyncIOMotorClient(settings.mongodb_uri)
        _client.db_name = settings.mongodb_db_name
    return _client


async def close_mongodb_connection():
    global _client
    if _client:
        _client.close()
        _client = None
