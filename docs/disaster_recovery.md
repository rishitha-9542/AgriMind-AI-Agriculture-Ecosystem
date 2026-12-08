# AgriMind Disaster Recovery (DR) & Backup Verification Runbook

## 1. Recovery Objectives
- **RPO (Recovery Point Objective):** 24 hours (daily automated `mysqldump --single-transaction` snapshots + pre-migration manual snapshots).
- **RTO (Recovery Time Objective):** < 30 minutes for schema/data restore and readiness probe verification (`GET /api/v1/health/ready`).

## 2. Pre-Migration Safe Backup Workflow
Always take a timestamped backup with SHA-256 integrity manifest before applying Alembic revisions:
```bash
python backend/scripts/backup_mysql.py
python backend/scripts/verify_backup_integrity.py backend/storage/backups/<archive>.sql
```

- `backup_mysql.py` passes credentials via the `MYSQL_PWD` environment variable (never exposed in process `argv` or logs) and emits a `.manifest.json` companion digest.

## 3. Restore & Post-Restore Verification Procedure
1. Create or target a clean recovery database:
   ```bash
   mysql -u root -p -e "CREATE DATABASE agrimind_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   ```
2. Verify archive integrity before loading:
   ```bash
   python backend/scripts/verify_backup_integrity.py backend/storage/backups/<archive>.sql
   ```
3. Restore dump cleanly:
   ```bash
   mysql -u root -p agrimind_restore < backend/storage/backups/<archive>.sql
   ```
4. Verify full Alembic head (`20261208_0067`), 116 core tables, foreign keys, and indexes:
   ```bash
   python backend/scripts/verify_mysql_schema.py
   ```
