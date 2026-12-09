"""Programmatic OpenAPI 3.1.0 specification generator from Flask blueprints & routes."""

from __future__ import annotations

from typing import Any


def _flask_rule_to_openapi_path(rule_str: str) -> str:
    """Convert Flask <int:id> / <string:slug> route parameters to OpenAPI {id} syntax."""
    parts = []
    for seg in rule_str.split("/"):
        if seg.startswith("<") and seg.endswith(">"):
            inner = seg[1:-1]
            name = inner.split(":", 1)[-1]
            parts.append("{" + name + "}")
        else:
            parts.append(seg)
    return "/".join(parts)


def _extract_path_params(rule_str: str) -> list[dict[str, Any]]:
    params = []
    for seg in rule_str.split("/"):
        if seg.startswith("<") and seg.endswith(">"):
            inner = seg[1:-1]
            if ":" in inner:
                ptype, pname = inner.split(":", 1)
            else:
                ptype, pname = "string", inner
            oa_type = "integer" if ptype == "int" else ("number" if ptype == "float" else "string")
            params.append({
                "name": pname,
                "in": "path",
                "required": True,
                "schema": {"type": oa_type},
            })
    return params


def build_openapi_spec(app, title: str = "AgriMind Precision Agriculture API", version: str = "1.8.0") -> dict:
    """Inspect Flask app.url_map and emit an OpenAPI 3.1.0 JSON specification."""
    paths: dict[str, dict] = {}
    tags_seen: set[str] = set()

    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        if rule.endpoint == "static" or not rule.rule.startswith("/api/"):
            continue
        oa_path = _flask_rule_to_openapi_path(rule.rule)
        tag = rule.endpoint.split(".", 1)[0] if "." in rule.endpoint else "core"
        tags_seen.add(tag)
        path_params = _extract_path_params(rule.rule)
        view_fn = app.view_functions.get(rule.endpoint)
        summary = (view_fn.__doc__ or rule.endpoint.replace("_", " ")).strip().splitlines()[0]

        methods = sorted(m for m in rule.methods if m not in {"HEAD", "OPTIONS"})
        path_item = paths.setdefault(oa_path, {})
        for method in methods:
            op: dict[str, Any] = {
                "operationId": f"{method.lower()}_{rule.endpoint.replace('.', '_')}",
                "tags": [tag],
                "summary": summary,
                "responses": {
                    "200": {"description": "Successful JSON envelope response"},
                    "401": {"description": "Authentication required"},
                    "403": {"description": "Missing RBAC permission or tenant scope"},
                },
            }
            if path_params:
                op["parameters"] = path_params
            if not rule.rule.startswith("/api/v1/health"):
                op["security"] = [{"BearerAuth": []}]
            if method in {"POST", "PUT", "PATCH"}:
                op["requestBody"] = {
                    "required": True,
                    "content": {"application/json": {"schema": {"type": "object"}}},
                }
            path_item[method.lower()] = op

    return {
        "openapi": "3.1.0",
        "info": {
            "title": title,
            "version": version,
            "description": "Local-first multi-tenant smart agriculture, IoT, ML, and agri-fintech platform.",
        },
        "servers": [{"url": "/"}],
        "tags": [{"name": t} for t in sorted(tags_seen)],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                }
            }
        },
        "paths": paths,
    }
