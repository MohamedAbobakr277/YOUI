import pytest

from app.config.settings import get_settings, validate_runtime_settings
from app.db.mongodb import ensure_auth_indexes
from app.api.middleware.rate_limit import reset_rate_limiter


def test_login_rate_limiting_enforced(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_REQUESTS", "3")
    monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    reset_rate_limiter()

    client.post("/auth/register", json={"email": "rl@example.com", "password": "StrongPassword123"})

    for _ in range(3):
        res = client.post("/auth/login", json={"email": "rl@example.com", "password": "WrongPassword1"})
        assert res.status_code == 401

    blocked = client.post("/auth/login", json={"email": "rl@example.com", "password": "WrongPassword1"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert "Retry-After" in blocked.headers


def test_production_settings_validation(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("JWT_SECRET_KEY", "change-me")
    monkeypatch.setenv("CSRF_SECRET_KEY", "change-me-csrf")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.youi.example")
    get_settings.cache_clear()

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        validate_runtime_settings(get_settings())

    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
    monkeypatch.setenv("CSRF_SECRET_KEY", "b" * 32)
    monkeypatch.setenv("CORS_ORIGINS", "*")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        validate_runtime_settings(get_settings())

    monkeypatch.setenv("CORS_ORIGINS", "https://app.youi.example")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="COOKIE_SECURE"):
        validate_runtime_settings(get_settings())

    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    get_settings.cache_clear()
    validate_runtime_settings(get_settings())


@pytest.mark.asyncio
async def test_auth_indexes_created(fake_db):
    await ensure_auth_indexes(fake_db)
    assert fake_db["users"].indexes["uq_users_email"]["unique"] is True
    assert fake_db["sessions"].indexes["uq_sessions_session_id"]["unique"] is True
    assert fake_db["sessions"].indexes["uq_sessions_jti"]["unique"] is True
    assert fake_db["sessions"].indexes["ttl_sessions_expires_at"]["expireAfterSeconds"] == 0
