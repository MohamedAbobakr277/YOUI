from datetime import datetime, timedelta, timezone

import jwt

from app.config.settings import get_settings


def _register_and_login(client, email: str = "user@example.com", password: str = "StrongPassword123"):
    reg = client.post("/auth/register", json={"email": email, "password": password})
    assert reg.status_code == 201
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login


def test_login_sets_httponly_cookie_and_csrf_cookie_and_persists_across_refresh(client, fake_db):
    login = _register_and_login(client, "  User@Example.COM ")
    data = login.json()
    assert data["email"] == "user@example.com"
    assert data["is_active"] is True
    assert "hashed_password" not in data

    settings = get_settings()
    set_cookies = login.headers.get_list("set-cookie")
    auth_cookie_header = next(c for c in set_cookies if c.startswith(f"{settings.auth_cookie_name}="))
    csrf_cookie_header = next(c for c in set_cookies if c.startswith(f"{settings.csrf_cookie_name}="))

    assert "HttpOnly" in auth_cookie_header
    assert "SameSite=lax" in auth_cookie_header
    assert "Path=/" in auth_cookie_header
    assert "HttpOnly" not in csrf_cookie_header
    assert "SameSite=lax" in csrf_cookie_header

    # Verify session persisted in MongoDB
    assert len(fake_db["sessions"].docs) == 1
    session_doc = fake_db["sessions"].docs[0]
    assert session_doc["status"] == "active"
    assert session_doc["user_id"] == data["id"]

    # Simulate browser refresh by calling GET /auth/me with cookies only
    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["id"] == data["id"]
    assert me.json()["email"] == "user@example.com"


def test_login_generic_error_on_wrong_password_or_unknown_email(client):
    client.post("/auth/register", json={"email": "known@example.com", "password": "StrongPassword123"})

    wrong_pw = client.post("/auth/login", json={"email": "known@example.com", "password": "WrongPassword123"})
    unknown = client.post("/auth/login", json={"email": "unknown@example.com", "password": "StrongPassword123"})

    assert wrong_pw.status_code == 401
    assert unknown.status_code == 401
    assert wrong_pw.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_login_inactive_user_rejected(client, fake_db):
    client.post("/auth/register", json={"email": "inactive@example.com", "password": "StrongPassword123"})
    fake_db["users"].docs[0]["is_active"] = False

    res = client.post("/auth/login", json={"email": "inactive@example.com", "password": "StrongPassword123"})
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "ACCOUNT_INACTIVE"


def test_invalid_or_missing_jwt_rejected(client):
    settings = get_settings()
    assert client.get("/auth/me").status_code == 401

    client.cookies.set(settings.auth_cookie_name, "not.a.valid.jwt")
    assert client.get("/auth/me").status_code == 401

    bad_sig = jwt.encode(
        {
            "sub": "123",
            "sid": "abc",
            "jti": "def",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp()),
        },
        "wrong-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
    )
    client.cookies.set(settings.auth_cookie_name, bad_sig)
    assert client.get("/auth/me").status_code == 401


def test_expired_server_side_session_rejected_even_with_valid_jwt(client, fake_db):
    _register_and_login(client)
    # Expire the MongoDB session independently of the JWT exp claim
    fake_db["sessions"].docs[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=5)

    me = client.get("/auth/me")
    assert me.status_code == 401
    assert me.json()["error"]["code"] == "INVALID_SESSION"


def test_revoked_session_rejected_and_logout_prevents_reuse(client, fake_db):
    _register_and_login(client)
    settings = get_settings()
    saved_auth_cookie = client.cookies.get(settings.auth_cookie_name)
    saved_csrf_cookie = client.cookies.get(settings.csrf_cookie_name)
    assert saved_auth_cookie and saved_csrf_cookie

    logout = client.post("/auth/logout", headers={settings.csrf_header_name: saved_csrf_cookie})
    assert logout.status_code == 200
    assert fake_db["sessions"].docs[0]["status"] == "revoked"
    assert fake_db["sessions"].docs[0]["revoked_at"] is not None

    # Replay the old cookie after logout
    client.cookies.set(settings.auth_cookie_name, saved_auth_cookie)
    client.cookies.set(settings.csrf_cookie_name, saved_csrf_cookie)
    assert client.get("/auth/me").status_code == 401


def test_csrf_missing_header_and_forgery_rejected(client):
    _register_and_login(client, "victim@example.com")
    settings = get_settings()
    victim_csrf = client.cookies.get(settings.csrf_cookie_name)
    victim_auth = client.cookies.get(settings.auth_cookie_name)

    # 1. Missing X-CSRF-Token header on logout
    no_header = client.post("/auth/logout")
    assert no_header.status_code == 403
    assert no_header.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

    # 2. Forged/mismatched header
    forged = client.post("/auth/logout", headers={settings.csrf_header_name: "forged-token"})
    assert forged.status_code == 403
    assert forged.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

    # 3. Attacker tries to set matching forged cookie + header (unsigned / wrong signature)
    client.cookies.clear()
    client.cookies.set(settings.auth_cookie_name, victim_auth)
    client.cookies.set(settings.csrf_cookie_name, "fake_nonce." + "a" * 64)
    fake_pair = client.post("/auth/logout", headers={settings.csrf_header_name: "fake_nonce." + "a" * 64})
    assert fake_pair.status_code == 403

    # 4. Attacker logs into their own session and tries to use their valid CSRF token against victim's session
    client.cookies.clear()
    attacker_login = client.post("/auth/login", json={"email": "victim@example.com", "password": "StrongPassword123"})
    assert attacker_login.status_code == 200
    attacker_csrf = client.cookies.get(settings.csrf_cookie_name)
    assert attacker_csrf != victim_csrf

    # Swap auth cookie back to victim's session, keep attacker's CSRF cookie + header
    client.cookies.clear()
    client.cookies.set(settings.auth_cookie_name, victim_auth)
    client.cookies.set(settings.csrf_cookie_name, attacker_csrf)
    cross_session = client.post("/auth/logout", headers={settings.csrf_header_name: attacker_csrf})
    assert cross_session.status_code == 403


def test_multiple_independent_sessions_supported(client, fake_db):
    client.post("/auth/register", json={"email": "multi@example.com", "password": "StrongPassword123"})
    settings = get_settings()

    login1 = client.post("/auth/login", json={"email": "multi@example.com", "password": "StrongPassword123"})
    assert login1.status_code == 200
    auth1 = client.cookies.get(settings.auth_cookie_name)
    csrf1 = client.cookies.get(settings.csrf_cookie_name)

    client.cookies.clear()
    login2 = client.post("/auth/login", json={"email": "multi@example.com", "password": "StrongPassword123"})
    assert login2.status_code == 200
    auth2 = client.cookies.get(settings.auth_cookie_name)
    csrf2 = client.cookies.get(settings.csrf_cookie_name)

    assert len(fake_db["sessions"].docs) == 2

    # Logout session 1
    client.cookies.clear()
    client.cookies.set(settings.auth_cookie_name, auth1)
    client.cookies.set(settings.csrf_cookie_name, csrf1)
    assert client.post("/auth/logout", headers={settings.csrf_header_name: csrf1}).status_code == 200

    # Session 2 must still work
    client.cookies.clear()
    client.cookies.set(settings.auth_cookie_name, auth2)
    client.cookies.set(settings.csrf_cookie_name, csrf2)
    assert client.get("/auth/me").status_code == 200
