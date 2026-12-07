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

## Phase 2 — Local AI/ML Ecosystem (Completed)
### Module 2.1 — AI Database Schema, Reversible Migrations & Model Registry (Completed)
- **Models & Alembic Migration (`20261207_0002`):** Added `ml_models`, `crop_recommendations`, and `disease_detections` tables with foreign keys, indexes, and reversible downgrade preserving all Phase 1 tables.
- **RBAC AI Permissions:** Added `ai:predict`, `ai:history_read`, and `ai:models_manage` to role definitions.
- **Model Registry Service & Endpoints:** Implemented `/api/v1/ai/models/status`, `/api/v1/ai/models`, `/api/v1/ai/models/sync`, and `/api/v1/ai/models/<id>/activate` with strict on-disk artifact verification (`status: "not_trained"` when artifacts are absent).

### Module 2.2 — Local ML Training, Evaluation & Strict Inference (Completed)
- **Local ML Stack:** Installed TensorFlow `2.18.1`, Scikit-learn `1.9.1`, OpenCV `5.1.0.95`, Pandas, NumPy, Pillow, and Joblib into `backend/.venv` (documented in `ml/requirements.txt`).
- **Training & Evaluation Scripts (`ml/training/`):**
  - `train_crop_model.py`: Cross-validates Scikit-learn `RandomForestClassifier` and `ExtraTreesClassifier` pipelines on local CSV datasets, exports `model.joblib`, `metrics.json`, and `manifest.json`.
  - `train_disease_model.py`: Trains a local `tf.keras` CNN from `<data_dir>/<class_name>/*` image folders (zero remote weight downloads), exports `model.keras`, `class_indices.json`, `metrics.json`, and `manifest.json`.
  - `evaluate_models.py`: Inspects and summarizes locally trained model manifests and metrics.
- **OpenCV & Strict Inference (`ml/inference/`):**
  - `image_preprocessor.py`: OpenCV image decoding, resolution/Laplacian blur/brightness validation, and HSV leaf lesion segmentation (`affected_area_pct` & `severity_level`).
  - `agronomy_analyzer.py`: Deterministic NPK, pH, temperature, humidity, and rainfall suitability diagnostics.
  - `crop_predictor.py` & `disease_predictor.py`: Strict local model loaders raising `ModelNotTrainedError` when artifacts are absent, paired with local `treatment_knowledge_base.json`.

### Module 2.3 — AI Prediction & History APIs (Completed)
- **Validation & Security (`backend/agrimind/schemas/ai_schemas.py`, `common/security.py`):** Added `CropRecommendSchema` agronomic range validation and shared magic-byte leaf image storage (`UPLOAD_FOLDER/leaf_images/`).
- **Prediction Service & Endpoints (`services/ai_prediction_service.py`, `api/ai.py`):**
  - `POST /api/v1/ai/crop-recommend` & `GET /api/v1/ai/crop-recommendations`
  - `POST /api/v1/ai/disease-detect`, `GET /api/v1/ai/disease-detections`, & `GET /api/v1/ai/disease-detections/image/<filename>`
  - Enforces `ai:predict` / `ai:history_read` permissions, farm/plot access ownership, audit logging, and strict `503 MODEL_NOT_TRAINED` when local trained artifacts are absent.

### Module 2.4 — React AI UI & Tests (Completed)
- **Pages (`frontend/src/pages/ai/`):**
  - `CropRecommendationPage.jsx`: Soil & climate inputs, farm/plot linking, top-K crop candidates, deterministic soil diagnostics, recommendation history, and explicit `MODEL_NOT_TRAINED` banner.
  - `DiseaseDetectionPage.jsx`: Leaf image upload & preview, OpenCV lesion coverage & severity badges, treatment/prevention tabs, detection history, and `MODEL_NOT_TRAINED` banner.
  - `AiModelsPage.jsx`: Admin model registry viewer, local `ml/models/` sync, and version activation.
- **Navigation & Routing (`AppLayout.jsx`, `App.jsx`):** Permission-gated `/ai/crop-advisor`, `/ai/disease-scanner`, and `/admin/ai-models` routes.
- **Tests:** `14 passed` Vitest cases (`Phase2AiPages.test.jsx` including file-upload disease scan + Phase 1 tests) and clean Vite production build.

### Module 2.5 — Dataset Acquisition, Training, Evaluation & Live Verification (Completed)
- **Datasets & Provenance (`ml/datasets/DATASET_SOURCES.md`, `ml/datasets/validate_and_preprocess.py`):**
  - Crop Recommendation: `2,200` clean rows across `22` balanced crops (`100` samples/class) validated and saved to `ml/datasets/processed/crop_recommendation_clean.csv`.
  - PlantVillage Subset (CC0 1.0 Public Domain): `16,228` validated RGB leaf images across `13` classes (`0` corrupted, `0` undersized).
- **Trained Local Models (`ml/models/`):**
  - `crop_recommendation/v1.0.0/model.joblib` (`RandomForestClassifier`): 5-fold CV F1 `0.9932`, holdout test accuracy `0.9955` (`440` samples), macro F1 `0.9955`.
  - `disease_detection/v1.0.0/model.keras` (`LocalLeafCNN`, 5 epochs early-stopped): validation accuracy `0.8268` (`3,245` samples), macro F1 `0.7982`.
- **Live Registry & Prediction Verification:** Registered both `v1.0.0` artifacts via `/api/v1/ai/models/sync` and verified live `/api/v1/ai/crop-recommend` and `/api/v1/ai/disease-detect` responses through both `test_phase2_trained_models_live.py` and the Vite proxy (`http://localhost:5173/api/v1`).

## Phase 3 — Soil Testing, Irrigation & Water Management, and Inventory (In Progress)
### Planned Phase 3 Pull Requests (10+ Feature PRs)
1. **PR #1 (`feature/phase3-soil-testing-api`):** Soil testing database (`soil_tests`), Alembic migration `20261207_0003`, RBAC permissions, repository/service/API CRUD, and metrics script.
2. **PR #2 (`feature/phase3-lab-reports`):** Laboratory report management (`soil_lab_reports`), file upload/parsing/verification workflow, and endpoints.
3. **PR #3 (`feature/phase3-soil-health-analysis`):** Soil health analysis engine, amendment recommendations, NPK/pH historical trend analytics, and React Soil Testing & Health UI.
4. **PR #4 (`feature/phase3-irrigation-scheduling`):** Irrigation scheduling models, Alembic migration, schedule CRUD, and next-run calculation APIs.
5. **PR #5 (`feature/phase3-water-consumption`):** Water consumption logs, efficiency tracking, and farm/plot water budgets.
6. **PR #6 (`feature/phase3-crop-water-engine`):** Deterministic crop water requirement engine (ET0 / crop coefficient Kc / soil moisture deficit) + React Irrigation & Water Management UI.
7. **PR #7 (`feature/phase3-seed-inventory`):** Seed inventory management, batch/germination/expiry tracking, and plot allocation transactions.
8. **PR #8 (`feature/phase3-fertilizer-inventory`):** Fertilizer & crop-input inventory management, nutrient composition, and low-stock/expiry alerts.
9. **PR #9 (`feature/phase3-suppliers-purchase-orders`):** Supplier directory and purchase order lifecycle with atomic stock-in receiving.
10. **PR #10 (`feature/phase3-inventory-analytics-ui`):** Inventory analytics, valuation/usage dashboards, and React Inventory & Supplier UI.

### GitHub Growth & Metrics Report (Measured via `backend/scripts/measure_repo_metrics.py`)
- **Repository:** `https://github.com/rishitha-9542/AgriMind-AI-Agriculture-Ecosystem` (`main`)
- **Main Branch Commits (before PR #1 merge):** `11` (Latest on `main`: `2305625`)
- **Total Merged PRs:** `0` → opening **PR #1**
- **Phase 3 PRs Created / Merged:** `1` created (`feature/phase3-soil-testing-api`)
- **Production LOC (excluding tests, docs, datasets, weights, venv, node_modules):**
  - Backend (`backend/agrimind/`): `3,664`
  - Database (`models/` + `migrations/`): `1,098`
  - Local ML (`ml/*.py`): `878`
  - Frontend (`frontend/src/` excl. `test/`): `4,912`
  - **Total Genuine Production LOC:** `9,971`
- **Test Status:** `27` backend tests (`25` existing + `2` new Soil Testing tests) & `14` frontend Vitest tests passing.
