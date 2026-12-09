"""Unit tests for query profiler, circuit breaker, PII crypto vault, and audit Merkle chain."""

import pytest

from agrimind.common.audit_integrity import build_hash_chain, compute_merkle_root, verify_hash_chain
from agrimind.common.circuit_breaker import CircuitBreaker, CircuitOpenError, IdempotencyStore
from agrimind.common.crypto_vault import (
    blind_index_token,
    decrypt_pii_field,
    encrypt_pii_field,
    mask_sensitive_identifier,
)
from agrimind.common.query_profiler import QueryProfilerBuffer, decode_keyset_cursor, encode_keyset_cursor


def test_keyset_cursor_roundtrip_and_tamper_rejection():
    secret = "super-secret-cursor-signing-key"
    token = encode_keyset_cursor({"last_id": 420, "sort": "desc"}, secret)
    assert decode_keyset_cursor(token, secret) == {"last_id": 420, "sort": "desc"}
    with pytest.raises(ValueError):
        decode_keyset_cursor(token[:-2] + "xx", secret)


def test_query_profiler_detects_slow_and_n_plus_one():
    buf = QueryProfilerBuffer(slow_threshold_ms=50.0)
    for _ in range(6):
        buf.record("SELECT * FROM farm_plots WHERE farm_id = ?", 12.0, endpoint="/api/v1/farms")
    buf.record("SELECT * FROM audit_logs ORDER BY id DESC", 140.0, endpoint="/api/v1/admin/audit-logs")
    summary = buf.summarize()
    assert summary["slow_count"] == 1
    assert len(summary["n_plus_one_suspects"]) == 1


def test_circuit_breaker_and_idempotency_store():
    cb = CircuitBreaker("mandi-feed", failure_threshold=2, recovery_timeout_s=0.1)

    def boom():
        raise RuntimeError("timeout")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            cb.call(boom)
    assert cb.state == "OPEN"
    with pytest.raises(CircuitOpenError):
        cb.call(lambda: "ok")

    store = IdempotencyStore(ttl_seconds=60.0)
    store.put("req-1", 201, {"id": 99})
    assert store.get("req-1") == (201, {"id": 99})


def test_crypto_vault_roundtrip_mac_and_masking():
    master = "agrimind-master-vault-key-32bytes"
    token = encrypt_pii_field("ABCDE1234F", master)
    assert decrypt_pii_field(token, master) == "ABCDE1234F"
    with pytest.raises(ValueError):
        decrypt_pii_field(token[:-4] + "AAAA", master)
    assert blind_index_token(" abcde1234f ", master) == blind_index_token("ABCDE1234F", master)
    assert mask_sensitive_identifier("123456789012") == "********9012"


def test_audit_hash_chain_and_merkle_root():
    chain = build_hash_chain([{"id": 1, "action": "login"}, {"id": 2, "action": "mint"}])
    assert verify_hash_chain(chain)["valid"] is True
    root = compute_merkle_root([c["entry_hash"] for c in chain])
    assert len(root) == 64

    chain[1]["record"]["action"] = "tampered"
    res = verify_hash_chain(chain)
    assert res["valid"] is False
    assert res["broken_index"] == 1
