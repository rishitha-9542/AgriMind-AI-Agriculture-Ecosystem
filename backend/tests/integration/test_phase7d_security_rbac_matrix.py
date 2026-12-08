"""Phase 7D PR #87: Security Headers, Production Secret Guards, Rate Limiting & RBAC Matrix."""

import pytest

from agrimind import create_app
from agrimind.common.rate_limiter import rate_limiter
from agrimind.config import validate_production_config


def test_security_headers_cors_and_hsts_behavior(app, client):
    resp = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert resp.headers.get("Cross-Origin-Resource-Policy") == "same-site"
    assert "default-src 'self'" in (resp.headers.get("Content-Security-Policy") or "")
    assert resp.headers.get("X-Request-ID")

    # Auth paths carry Cache-Control: no-store
    auth_resp = client.post("/api/v1/auth/login", json={})
    assert auth_resp.headers.get("Cache-Control") == "no-store"

    # HSTS activates when HTTPS_ENABLED is True
    app.config["HTTPS_ENABLED"] = True
    try:
        hsts_resp = client.get("/api/v1/health")
        assert "max-age=31536000" in (hsts_resp.headers.get("Strict-Transport-Security") or "")
    finally:
        app.config["HTTPS_ENABLED"] = False


def test_production_secret_validation_rejects_placeholders():
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        validate_production_config({"SQLALCHEMY_DATABASE_URI": "False", "SECRET_KEY": "x" * 40, "JWT_SECRET_KEY": "y" * 40})

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_production_config({"SQLALCHEMY_DATABASE_URI": "mysql+pymysql://u:p@localhost/db", "SECRET_KEY": "False", "JWT_SECRET_KEY": "y" * 40})

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        validate_production_config({"SQLALCHEMY_DATABASE_URI": "mysql+pymysql://u:p@localhost/db", "SECRET_KEY": "x" * 40, "JWT_SECRET_KEY": "short"})

    # Strong values succeed cleanly
    validate_production_config(
        {
            "SQLALCHEMY_DATABASE_URI": "mysql+pymysql://u:p@localhost/db",
            "SECRET_KEY": "A" * 40,
            "JWT_SECRET_KEY": "B" * 40,
        }
    )


def test_rate_limiter_enforces_429_and_headers(monkeypatch):
    monkeypatch.setattr("agrimind.config.TestingConfig.RATELIMIT_ENABLED", True)
    monkeypatch.setattr("agrimind.config.TestingConfig.RATELIMIT_DEFAULT_PER_MINUTE", 3)
    rate_limiter.reset()
    limited_app = create_app("testing")
    test_client = limited_app.test_client()

    for idx in range(3):
        r = test_client.get("/api/v1/farms")
        assert r.status_code == 401
        assert r.headers.get("X-RateLimit-Limit") == "3"
        assert r.headers.get("X-RateLimit-Remaining") == str(2 - idx)

    blocked = test_client.get("/api/v1/farms")
    assert blocked.status_code == 429
    assert blocked.get_json()["code"] == "TOO_MANY_REQUESTS"
    assert int(blocked.headers.get("Retry-After", "0")) >= 1
    rate_limiter.reset()


@pytest.mark.parametrize(
    ("method", "path", "allowed_roles", "denied_roles"),
    [
        ("GET", "/api/v1/admin/users", ("admin",), ("farmer", "agronomist", "field_officer")),
        ("GET", "/api/v1/admin/audit-logs", ("admin",), ("farmer", "agronomist", "field_officer")),
        ("POST", "/api/v1/reports/quotas/meter", ("admin",), ("farmer", "agronomist", "field_officer")),
        ("GET", "/api/v1/reports/governance/unified-bundle.csv", ("admin",), ("farmer", "agronomist", "field_officer")),
        ("POST", "/api/v1/ai/models/1/health-snapshot", ("admin",), ("farmer", "agronomist", "field_officer")),
        ("POST", "/api/v1/marketplace/listings", ("admin", "farmer"), ("agronomist", "field_officer")),
        ("GET", "/api/v1/farms", ("admin", "agronomist", "farmer", "field_officer"), ()),
        ("GET", "/api/v1/analytics/overview", ("admin", "agronomist", "farmer", "field_officer"), ()),
    ],
)
def test_strict_rbac_permission_matrix(client, make_user, auth_headers, method, path, allowed_roles, denied_roles):
    # Unauthenticated caller always receives 401
    unauth = client.open(path, method=method, json={})
    assert unauth.status_code == 401

    for idx, role in enumerate(denied_roles):
        email = f"rbac.deny.{role}.{idx}.{abs(hash(path)) % 10000}@agrimind.test"
        make_user(email, role_name=role)
        hdr = auth_headers(email)["headers"]
        res = client.open(path, method=method, headers=hdr, json={})
        assert res.status_code == 403, f"Expected 403 for role={role} on {method} {path}, got {res.status_code}"

    for idx, role in enumerate(allowed_roles):
        email = f"rbac.allow.{role}.{idx}.{abs(hash(path)) % 10000}@agrimind.test"
        make_user(email, role_name=role)
        hdr = auth_headers(email)["headers"]
        res = client.open(path, method=method, headers=hdr, json={})
        assert res.status_code != 403, f"Unexpected 403 for authorized role={role} on {method} {path}"
        assert res.status_code != 401
