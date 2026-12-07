"""Flask application factory for AgriMind."""

from pathlib import Path
from flask import Flask, jsonify

from agrimind import models  # noqa: F401
from agrimind.api.admin import admin_bp
from agrimind.api.ai import ai_bp
from agrimind.api.analytics import analytics_bp
from agrimind.api.auth import auth_bp
from agrimind.api.community import community_bp
from agrimind.api.consultations import consultations_bp
from agrimind.api.dashboard import dashboard_bp
from agrimind.api.equipment import equipment_bp
from agrimind.api.farms import farms_bp
from agrimind.api.finance import finance_bp
from agrimind.api.health import health_bp
from agrimind.api.inventory import inventory_bp
from agrimind.api.irrigation import irrigation_bp
from agrimind.api.logistics import logistics_bp
from agrimind.api.marketplace import marketplace_bp
from agrimind.api.plots import plots_bp
from agrimind.api.profile import profile_bp
from agrimind.api.schemes import schemes_bp
from agrimind.api.soil import soil_bp
from agrimind.common.errors import register_error_handlers
from agrimind.config import CONFIG_MAP
from agrimind.extensions import cors, db, jwt, migrate


def _register_jwt_handlers() -> None:
    """Standardize JWT error payloads to match ApiError format."""

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return jsonify({"status": "error", "code": "UNAUTHORIZED", "message": reason}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"status": "error", "code": "INVALID_TOKEN", "message": reason}), 401

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"status": "error", "code": "TOKEN_EXPIRED", "message": "Token has expired."}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"status": "error", "code": "TOKEN_REVOKED", "message": "Token has been revoked."}), 401


def create_app(config_name: str = "development") -> Flask:
    """Create and configure a Flask application instance."""
    app = Flask(__name__)
    config_cls = CONFIG_MAP.get(config_name, CONFIG_MAP["development"])
    app.config.from_object(config_cls)

    if config_name == "production" and not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL must be configured in production.")

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["EXPORT_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}}, supports_credentials=True)

    _register_jwt_handlers()
    register_error_handlers(app)

    app.register_blueprint(health_bp, url_prefix="/api/v1")
    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(profile_bp, url_prefix="/api/v1/profile")
    app.register_blueprint(farms_bp, url_prefix="/api/v1/farms")
    app.register_blueprint(plots_bp, url_prefix="/api/v1/plots")
    app.register_blueprint(dashboard_bp, url_prefix="/api/v1/dashboard")
    app.register_blueprint(admin_bp, url_prefix="/api/v1/admin")
    app.register_blueprint(ai_bp, url_prefix="/api/v1/ai")
    app.register_blueprint(soil_bp, url_prefix="/api/v1/soil")
    app.register_blueprint(irrigation_bp, url_prefix="/api/v1/irrigation")
    app.register_blueprint(inventory_bp, url_prefix="/api/v1/inventory")
    app.register_blueprint(equipment_bp, url_prefix="/api/v1/equipment")
    app.register_blueprint(marketplace_bp, url_prefix="/api/v1/marketplace")
    app.register_blueprint(finance_bp, url_prefix="/api/v1/finance")
    app.register_blueprint(schemes_bp, url_prefix="/api/v1/schemes")
    app.register_blueprint(consultations_bp, url_prefix="/api/v1/consultations")
    app.register_blueprint(community_bp, url_prefix="/api/v1/community")
    app.register_blueprint(logistics_bp, url_prefix="/api/v1/logistics")
    app.register_blueprint(analytics_bp, url_prefix="/api/v1/analytics")

    return app
