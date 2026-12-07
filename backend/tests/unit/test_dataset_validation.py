"""Unit tests for dataset validation and preprocessing."""

import csv
import cv2
import numpy as np
import pytest

from ml.datasets.validate_and_preprocess import (
    validate_and_preprocess_crop_dataset,
    validate_and_preprocess_disease_dataset,
)
from ml.inference.exceptions import DatasetValidationError


def test_crop_dataset_validation_dedup_and_range_checks(tmp_path):
    raw_csv = tmp_path / "raw_crop.csv"
    rows = []
    for i in range(12):
        rows.append([80 + i, 40, 40, 24.0, 80.0, 6.5, 200.0, "rice"])
        rows.append([35 + i, 55, 30, 17.0, 55.0, 6.8, 75.0, "wheat"])
    # Duplicate and invalid pH row
    rows.append([80, 40, 40, 24.0, 80.0, 6.5, 200.0, "rice"])
    rows.append([50, 40, 40, 24.0, 80.0, 19.0, 100.0, "wheat"])

    with raw_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"])
        w.writerows(rows)

    processed_dir = tmp_path / "processed"
    report = validate_and_preprocess_crop_dataset(raw_csv, processed_dir)
    assert report["duplicates_removed"] == 1
    assert report["out_of_range_removed"] == 1
    assert report["clean_rows"] == 24
    assert report["num_classes"] == 2
    assert (processed_dir / "crop_recommendation_clean.csv").is_file()
    assert (processed_dir / "crop_dataset_report.json").is_file()


def test_disease_dataset_validation_filters_corrupted_and_undersized(tmp_path):
    ds_dir = tmp_path / "plant_disease"
    c1 = ds_dir / "Tomato___healthy"
    c2 = ds_dir / "Tomato___Early_blight"
    c3 = ds_dir / "Too_Small_Class"
    for d in (c1, c2, c3):
        d.mkdir(parents=True)

    for i in range(10):
        cv2.imwrite(str(c1 / f"h_{i}.png"), np.full((64, 64, 3), (40, 170, 40), dtype=np.uint8))
        cv2.imwrite(str(c2 / f"b_{i}.png"), np.full((64, 64, 3), (20, 90, 160), dtype=np.uint8))

    # Add corrupted and undersized images
    (c1 / "corrupt.png").write_bytes(b"not-an-image")
    cv2.imwrite(str(c2 / "tiny.png"), np.zeros((32, 32, 3), dtype=np.uint8))
    cv2.imwrite(str(c3 / "only_one.png"), np.full((64, 64, 3), (40, 170, 40), dtype=np.uint8))

    processed_dir = tmp_path / "processed"
    report = validate_and_preprocess_disease_dataset(ds_dir, processed_dir, min_images_per_class=10)
    assert report["num_classes"] == 2
    assert report["total_valid_images"] == 20
    assert report["corrupted_count"] == 1
    assert report["undersized_count"] == 1
    assert report["excluded_classes"] == {"Too_Small_Class": 1}

    with pytest.raises(DatasetValidationError):
        validate_and_preprocess_disease_dataset(tmp_path / "missing", processed_dir)
