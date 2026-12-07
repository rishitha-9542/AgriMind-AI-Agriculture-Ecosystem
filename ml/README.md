# AgriMind Local ML Workspace

All AI models and datasets are stored and processed **100% locally** with zero external API calls.

## Directory Layout
- `datasets/raw/`: Place your local CSV and image datasets here (ignored by git).
  - Crop recommendation dataset: `ml/datasets/raw/crop_recommendation.csv`
  - Leaf disease image folders: `ml/datasets/raw/plant_disease/<class_name>/*.jpg`
- `datasets/processed/`: Cleaned splits and serialized preprocessing artifacts.
- `models/crop_recommendation/`: Trained Scikit-learn pipeline (`.joblib`), label encoder, and `metrics.json`.
- `models/disease_detection/`: Trained TensorFlow CNN (`.keras`), `class_indices.json`, and `metrics.json`.
- `training/`: Offline training and evaluation scripts (implemented in Phase 2).
- `inference/`: Strict local model loaders and OpenCV preprocessors (implemented in Phase 2).

## Model Honesty Policy
If trained model artifacts are absent, inference endpoints return HTTP `503 Service Unavailable` with error code `MODEL_NOT_TRAINED` instead of generating synthetic or fake predictions.
