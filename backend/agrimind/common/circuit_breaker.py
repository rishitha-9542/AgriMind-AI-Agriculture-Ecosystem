"""Thread-safe Circuit Breaker, Token Bucket governor, and Idempotency Response Store."""

from __future__ import annotations

import threading
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class CircuitOpenError(RuntimeError):
    """Raised when an operation is rejected because the circuit breaker is OPEN."""


class CircuitBreaker:
    """Protects downstream integrations with CLOSED -> OPEN -> HALF_OPEN state machine."""

    def __init__(self, name: str, failure_threshold: int = 5, recovery_timeout_s: float = 30.0) -> None:
        self.name = name
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout_s = max(0.1, float(recovery_timeout_s))
        self._state = "CLOSED"
        self._failure_count = 0
        self._opened_at = 0.0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "OPEN" and (time.monotonic() - self._opened_at) >= self.recovery_timeout_s:
                self._state = "HALF_OPEN"
            return self._state

    def call(self, fn: Callable[..., T], *args, **kwargs) -> T:
        current = self.state
        if current == "OPEN":
            raise CircuitOpenError(f"Circuit '{self.name}' is OPEN.")
        try:
            result = fn(*args, **kwargs)
        except Exception:
            self._on_failure()
            raise
        self._on_success()
        return result

    def _on_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            if self._state == "HALF_OPEN" or self._failure_count >= self.failure_threshold:
                self._state = "OPEN"
                self._opened_at = time.monotonic()

    def _on_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            self._state = "CLOSED"


class IdempotencyStore:
    """Bounded TTL store preventing duplicate execution of retried mutating API requests."""

    def __init__(self, ttl_seconds: float = 3600.0, max_entries: int = 2000) -> None:
        self.ttl_seconds = max(1.0, float(ttl_seconds))
        self.max_entries = max(10, int(max_entries))
        self._entries: dict[str, tuple[float, int, dict]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> tuple[int, dict] | None:
        now = time.monotonic()
        with self._lock:
            item = self._entries.get(key)
            if not item:
                return None
            expires_at, status_code, payload = item
            if now >= expires_at:
                del self._entries[key]
                return None
            return status_code, payload

    def put(self, key: str, status_code: int, payload: dict) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._entries) >= self.max_entries:
                expired = [k for k, (exp, _, _) in self._entries.items() if now >= exp]
                for k in expired:
                    del self._entries[k]
                if len(self._entries) >= self.max_entries:
                    oldest_key = min(self._entries, key=lambda k: self._entries[k][0])
                    del self._entries[oldest_key]
            self._entries[key] = (now + self.ttl_seconds, int(status_code), dict(payload))
