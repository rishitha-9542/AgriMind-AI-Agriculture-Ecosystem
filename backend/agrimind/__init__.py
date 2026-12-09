"""Flask application factory for AgriMind."""

from pathlib import Path
import uuid
from flask import Flask, g, jsonify, request

from agrimind import models  # noqa: F401
from agrimind.api.admin import admin_bp
from agrimind.api.ai import ai_bp
from agrimind.api.analytics import analytics_bp
from agrimind.api.auth import auth_bp
from agrimind.api.community import community_bp
from agrimind.api.consultations import consultations_bp
from agrimind.api.dashboard import dashboard_bp
from agrimind.api.enterprise_ops import enterprise_ops_bp
from agrimind.api.equipment import equipment_bp
from agrimind.api.farms import farms_bp
from agrimind.api.finance import finance_bp
from agrimind.api.health import health_bp
from agrimind.api.inventory import inventory_bp
from agrimind.api.iot import iot_bp
from agrimind.api.irrigation import irrigation_bp
from agrimind.api.weather import weather_bp
from agrimind.api.logistics import logistics_bp
from agrimind.api.marketplace import marketplace_bp
from agrimind.api.notifications import notifications_bp
from agrimind.api.operations import operations_bp
from agrimind.api.plots import plots_bp
from agrimind.api.precision import precision_bp
from agrimind.api.profile import profile_bp
from agrimind.api.quality_grading import quality_bp
from agrimind.api.schemes import schemes_bp
from agrimind.api.soil import soil_bp
from agrimind.api.sustainability import sustainability_bp
from agrimind.api.remote_sensing import remote_sensing_bp
from agrimind.api.livestock import livestock_bp
from agrimind.api.fpo_governance import fpo_bp
from agrimind.api.packhouse import packhouse_bp
from agrimind.api.agronomy_rx import agronomy_rx_bp
from agrimind.api.fintech import fintech_bp
from agrimind.api.export_compliance import export_compliance_bp
from agrimind.api.energy_aquifer import energy_bp
from agrimind.api.field_trials import trials_bp
from agrimind.api.workforce import workforce_bp
from agrimind.api.observability import observability_bp
from agrimind.api.engineering_calculators import calculators_bp
from agrimind.api.knowledge_hub import knowledge_bp
from agrimind.api.apiculture import apiculture_bp
from agrimind.api.watershed import watershed_bp
from agrimind.api.asset_accounting import accounting_bp
from agrimind.api.soil_microbiome import microbiome_bp
from agrimind.api.chc_fleet import chc_bp
from agrimind.api.polyhouse import polyhouse_bp
from agrimind.api.security_compliance import security_compliance_bp
from agrimind.api.schemes_advisory import schemes_advisory_bp
from agrimind.api.spray_stewardship import spray_stewardship_bp
from agrimind.common.errors import register_error_handlers
from agrimind.common.logging_config import configure_logging
from agrimind.common.rate_limiter import rate_limiter
from agrimind.config import CONFIG_MAP, validate_production_config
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

    if config_name == "production":
        validate_production_config(app.config)

    configure_logging(app)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["EXPORT_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}}, supports_credentials=True)
    rate_limiter.init_app(app)

    @app.before_request
    def _attach_request_id():
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        g.request_id = req_id

    @app.after_request
    def _apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'",
        )
        if request.path.startswith("/api/v1/auth/"):
            response.headers["Cache-Control"] = "no-store"
        if app.config.get("HTTPS_ENABLED"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        req_id = getattr(g, "request_id", None)
        if req_id:
            response.headers.setdefault("X-Request-ID", req_id)
        return response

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
    app.register_blueprint(iot_bp, url_prefix="/api/v1/iot")
    app.register_blueprint(weather_bp, url_prefix="/api/v1/weather")
    app.register_blueprint(precision_bp, url_prefix="/api/v1/precision")
    app.register_blueprint(notifications_bp, url_prefix="/api/v1/notifications")
    app.register_blueprint(enterprise_ops_bp, url_prefix="/api/v1/reports")
    app.register_blueprint(sustainability_bp, url_prefix="/api/v1/sustainability")
    app.register_blueprint(operations_bp, url_prefix="/api/v1/operations")
    app.register_blueprint(quality_bp, url_prefix="/api/v1/quality")

    app.register_blueprint(remote_sensing_bp, url_prefix="/api/v1/remote-sensing")
    app.register_blueprint(livestock_bp, url_prefix="/api/v1/livestock")
    app.register_blueprint(fpo_bp, url_prefix="/api/v1/fpo")
    app.register_blueprint(packhouse_bp, url_prefix="/api/v1/packhouse")
    app.register_blueprint(agronomy_rx_bp, url_prefix="/api/v1/agronomy-rx")
    app.register_blueprint(fintech_bp, url_prefix="/api/v1/fintech")
    app.register_blueprint(export_compliance_bp, url_prefix="/api/v1/export-compliance")
    app.register_blueprint(energy_bp, url_prefix="/api/v1/energy")
    app.register_blueprint(trials_bp, url_prefix="/api/v1/trials")
    app.register_blueprint(workforce_bp, url_prefix="/api/v1/workforce")
    app.register_blueprint(observability_bp, url_prefix="/api/v1/observability")
    app.register_blueprint(calculators_bp, url_prefix="/api/v1/calculators")
    app.register_blueprint(knowledge_bp, url_prefix="/api/v1/knowledge")
    app.register_blueprint(apiculture_bp, url_prefix="/api/v1/apiculture")
    app.register_blueprint(watershed_bp, url_prefix="/api/v1/watershed")
    app.register_blueprint(accounting_bp, url_prefix="/api/v1/accounting")
    app.register_blueprint(microbiome_bp, url_prefix="/api/v1/microbiome")
    app.register_blueprint(chc_bp, url_prefix="/api/v1/chc")
    app.register_blueprint(polyhouse_bp, url_prefix="/api/v1/polyhouse")
    app.register_blueprint(security_compliance_bp, url_prefix="/api/v1/security-compliance")
    app.register_blueprint(schemes_advisory_bp, url_prefix="/api/v1/schemes-advisory")
    app.register_blueprint(spray_stewardship_bp, url_prefix="/api/v1/spray-stewardship")
    return app
