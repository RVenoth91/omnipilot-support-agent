"""API FastAPI via TestClient : santé, guides, confirmations, validation."""
from fastapi.testclient import TestClient

from omnipilot.api import create_app
from omnipilot.config import Settings
from omnipilot.database import Repository
from omnipilot.guide import build_guide
from omnipilot.models import Step


def make_client(tmp_path):
    settings = Settings(database_path=tmp_path / "api.db",
                        session_path=tmp_path / "session.json",
                        screenshot_dir=tmp_path / "shots")
    repo = Repository(settings.database_path)
    return TestClient(create_app(settings, repo)), repo


def test_health_and_index(tmp_path):
    client, _ = make_client(tmp_path)
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["author"] == "Venoth RAJASEKARAN"
    assert "browser_use_installed" in body["ai"]

    index = client.get("/")
    assert index.status_code == 200
    assert "OmniPilot Support Agent" in index.text
    assert "logo-white.svg" in index.text
    assert client.get("/static/logo-black.svg").status_code == 200
    assert client.get("/favicon.ico").status_code == 200


def test_guides_endpoints(tmp_path):
    client, repo = make_client(tmp_path)
    assert client.get("/api/guides").json() == []
    run_id = repo.create_run("visit", "https://example.com")
    step = repo.add_step(run_id, Step(action="goto", label="la page",
                                      breadcrumb="Visite"))
    markdown, payload = build_guide("Visite", "https://example.com", [step])
    guide_id = repo.save_guide(run_id, "Visite", markdown, payload)

    listed = client.get("/api/guides").json()
    assert listed[0]["id"] == guide_id
    detail = client.get(f"/api/guides/{guide_id}").json()
    assert "Guide GPS" in detail["markdown"]
    assert client.get("/api/guides/9999").status_code == 404
    assert client.get("/api/runs/9999").status_code == 404
    run = client.get(f"/api/runs/{run_id}").json()
    assert run["steps"][0]["action"] == "goto"


def test_run_validation_and_confirmations(tmp_path):
    client, _ = make_client(tmp_path)
    # workflow inconnu -> 422 Pydantic
    assert client.post("/api/runs", json={"workflow": "nimporte_quoi"}).status_code == 422
    # visit sans URL -> 422 métier
    assert client.post("/api/runs", json={"workflow": "visit"}).status_code == 422
    # aucune confirmation en attente, résolution inconnue -> 404
    assert client.get("/api/confirmations/pending").json() == []
    res = client.post("/api/confirmations/abc", json={"approved": True})
    assert res.status_code == 404
