"""Integration tests for registration, login, password hashing, JWT refresh/logout, and password reset."""

from agrimind.models.user import PasswordResetToken, User


def test_register_login_and_password_hashing(client, app):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ramesh Patel",
            "email": "Ramesh@Farm.Test",
            "password": "AgriPass123",
            "role": "farmer",
            "district": "Anand",
            "state": "Gujarat",
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()["data"]
    assert data["user"]["email"] == "ramesh@farm.test"
    assert data["user"]["role"] == "farmer"
    assert "access_token" in data
    assert "refresh_token" in data

    with app.app_context():
        user = User.query.filter_by(email="ramesh@farm.test").first()
        assert user is not None
        assert user.password_hash != "AgriPass123"
        assert user.password_hash.startswith("$2")


def test_register_blocks_admin_role_and_weak_password(client):
    resp_admin = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Attacker",
            "email": "attacker@test.com",
            "password": "StrongPass1!",
            "role": "admin",
        },
    )
    assert resp_admin.status_code == 422

    resp_weak = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Weak",
            "email": "weak@test.com",
            "password": "short",
            "role": "farmer",
        },
    )
    assert resp_weak.status_code == 422


def test_duplicate_email_returns_409(client, make_user):
    make_user("dup@test.com", role_name="farmer")
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Duplicate",
            "email": "dup@test.com",
            "password": "StrongPass1!",
            "role": "farmer",
        },
    )
    assert resp.status_code == 409
    assert resp.get_json()["code"] == "EMAIL_EXISTS"


def test_jwt_validation_refresh_rotation_and_logout(client, make_user, auth_headers):
    make_user("farmer1@test.com", role_name="farmer")

    # Missing token -> 401
    assert client.get("/api/v1/auth/me").status_code == 401

    session = auth_headers("farmer1@test.com")
    me_resp = client.get("/api/v1/auth/me", headers=session["headers"])
    assert me_resp.status_code == 200
    assert me_resp.get_json()["data"]["email"] == "farmer1@test.com"

    # Refresh rotates token
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {session['refresh_token']}"},
    )
    assert refresh_resp.status_code == 200
    new_refresh = refresh_resp.get_json()["data"]["refresh_token"]
    assert new_refresh != session["refresh_token"]

    # Old refresh token is now revoked
    reuse_resp = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {session['refresh_token']}"},
    )
    assert reuse_resp.status_code == 401

    # Logout revokes the new refresh token
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {refresh_resp.get_json()['data']['access_token']}"},
        json={"refresh_token": new_refresh},
    )
    assert logout_resp.status_code == 200

    after_logout = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {new_refresh}"},
    )
    assert after_logout.status_code == 401


def test_forgot_and_reset_password_workflow(client, app, make_user):
    make_user("reset@test.com", role_name="agronomist", password="OldPassword1")

    forgot_resp = client.post("/api/v1/auth/forgot-password", json={"email": "reset@test.com"})
    assert forgot_resp.status_code == 200
    raw_token = forgot_resp.get_json()["data"]["local_reset_token"]

    with app.app_context():
        record = PasswordResetToken.query.first()
        assert record is not None
        assert record.token_hash != raw_token

    reset_resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "NewPassword2"},
    )
    assert reset_resp.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post("/api/v1/auth/login", json={"email": "reset@test.com", "password": "OldPassword1"})
    assert old_login.status_code == 401

    new_login = client.post("/api/v1/auth/login", json={"email": "reset@test.com", "password": "NewPassword2"})
    assert new_login.status_code == 200

    # Token cannot be reused
    reuse_resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "NewPassword3"},
    )
    assert reuse_resp.status_code == 400
