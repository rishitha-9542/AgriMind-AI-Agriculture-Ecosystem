"""Local TensorFlow + OpenCV CNN training script for Plant Leaf Disease Detection."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.exceptions import DatasetValidationError  # noqa: E402

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def load_local_leaf_dataset(data_dir: str | Path, img_size: tuple[int, int] = (128, 128)) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Load labeled leaf images from <data_dir>/<class_name>/* locally without remote downloads."""
    root = Path(data_dir)
    if not root.is_dir():
        raise DatasetValidationError(f"Disease dataset directory not found at {root}.")

    class_dirs = sorted([p for p in root.iterdir() if p.is_dir()])
    if len(class_dirs) < 2:
        raise DatasetValidationError("Disease dataset directory must contain at least 2 class subdirectories.")

    classes = [d.name for d in class_dirs]
    images = []
    labels = []

    for class_idx, class_dir in enumerate(class_dirs):
        files = [f for f in class_dir.iterdir() if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS]
        if len(files) < 2:
            raise DatasetValidationError(f"Class '{class_dir.name}' must contain at least 2 valid image files.")
        for img_file in files:
            bgr = cv2.imread(str(img_file), cv2.IMREAD_COLOR)
            if bgr is None:
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            resized = cv2.resize(rgb, img_size, interpolation=cv2.INTER_AREA)
            images.append(resized.astype(np.float32) / 255.0)
            labels.append(class_idx)

    if len(images) < 10:
        raise DatasetValidationError("Dataset must contain at least 10 readable leaf images.")

    return np.asarray(images, dtype=np.float32), np.asarray(labels, dtype=np.int32), classes


def build_local_leaf_cnn(num_classes: int, img_size: tuple[int, int] = (128, 128)):
    """Build a compact local Keras CNN trained from scratch (no external pretrained weights)."""
    import tensorflow as tf

    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(img_size[0], img_size[1], 3)),
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.08),
            tf.keras.layers.Conv2D(32, (3, 3), activation="relu", padding="same"),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.MaxPooling2D((2, 2)),
            tf.keras.layers.Conv2D(64, (3, 3), activation="relu", padding="same"),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.MaxPooling2D((2, 2)),
            tf.keras.layers.Conv2D(128, (3, 3), activation="relu", padding="same"),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.GlobalAveragePooling2D(),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(64, activation="relu"),
            tf.keras.layers.Dense(num_classes, activation="softmax"),
        ]
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def train_disease_detection_model(
    data_dir: str | Path,
    output_root: str | Path,
    version: str = "v1.0.0",
    epochs: int = 10,
    batch_size: int = 16,
    img_size: int = 128,
    random_state: int = 42,
) -> dict:
    """Train, evaluate, and export a local TensorFlow CNN for plant leaf disease detection."""
    import tensorflow as tf

    tf.keras.utils.set_random_seed(random_state)
    root = Path(data_dir)
    if not root.is_dir():
        raise DatasetValidationError(f"Disease dataset directory not found at {root}.")

    class_dirs = sorted([p for p in root.iterdir() if p.is_dir()])
    if len(class_dirs) < 2:
        raise DatasetValidationError("Disease dataset directory must contain at least 2 class subdirectories.")

    target_size = (img_size, img_size)
    total_files = sum(
        len([f for f in c.iterdir() if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS])
        for c in class_dirs
    )

    if total_files <= 200:
        # Small dataset path (e.g., fast unit tests with < 200 images)
        X, y, classes = load_local_leaf_dataset(data_dir, img_size=target_size)
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=random_state, stratify=y
        )
        train_ds = tf.data.Dataset.from_tensor_slices((X_train, y_train)).batch(min(batch_size, len(X_train)))
        val_ds = tf.data.Dataset.from_tensor_slices((X_val, y_val)).batch(min(batch_size, len(X_val)))
        train_count = int(len(X_train))
    else:
        # Streaming disk-backed pipeline for real datasets like PlantVillage
        raw_train_ds = tf.keras.utils.image_dataset_from_directory(
            str(root),
            validation_split=0.2,
            subset="training",
            seed=random_state,
            image_size=target_size,
            batch_size=batch_size,
            label_mode="int",
        )
        raw_val_ds = tf.keras.utils.image_dataset_from_directory(
            str(root),
            validation_split=0.2,
            subset="validation",
            seed=random_state,
            image_size=target_size,
            batch_size=batch_size,
            label_mode="int",
        )
        classes = list(raw_train_ds.class_names)
        train_count = int(tf.data.experimental.cardinality(raw_train_ds).numpy() * batch_size)

        autotune = tf.data.AUTOTUNE
        train_ds = raw_train_ds.map(lambda x, y: (tf.cast(x, tf.float32) / 255.0, y), num_parallel_calls=autotune).prefetch(autotune)
        val_ds = raw_val_ds.map(lambda x, y: (tf.cast(x, tf.float32) / 255.0, y), num_parallel_calls=autotune).prefetch(autotune)

    model = build_local_leaf_cnn(num_classes=len(classes), img_size=target_size)
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True),
    ]
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        callbacks=callbacks,
        verbose=1,
    )

    y_val_true = []
    val_probs_list = []
    for batch_x, batch_y in val_ds:
        y_val_true.extend(batch_y.numpy().tolist())
        val_probs_list.append(model.predict(batch_x, verbose=0))
    val_probs = np.vstack(val_probs_list)
    val_preds = np.argmax(val_probs, axis=1)
    y_val_arr = np.asarray(y_val_true, dtype=np.int32)

    metrics = {
        "accuracy": round(float(accuracy_score(y_val_arr, val_preds)), 4),
        "f1_macro": round(float(f1_score(y_val_arr, val_preds, average="macro", zero_division=0)), 4),
        "train_samples": train_count,
        "val_samples": int(len(y_val_arr)),
        "num_classes": len(classes),
        "epochs_trained": len(history.history.get("loss", [])),
    }

    version_dir = Path(output_root) / "disease_detection" / version
    version_dir.mkdir(parents=True, exist_ok=True)

    artifact_path = version_dir / "model.keras"
    class_path = version_dir / "class_indices.json"
    metrics_path = version_dir / "metrics.json"
    manifest_path = version_dir / "manifest.json"

    model.save(artifact_path)
    class_path.write_text(json.dumps({"classes": classes, "image_size": [img_size, img_size]}, indent=2), encoding="utf-8")
    metrics_path.write_text(json.dumps({**metrics, "classes": classes}, indent=2), encoding="utf-8")

    manifest_payload = {
        "task_type": "disease_detection",
        "version": version,
        "algorithm": "LocalLeafCNN",
        "dataset_name": Path(data_dir).name,
        "artifact_file": "model.keras",
        "metadata_file": "class_indices.json",
        "metrics_file": "metrics.json",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
    }
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
    return manifest_payload


def main():
    parser = argparse.ArgumentParser(description="Train AgriMind local TensorFlow leaf disease CNN.")
    parser.add_argument("--data-dir", required=True, help="Directory with <class_name>/*.jpg folders")
    parser.add_argument("--output-root", default=str(PROJECT_ROOT / "ml" / "models"), help="Models output root directory")
    parser.add_argument("--version", default="v1.0.0", help="Semantic model version tag")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--img-size", type=int, default=128)
    args = parser.parse_args()

    manifest = train_disease_detection_model(
        args.data_dir,
        args.output_root,
        version=args.version,
        epochs=args.epochs,
        batch_size=args.batch_size,
        img_size=args.img_size,
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
