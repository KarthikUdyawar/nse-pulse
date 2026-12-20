"""CORS is limited to configured origins, methods and headers (Sprint 2, S2-6). No network."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app

DASHBOARD = "http://localhost:8501"
EVIL = "https://evil.example"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    get_settings.cache_clear()
    return TestClient(create_app())


def preflight(client: TestClient, origin: str, method: str = "GET", headers: str = "") -> object:
    req_headers = {
        "Origin": origin,
        "Access-Control-Request-Method": method,
    }
    if headers:
        req_headers["Access-Control-Request-Headers"] = headers
    return client.options("/health", headers=req_headers)


def test_configured_dashboard_origin_is_allowed(client: TestClient) -> None:
    resp = preflight(client, DASHBOARD)
    assert resp.headers.get("access-control-allow-origin") == DASHBOARD


def test_unknown_origin_is_rejected(client: TestClient) -> None:
    resp = preflight(client, EVIL)
    assert "access-control-allow-origin" not in resp.headers


def test_wildcard_origin_is_not_sent(client: TestClient) -> None:
    resp = preflight(client, EVIL)
    assert resp.headers.get("access-control-allow-origin") != "*"


def test_put_method_is_not_allowed(client: TestClient) -> None:
    # A disallowed preflight gets 400, and the browser blocks the request. PUT is never granted.
    resp = preflight(client, DASHBOARD, method="PUT")
    assert resp.status_code == 400
    assert "PUT" not in resp.headers.get("access-control-allow-methods", "")


def test_patch_and_post_are_allowed(client: TestClient) -> None:
    for method in ("POST", "PATCH"):
        resp = preflight(client, DASHBOARD, method=method)
        assert resp.headers.get("access-control-allow-origin") == DASHBOARD, method


def test_only_content_type_header_is_allowed(client: TestClient) -> None:
    resp = preflight(client, DASHBOARD, headers="X-Custom-Secret")
    assert resp.status_code == 400
    assert "x-custom-secret" not in resp.headers.get("access-control-allow-headers", "").lower()
    resp_ok = preflight(client, DASHBOARD, headers="Content-Type")
    assert resp_ok.headers.get("access-control-allow-origin") == DASHBOARD


def test_multiple_origins_come_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test:9000, http://b.test:9001")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        assert (
            preflight(client, "http://a.test:9000").headers.get("access-control-allow-origin")
            == "http://a.test:9000"
        )
        assert (
            preflight(client, "http://b.test:9001").headers.get("access-control-allow-origin")
            == "http://b.test:9001"
        )
        assert preflight(client, DASHBOARD).headers.get("access-control-allow-origin") is None
    finally:
        get_settings.cache_clear()
