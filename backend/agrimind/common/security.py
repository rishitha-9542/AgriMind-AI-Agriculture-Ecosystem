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
    """Validate non-empty size limit and magic bytes, storing under UPLOAD_FOLDER/<subdir>/."""
    if not file_storage or not file_storage.filename:
        raise ApiError("No image file provided.", status_code=400, code="IMAGE_REQUIRED")

    max_mb = int(current_app.config.get("MAX_IMAGE_UPLOAD_MB", 5))
    max_bytes = max_mb * 1024 * 1024
    raw_bytes = file_storage.stream.read(max_bytes + 1)
    file_storage.stream.seek(0)

    if not raw_bytes:
        raise ApiError("Uploaded image file is empty.", status_code=400, code="EMPTY_IMAGE")
    if len(raw_bytes) > max_bytes:
        raise ApiError(
            f"Image file exceeds maximum allowed size of {max_mb} MB.",
            status_code=400,
            code="IMAGE_TOO_LARGE",
        )

    header = raw_bytes[:16]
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
    dest_path.write_bytes(raw_bytes)
    return filename, dest_path


def save_profile_image(file_storage: FileStorage) -> str:
    """Validate uploaded profile image and store under UPLOAD_FOLDER/profiles/."""
    filename, _ = _validate_and_save_image(file_storage, "profiles")
    return filename


def save_leaf_image(file_storage: FileStorage) -> tuple[str, Path]:
    """Validate uploaded leaf image and store under UPLOAD_FOLDER/leaf_images/."""
    return _validate_and_save_image(file_storage, "leaf_images")


LAB_REPORT_MAX_BYTES = 10 * 1024 * 1024


def save_lab_report_file(file_storage: FileStorage) -> tuple[str, str, str, int]:
    """Validate and persist a soil lab report attachment (PDF, PNG, JPG, or CSV)."""
    if not file_storage or not file_storage.filename:
        raise ApiError("No lab report file provided.", status_code=400, code="FILE_REQUIRED")

    raw_bytes = file_storage.stream.read(LAB_REPORT_MAX_BYTES + 1)
    file_storage.stream.seek(0)
    if not raw_bytes:
        raise ApiError("Uploaded lab report file is empty.", status_code=400, code="EMPTY_FILE")
    if len(raw_bytes) > LAB_REPORT_MAX_BYTES:
        raise ApiError("Lab report file exceeds 10 MB limit.", status_code=400, code="FILE_TOO_LARGE")

    original_name = Path(file_storage.filename).name[:255]
    lower_name = original_name.lower()

    ext = None
    mime_type = None
    if raw_bytes.startswith(b"%PDF-"):
        ext = "pdf"
        mime_type = "application/pdf"
    elif raw_bytes.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
        mime_type = "image/jpeg"
    elif raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
        mime_type = "image/png"
    elif lower_name.endswith(".csv") and b"\x00" not in raw_bytes:
        try:
            raw_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ApiError("CSV lab report must be valid UTF-8 text.", status_code=400, code="INVALID_REPORT_FORMAT") from exc
        ext = "csv"
        mime_type = "text/csv"

    if not ext:
        raise ApiError(
            "Unsupported lab report format. Allowed formats: PDF, PNG, JPG, CSV.",
            status_code=400,
            code="INVALID_REPORT_FORMAT",
        )

    target_dir = Path(current_app.config["UPLOAD_FOLDER"]) / "lab_reports"
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}.{ext}"
    (target_dir / stored_filename).write_bytes(raw_bytes)
    return stored_filename, original_name, mime_type, len(raw_bytes)


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula-injection prefixes (=, +, -, @, tab, CR) in CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def resolve_safe_upload_path(base_dir: str | Path, subdir: str, filename: str) -> Path:
    """Resolve an upload artifact path while strictly preventing directory traversal escapes."""
    clean_name = str(filename or "")
    if not clean_name or "\x00" in clean_name or "/" in clean_name or "\\" in clean_name or clean_name in {".", ".."}:
        raise ApiError("Invalid file path reference.", status_code=400, code="INVALID_FILE_PATH")

    root = (Path(base_dir) / subdir).resolve()
    candidate = (root / clean_name).resolve()
    if not candidate.is_relative_to(root):
        raise ApiError("Directory traversal attempt blocked.", status_code=403, code="PATH_TRAVERSAL_BLOCKED")
    return candidate
