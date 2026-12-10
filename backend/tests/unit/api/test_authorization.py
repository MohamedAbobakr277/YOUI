from app.config.settings import get_settings


def _login_user(client, email: str, password: str = "StrongPassword123") -> tuple[str, str]:
    reg = client.post("/auth/register", json={"email": email, "password": password})
    assert reg.status_code == 201
    user_id = reg.json()["id"]
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    settings = get_settings()
    csrf = client.cookies.get(settings.csrf_cookie_name)
    assert csrf
    return user_id, csrf


def _sample_spec(spec_id: str, user_id: str, project_name: str = "Nordic Roastery") -> dict:
    return {
        "spec_id": spec_id,
        "schema_version": "1.0",
        "user_id": user_id,
        "conversation_id": "conv_1",
        "project_name": project_name,
        "industry": "Coffee",
        "status": "approved",
        "doc_title": f"{project_name} UI Design Specification",
        "formatted_doc_text": f"## Brand & Visual Direction\n- Project: {project_name}\n",
        "pillars": {
            "brand_identity": {"vibe_keywords": ["warm"], "visual_archetype": "editorial", "tone_of_voice": "calm"},
            "target_audience": {"primary_persona": "coffee lovers", "device_priority": "desktop"},
            "color_palette": {
                "mood": "earthy",
                "theme_mode": "light",
                "tokens": {
                    "background": "#FAF7F2",
                    "surface": "#FFFFFF",
                    "primary": "#6F4E37",
                    "accent": "#D97706",
                    "text_primary": "#1F2937",
                },
            },
            "typography": {"pairing_style": "editorial", "heading_font": "Playfair Display", "body_font": "Inter"},
            "call_to_action": {"primary_cta_text": "Shop Beans", "cta_style": "solid", "placement_strategy": "hero"},
            "desired_pages": [{"name": "home", "sections": ["hero", "featured"]}],
        },
        "components_and_microinteractions": ["Navbar", "Hero CTA"],
    }


def test_health_endpoint_is_public(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_chat_requires_authentication_and_csrf(client, fake_orchestrator):
    unauth = client.post("/chat", json={"session_id": "s1", "message": "Hello"})
    assert unauth.status_code == 401

    user_id, csrf = _login_user(client, "chatuser@example.com")
    settings = get_settings()

    missing_csrf = client.post("/chat", json={"session_id": "s1", "message": "Hello"})
    assert missing_csrf.status_code == 403

    # Forged user_id in request body must be ignored; verified user_id must be passed
    ok = client.post(
        "/chat",
        json={"session_id": "chat-thread-1", "message": "Design a bakery site", "user_id": "forged-attacker-id"},
        headers={settings.csrf_header_name: csrf},
    )
    assert ok.status_code == 200
    assert len(fake_orchestrator.calls) == 1
    assert fake_orchestrator.calls[0]["user_id"] == user_id
    assert fake_orchestrator.calls[0]["session_id"] == "chat-thread-1"


def test_inactive_user_rejected_on_protected_routes(client, fake_db):
    _, csrf = _login_user(client, "deactivated@example.com")
    settings = get_settings()
    fake_db["users"].docs[0]["is_active"] = False

    assert client.get("/auth/me").status_code == 403
    assert (
        client.post(
            "/chat",
            json={"session_id": "s1", "message": "Hi"},
            headers={settings.csrf_header_name: csrf},
        ).status_code
        == 403
    )
    assert client.get("/specs/any_spec").status_code == 403


def test_specs_require_authentication_and_enforce_user_ownership(client, fake_specs_collection):
    assert client.get("/specs/spec_user_a").status_code == 401

    user_a_id, _ = _login_user(client, "ownera@example.com")
    client.cookies.clear()
    user_b_id, _ = _login_user(client, "ownerb@example.com")

    fake_specs_collection.insert_one(_sample_spec("spec_user_a", user_a_id, "Alpha Brand"))
    fake_specs_collection.insert_one(_sample_spec("spec_user_b", user_b_id, "Beta Brand"))
    fake_specs_collection.insert_one(_sample_spec("spec_legacy", "", "Legacy Brand"))

    # Currently logged in as User B: cannot access User A's spec or legacy unowned spec
    assert client.get("/specs/spec_user_a").status_code == 404
    # Even if User B tries to forge ?user_id=<user_a_id>
    assert client.get(f"/specs/spec_user_a?user_id={user_a_id}").status_code == 404
    assert client.get("/specs/spec_legacy").status_code == 404

    # User B can download their own spec in JSON, PDF, and Markdown
    json_res = client.get("/specs/spec_user_b?format=json")
    assert json_res.status_code == 200
    assert json_res.json()["project_name"] == "Beta Brand"

    pdf_res = client.get("/specs/spec_user_b?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    md_res = client.get("/specs/spec_user_b?format=md")
    assert md_res.status_code == 200
    assert "Beta Brand" in md_res.text
