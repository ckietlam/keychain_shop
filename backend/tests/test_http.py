"""Regression checks for global HTTP policy."""

import pytest

from apps.core.middleware import LIMITS, scopes


def test_health(client):
    response = client.get("/health")
    assert response.json()["requestId"] == response["X-Request-ID"]
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert client.get("/rate-limit-info").json()["lookup"] == "30 requests per 15 min"
    assert client.get("/unknown").json()["error"] == "Route not found"


def test_cors(client):
    for origin, allowed in [
        ("http://localhost:3000", True),
        ("https://example.invalid", False),
    ]:
        response = client.options(
            "/health", HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST"
        )
        assert ("Access-Control-Allow-Origin" in response) == allowed


@pytest.mark.parametrize(
    "url,scope",
    [
        ("/health", "general"),
        ("/api/orders/lookup", "lookup"),
        ("/api/search", "search"),
    ],
)
def test_boundary(client, monkeypatch, url, scope):
    _, seconds, text = LIMITS[scope]
    monkeypatch.setitem(LIMITS, scope, (2, seconds, text))
    for _ in range(2):
        assert client.get(url).status_code != 429
    assert client.get(url, HTTP_X_FORWARDED_FOR="1.2.3.4").status_code == 429


def test_aliases():
    assert scopes("/api/orders/lookup", "POST") == ["general", "lookup", "orders"]
    assert scopes("/api/admin/images", "POST") == ["general"]
    assert scopes("/api/users/email/test", "GET") == ["general", "users", "auth"]
