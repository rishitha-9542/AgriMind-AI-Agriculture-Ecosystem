"""Tamper-evident hash-chain and Merkle tree verification for compliance audit trails."""

from __future__ import annotations

import hashlib
import json
from typing import Sequence


def canonical_record_hash(record: dict, prev_hash: str = "GENESIS") -> str:
    """Compute deterministic SHA-256 chain hash linking record payload and previous hash."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(f"{prev_hash}|{canonical}".encode("utf-8")).hexdigest()


def build_hash_chain(records: Sequence[dict]) -> list[dict]:
    """Attach sequential prev_hash and entry_hash values to an ordered audit sequence."""
    prev = "GENESIS"
    chained = []
    for item in records:
        entry_hash = canonical_record_hash(item, prev)
        chained.append({"record": item, "prev_hash": prev, "entry_hash": entry_hash})
        prev = entry_hash
    return chained


def verify_hash_chain(chained_records: Sequence[dict]) -> dict:
    """Verify sequential integrity of an audit hash chain, identifying first tampered index."""
    expected_prev = "GENESIS"
    for idx, node in enumerate(chained_records):
        if node.get("prev_hash") != expected_prev:
            return {"valid": False, "broken_index": idx, "reason": "prev_hash_mismatch"}
        recomputed = canonical_record_hash(node.get("record", {}), expected_prev)
        if node.get("entry_hash") != recomputed:
            return {"valid": False, "broken_index": idx, "reason": "entry_hash_mismatch"}
        expected_prev = recomputed
    return {"valid": True, "checked_count": len(chained_records), "head_hash": expected_prev}


def compute_merkle_root(leaf_hashes: Sequence[str]) -> str:
    """Compute SHA-256 Merkle root over an ordered list of hex leaf hashes."""
    if not leaf_hashes:
        return hashlib.sha256(b"EMPTY_MERKLE_TREE").hexdigest()
    level = list(leaf_hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        next_level = []
        for i in range(0, len(level), 2):
            combined = (level[i] + level[i + 1]).encode("utf-8")
            next_level.append(hashlib.sha256(combined).hexdigest())
        level = next_level
    return level[0]
