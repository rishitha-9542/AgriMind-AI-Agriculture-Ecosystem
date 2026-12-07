"""Dataset validation, cleaning, and distribution reporting for AgriMind local ML datasets."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.exceptions import DatasetValidationError  # noqa: E402
from ml.training.train_crop_model import FEATURE_COLUMNS, load_and_validate_crop_csv  # noqa: E402

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def validate_and_preprocess_crop_dataset(
    raw_csv_path: str | Path,
    processed_dir: str | Path,
) -> dict:
    """Validate, deduplicate, range-check, and summarize a crop recommendation CSV dataset."""
    df = load_and_validate_crop_csv(raw_csv_path)
    initial_rows = len(df)

    # Deduplicate exact rows and enforce physical agronomic sanity bounds
    df = df.drop_duplicates().copy()
    duplicates_removed = initial_rows - len(df)

    valid_mask = (
        (df["nitrogen"] >= 0)
        & (df["phosphorus"] >= 0)
        & (df["potassium"] >= 0)
        & (df["ph"] >= 0)
        & (df["ph"] <= 14)
        & (df["humidity_pct"] >= 0)
        & (df["humidity_pct"] <= 100)
        & (df["rainfall_mm"] >= 0)
    )
    out_of_range_removed = int((~valid_mask).sum())
    df = df[valid_mask].reset_index(drop=True)

    if len(df) < 20 or df["label"].nunique() < 2:
        raise DatasetValidationError("Insufficient valid rows or crop classes remaining after cleaning.")

    out_dir = Path(processed_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_csv = out_dir / "crop_recommendation_clean.csv"
    df.to_csv(clean_csv, index=False)

    class_counts = {str(k): int(v) for k, v in df["label"].value_counts().sort_index().items()}
    feature_stats = {
        col: {
            "min": round(float(df[col].min()), 3),
            "max": round(float(df[col].max()), 3),
            "mean": round(float(df[col].mean()), 3),
            "std": round(float(df[col].std()), 3),
        }
        for col in FEATURE_COLUMNS
    }

    sha256 = hashlib.sha256(clean_csv.read_bytes()).hexdigest()
    report = {
        "source_file": str(Path(raw_csv_path)),
        "clean_file": str(clean_csv),
        "clean_sha256": sha256,
        "initial_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "out_of_range_removed": out_of_range_removed,
        "clean_rows": int(len(df)),
        "num_classes": int(df["label"].nunique()),
        "class_distribution": class_counts,
        "feature_stats": feature_stats,
    }
    (out_dir / "crop_dataset_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def validate_and_preprocess_disease_dataset(
    raw_dir: str | Path,
    processed_dir: str | Path,
    min_images_per_class: int = 10,
    min_resolution: int = 64,
) -> dict:
    """Validate labeled leaf image folders, check image readability/resolution, and report distributions."""
    root = Path(raw_dir)
    if not root.is_dir():
        raise DatasetValidationError(f"Disease dataset directory not found at {root}.")

    class_dirs = sorted([p for p in root.iterdir() if p.is_dir()])
    if len(class_dirs) < 2:
        raise DatasetValidationError("Disease dataset must contain at least 2 class subdirectories.")

    class_distribution = {}
    corrupted_files = []
    undersized_files = []
    excluded_classes = {}
    valid_records = []

    for class_dir in class_dirs:
        files = sorted([f for f in class_dir.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS])
        valid_for_class = []
        for img_path in files:
            bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
            if bgr is None or bgr.size == 0:
                corrupted_files.append(str(img_path))
                continue
            h, w = bgr.shape[:2]
            if h < min_resolution or w < min_resolution:
                undersized_files.append(str(img_path))
                continue
            valid_for_class.append({"path": str(img_path), "label": class_dir.name, "width": int(w), "height": int(h)})

        if len(valid_for_class) < min_images_per_class:
            excluded_classes[class_dir.name] = len(valid_for_class)
            continue

        class_distribution[class_dir.name] = len(valid_for_class)
        valid_records.extend(valid_for_class)

    if len(class_distribution) < 2:
        raise DatasetValidationError(
            f"Fewer than 2 classes met the minimum threshold of {min_images_per_class} valid images."
        )

    out_dir = Path(processed_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "source_dir": str(root),
        "total_valid_images": len(valid_records),
        "num_classes": len(class_distribution),
        "class_distribution": class_distribution,
        "excluded_classes": excluded_classes,
        "corrupted_count": len(corrupted_files),
        "undersized_count": len(undersized_files),
        "min_resolution": min_resolution,
    }
    (out_dir / "disease_dataset_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description="Validate and preprocess local AgriMind datasets.")
    parser.add_argument("--crop-csv", default=str(PROJECT_ROOT / "ml" / "datasets" / "raw" / "crop_recommendation.csv"))
    parser.add_argument("--disease-dir", default=str(PROJECT_ROOT / "ml" / "datasets" / "raw" / "plant_disease"))
    parser.add_argument("--processed-dir", default=str(PROJECT_ROOT / "ml" / "datasets" / "processed"))
    parser.add_argument("--min-images-per-class", type=int, default=10)
    args = parser.parse_args()

    results = {}
    if Path(args.crop_csv).is_file():
        results["crop"] = validate_and_preprocess_crop_dataset(args.crop_csv, args.processed_dir)
    if Path(args.disease_dir).is_dir():
        results["disease"] = validate_and_preprocess_disease_dataset(
            args.disease_dir, args.processed_dir, min_images_per_class=args.min_images_per_class
        )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
