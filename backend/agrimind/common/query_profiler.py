"""Keyset cursor pagination, slow-query ring buffer, and N+1 query profiler helpers."""

from __future__ import annotations

import base64
from collections import deque
import hashlib
import hmac
import json
import threading
import time
from typing import Any


def encode_keyset_cursor(payload: dict[str, Any], secret_key: str) -> str:
    """Create a tamper-evident HMAC-signed opaque cursor for keyset pagination."""
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(secret_key.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()[:24]
    return f"{b64}.{sig}"


def decode_keyset_cursor(token: str, secret_key: str) -> dict[str, Any]:
    """Verify and decode a signed keyset pagination cursor."""
    if not token or "." not in token:
        raise ValueError("Malformed pagination cursor.")
    b64, sig = token.rsplit(".", 1)
    expected = hmac.new(secret_key.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid pagination cursor signature.")
    padded = b64 + ("=" * ((4 - len(b64) % 4) % 4))
    data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Cursor payload must be a JSON object.")
    return data


class QueryProfilerBuffer:
    """Thread-safe ring buffer tracking slow SQL queries and N+1 repetition hotspots."""

    def __init__(self, slow_threshold_ms: float = 120.0, capacity: int = 500) -> None:
        self._slow_threshold_ms = max(1.0, float(slow_threshold_ms))
        self._events: deque[dict] = deque(maxlen=max(10, int(capacity)))
        self._lock = threading.Lock()

    def record(self, statement: str, duration_ms: float, endpoint: str = "") -> None:
        normalized = " ".join(statement.strip().split())[:240]
        entry = {
            "statement": normalized,
            "duration_ms": round(float(duration_ms), 2),
            "endpoint": endpoint,
            "is_slow": float(duration_ms) >= self._slow_threshold_ms,
            "recorded_at": round(time.time(), 3),
        }
        with self._lock:
            self._events.append(entry)

    def summarize(self) -> dict:
        with self._lock:
            items = list(self._events)
        if not items:
            return {"total_recorded": 0, "slow_count": 0, "avg_ms": 0.0, "max_ms": 0.0, "n_plus_one_suspects": []}

        durations = [x["duration_ms"] for x in items]
        slow = [x for x in items if x["is_slow"]]
        freq: dict[tuple[str, str], int] = {}
        for x in items:
            key = (x["endpoint"], x["statement"])
            freq[key] = freq.get(key, 0) + 1
        suspects = [
            {"endpoint": ep, "statement": stmt, "repeat_count": cnt}
            for (ep, stmt), cnt in sorted(freq.items(), key=lambda kv: -kv[1])
            if cnt >= 5
        ][:10]
        return {
            "total_recorded": len(items),
            "slow_count": len(slow),
            "avg_ms": round(sum(durations) / len(durations), 2),
            "max_ms": max(durations),
            "n_plus_one_suspects": suspects,
        }
