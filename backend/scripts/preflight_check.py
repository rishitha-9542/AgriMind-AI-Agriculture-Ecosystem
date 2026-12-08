"""Production deployment & environment preflight verification script (secret-safe)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent

REQUIRED_DEPLOY_FILES = (
    "docker-compose.yml",
    "backend/Dockerfile",
    "backend/wsgi.py",
    "backend/requirements.txt",
    "frontend/Dockerfile",
    "frontend/nginx.conf",
    "frontend/package.json",
)


def _is_truthy_secret(val: str | None) -> bool:
    clean = str(val or "").strip()
    return bool(clean and clean.lower() not in {"false", "true", "changeme", "default", "secret"} and len(clean) >= 16)


def run_preflight() -> dict:
    load_dotenv(BACKEND_DIR / ".env")
    missing_files = [rel for rel in REQUIRED_DEPLOY_FILES if not (REPO_ROOT / rel).is_file()]
    ml_models_dir = REPO_ROOT / "ml" / "models"
    migrations_dir = BACKEND_DIR / "migrations" / "versions"
    migration_files = sorted(p.name for p in migrations_dir.glob("*.py")) if migrations_dir.is_dir() else []

    db_url = os.getenv("DATABASE_URL", "").strip()
    mysql_configured = bool(db_url and db_url.lower() not in {"false", "none"} and "mysql" in db_url.lower())

    return {
        "repo_root": str(REPO_ROOT),
        "missing_deploy_files": missing_files,
        "deploy_manifests_complete": len(missing_files) == 0,
        "ml_models_dir_exists": ml_models_dir.is_dir(),
        "migration_count": len(migration_files),
        "latest_migration_file": migration_files[-1] if migration_files else None,
        "env_file_exists": (BACKEND_DIR / ".env").is_file(),
        "mysql_url_configured": mysql_configured,
        "secret_key_configured": _is_truthy_secret(os.getenv("SECRET_KEY")),
        "jwt_secret_configured": _is_truthy_secret(os.getenv("JWT_SECRET_KEY")),
    }


def main() -> int:
    report = run_preflight()
    print(json.dumps(report, indent=2))
    return 0 if report["deploy_manifests_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
