"""Integration tests for dynamic RBAC permission enforcement and Field Officer farm assignment."""


def test_dynamic_permission_changes_take_immediate_effect(client, make_user, auth_headers):
    make_user("admin@perm.test", role_name="admin")
    farmer = make_user("farmer@perm.test", role_name="farmer")
    make_user("agro@perm.test", role_name="agronomist")
    officer = make_user("officer@perm.test", role_name="field_officer")

    admin_hdr = auth_headers("admin@perm.test")["headers"]
    farmer_hdr = auth_headers("farmer@perm.test")["headers"]
    agro_hdr = auth_headers("agro@perm.test")["headers"]
    officer_hdr = auth_headers("officer@perm.test")["headers"]

    # Create farm owned by farmer and assigned to officer
    farm_resp = client.post(
        "/api/v1/farms",
        headers=admin_hdr,
        json={
            "name": "Permission Test Farm",
            "district": "Satara",
            "state": "Maharashtra",
            "total_area_acres": 12.0,
            "owner_id": farmer["id"],
            "assigned_officer_id": officer["id"],
        },
    )
    assert farm_resp.status_code == 201
    farm_id = farm_resp.get_json()["data"]["id"]

    # Fetch roles
    roles_data = client.get("/api/v1/admin/roles", headers=admin_hdr).get_json()["data"]["roles"]
    officer_role = next(r for r in roles_data if r["name"] == "field_officer")
    farmer_role = next(r for r in roles_data if r["name"] == "farmer")
    agro_role = next(r for r in roles_data if r["name"] == "agronomist")

    # 1. Officer initially has farms:manage_assigned -> update succeeds
    assert (
        client.put(f"/api/v1/farms/{farm_id}", headers=officer_hdr, json={"village_or_city": "Wai"}).status_code == 200
    )

    # Revoke farms:manage_assigned -> immediate 403
    reduced_officer_perms = [p for p in officer_role["permissions"] if p != "farms:manage_assigned"]
    assert (
        client.put(
            f"/api/v1/admin/roles/{officer_role['id']}/permissions",
            headers=admin_hdr,
            json={"permissions": reduced_officer_perms},
        ).status_code
        == 200
    )
    assert (
        client.put(f"/api/v1/farms/{farm_id}", headers=officer_hdr, json={"village_or_city": "Karad"}).status_code
        == 403
    )

    # Restore farms:manage_assigned -> immediate 200
    assert (
        client.put(
            f"/api/v1/admin/roles/{officer_role['id']}/permissions",
            headers=admin_hdr,
            json={"permissions": officer_role["permissions"]},
        ).status_code
        == 200
    )
    assert (
        client.put(f"/api/v1/farms/{farm_id}", headers=officer_hdr, json={"village_or_city": "Karad"}).status_code
        == 200
    )

    # 2. Revoke farms:manage_own from farmer -> cannot create farm
    reduced_farmer_perms = [p for p in farmer_role["permissions"] if p != "farms:manage_own"]
    client.put(
        f"/api/v1/admin/roles/{farmer_role['id']}/permissions",
        headers=admin_hdr,
        json={"permissions": reduced_farmer_perms},
    )
    blocked_create = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Blocked Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 2.0},
    )
    assert blocked_create.status_code == 403

    # 3. Grant audit:read to agronomist -> audit-logs allowed, users still 403
    assert client.get("/api/v1/admin/audit-logs", headers=agro_hdr).status_code == 403
    client.put(
        f"/api/v1/admin/roles/{agro_role['id']}/permissions",
        headers=admin_hdr,
        json={"permissions": [*agro_role["permissions"], "audit:read"]},
    )
    assert client.get("/api/v1/admin/audit-logs", headers=agro_hdr).status_code == 200
    assert client.get("/api/v1/admin/users", headers=agro_hdr).status_code == 403


def test_field_officer_assignment_filter_reassignment_and_removal(client, make_user, auth_headers):
    make_user("admin@assign.test", role_name="admin")
    make_user("farmer@assign.test", role_name="farmer")
    officer1 = make_user("officer1@assign.test", role_name="field_officer", full_name="Officer One")
    officer2 = make_user("officer2@assign.test", role_name="field_officer", full_name="Officer Two")

    admin_hdr = auth_headers("admin@assign.test")["headers"]
    farmer_hdr = auth_headers("farmer@assign.test")["headers"]
    officer1_hdr = auth_headers("officer1@assign.test")["headers"]
    officer2_hdr = auth_headers("officer2@assign.test")["headers"]

    # Non-admin cannot list field officers endpoint
    assert client.get("/api/v1/farms/field-officers", headers=farmer_hdr).status_code == 403
    officers_resp = client.get("/api/v1/farms/field-officers", headers=admin_hdr)
    assert officers_resp.status_code == 200
    assert len(officers_resp.get_json()["data"]) == 2

    # Farmer creates two farms
    f1 = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Alpha Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 5.0},
    ).get_json()["data"]["id"]
    f2 = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Beta Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    # Farmer cannot assign field officers
    assert (
        client.put(f"/api/v1/farms/{f1}", headers=farmer_hdr, json={"assigned_officer_id": officer1["id"]}).status_code
        == 403
    )

    # Admin assigns Officer One to Alpha Farm
    assign_resp = client.put(
        f"/api/v1/farms/{f1}",
        headers=admin_hdr,
        json={"assigned_officer_id": officer1["id"]},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.get_json()["data"]["assigned_officer_name"] == "Officer One"

    # Officer One filters with assigned_to_me=true -> sees only Alpha Farm
    my_farms = client.get("/api/v1/farms?assigned_to_me=true", headers=officer1_hdr).get_json()["data"]["items"]
    assert [f["id"] for f in my_farms] == [f1]

    # Admin reassigns Alpha Farm to Officer Two -> Officer One loses write access
    reassign_resp = client.put(
        f"/api/v1/farms/{f1}",
        headers=admin_hdr,
        json={"assigned_officer_id": officer2["id"]},
    )
    assert reassign_resp.status_code == 200
    assert (
        client.put(f"/api/v1/farms/{f1}", headers=officer1_hdr, json={"village_or_city": "Blocked"}).status_code == 403
    )
    assert (
        client.put(f"/api/v1/farms/{f1}", headers=officer2_hdr, json={"village_or_city": "Allowed"}).status_code == 200
    )

    # Admin removes assignment (null) -> Officer Two loses write access and assigned_to_me is empty
    unassign_resp = client.put(
        f"/api/v1/farms/{f1}",
        headers=admin_hdr,
        json={"assigned_officer_id": None},
    )
    assert unassign_resp.status_code == 200
    assert unassign_resp.get_json()["data"]["assigned_officer_id"] is None
    assert (
        client.put(f"/api/v1/farms/{f1}", headers=officer2_hdr, json={"village_or_city": "Blocked"}).status_code == 403
    )
    assert client.get("/api/v1/farms?assigned_to_me=true", headers=officer2_hdr).get_json()["data"]["items"] == []

    # Verify audit trail includes farm.assign_officer
    logs = client.get("/api/v1/admin/audit-logs?action=farm.assign_officer", headers=admin_hdr).get_json()["data"][
        "items"
    ]
    assert len(logs) == 3
    assert f2 is not None
