"""Security utilities: bcrypt password hashing and local image upload validation."""

import hashlib
import secrets
import uuid
from pathlib import Path

import bcrypt
from flask import current_app
from werkzeug.datastructures import FileStorage

from agrimind.common.errors import ApiError

ALLOWED_IMAGE_SIGNATURES = {
    b"\xff\xd8\xff": "jpg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"RIFF": "webp",
}


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def generate_reset_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hex_digest)."""
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    return raw_token, token_hash


def hash_reset_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest of a raw reset token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _validate_and_save_image(file_storage: FileStorage, subdir: str) -> tuple[str, Path]:
    """Validate uploaded image magic bytes and save under UPLOAD_FOLDER/<subdir>/."""
    if not file_storage or not file_storage.filename:
        raise ApiError("No image file provided.", status_code=400, code="IMAGE_REQUIRED")

    header = file_storage.stream.read(16)
    file_storage.stream.seek(0)

    ext = None
    for sig, candidate_ext in ALLOWED_IMAGE_SIGNATURES.items():
        if header.startswith(sig):
            if candidate_ext == "webp" and header[8:12] != b"WEBP":
                continue
            ext = candidate_ext
            break

    if not ext:
        raise ApiError(
            "Unsupported image format. Please upload a valid JPG, PNG, or WEBP file.",
            status_code=400,
            code="INVALID_IMAGE_FORMAT",
        )

    target_dir = Path(current_app.config["UPLOAD_FOLDER"]) / subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.{ext}"
    dest_path = target_dir / filename
    file_storage.save(dest_path)
    return filename, dest_path


def save_profile_image(file_storage: FileStorage) -> str:
    """Validate uploaded profile image and store under UPLOAD_FOLDER/profiles/."""
    filename, _ = _validate_and_save_image(file_storage, "profiles")
    return filename


def save_leaf_image(file_storage: FileStorage) -> tuple[str, Path]:
    """Validate uploaded leaf image and store under UPLOAD_FOLDER/leaf_images/."""
    return _validate_and_save_image(file_storage, "leaf_images")
