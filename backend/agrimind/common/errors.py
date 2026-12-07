"""Unified JSON error handling for the AgriMind API."""

from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    """Domain-level API error with machine-readable code and HTTP status."""

    def __init__(self, message: str, status_code: int = 400, code: str = "BAD_REQUEST", details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


def register_error_handlers(app):
    """Attach standardized JSON error handlers to the Flask app."""

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        payload = {"status": "error", "code": err.code, "message": err.message}
        if err.details is not None:
            payload["details"] = err.details
        return jsonify(payload), err.status_code

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed.",
                    "details": err.messages,
                }
            ),
            422,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": err.name.upper().replace(" ", "_"),
                    "message": err.description,
                }
            ),
            err.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled server exception: %s", err)
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected internal error occurred.",
                }
            ),
            500,
        )
