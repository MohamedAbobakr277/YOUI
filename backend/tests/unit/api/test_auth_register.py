import asyncio

from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.security import verify_password
from app.repositories.users import DuplicateEmailError, UserRepository
from app.services.auth_service import AuthService


def test_register_success_and_password_is_hashed_and_hidden(client, fake_db):
    response = client.post(
        "/auth/register",
        json={"email": "User@Example.COM", "password": "StrongPassword123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data
    assert "hashed_password" not in data
    assert not response.cookies

    stored = fake_db["users"].docs[0]
    assert stored["email"] == "user@example.com"
    assert stored["hashed_password"] != "StrongPassword123"
    assert stored["hashed_password"].startswith("$argon2")
    assert verify_password("StrongPassword123", stored["hashed_password"]) is True


def test_register_email_normalization_and_duplicate_rejected(client):
    first = client.post(
        "/auth/register",
        json={"email": "  Alice@Example.com ", "password": "StrongPassword123"},
    )
    assert first.status_code == 201
    assert first.json()["email"] == "alice@example.com"

    duplicate = client.post(
        "/auth/register",
        json={"email": "ALICE@example.com", "password": "StrongPassword123"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_register_concurrent_duplicate_key_error_handled(fake_db):
    asyncio.run(fake_db["users"].create_index("email", unique=True, name="uq_users_email"))
    repo = UserRepository(collection=fake_db["users"])

    async def race_register():
        service = AuthService(user_repo=repo)
        # Simulate race condition: pre-check misses, insert_one hits unique index DuplicateKeyError
        original_get = repo.get_by_email

        async def always_none(email: str):
            return None

        await service.register_user("race@example.com", "StrongPassword123")
        repo.get_by_email = always_none  # type: ignore[method-assign]
        try:
            await service.register_user("race@example.com", "StrongPassword123")
            assert False, "Expected EmailAlreadyExistsError"
        except Exception as exc:
            assert exc.__class__.__name__ == "EmailAlreadyExistsError"
        finally:
            repo.get_by_email = original_get  # type: ignore[method-assign]

    asyncio.run(race_register())


def test_register_invalid_email_rejected(client):
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "StrongPassword123"},
    )
    assert response.status_code == 422


def test_register_weak_password_rejected(client):
    for weak in ("short", "alllowercase123", "ALLUPPERCASE123", "NoDigitsHere", " StrongPassword123"):
        response = client.post(
            "/auth/register",
            json={"email": "valid@example.com", "password": weak},
        )
        assert response.status_code == 422


def test_register_database_failure_returns_safe_503(client, fake_db):
    fake_db["users"].fail_next_with = PyMongoError("Simulated Mongo outage")
    response = client.post(
        "/auth/register",
        json={"email": "dbdown@example.com", "password": "StrongPassword123"},
    )
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert "Simulated Mongo outage" not in response.text
