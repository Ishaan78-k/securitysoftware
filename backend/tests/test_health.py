from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_contract() -> None:
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "secureexam-api"
