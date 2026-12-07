"""Environment-specific configuration classes for AgriMind."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    """Shared configuration defaults."""

    SECRET_KEY = os.getenv("SECRET_KEY", "agrimind-dev-secret-key-please-change-in-env-32bytes")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "agrimind-dev-jwt-secret-key-please-change-in-env-32b")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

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
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:",
    )


class ProductionConfig(BaseConfig):
    """Production configuration requiring explicit environment secrets."""

    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
