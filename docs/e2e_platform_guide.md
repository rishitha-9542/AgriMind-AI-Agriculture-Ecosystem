# AgriMind End-to-End Platform Demonstration & Verification Guide

This playbook outlines the core operational workflows across AgriMind's 4 enterprise workstreams.

## 1. AI & Agronomy Intelligence Flow
1. **Farm & Soil Onboarding:** Create a Farm (`POST /api/v1/farms`) and FarmPlot (`POST /api/v1/farms/<id>/plots`), then log sequential soil NPK/pH/SOC tests (`POST /api/v1/soil/tests`).
2. **Trend Intelligence & Anomaly Radar:** Inspect nutrient velocities via `GET /api/v1/soil/plots/<plot_id>/trend-intelligence` and run farm-wide moisture/pH anomaly scans via `POST /api/v1/ai/anomalies/scan`.
3. **Explainable Crop Recommendation & Yield Quantiles:** Run crop prediction and inspect feature contributions (`GET /api/v1/ai/crop-recommendations/<id>/explain`), generate P10/P50/P90 yield forecasts (`POST /api/v1/ai/yield-forecasts`), and close the feedback loop (`POST /api/v1/ai/feedback`).
4. **Model Governance:** Capture health snapshots, compute PSI drift (`POST /api/v1/ai/models/<id>/drift-check`), and review unified farm insights (`GET /api/v1/ai/farms/<farm_id>/insights`).

## 2. IoT & Smart Farming Flow
1. **Sensor Calibration & Rules:** Register probes (`POST /api/v1/iot/devices`), apply reference offset calibration (`POST /api/v1/iot/devices/<id>/calibrations`), and attach threshold rules (`POST /api/v1/iot/rules`).
2. **Edge Gateway Store-and-Forward:** Sync LoRaWAN/MQTT gateway batches idempotently via `POST /api/v1/iot/gateways/sync`, triggering rule incidents triageable on `/iot/rule-alerts`.
3. **Smart Irrigation, Pumps & Fertigation:** Adjust plot schedules with live weather ET₀ deficits (`POST /api/v1/irrigation/smart-adjust`), record solar/grid pump energy runs (`POST /api/v1/irrigation/pump-telemetry`), and log EC/pH fertigation recipes (`POST /api/v1/irrigation/fertigation-runs`).

## 3. Commerce, FPO Settlements, Finance & ESG Flow
1. **Mandi & FPO Pools:** Evaluate commodity CV% volatility (`GET /api/v1/marketplace/mandi/volatility`), collect member pledges into cooperative pools, and execute pro-rata settlements (`POST /api/v1/marketplace/pools/<id>/settle`) posting automated farm ledger income.
2. **GST Tax Invoices:** Issue HSN-mapped CGST+SGST or IGST tax invoices on produce orders (`POST /api/v1/marketplace/orders/<id>/invoice`).
3. **Credit Scoring, Insurance & VaR-95% Hedging:** Run farm-wide parametric weather audits (`POST /api/v1/finance/insurance/farms/<id>/parametric-audit`), compute 0–1000 farm creditworthiness scores (`POST /api/v1/finance/credit-scores`), and simulate forward contract VaR-95% hedge floors (`POST /api/v1/finance/forecasts/<id>/hedge-plans`).
4. **Carbon Tranches & Enterprise Compliance:** Allocate partial buyer carbon credit tranches (`POST /api/v1/sustainability/carbon/batches/<id>/allocate`), capture quota snapshots (`POST /api/v1/reports/quotas/meter`), and download sanitized ESG/governance compliance CSVs (`GET /api/v1/reports/governance/unified-bundle.csv`).

## 4. Security, Offline Sync & Resilience Flow
1. **Signed Automation Webhooks:** Dispatch HMAC-SHA256 signed rule webhooks (`POST /api/v1/notifications/automation-rules/<id>/dispatch-webhook`) and validate anti-replay digests (`POST /api/v1/notifications/automation-webhooks/verify`).
2. **Offline Mobile Conflict Resolution:** Batch-sync stale field captures via `POST /api/v1/dashboard/mobile-sync` and resolve pending conflicts (`accept_client` | `keep_server`) via `POST /api/v1/dashboard/mobile-captures/<id>/resolve-conflict`.
