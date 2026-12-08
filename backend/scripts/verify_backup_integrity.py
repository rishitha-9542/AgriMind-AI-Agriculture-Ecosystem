"""Verify database backup archive SHA-256 manifest and structural integrity."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def verify_backup_archive(backup_path: Path) -> dict:
    """Validate non-empty archive, companion SHA-256 manifest, and structural syntax."""
    if not backup_path.is_file():
        raise FileNotFoundError(f"Backup archive not found: {backup_path}")

    raw_bytes = backup_path.read_bytes()
    if not raw_bytes:
        raise ValueError(f"Backup archive is empty: {backup_path}")

    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    manifest_path = Path(f"{backup_path}.manifest.json")
    manifest_verified = False
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected_sha = str(manifest.get("sha256") or "")
        if actual_sha256 != expected_sha:
            raise ValueError(
                f"SHA-256 checksum mismatch for {backup_path.name}: expected {expected_sha}, got {actual_sha256}"
            )
        manifest_verified = True

    suffix = backup_path.suffix.lower()
    structure_ok = False
    if suffix in {".sqlite", ".db"}:
        conn = sqlite3.connect(str(backup_path))
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
            structure_ok = bool(row and row[0] == "ok")
        finally:
            conn.close()
        if not structure_ok:
            raise ValueError(f"SQLite PRAGMA integrity_check failed for {backup_path.name}")
    else:
        text = raw_bytes.decode("utf-8", errors="replace")
        structure_ok = ("CREATE TABLE" in text.upper()) or ("INSERT INTO" in text.upper()) or ("-- MYSQLDUMP" in text.upper())
        if not structure_ok:
            raise ValueError(f"SQL backup {backup_path.name} lacks expected schema/data statements.")

    return {
        "backup_file": str(backup_path),
        "size_bytes": len(raw_bytes),
        "sha256": actual_sha256,
        "manifest_verified": manifest_verified,
        "structure_verified": structure_ok,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify AgriMind database backup integrity.")
    parser.add_argument("backup_file", help="Path to .sql or .sqlite backup archive.")
    args = parser.parse_args()
    try:
        report = verify_backup_archive(Path(args.backup_file))
        print(json.dumps(report, indent=2))
        return 0
    except Exception as exc:
        print(f"VERIFICATION FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
