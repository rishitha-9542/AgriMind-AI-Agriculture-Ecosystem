"""Local Scikit-learn training script for Soil & Environmental Crop Recommendation."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.exceptions import DatasetValidationError  # noqa: E402

COLUMN_ALIASES = {
    "n": "nitrogen",
    "nitrogen": "nitrogen",
    "p": "phosphorus",
    "phosphorus": "phosphorus",
    "k": "potassium",
    "potassium": "potassium",
    "temperature": "temperature_c",
    "temperature_c": "temperature_c",
    "humidity": "humidity_pct",
    "humidity_pct": "humidity_pct",
    "ph": "ph",
    "rainfall": "rainfall_mm",
    "rainfall_mm": "rainfall_mm",
    "label": "label",
    "crop": "label",
}

FEATURE_COLUMNS = ["nitrogen", "phosphorus", "potassium", "temperature_c", "humidity_pct", "ph", "rainfall_mm"]


def load_and_validate_crop_csv(csv_path: str | Path) -> pd.DataFrame:
    """Load local CSV dataset and normalize expected agronomic columns."""
    path = Path(csv_path)
    if not path.is_file():
        raise DatasetValidationError(f"Crop dataset CSV not found at {path}.")

    df = pd.read_csv(path)
    renamed = {}
    for col in df.columns:
        key = col.strip().lower()
        if key in COLUMN_ALIASES:
            renamed[col] = COLUMN_ALIASES[key]
    df = df.rename(columns=renamed)

    required = [*FEATURE_COLUMNS, "label"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise DatasetValidationError(f"Dataset is missing required columns: {missing}")

    df = df[required].dropna()
    if len(df) < 20:
        raise DatasetValidationError("Dataset must contain at least 20 valid rows after dropping missing values.")

    df["label"] = df["label"].astype(str).str.strip()
    if df["label"].nunique() < 2:
        raise DatasetValidationError("Dataset must contain at least 2 distinct crop classes.")

    return df


def train_crop_recommendation_model(
    csv_path: str | Path,
    output_root: str | Path,
    version: str = "v1.0.0",
    random_state: int = 42,
) -> dict:
    """Train, cross-validate, evaluate, and export a Scikit-learn crop recommendation pipeline."""
    df = load_and_validate_crop_csv(csv_path)
    X = df[FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    y = df["label"].to_numpy(dtype=str)

    min_class_count = int(df["label"].value_counts().min())
    test_size = 0.2
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    cv_splits = max(2, min(5, int(min_class_count * (1 - test_size))))
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=random_state)

    candidates = {
        "RandomForestClassifier": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=150, random_state=random_state, n_jobs=-1)),
            ]
        ),
        "ExtraTreesClassifier": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", ExtraTreesClassifier(n_estimators=150, random_state=random_state, n_jobs=-1)),
            ]
        ),
    }

    best_name = None
    best_pipeline = None
    best_cv_f1 = -1.0
    cv_summary = {}

    for name, pipeline in candidates.items():
        scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="f1_macro")
        mean_f1 = float(np.mean(scores))
        cv_summary[name] = {"cv_f1_macro_mean": round(mean_f1, 4), "cv_f1_macro_std": round(float(np.std(scores)), 4)}
        if mean_f1 > best_cv_f1:
            best_cv_f1 = mean_f1
            best_name = name
            best_pipeline = pipeline

    best_pipeline.fit(X_train, y_train)
    y_pred = best_pipeline.predict(X_test)
    classes = [str(c) for c in best_pipeline.classes_]

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "cv_comparison": cv_summary,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "num_classes": len(classes),
    }

    version_dir = Path(output_root) / "crop_recommendation" / version
    version_dir.mkdir(parents=True, exist_ok=True)

    artifact_path = version_dir / "model.joblib"
    metrics_path = version_dir / "metrics.json"
    manifest_path = version_dir / "manifest.json"

    joblib.dump(
        {
            "pipeline": best_pipeline,
            "feature_names": FEATURE_COLUMNS,
            "classes": classes,
            "version": version,
            "algorithm": best_name,
        },
        artifact_path,
    )

    metrics_payload = {
        **metrics,
        "classes": classes,
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=classes).tolist(),
        "classification_report": classification_report(y_test, y_pred, output_dict=True, zero_division=0),
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    trained_at = datetime.now(timezone.utc).isoformat()
    manifest_payload = {
        "task_type": "crop_recommendation",
        "version": version,
        "algorithm": best_name,
        "dataset_name": Path(csv_path).name,
        "artifact_file": "model.joblib",
        "metrics_file": "metrics.json",
        "trained_at": trained_at,
        "metrics": metrics,
    }
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
    return manifest_payload


def main():
    parser = argparse.ArgumentParser(description="Train AgriMind local crop recommendation model.")
    parser.add_argument("--data", required=True, help="Path to local crop recommendation CSV dataset")
    parser.add_argument("--output-root", default=str(PROJECT_ROOT / "ml" / "models"), help="Models output root directory")
    parser.add_argument("--version", default="v1.0.0", help="Semantic model version tag")
    args = parser.parse_args()

    manifest = train_crop_recommendation_model(args.data, args.output_root, version=args.version)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
