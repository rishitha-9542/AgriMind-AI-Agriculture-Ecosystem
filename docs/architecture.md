# AgriMind Architecture Overview

## Stack
- **Frontend:** React.js (Vite + React Router)
- **Backend:** Python Flask (Application Factory + Blueprints + Marshmallow + SQLAlchemy + Flask-Migrate/Alembic)
- **Database:** MySQL 8.0 (`InnoDB`, `utf8mb4_unicode_ci`)
- **AI / ML (Local Only):** Scikit-learn, TensorFlow, OpenCV

## Design Principles
1. **Zero External APIs:** All data, inference, image storage, and reporting run locally.
2. **Strict Model Honesty:** AI endpoints never return fake or hardcoded predictions. Missing trained models return `503 MODEL_NOT_TRAINED`.
3. **Role-Based Access Control (RBAC):** Every protected route enforces role permissions (`super_admin`, `admin`, `farmer`, `buyer`, `expert`, `logistics`).
4. **Migrations First:** All schema changes are managed via Alembic (`flask db migrate` / `flask db upgrade`).
