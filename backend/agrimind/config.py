"""Environment-specific configuration classes for AgriMind."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEV_DEFAULT_SECRET = "agrimind-dev-secret-key-please-change-in-env-32bytes"
DEV_DEFAULT_JWT_SECRET = "agrimind-dev-jwt-secret-key-please-change-in-env-32b"


class BaseConfig:
    """Shared configuration defaults."""

    SECRET_KEY = os.getenv("SECRET_KEY", DEV_DEFAULT_SECRET)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", DEV_DEFAULT_JWT_SECRET)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    RATELIMIT_ENABLED = os.getenv("RATELIMIT_ENABLED", "true").lower() in ("1", "true", "yes")
    RATELIMIT_AUTH_PER_MINUTE = int(os.getenv("RATELIMIT_AUTH_PER_MINUTE", "20"))
    RATELIMIT_DEFAULT_PER_MINUTE = int(os.getenv("RATELIMIT_DEFAULT_PER_MINUTE", "180"))
    HTTPS_ENABLED = os.getenv("HTTPS_ENABLED", "false").lower() in ("1", "true", "yes")
    LOG_FORMAT = os.getenv("LOG_FORMAT", "text")
    MAX_IMAGE_UPLOAD_MB = int(os.getenv("MAX_IMAGE_UPLOAD_MB", "5"))

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    ]

    UPLOAD_FOLDER = str((BASE_DIR / os.getenv("UPLOAD_FOLDER", "storage/uploads")).resolve())
    EXPORT_FOLDER = str((BASE_DIR / os.getenv("EXPORT_FOLDER", "storage/exports")).resolve())
    ML_MODELS_DIR = str((BASE_DIR / os.getenv("ML_MODELS_DIR", "../ml/models")).resolve())
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:@127.0.0.1:3306/agrimind_db?charset=utf8mb4",
    )


class TestingConfig(BaseConfig):
    """Automated test suite configuration."""

    TESTING = True
    DEBUG = False
    RATELIMIT_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:",
    )


class ProductionConfig(BaseConfig):
    """Production configuration requiring explicit environment secrets."""

    DEBUG = False
    RATELIMIT_ENABLED = True
    LOG_FORMAT = os.getenv("LOG_FORMAT", "json")
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")


def validate_production_config(app_config) -> None:
    """Fail fast on insecure defaults when running under ProductionConfig."""
    placeholder_values = {"", "false", "true", "changeme", "secret", "password", "default"}
    db_uri = str(app_config.get("SQLALCHEMY_DATABASE_URI") or "").strip()
    if not db_uri or db_uri.lower() in placeholder_values:
        raise RuntimeError("DATABASE_URL must be configured in production.")

    secret = str(app_config.get("SECRET_KEY") or "").strip()
    jwt_secret = str(app_config.get("JWT_SECRET_KEY") or "").strip()
    if secret.lower() in placeholder_values or secret == DEV_DEFAULT_SECRET or len(secret) < 32:
        raise RuntimeError("SECRET_KEY must be set to a strong 32+ character secret in production.")
    if jwt_secret.lower() in placeholder_values or jwt_secret == DEV_DEFAULT_JWT_SECRET or len(jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be set to a strong 32+ character secret in production.")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
