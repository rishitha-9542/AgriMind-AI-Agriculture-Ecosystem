"""Health check, liveness, and readiness endpoints."""

from datetime import datetime, timezone
import time

from flask import Blueprint, current_app, jsonify
from sqlalchemy import inspect, text

from agrimind.extensions import db

health_bp = Blueprint("health", __name__)
_BOOT_TIME = time.monotonic()


@health_bp.get("/health")
def health_check():
    """Return service and database connectivity status."""
    db_status = "ok"
    db_error = None
    dialect = None
    try:
        db.session.execute(text("SELECT 1"))
        dialect = db.engine.dialect.name
    except Exception as exc:
        db_status = "unavailable"
        db_error = str(exc) if current_app.config.get("DEBUG") else "Database check failed"

    http_status = 200 if db_status == "ok" else 503
    payload = {
        "status": "ok" if db_status == "ok" else "degraded",
        "service": "AgriMind API",
        "version": "0.1.0",
        "database": db_status,
        "dialect": dialect,
        "uptime_seconds": round(time.monotonic() - _BOOT_TIME, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if db_error:
        payload["database_error"] = db_error
    return jsonify(payload), http_status


@health_bp.get("/health/live")
def liveness_probe():
    """Lightweight liveness check confirming WSGI worker responsiveness."""
    return jsonify({"status": "ok", "service": "AgriMind API", "probe": "live"}), 200


@health_bp.get("/health/ready")
def readiness_probe():
    """Readiness probe verifying database connectivity and core schema presence."""
    try:
        db.session.execute(text("SELECT 1"))
        tables = set(inspect(db.engine).get_table_names())
        schema_ready = {"users", "roles", "farms"}.issubset(tables)
        if not schema_ready:
            return (
                jsonify(
                    {
                        "status": "degraded",
                        "probe": "ready",
                        "database": "ok",
                        "schema_ready": False,
                    }
                ),
                503,
            )
        return (
            jsonify(
                {
                    "status": "ok",
                    "probe": "ready",
                    "database": "ok",
                    "schema_ready": True,
                    "table_count": len(tables),
                }
            ),
            200,
        )
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "degraded",
                    "probe": "ready",
                    "database": "unavailable",
                    "error": str(exc) if current_app.config.get("DEBUG") else "Readiness check failed",
                }
            ),
            503,
        )
