"""Safe MySQL backup utility using mysqldump without printing credentials."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]


def build_backup_command(database_url: str, output_path: Path) -> tuple[list[str], dict[str, str]]:
    """Build mysqldump argv and sanitized environment dict with MYSQL_PWD."""
    parsed = make_url(database_url)
    if not parsed.drivername.startswith("mysql"):
        raise ValueError("DATABASE_URL must target a MySQL database for mysqldump backups.")

    mysqldump_bin = shutil.which("mysqldump") or "mysqldump"
    cmd = [
        mysqldump_bin,
        f"--host={parsed.host or '127.0.0.1'}",
        f"--port={parsed.port or 3306}",
        f"--user={parsed.username or 'root'}",
        "--single-transaction",
        "--routines",
        "--triggers",
        "--hex-blob",
        f"--result-file={output_path}",
        parsed.database,
    ]
    env = os.environ.copy()
    if parsed.password:
        env["MYSQL_PWD"] = parsed.password
    return cmd, env


def main() -> int:
    load_dotenv(BACKEND_DIR / ".env")

    parser = argparse.ArgumentParser(description="Create a timestamped MySQL backup for AgriMind.")
    parser.add_argument(
        "--output-dir",
        default=str(BACKEND_DIR / "storage" / "backups"),
        help="Directory where SQL backup archives will be saved.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate config and print sanitized target only.")
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        print("ERROR: DATABASE_URL is not configured in backend/.env or environment.", file=sys.stderr)
        return 1

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    parsed = make_url(database_url)
    out_file = out_dir / f"{parsed.database}_backup_{ts}.sql"

    cmd, env = build_backup_command(database_url, out_file)
    if args.dry_run:
        print(f"DRY RUN: database={parsed.database} host={parsed.host} output={out_file}")
        return 0

    result = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        print(f"BACKUP FAILED ({result.returncode}): {result.stderr.strip()}", file=sys.stderr)
        return result.returncode

    size_kb = round(out_file.stat().st_size / 1024, 2)
    manifest_file = write_backup_manifest(out_file, parsed.database)
    print(f"Backup written to {out_file} ({size_kb} KB); manifest: {manifest_file}")
    return 0


def write_backup_manifest(backup_file: Path, database_name: str) -> Path:
    """Write a companion SHA-256 integrity manifest alongside a backup archive."""
    digest = hashlib.sha256(backup_file.read_bytes()).hexdigest()
    manifest_path = Path(f"{backup_file}.manifest.json")
    manifest = {
        "backup_filename": backup_file.name,
        "database": database_name,
        "size_bytes": backup_file.stat().st_size,
        "sha256": digest,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


if __name__ == "__main__":
    raise SystemExit(main())
