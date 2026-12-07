"""Shared pytest fixtures for AgriMind backend tests."""

import os
from pathlib import Path

_TEST_HOME = (Path(__file__).resolve().parents[1] / "storage" / ".test_home").resolve()
(_TEST_HOME / ".keras").mkdir(parents=True, exist_ok=True)
os.environ["KERAS_HOME"] = str(_TEST_HOME / ".keras")
os.environ["USERPROFILE"] = str(_TEST_HOME)
os.environ["HOME"] = str(_TEST_HOME)

import pytest  # noqa: E402

from agrimind import create_app  # noqa: E402
from agrimind.common.security import hash_password  # noqa: E402
from agrimind.extensions import db  # noqa: E402
from agrimind.repositories.user_repository import RoleRepository, UserRepository  # noqa: E402
from agrimind.services.rbac_service import RbacService  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    """Create a Flask app configured for isolated testing."""
    app = create_app("testing")
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    app.config["EXPORT_FOLDER"] = str(tmp_path / "exports")

    with app.app_context():
        db.create_all()
        RbacService.ensure_default_roles()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def make_user(app):
    """Factory fixture to create users with any role and log them in."""

    def _make_user(
        email: str,
        role_name: str = "farmer",
        full_name: str = "Test User",
        password: str = "StrongPass1!",
        is_active: bool = True,
    ):
        with app.app_context():
            RbacService.ensure_default_roles()
            role = RoleRepository.get_by_name(role_name)
            user = UserRepository.create_user(
                full_name=full_name,
                email=email,
                password_hash=hash_password(password),
                role=role,
                is_active=is_active,
            )
            db.session.commit()
            return {"id": user.id, "email": user.email, "role": role_name, "password": password}

    return _make_user


@pytest.fixture()
def auth_headers(client):
    """Return Authorization header dict for given credentials."""

    def _login(email: str, password: str = "StrongPass1!"):
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert resp.status_code == 200, resp.get_json()
        data = resp.get_json()["data"]
        return {
            "headers": {"Authorization": f"Bearer {data['access_token']}"},
            "refresh_token": data["refresh_token"],
            "user": data["user"],
        }

    return _login
