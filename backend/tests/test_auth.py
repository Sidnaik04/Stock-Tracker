import re

from app.security import COOKIE_NAME, MAX_FAILED_ATTEMPTS
from tests.conftest import TEST_PASSWORD

PUBLIC_API = {("POST", "/api/auth/login")}


def _concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", path)


def _api_operations(app) -> list[tuple[str, str]]:
    """Every /api operation: all schema routes plus the docs routes hidden from the schema."""
    ops = [
        (method.upper(), path)
        for path, item in app.openapi()["paths"].items()
        if path.startswith("/api")
        for method in item
    ]
    return ops + [("GET", "/api/docs"), ("GET", "/api/openapi.json")]


def test_every_api_route_requires_session(client):
    ops = [op for op in _api_operations(client.app) if op not in PUBLIC_API]
    assert len(ops) >= 8  # sanity: the walk found the routes
    for method, path in ops:
        r = client.request(method, _concrete(path))
        assert r.status_code == 401, f"{method} {path} -> {r.status_code}"


def test_health_is_public(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["db"] is True


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"password": "nope"})
    assert r.status_code == 401
    assert COOKIE_NAME not in r.cookies


def test_login_sets_secure_session_cookie(client):
    r = client.post("/api/auth/login", json={"password": TEST_PASSWORD})
    assert r.status_code == 204
    set_cookie = r.headers["set-cookie"].lower()
    assert f"{COOKIE_NAME}=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "max-age=2592000" in set_cookie  # 30 days
    assert "secure" not in set_cookie  # plain http in tests
    assert client.get("/api/auth/me").status_code == 200


def test_logout_ends_session(auth_client):
    assert auth_client.post("/api/auth/logout").status_code == 204
    assert auth_client.get("/api/auth/me").status_code == 401


def test_tampered_cookie_rejected(client):
    client.cookies.set(COOKIE_NAME, "forged.value.sig")
    assert client.get("/api/auth/me").status_code == 401


def test_login_rate_limited_after_failures(client):
    for _ in range(MAX_FAILED_ATTEMPTS):
        assert client.post("/api/auth/login", json={"password": "bad"}).status_code == 401
    r = client.post("/api/auth/login", json={"password": TEST_PASSWORD})
    assert r.status_code == 429
    assert "retry-after" in r.headers


def test_unknown_api_path_is_json_404(auth_client):
    r = auth_client.get("/api/does-not-exist")
    assert r.status_code == 404
    assert r.json() == {"detail": "Not found"}
