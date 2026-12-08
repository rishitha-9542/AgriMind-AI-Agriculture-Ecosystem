"""Phase 7D PR #92: Backup Manifest Checksum, Tamper Rejection & DR Verification Tests."""

import sqlite3
import pytest

from scripts.backup_mysql import build_backup_command, write_backup_manifest
from scripts.verify_backup_integrity import verify_backup_archive


def test_backup_command_hides_password_from_argv():
    cmd, env = build_backup_command(
        "mysql+pymysql://agrimind:Sup3rSecret!@127.0.0.1:3306/agrimind_db",
        backup_path := __import__("pathlib").Path("/tmp/test_backup.sql"),
    )
    assert str(backup_path) in " ".join(cmd)
    assert all("Sup3rSecret!" not in arg for arg in cmd)
    assert env.get("MYSQL_PWD") == "Sup3rSecret!"


def test_sql_and_sqlite_backup_manifest_verification_and_tamper_detection(tmp_path):
    sql_file = tmp_path / "agrimind_20261208.sql"
    sql_file.write_text("-- mysqldump\nCREATE TABLE users (id INT PRIMARY KEY);\n", encoding="utf-8")
    manifest_path = write_backup_manifest(sql_file, "agrimind_db")
    assert manifest_path.is_file()

    rep = verify_backup_archive(sql_file)
    assert rep["manifest_verified"] is True
    assert rep["structure_verified"] is True

    # Tampering invalidates SHA-256 manifest
    sql_file.write_text("-- tampered\nCREATE TABLE evil (id INT);\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 checksum mismatch"):
        verify_backup_archive(sql_file)

    # SQLite PRAGMA integrity_check passes cleanly
    db_file = tmp_path / "recovery_test.sqlite"
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE farms (id INTEGER PRIMARY KEY, name TEXT);")
    conn.commit()
    conn.close()
    write_backup_manifest(db_file, "agrimind_sqlite")
    db_rep = verify_backup_archive(db_file)
    assert db_rep["manifest_verified"] is True
    assert db_rep["structure_verified"] is True
