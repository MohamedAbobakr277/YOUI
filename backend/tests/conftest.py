import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any

from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError, PyMongoError
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api.dependencies.orchestrator import get_orchestrator
from app.api.middleware.rate_limit import reset_rate_limiter
from app.config.settings import get_settings
from app.db import mongodb as db_module
from app.main import create_app
from app.schemas.chat import ChatResponse


class FakeInsertOneResult:
    def __init__(self, inserted_id: Any) -> None:
        self.inserted_id = inserted_id


class FakeUpdateResult:
    def __init__(self, matched_count: int, modified_count: int) -> None:
        self.matched_count = matched_count
        self.modified_count = modified_count


class FakeAsyncCollection:
    """In-memory async MongoDB collection supporting unique indexes and failure injection."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.docs: list[dict[str, Any]] = []
        self.indexes: dict[str, dict[str, Any]] = {}
        self.unique_fields: set[str] = set()
        self.fail_next_with: Exception | None = None

    def _maybe_fail(self) -> None:
        if self.fail_next_with is not None:
            exc = self.fail_next_with
            self.fail_next_with = None
            raise exc

    async def create_index(self, keys: Any, *, unique: bool = False, name: str = "", **kwargs: Any) -> str:
        index_name = name or str(keys)
        self.indexes[index_name] = {"keys": keys, "unique": unique, **kwargs}
        if unique and isinstance(keys, str):
            self.unique_fields.add(keys)
        return index_name

    async def insert_one(self, document: dict[str, Any]) -> FakeInsertOneResult:
        self._maybe_fail()
        stored = copy.deepcopy(document)
        for field in self.unique_fields:
            val = stored.get(field)
            if any(existing.get(field) == val for existing in self.docs):
                raise DuplicateKeyError(f"E11000 duplicate key error on {self.name}.{field}")
        self.docs.append(stored)
        return FakeInsertOneResult(stored.get("_id"))

    async def find_one(self, query: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        self._maybe_fail()
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                result = copy.deepcopy(doc)
                if projection and projection.get("_id") == 0:
                    result.pop("_id", None)
                return result
        return None

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> FakeUpdateResult:
        self._maybe_fail()
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                for field, value in update.get("$set", {}).items():
                    doc[field] = copy.deepcopy(value)
                return FakeUpdateResult(matched_count=1, modified_count=1)
        return FakeUpdateResult(matched_count=0, modified_count=0)


class FakeAsyncDatabase:
    def __init__(self) -> None:
        self._collections: dict[str, FakeAsyncCollection] = {}

    def __getitem__(self, name: str) -> FakeAsyncCollection:
        if name not in self._collections:
            self._collections[name] = FakeAsyncCollection(name)
        return self._collections[name]


class FakeSyncCollection:
    """In-memory synchronous MongoDB collection for specs route testing."""

    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []
        self.fail_next_with: Exception | None = None

    def insert_one(self, document: dict[str, Any]) -> None:
        self.docs.append(copy.deepcopy(document))

    def find_one(self, query: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        if self.fail_next_with is not None:
            exc = self.fail_next_with
            self.fail_next_with = None
            raise exc
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                result = copy.deepcopy(doc)
                if projection and projection.get("_id") == 0:
                    result.pop("_id", None)
                return result
        return None


class FakeOrchestrator:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def run_chat_turn(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
        conversation_id: str | None = None,
        user_override: bool = False,
    ) -> ChatResponse:
        self.calls.append(
            {
                "session_id": session_id,
                "message": message,
                "user_id": user_id,
                "conversation_id": conversation_id,
                "user_override": user_override,
            }
        )
        return ChatResponse(
            reply="What should your brand feel like?",
            agent_output="What should your brand feel like?",
            is_spec_complete=False,
        )


@pytest.fixture
def fake_db(monkeypatch: pytest.MonkeyPatch) -> FakeAsyncDatabase:
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGODB_DATABASE", "youi_test")
    monkeypatch.setenv("MONGODB_DB_NAME", "youi_test")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("CSRF_SECRET_KEY", "test-csrf-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_EXPIRY_MINUTES", "60")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000")
    monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_REQUESTS", "100")
    monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    reset_rate_limiter()

    database = FakeAsyncDatabase()

    async def fake_init_db(*args: Any, **kwargs: Any) -> FakeAsyncDatabase:
        await db_module.ensure_auth_indexes(database)  # type: ignore[arg-type]
        db_module.set_async_database(database)  # type: ignore[arg-type]
        return database

    async def fake_close_db() -> None:
        db_module.set_async_database(None)

    monkeypatch.setattr(db_module, "init_db", fake_init_db)
    monkeypatch.setattr(db_module, "close_db", fake_close_db)

    import app.main as main_module

    monkeypatch.setattr(main_module, "init_db", fake_init_db)
    monkeypatch.setattr(main_module, "close_db", fake_close_db)
    return database


@pytest.fixture
def fake_specs_collection(monkeypatch: pytest.MonkeyPatch) -> FakeSyncCollection:
    collection = FakeSyncCollection()
    import app.api.routes.specs as specs_route

    monkeypatch.setattr(specs_route, "get_specs_collection", lambda: collection)
    return collection


@pytest.fixture
def fake_orchestrator() -> FakeOrchestrator:
    return FakeOrchestrator()


@pytest.fixture
def client(
    fake_db: FakeAsyncDatabase,
    fake_specs_collection: FakeSyncCollection,
    fake_orchestrator: FakeOrchestrator,
):
    app = create_app()
    app.dependency_overrides[get_orchestrator] = lambda: fake_orchestrator
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    get_settings.cache_clear()
    reset_rate_limiter()
