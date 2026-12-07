"""Phase 5 API Security tests: rate limiting, security headers, upload sanitization, SQLi resilience, RBAC & production config."""

import io
import pytest

from agrimind import create_app
from agrimind.common.rate_limiter import rate_limiter


def test_security_headers_and_auth_no_store(client):
    health = client.get("/api/v1/health")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in (health.headers.get("Content-Security-Policy") or "")
    assert health.headers.get("X-Request-ID")

    bad_login = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert bad_login.headers.get("Cache-Control") == "no-store"


def test_auth_rate_limiting_enforces_429_when_enabled(app, client):
    rate_limiter.reset()
    app.config["RATELIMIT_ENABLED"] = True
    app.config["RATELIMIT_AUTH_PER_MINUTE"] = 3
    try:
        for _ in range(3):
            res = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "bad"})
            assert res.status_code in (401, 422)
            assert res.headers.get("X-RateLimit-Limit") == "3"

        blocked = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "bad"})
        assert blocked.status_code == 429
        assert blocked.get_json()["code"] == "TOO_MANY_REQUESTS"
        assert blocked.headers.get("Retry-After") is not None
    finally:
        app.config["RATELIMIT_ENABLED"] = False
        rate_limiter.reset()


def test_upload_validation_blocks_spoofed_empty_and_oversized_files(app, client, make_user, auth_headers):
    make_user("sec.farmer@example.com", role_name="farmer", full_name="Sec Farmer")
    hdr = auth_headers("sec.farmer@example.com")["headers"]

    # 1. Spoofed HTML script disguised as .jpg -> rejected by magic-byte check
    spoof_res = client.post(
        "/api/v1/profile/image",
        headers=hdr,
        data={"image": (io.BytesIO(b"<script>alert(1)</script>"), "avatar.jpg")},
        content_type="multipart/form-data",
    )
    assert spoof_res.status_code == 400
    assert spoof_res.get_json()["code"] == "INVALID_IMAGE_FORMAT"

    # 2. Empty file -> rejected cleanly
    empty_res = client.post(
        "/api/v1/profile/image",
        headers=hdr,
        data={"image": (io.BytesIO(b""), "empty.png")},
        content_type="multipart/form-data",
    )
    assert empty_res.status_code == 400
    assert empty_res.get_json()["code"] == "EMPTY_IMAGE"

    # 3. Oversized file (>5 MB limit) -> rejected cleanly
    old_limit = app.config.get("MAX_IMAGE_UPLOAD_MB", 5)
    app.config["MAX_IMAGE_UPLOAD_MB"] = 1
    try:
        big_jpg = b"\xff\xd8\xff\xe0" + (b"0" * (1024 * 1024 + 100))
        big_res = client.post(
            "/api/v1/profile/image",
            headers=hdr,
            data={"image": (io.BytesIO(big_jpg), "huge.jpg")},
            content_type="multipart/form-data",
        )
        assert big_res.status_code == 400
        assert big_res.get_json()["code"] == "IMAGE_TOO_LARGE"
    finally:
        app.config["MAX_IMAGE_UPLOAD_MB"] = old_limit

    # 4. Path traversal blocked on image retrieval
    trav = client.get("/api/v1/profile/image/..%2F..%2Fconfig.py")
    assert trav.status_code in (400, 404)


def test_sql_injection_payloads_safe_and_rbac_enforced(client, make_user, auth_headers):
    make_user("sqli.farmer@example.com", role_name="farmer", full_name="Safe Farmer")
    make_user("sqli.agro@example.com", role_name="agronomist", full_name="Safe Agro")
    farmer_hdr = auth_headers("sqli.farmer@example.com")["headers"]
    agro_hdr = auth_headers("sqli.agro@example.com")["headers"]

    sqli_q = "' OR '1'='1'; DROP TABLE users; --"
    assert client.get("/api/v1/farms", headers=farmer_hdr, query_string={"search": sqli_q}).status_code == 200
    assert client.get("/api/v1/community/posts", headers=farmer_hdr, query_string={"search": sqli_q}).status_code == 200
    assert client.get("/api/v1/marketplace/listings", headers=farmer_hdr, query_string={"search": sqli_q}).status_code == 200

    # Role boundary enforcement
    assert client.get("/api/v1/admin/users", headers=farmer_hdr).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=agro_hdr).status_code == 403
    assert client.post("/api/v1/ai/models/sync", headers=farmer_hdr).status_code == 403
    assert (
        client.post(
            "/api/v1/schemes",
            headers=farmer_hdr,
            json={"scheme_code": "HACK", "title": "Hack", "category": "other", "ministry_or_agency": "X", "description": "Y"},
        ).status_code
        == 403
    )


def test_production_config_rejects_missing_db_and_default_secrets(monkeypatch):
    monkeypatch.setattr("agrimind.config.ProductionConfig.SQLALCHEMY_DATABASE_URI", "")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("production")

    monkeypatch.setattr("agrimind.config.ProductionConfig.SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
