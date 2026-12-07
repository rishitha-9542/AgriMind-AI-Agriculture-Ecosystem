"""Integration tests for user profile management, avatar upload, and activity history."""

import io


def test_profile_update_image_upload_and_activity_history(client, make_user, auth_headers):
    make_user("profile_user@test.com", role_name="farmer", full_name="Initial Name")
    session = auth_headers("profile_user@test.com")

    # Update profile fields
    put_resp = client.put(
        "/api/v1/profile",
        headers=session["headers"],
        json={
            "full_name": "Suresh Kumar",
            "phone": "+91-9876543210",
            "address_line1": "Plot 12, Green Valley",
            "city": "Nashik",
            "district": "Nashik",
            "state": "Maharashtra",
            "postal_code": "422001",
            "bio": "Organic grape and onion grower.",
            "notification_preferences": {"email_alerts": False, "in_app_alerts": True},
        },
    )
    assert put_resp.status_code == 200
    updated = put_resp.get_json()["data"]
    assert updated["full_name"] == "Suresh Kumar"
    assert updated["profile"]["city"] == "Nashik"
    assert updated["profile"]["notification_preferences"]["email_alerts"] is False

    # Reject non-image file
    bad_img = client.post(
        "/api/v1/profile/image",
        headers=session["headers"],
        data={"image": (io.BytesIO(b"not-an-image"), "evil.png")},
        content_type="multipart/form-data",
    )
    assert bad_img.status_code == 400
    assert bad_img.get_json()["code"] == "INVALID_IMAGE_FORMAT"

    # Accept valid PNG signature
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    good_img = client.post(
        "/api/v1/profile/image",
        headers=session["headers"],
        data={"image": (io.BytesIO(png_bytes), "avatar.png")},
        content_type="multipart/form-data",
    )
    assert good_img.status_code == 200
    img_url = good_img.get_json()["data"]["profile"]["profile_image_url"]
    assert img_url.startswith("/api/v1/profile/image/")

    # Serve uploaded image
    fetch_img = client.get(img_url)
    assert fetch_img.status_code == 200
    assert fetch_img.data.startswith(b"\x89PNG")

    # Activity history contains login, profile.update, profile.image_update
    act_resp = client.get("/api/v1/profile/activity", headers=session["headers"])
    assert act_resp.status_code == 200
    actions = {item["action"] for item in act_resp.get_json()["data"]["items"]}
    assert {"auth.login", "profile.update", "profile.image_update"}.issubset(actions)
