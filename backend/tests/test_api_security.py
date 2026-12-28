import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.routes import auth as auth_routes
from app.db.session import get_db
from app.main import app
from app.services.rate_limit import FailureLimiter


class _NoUserSession:
    def scalar(self, _statement):
        return None


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: _NoUserSession()
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_leaderboards_require_login(client) -> None:
    some_id = uuid.uuid4()
    for path in (
        f"/api/leaderboards/rounds/{some_id}",
        f"/api/leaderboards/tournaments/{some_id}",
        f"/api/leaderboards/tournaments/{some_id}/overview",
    ):
        assert client.get(path).status_code == 401


def test_login_is_blocked_after_repeated_failures(client, monkeypatch) -> None:
    monkeypatch.setattr(auth_routes, "login_limiter", FailureLimiter(3, 300))
    body = {"username": "Joost", "password": "wrong"}

    for _ in range(3):
        assert client.post("/api/auth/login", json=body).status_code == 401

    blocked = client.post("/api/auth/login", json=body)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    # Another username from the same address is not affected.
    assert client.post("/api/auth/login", json={"username": "other", "password": "x"}).status_code == 401


def test_cors_allows_only_configured_origins(client) -> None:
    allowed = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    denied = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in denied.headers
