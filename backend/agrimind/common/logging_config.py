"""Structured JSON and text logging configuration with request correlation."""

from datetime import datetime, timezone
import json
import logging

from flask import g, has_request_context, request


class JsonLogFormatter(logging.Formatter):
    """Render application log records as single-line JSON for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if has_request_context():
            payload["request_id"] = getattr(g, "request_id", None)
            payload["method"] = request.method
            payload["path"] = request.path
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=True)


def configure_logging(app) -> None:
    """Attach structured logging handler cleanly without duplicating handlers across test apps."""
    log_format = (app.config.get("LOG_FORMAT") or "text").lower()
    level = logging.DEBUG if app.config.get("DEBUG") else logging.INFO

    handler = logging.StreamHandler()
    if log_format == "json":
        handler.setFormatter(JsonLogFormatter())
    else:
        handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s"))

    app.logger.handlers = [handler]
    app.logger.setLevel(level)
    app.logger.propagate = False
