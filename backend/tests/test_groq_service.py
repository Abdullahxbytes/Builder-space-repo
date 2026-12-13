from dataclasses import replace

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def test_groq_key_is_loaded_from_environment(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "unit-test-key-from-env")
    assert get_settings().groq_api_key == "unit-test-key-from-env"


def test_invalid_groq_key_uses_json_mode_and_falls_back(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "invalid-test-key")
    request_bodies = []

    class UnauthorizedResponse:
        status_code = 401
        is_error = True

    class FakeAsyncClient:
        def __init__(self, timeout):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return False

        async def post(self, url, *, headers, json):
            request_bodies.append(json)
            assert headers["Authorization"] == "Bearer invalid-test-key"
            return UnauthorizedResponse()

    monkeypatch.setattr("app.groq_service.httpx.AsyncClient", FakeAsyncClient)
    app = create_app()
    app.state.settings = replace(app.state.settings, groq_api_key="invalid-test-key")

    with TestClient(app) as client:
        response = client.post("/api/v1/plan", json={
            "budget_pkr": 8000,
            "days": 1,
            "headcount": 2,
            "meals_per_day": 2,
            "zone_id": "G_SECTORS",
        })

    assert response.status_code == 200
    assert response.json()["ai_used"] is False
    assert request_bodies
    assert all(body["response_format"] == {"type": "json_object"} for body in request_bodies)
