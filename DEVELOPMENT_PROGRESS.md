# AgriMind Development Progress

## Phase 0 — Repository Hygiene & Project Scaffolding (Completed)
- Preserved existing `README.md` and `LICENSE`, extended `.gitignore` for Node/React, local uploads/exports, and ML datasets/weights.
- Created `backend/` (Flask app factory, SQLAlchemy, Flask-Migrate/Alembic, unified error handling, `/api/v1/health`, pytest + ruff).
- Created `frontend/` (React + Vite + Axios client + responsive shell).
- Created `ml/` local workspace layout and `docs/architecture.md`.

## Phase 1 — Authentication, RBAC & Core Platform (Completed)
### Backend (`backend/agrimind/`)
- **Database Models & Reversible Alembic Migration (`20261207_0001`):**
  - `roles`, `users`, `user_profiles`, `refresh_tokens`, `password_reset_tokens`, `audit_logs`, `farms`, `farm_plots`, `plot_histories`.
  - Foreign keys, unique constraints (`uq_roles_name`, `uq_users_email`, `uq_user_profiles_user_id`, `uq_refresh_tokens_jti`, `uq_password_reset_tokens_hash`, `uq_farms_farm_code`, `uq_farms_owner_name`, `uq_farm_plots_farm_code`), and indexes.
- **Authentication & Security:**
  - Registration (self-registration restricted to `farmer`, `agronomist`, `field_officer`), bcrypt password hashing (`rounds=12`), login, JWT access + refresh rotation, logout with token revocation, forgot/reset password with hashed single-use tokens, change password.
- **RBAC:**
  - Seeded roles: `admin`, `farmer`, `agronomist`, `field_officer` with editable `permissions_json`.
  - Dynamic `@permissions_required` / `@any_permission_required` enforcement across endpoints and `FarmService` so `AdminRolesPage` permission changes take immediate effect.
- **Profiles & Audit Logs:**
  - Profile CRUD, magic-byte-validated local image upload & serving, notification preferences, personal activity history, and Admin audit log viewer (`farm.assign_officer` events included).
- **Farms & Plots:**
  - Farm CRUD, farm ownership & Admin Field Officer assignment (`GET /api/v1/farms/field-officers`, `FarmDetailPage` & `FarmsPage` assignment controls, `"Assigned to me"` filter), farm capacity validation, Plot CRUD, and automatic `PlotHistory` tracking on crop/status updates.
  - Role-specific `/api/v1/dashboard/summary` aggregation.
- **CLI Admin Seeder:** `backend/scripts/create_admin.py`.

### Frontend (`frontend/src/`)
- JWT refresh interceptor (`src/api/client.js`) and `AuthContext` (`src/context/AuthContext.jsx`).
- Permission-aware routing (`ProtectedRoute.jsx`) and responsive collapsible sidebar/topbar layout (`AppLayout.jsx`).
- Pages: Login, Register, Forgot/Reset Password, Role-specific Dashboard, Farms Directory (with Field Officer `"Assigned to me"` filter & Admin assignment), Farm Detail (with inline Field Officer assignment/reassignment/removal + Plot Creation), Plots Directory, Plot Detail + History Timeline, Profile + Avatar + Activity History, Admin Users, Admin Roles & Permissions, and Admin Audit Logs.
- **Automated Tests (Vitest + React Testing Library):** `src/test/AppAndAuth.test.jsx` and `src/test/FarmsPlotsDashboard.test.jsx` (`npm run test`).

### Pending Environment Step for Live MySQL Execution
- Create `agrimind_db` and `agrimind_test_db` using `backend/scripts/init_mysql.sql`, copy `backend/.env.example` to `backend/.env` with your MySQL credentials, and run `flask --app app.py db upgrade` + `python scripts/create_admin.py`.

## Phase 2 — Local AI/ML Ecosystem (In Progress)
### Module 2.1 — AI Database Schema, Reversible Migrations & Model Registry (Completed)
- **Models & Alembic Migration (`20261207_0002`):** Added `ml_models`, `crop_recommendations`, and `disease_detections` tables with foreign keys, indexes, and reversible downgrade preserving all Phase 1 tables.
- **RBAC AI Permissions:** Added `ai:predict`, `ai:history_read`, and `ai:models_manage` to role definitions.
- **Model Registry Service & Endpoints:** Implemented `/api/v1/ai/models/status`, `/api/v1/ai/models`, `/api/v1/ai/models/sync`, and `/api/v1/ai/models/<id>/activate` with strict on-disk artifact verification (`status: "not_trained"` when artifacts are absent).
- **Tests:** Verified with `16 passed` pytest cases (`test_phase2_module1_registry_and_migrations.py`), `ruff` clean, and MySQL DDL generation.

### Upcoming Phase 2 Modules
- **Module 2.2:** Local ML training, evaluation & strict inference (`ml/` — Scikit-learn, TensorFlow, OpenCV).
- **Module 2.3:** AI Crop Recommendation & Disease Detection prediction/history APIs.
- **Module 2.4:** React AI Crop Advisor, Disease Scanner & Model Registry UI + Vitest tests.
