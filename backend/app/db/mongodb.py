import logging
from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.config.settings import get_settings

logger = logging.getLogger("youi.db")

_async_client: AsyncMongoClient[dict[str, Any]] | None = None
_async_database: AsyncDatabase[dict[str, Any]] | None = None


class DatabaseConnectionError(RuntimeError):
    """Raised when the async MongoDB client cannot be initialized or reached."""


async def ensure_auth_indexes(database: AsyncDatabase[dict[str, Any]]) -> None:
    """Idempotently create indexes for authentication collections without altering existing data."""
    settings = get_settings()
    users = database[settings.mongodb_users_collection]
    sessions = database[settings.mongodb_sessions_collection]

    await users.create_index("email", unique=True, name="uq_users_email")

    await sessions.create_index("session_id", unique=True, name="uq_sessions_session_id")
    await sessions.create_index("jti", unique=True, name="uq_sessions_jti")
    await sessions.create_index(
        [("user_id", 1), ("status", 1)],
        name="idx_sessions_user_status",
    )
    await sessions.create_index(
        "expires_at",
        expireAfterSeconds=0,
        name="ttl_sessions_expires_at",
    )


async def init_db(
    client: AsyncMongoClient[dict[str, Any]] | None = None,
    *,
    verify_connection: bool = True,
) -> AsyncDatabase[dict[str, Any]]:
    """Initialize the shared async MongoDB client, verify connectivity, and ensure indexes."""
    global _async_client, _async_database
    settings = get_settings()

    if client is None:
        if not settings.mongodb_uri:
            raise DatabaseConnectionError("MONGODB_URI is missing in environment variables.")
        active_client: AsyncMongoClient[dict[str, Any]] = AsyncMongoClient(
            settings.mongodb_uri,
            tz_aware=True,
            serverSelectionTimeoutMS=5000,
        )
    else:
        active_client = client

    try:
        if verify_connection:
            await active_client.admin.command("ping")
        database = active_client[settings.mongodb_database]
        await ensure_auth_indexes(database)
    except PyMongoError as exc:
        if client is None:
            await active_client.close()
        logger.error("Failed to initialize MongoDB connection or indexes: %s", exc)
        raise DatabaseConnectionError("Database connection unavailable.") from exc

    _async_client = active_client
    _async_database = database
    logger.info("Initialized async MongoDB connection for database '%s'.", settings.mongodb_database)
    return database


async def close_db() -> None:
    """Close the async MongoDB client during application shutdown."""
    global _async_client, _async_database
    if _async_client is not None:
        await _async_client.close()
        logger.info("Closed async MongoDB connection.")
    _async_client = None
    _async_database = None


def set_async_database(database: AsyncDatabase[dict[str, Any]] | None) -> None:
    """Override the active async database reference (primarily for isolated testing)."""
    global _async_database
    _async_database = database


def get_async_database() -> AsyncDatabase[dict[str, Any]]:
    """Return the initialized async MongoDB database."""
    if _async_database is None:
        raise DatabaseConnectionError("Async MongoDB database has not been initialized.")
    return _async_database


def get_users_collection() -> AsyncCollection[dict[str, Any]]:
    settings = get_settings()
    return get_async_database()[settings.mongodb_users_collection]


def get_sessions_collection() -> AsyncCollection[dict[str, Any]]:
    settings = get_settings()
    return get_async_database()[settings.mongodb_sessions_collection]
