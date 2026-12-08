# AgriMind — AI-Powered Agriculture Ecosystem

AgriMind is an enterprise-grade, multi-tenant smart agriculture platform unifying **Agronomy AI**, **IoT Telemetry & Smart Irrigation**, **Farm Finance & Insurance**, **Direct Produce Marketplace & FPO Supply Contracts**, **Regenerative Carbon Registry**, **Offline Mobile Field Sync**, and **Governance/Compliance Reporting**.

---

## Platform Architecture

| Layer | Technology Stack | Key Capabilities |
| :--- | :--- | :--- |
| **Backend API** | Python 3.11, Flask, Marshmallow, SQLAlchemy, Alembic, Waitress | 27 REST API Blueprints under `/api/v1/*`, JWT Auth + RBAC + Sliding-Window Rate Limiter, HMAC-SHA256 Signed Webhooks |
| **Database** | MySQL 8.0 (`pymysql`) / SQLite (automated testing) | **116 core tables**, Alembic migrations `0001` through `20261208_0067` |
| **ML & Agronomy** | scikit-learn, NumPy, SciPy | Explainable Crop Recommender, Calibrated Leaf Disease Classifier, P10/P50/P90 Yield Forecaster, PSI Drift & Soil Velocity Analytics, IPCC Tier-1 Carbon Estimator |
| **Frontend Web** | React 19, Vite 6, React Router, Lucide Icons, Vitest | Role-aware UI across Farms, AI Studio, Soil, Irrigation, IoT, Marketplace, FPO Pools, Finance/Insurance, Carbon Ledger & Admin Console |
| **Deployment** | Docker Compose, NGINX (`nginx.conf`), Waitress WSGI (`wsgi.py`) | Production health/readiness probes (`/api/v1/health/live`, `/api/v1/health/ready`), CSV formula sanitization, backup integrity verification |

---

## Core Modules & Phase 7 Highlights

- **AI & Agronomy (`PRs #56–#65`):** Feature-attribution crop explanations, disease probability calibration, model drift PSI monitoring + rollback, soil NPK/SOC velocity alerts, quantile crop yield prediction, closed-loop farmer feedback, agronomic anomaly radar, and unified Farm AI Briefing.
- **IoT & Smart Farming (`PRs #66–#75`):** Batch telemetry ingestion & offline fleet detection, probe calibration offset logging, threshold incident workflows, ET₀ weather-driven smart irrigation adjustments, pump energy-cost telemetry, frost/heatwave extreme event radar, variable-rate (VRA) prescription as-applied logging, fertigation EC/pH recipe tracking, and idempotent edge LoRaWAN/MQTT gateway store-and-forward sync.
- **Finance, Marketplace & Enterprise (`PRs #76–#85`):** APMC Mandi price volatility & hedging signals, FPO cooperative pool pro-rata payout settlement ledger, HSN/GST (CGST/SGST/IGST) tax invoices, 0–1000 farm creditworthiness scoring, farm-wide parametric insurance audits, VaR-95% spot vs forward hedging plans, tenant quota metering, unified ESG/governance compliance CSV exports, and partial carbon credit buyer tranche transfers.
- **Quality, Security & Deployment (`PRs #86–#95`):** Signed HMAC-SHA256 automation webhooks with 300s anti-replay & SSRF blocking, strict RBAC & cross-tenant isolation audits, magic-byte upload & path traversal containment, pagination/N+1 query guards, offline mobile sync conflict resolution, and SHA-256 backup manifest verification.

---

## Quick Start (Local Development & Verification)

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Configure backend/.env (see docs/deployment.md — never commit credentials)
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q
```

### 2. Frontend Setup & Production Build
```powershell
cd frontend
npm ci
npx vitest run
npm run build
```

### 3. Production & Operations Documentation
- [Deployment Guide](docs/deployment.md)
- [Disaster Recovery & Backup Verification](docs/disaster_recovery.md)
- [End-to-End Platform Demonstration Guide](docs/e2e_platform_guide.md)
- [Architecture Overview](docs/architecture.md)
- [ML Pipeline Documentation](docs/ml_pipeline.md)
