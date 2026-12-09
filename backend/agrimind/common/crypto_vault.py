"""Field-level authenticated PII encryption, blind indexing, and sensitive ID masking."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets


def _derive_subkeys(master_secret: str) -> tuple[bytes, bytes]:
    raw = master_secret.encode("utf-8")
    enc_key = hashlib.sha256(b"agrimind-enc:" + raw).digest()
    mac_key = hashlib.sha256(b"agrimind-mac:" + raw).digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    while sum(len(b) for b in blocks) < length:
        blocks.append(hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest())
        counter += 1
    return b"".join(blocks)[:length]


def encrypt_pii_field(plaintext: str, master_secret: str) -> str:
    """Encrypt a sensitive PII string using SHA256-CTR + Encrypt-then-MAC HMAC-SHA256."""
    if not master_secret or len(master_secret) < 16:
        raise ValueError("master_secret must be at least 16 characters.")
    enc_key, mac_key = _derive_subkeys(master_secret)
    nonce = secrets.token_bytes(16)
    pt_bytes = plaintext.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(pt_bytes))
    ct = bytes(a ^ b for a, b in zip(pt_bytes, stream))
    tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()[:16]
    return "v1:" + base64.urlsafe_b64encode(nonce + ct + tag).decode("ascii")


def decrypt_pii_field(ciphertext_token: str, master_secret: str) -> str:
    """Verify MAC and decrypt a v1 encrypted PII token."""
    if not ciphertext_token.startswith("v1:"):
        raise ValueError("Unsupported ciphertext envelope version.")
    enc_key, mac_key = _derive_subkeys(master_secret)
    raw = base64.urlsafe_b64decode(ciphertext_token[3:].encode("ascii"))
    if len(raw) < 32:
        raise ValueError("Corrupted ciphertext envelope.")
    nonce, ct, tag = raw[:16], raw[16:-16], raw[-16:]
    expected_tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Ciphertext authentication failed.")
    stream = _keystream(enc_key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    return pt.decode("utf-8")


def blind_index_token(value: str, index_secret: str) -> str:
    """Compute a normalized deterministic HMAC-SHA256 blind index for exact-match lookup."""
    normalized = value.strip().upper().encode("utf-8")
    return hmac.new(index_secret.encode("utf-8"), normalized, hashlib.sha256).hexdigest()


def mask_sensitive_identifier(value: str, visible_tail: int = 4) -> str:
    """Mask sensitive bank/tax/identity strings leaving only trailing characters."""
    clean = str(value or "").strip()
    if len(clean) <= visible_tail:
        return "*" * len(clean)
    return ("*" * (len(clean) - visible_tail)) + clean[-visible_tail:]
