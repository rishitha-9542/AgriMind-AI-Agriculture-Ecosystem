"""Lightweight thread-safe sliding-window rate limiter for AgriMind API endpoints."""

from collections import defaultdict, deque
import math
import threading
import time

from flask import Flask, g, jsonify, request

AUTH_SENSITIVE_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
}


class SlidingWindowRateLimiter:
    """In-memory per-IP sliding-window HTTP rate limiter (60-second window)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def init_app(self, app: Flask) -> None:
        @app.before_request
        def _enforce_rate_limit():
            if not app.config.get("RATELIMIT_ENABLED", False):
                return None

            path = request.path or ""
            if not path.startswith("/api/") or path.startswith("/api/v1/health"):
                return None

            is_auth = path in AUTH_SENSITIVE_PATHS
            bucket = "auth" if is_auth else "api"
            limit = int(
                app.config.get("RATELIMIT_AUTH_PER_MINUTE", 20)
                if is_auth
                else app.config.get("RATELIMIT_DEFAULT_PER_MINUTE", 180)
            )
            if limit <= 0:
                return None

            forwarded_for = request.headers.get("X-Forwarded-For", "")
            client_ip = (forwarded_for.split(",")[0].strip() if forwarded_for else None) or request.remote_addr or "unknown"
            key = (bucket, client_ip)
            now = time.monotonic()
            window_start = now - 60.0

            with self._lock:
                dq = self._hits[key]
                while dq and dq[0] <= window_start:
                    dq.popleft()

                if len(dq) >= limit:
                    retry_after = max(1, math.ceil(60.0 - (now - dq[0])))
                    resp = jsonify(
                        {
                            "status": "error",
                            "code": "TOO_MANY_REQUESTS",
                            "message": "Rate limit exceeded. Please retry after a short wait.",
                        }
                    )
                    resp.status_code = 429
                    resp.headers["Retry-After"] = str(retry_after)
                    resp.headers["X-RateLimit-Limit"] = str(limit)
                    resp.headers["X-RateLimit-Remaining"] = "0"
                    resp.headers["X-RateLimit-Reset"] = str(retry_after)
                    return resp

                dq.append(now)
                remaining = max(0, limit - len(dq))
                reset_in = max(1, math.ceil(60.0 - (now - dq[0]))) if dq else 60
                g.ratelimit_headers = {
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(reset_in),
                }
            return None

        @app.after_request
        def _attach_rate_limit_headers(response):
            headers = getattr(g, "ratelimit_headers", None)
            if headers:
                for name, value in headers.items():
                    response.headers.setdefault(name, value)
            return response


rate_limiter = SlidingWindowRateLimiter()
