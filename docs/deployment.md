# AgriMind Production Deployment Guide

## 1. Environment Configuration
1. Copy `backend/.env.example` to `backend/.env` and provide strong secrets (`SECRET_KEY` and `JWT_SECRET_KEY`, 32+ characters each).
2. Configure MySQL 8.0 credentials (`DATABASE_URL` and `TEST_DATABASE_URL`):
   ```ini
   DATABASE_URL=mysql+pymysql://<user>:<password>@127.0.0.1:3306/agrimind_db?charset=utf8mb4
   TEST_DATABASE_URL=mysql+pymysql://<user>:<password>@127.0.0.1:3306/agrimind_test_db?charset=utf8mb4
   ```
3. Keep `backend/.env` untracked (enforced by `.gitignore`).

## 2. Database Initialization, Backups & Migrations
```bash
# Create databases
mysql -u root -p < backend/scripts/init_mysql.sql

# Backup existing MySQL database BEFORE running migrations
python backend/scripts/backup_mysql.py

# Apply Alembic migrations (0001 - 20261208_0067)
cd backend
flask --app app.py db upgrade

# Verify backup archive SHA-256 integrity
python scripts/verify_backup_integrity.py storage/backups/<archive>.sql

# Seed roles and initial Admin user (prompted securely)
python scripts/create_admin.py

# Verify 116 core tables, foreign keys, indexes, and Alembic head
python scripts/verify_mysql_schema.py

# Run secret-safe deployment preflight check
python scripts/preflight_check.py
```

## 3. Running with Docker Compose (Local Production Stack)
Set `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, `SECRET_KEY`, and `JWT_SECRET_KEY` in a root `.env` file, then launch:
```bash
docker compose up -d --build
```
- **Frontend (NGINX):** `http://localhost:8080/` (serves React `dist/` bundle + proxies `/api/` to `backend:5000`)
- **Backend WSGI (Waitress):** `http://127.0.0.1:5000/api/v1/health/ready`

## 4. Health & Monitoring Endpoints
- `GET /api/v1/health`: Service status, DB connectivity, dialect, uptime, UTC timestamp.
- `GET /api/v1/health/live`: Fast liveness probe (`200 OK`).
- `GET /api/v1/health/ready`: Verifies database reachability, core schema tables, active `alembic_revision`, ML directory presence, and blueprint registration count.
- Production sets `LOG_FORMAT=json` emitting structured JSON logs with `request_id` correlation and enforces HSTS (`HTTPS_ENABLED=true`), CSP, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`, and `no-store` auth headers.
