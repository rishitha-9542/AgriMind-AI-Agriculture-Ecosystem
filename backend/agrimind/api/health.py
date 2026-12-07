"""Health check and system readiness endpoints."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from agrimind.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health_check():
    """Return service and database connectivity status."""
    db_status = "ok"
    db_error = None
    try:
        db.session.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = "unavailable"
        db_error = str(exc) if current_app.config.get("DEBUG") else "Database check failed"

    http_status = 200 if db_status == "ok" else 503
    payload = {
        "status": "ok" if db_status == "ok" else "degraded",
        "service": "AgriMind API",
        "version": "0.1.0",
        "database": db_status,
    }
    if db_error:
        payload["database_error"] = db_error
    return jsonify(payload), http_status
