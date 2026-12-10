import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from io import BytesIO
from zipfile import ZipFile

import jwt
import pytest
from fastapi.testclient import TestClient

from app.agents.agent2.edit_graph import FileEdit, Patch, TokenEdit
from app.api.dependencies.orchestrator import get_orchestrator
from app.api.routes import specs as spec_routes
from app.config.settings import get_settings
from app.main import app
from app.repositories import builds
from app.repositories.specs import get_specs_collection
from app.review import runner
from app.schemas.chat import ChatResponse
from tests.conftest import component

SECRET = "local-test-signing-key-01234567890123456789"
ROOT = "/conversations/c"


def token(user):
    return {"Authorization": "Bearer " + jwt.encode(
        {"sub": user, "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, SECRET, algorithm="HS256")}


@pytest.fixture
def api(db, spec, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", SECRET)
    monkeypatch.setenv("BUILD_COOLDOWN_SECONDS", "30")
    get_settings.cache_clear()
    builds.claim_conversation("c", "a")
    builds.link_spec("c", "a", "s")
    get_specs_collection(db).insert_one({**spec, "spec_id": "s", "conversation_id": "c", "user_id": "a",
                                         "status": "approved", "approval_status": "pending", "approved_at": None})
    with TestClient(app, headers=token("a")) as client:
        yield client
    get_settings.cache_clear()


@pytest.fixture
def fast_review(monkeypatch):
    monkeypatch.setattr(runner, "browser_check", lambda *args: [])


def approve(api):
    assert api.post(ROOT + "/specs/s/approve").status_code == 200


@pytest.mark.parametrize("count", [1, 3])
def test_build_review_and_zip(api, db, spec, count, model, tmp_path):
    get_specs_collection(db).update_one({"spec_id": "s"}, {"$set": {
        "pillars.desired_pages": spec["pillars"]["desired_pages"][:count]}})
    assert api.post(ROOT + "/builds").status_code == 409
    assert model.calls == 0
    approve(api)
    response = api.post(ROOT + "/builds")
    assert response.status_code == 200, response.text
    build = response.json()
    assert build["review_report"]["passed"], build["review_report"]
    assert build["version"] == 1 and len(model.pages) == count
    assert db.builds.find_one({"_id": build["build_id"]})["is_build_attempt"]
    download = api.get(ROOT + "/download")
    assert download.headers["content-type"] == "application/zip"
    with ZipFile(BytesIO(download.content)) as archive:
        assert archive.testzip() is None
        archive.extractall(tmp_path)
    assert len(list((tmp_path / "src/pages").glob("*.jsx"))) == count
    assert "vite" in json.loads((tmp_path / "package.json").read_text())["scripts"]["dev"]
    for path, source in build["files"].items():
        assert (tmp_path / path).read_text() == source
    assert "Page0" in (tmp_path / "src/App.jsx").read_text()


def test_real_browser_faults_and_repair(api, model, monkeypatch):
    approve(api)
    reviews = []
    review_pages = runner.review_pages

    def capture(*args):
        report = review_pages(*args)
        reviews.append(report)
        return report

    monkeypatch.setattr(runner, "review_pages", capture)
    broken = component("Catalog").replace('<main ', '<main style={{width: "900px", color: "#999999"}} ')
    model.faults = {"Catalog": [broken + "<script>", broken]}
    response = api.post(ROOT + "/builds")
    assert response.status_code == 200, response.text
    assert model.pages == ["Home", "Catalog", "About", "Catalog", "Catalog"], reviews
    observed = {issue.check for report in reviews for issue in report.pages["src/pages/CatalogPage.jsx"]}
    assert {"security", "tokens", "overflow", "contrast"} <= observed
    assert response.json()["review_report"]["passed"]


def test_edits_revert_and_isolation(api, db, model, fast_review):
    for path, method in [("/builds", "post"), ("/edits", "post"), ("/download", "get"),
                         ("/builds/revert", "post"), ("/specs/s/approve", "post")]:
        args = {"json": {"edit_instruction": "Change heading"}} if path == "/edits" else {}
        assert getattr(api, method)(ROOT + path, headers=token("b"), **args).status_code == 404
    assert api.post(ROOT + "/builds", headers={"Authorization": "Bearer invalid"}).status_code == 401
    approve(api)
    build = api.post(ROOT + "/builds").json()
    ledger = list(db.build_attempts.find())
    model.allowed = False
    assert api.post(ROOT + "/edits", json={"edit_instruction": "impersonate another company"}).status_code == 422
    model.allowed = True
    for patch, path in [(Patch(modified_files=[FileEdit(path="src/pages/HomePage.jsx", source=component("New title"))]),
                         "src/pages/HomePage.jsx"),
                        (Patch(token_changes=[TokenEdit(name="primary", value="#233344")]), "src/index.css")]:
        model.patch = patch
        edit = api.post(ROOT + "/edits", json={"edit_instruction": "Apply the requested design change"}).json()
        assert [p for p in edit["files"] if edit["files"][p] != build["files"][p]] == [path]
        assert edit["version"] == 2
        record = db.builds.find_one({"_id": edit["build_id"]})
        assert record["parent_version"] == build["build_id"] and not record["is_build_attempt"]
        assert api.post(ROOT + "/builds/revert").json() == build
    assert list(db.build_attempts.find()) == ledger
    assert api.post(ROOT + "/builds/revert").status_code == 409


def test_quota_and_concurrent_reservations(api, db, model, fast_review):
    approve(api)
    for _ in range(3):
        assert api.post(ROOT + "/builds").status_code == 200
    limited = api.post(ROOT + "/builds")
    assert limited.status_code == 429 and limited.json()["detail"]["unlocks_at"]
    assert model.calls == 9
    assert db.build_attempts.count_documents({"user_id": "a"}) == 3
    db.build_attempts.update_one({"user_id": "a", "slot": 0}, {"$set": {"created_at": datetime(2000, 1, 1)}})
    assert api.post(ROOT + "/builds").status_code == 200

    def reserve(i):
        try:
            builds.reserve_attempt("another", str(i))
            return 200
        except builds.BuildError as exc:
            return exc.status
    with ThreadPoolExecutor(max_workers=6) as pool:
        assert sorted(pool.map(reserve, range(8))) == [200] * 3 + [429] * 5


def test_new_cookie_account_has_own_build_quota(api, db, model, fast_review):
    approve(api)
    for _ in range(3):
        builds.reserve_attempt("a", "c")
    assert api.post(ROOT + "/builds").status_code == 429

    builds.claim_conversation("other", "b")
    spec = get_specs_collection(db).find_one({"spec_id": "s"}, {"_id": 0})
    get_specs_collection(db).insert_one({**spec, "spec_id": "other-spec",
                                        "conversation_id": "other", "user_id": "b"})
    builds.link_spec("other", "b", "other-spec")
    with TestClient(app) as browser:
        browser.cookies.set("access_token", token("b")["Authorization"].split()[1])
        assert browser.post("/conversations/other/builds").status_code == 200
        assert browser.get(ROOT + "/builds").status_code == 404
    assert db.build_attempts.count_documents({"user_id": "b"}) == 1


def test_chat_handoff_and_existing_routes(api, db, monkeypatch):
    observed = []

    def chat_turn(**kwargs):
        observed.append(kwargs)
        return ChatResponse(reply="Ready", agent_output="Ready", is_spec_complete=True, spec_id="s")

    monkeypatch.setattr(get_orchestrator(), "run_chat_turn", chat_turn)
    monkeypatch.setattr(spec_routes, "get_specs_collection", lambda: get_specs_collection(db))
    chat = {"message": "A bookshop", "session_id": "thread", "conversation_id": "c", "user_id": "claimed"}
    assert api.post("/chat", json=chat).status_code == 200
    assert observed[-1]["user_id"] == "a"
    assert api.post("/chat", json=chat, headers=token("b")).status_code == 404
    assert len(observed) == 1
    get_specs_collection(db).update_one({"spec_id": "s"}, {"$set": {"authenticated": True}})
    assert api.get("/specs/s").status_code == 200
    assert api.get("/specs/s?user_id=a", headers=token("b")).status_code == 404
    with TestClient(app) as anonymous:
        assert anonymous.get("/health").json() == {"status": "ok"}
        assert anonymous.post(ROOT + "/builds").status_code == 401
        assert anonymous.post("/chat", json=chat).status_code == 200
        assert observed[-1]["user_id"] == "claimed"
        assert observed[0]["session_id"] != observed[-1]["session_id"]


def test_failed_build_releases_reserved_slot(api, db, model, fast_review, monkeypatch):
    approve(api)

    def fail_invoke(*args, **kwargs):
        raise builds.BuildError(503, "Upstream model unavailable.")

    monkeypatch.setattr(get_orchestrator(), "_invoke_agent2", fail_invoke)
    for _ in range(4):
        assert api.post(ROOT + "/builds").status_code == 503
    assert db.build_attempts.count_documents({"user_id": "a"}) == 0
