"""Integration tests for RBAC permissions, admin user governance, and audit logs."""


def test_non_admin_cannot_access_admin_endpoints(client, make_user, auth_headers):
    for role in ("farmer", "agronomist", "field_officer"):
        email = f"{role}@test.com"
        make_user(email, role_name=role)
        session = auth_headers(email)

        assert client.get("/api/v1/admin/users", headers=session["headers"]).status_code == 403
        assert client.get("/api/v1/admin/roles", headers=session["headers"]).status_code == 403
        assert client.get("/api/v1/admin/audit-logs", headers=session["headers"]).status_code == 403


def test_admin_user_lifecycle_role_change_and_audit_logs(client, make_user, auth_headers):
    admin = make_user("admin@test.com", role_name="admin")
    farmer = make_user("f1@test.com", role_name="farmer")
    admin_session = auth_headers("admin@test.com")
    farmer_session = auth_headers("f1@test.com")

    # Admin creates an agronomist user
    create_resp = client.post(
        "/api/v1/admin/users",
        headers=admin_session["headers"],
        json={
            "full_name": "Dr. Kavita Rao",
            "email": "kavita@test.com",
            "password": "StrongPass1!",
            "role": "agronomist",
        },
    )
    assert create_resp.status_code == 201
    created_id = create_resp.get_json()["data"]["id"]

    # Admin changes farmer role to field_officer
    role_resp = client.patch(
        f"/api/v1/admin/users/{farmer['id']}/role",
        headers=admin_session["headers"],
        json={"role": "field_officer"},
    )
    assert role_resp.status_code == 200
    assert role_resp.get_json()["data"]["role"] == "field_officer"

    # Admin deactivates user -> refresh token invalidated & login blocked
    status_resp = client.patch(
        f"/api/v1/admin/users/{farmer['id']}/status",
        headers=admin_session["headers"],
        json={"is_active": False, "reason": "Seasonal suspension"},
    )
    assert status_resp.status_code == 200
    assert status_resp.get_json()["data"]["is_active"] is False

    refresh_blocked = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {farmer_session['refresh_token']}"},
    )
    assert refresh_blocked.status_code == 401

    login_blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "f1@test.com", "password": farmer["password"]},
    )
    assert login_blocked.status_code == 403

    # Admin cannot deactivate themselves
    self_deactivate = client.patch(
        f"/api/v1/admin/users/{admin['id']}/status",
        headers=admin_session["headers"],
        json={"is_active": False},
    )
    assert self_deactivate.status_code == 400

    # Admin updates role permissions
    roles_resp = client.get("/api/v1/admin/roles", headers=admin_session["headers"])
    assert roles_resp.status_code == 200
    roles = roles_resp.get_json()["data"]["roles"]
    officer_role = next(r for r in roles if r["name"] == "field_officer")

    perm_resp = client.put(
        f"/api/v1/admin/roles/{officer_role['id']}/permissions",
        headers=admin_session["headers"],
        json={"permissions": ["farms:read_all", "profile:manage_own", "dashboard:field_officer"]},
    )
    assert perm_resp.status_code == 200
    assert "farms:manage_assigned" not in perm_resp.get_json()["data"]["permissions"]

    # Audit logs capture all key events
    audit_resp = client.get("/api/v1/admin/audit-logs", headers=admin_session["headers"])
    assert audit_resp.status_code == 200
    actions = {item["action"] for item in audit_resp.get_json()["data"]["items"]}
    assert {"auth.login", "user.create", "user.role_change", "user.status_change", "role.permissions_update"}.issubset(
        actions
    )
    assert created_id is not None
