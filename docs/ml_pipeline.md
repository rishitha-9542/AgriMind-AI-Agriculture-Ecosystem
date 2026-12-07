# AgriMind Local ML Pipeline Guide

All models, datasets, training runs, and inference execute locally with zero external APIs.

## 1. Crop Recommendation (Scikit-learn)
Place your local CSV dataset at `ml/datasets/raw/crop_recommendation.csv` with columns:
`N, P, K, temperature, humidity, ph, rainfall, label`

Train and evaluate locally (from repository root):
```powershell
.\backend\.venv\Scripts\python.exe ml\training\train_crop_model.py --data ml\datasets\raw\crop_recommendation.csv --version v1.0.0
```
Outputs `model.joblib`, `metrics.json`, and `manifest.json` under `ml/models/crop_recommendation/v1.0.0/`.

## 2. Plant Leaf Disease Detection (TensorFlow + OpenCV)
Place labeled image folders under `ml/datasets/raw/plant_disease/<class_name>/*.jpg` (for example `Tomato___healthy/`, `Tomato___Early_blight/`).

Train locally:
```powershell
.\backend\.venv\Scripts\python.exe ml\training\train_disease_model.py --data-dir ml\datasets\raw\plant_disease --version v1.0.0 --epochs 10
```
Outputs `model.keras`, `class_indices.json`, `metrics.json`, and `manifest.json` under `ml/models/disease_detection/v1.0.0/`.

## 3. Evaluation & Model Registry Sync
Inspect local artifacts:
```powershell
.\backend\.venv\Scripts\python.exe ml\training\evaluate_models.py
```
Then sign in as Admin and open **AI Models** (`/admin/ai-models`) or call `POST /api/v1/ai/models/sync` to register and activate trained versions.
