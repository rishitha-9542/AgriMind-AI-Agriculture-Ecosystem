"""OpenCV leaf image validation, preprocessing, and lesion severity estimation."""

from pathlib import Path

import cv2
import numpy as np

from ml.inference.exceptions import InvalidImageError


def validate_and_inspect_image(image_path: str | Path) -> tuple[np.ndarray, dict]:
    """Load an image with OpenCV, verify integrity/dimensions, and compute quality metrics."""
    path = Path(image_path)
    if not path.is_file():
        raise InvalidImageError("Leaf image file does not exist.")

    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None or bgr.size == 0:
        raise InvalidImageError("Uploaded file could not be decoded as a valid image.")

    height, width = bgr.shape[:2]
    if height < 64 or width < 64:
        raise InvalidImageError(f"Image resolution ({width}x{height}) is too small; minimum is 64x64 pixels.")

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mean_brightness = float(np.mean(hsv[:, :, 2]))

    # Green / healthy vegetation hue range in OpenCV HSV (H: 25..95, S >= 25, V >= 25)
    green_mask = cv2.inRange(hsv, np.array([25, 25, 25]), np.array([95, 255, 255]))
    green_ratio = float(np.count_nonzero(green_mask) / (height * width))

    quality = {
        "width": int(width),
        "height": int(height),
        "blur_variance": round(blur_score, 2),
        "is_blurry": blur_score < 20.0,
        "mean_brightness": round(mean_brightness, 2),
        "green_vegetation_ratio": round(green_ratio, 4),
    }
    return bgr, quality


def preprocess_leaf_for_cnn(bgr: np.ndarray, target_size: tuple[int, int] = (128, 128)) -> np.ndarray:
    """Convert BGR image to normalized RGB float32 tensor of shape (1, H, W, 3)."""
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, target_size, interpolation=cv2.INTER_AREA)
    normalized = resized.astype(np.float32) / 255.0
    return np.expand_dims(normalized, axis=0)


def assess_leaf_lesion_severity(bgr: np.ndarray, predicted_label: str) -> dict:
    """Estimate leaf lesion coverage using HSV segmentation and map to severity level."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    # Leaf canopy mask: green + yellow/brown/necrotic vegetation hues excluding pure white/gray background
    leaf_mask = cv2.inRange(hsv, np.array([8, 25, 20]), np.array([98, 255, 255]))
    leaf_pixels = int(np.count_nonzero(leaf_mask))
    if leaf_pixels < 50:
        # Fallback to entire image if background segmentation yields very few pixels
        leaf_pixels = int(bgr.shape[0] * bgr.shape[1])
        lesion_mask = cv2.inRange(hsv, np.array([5, 35, 20]), np.array([28, 255, 230]))
    else:
        raw_lesion = cv2.inRange(hsv, np.array([5, 35, 20]), np.array([28, 255, 230]))
        lesion_mask = cv2.bitwise_and(raw_lesion, leaf_mask)

    lesion_pixels = int(np.count_nonzero(lesion_mask))
    affected_pct = round(min(100.0, (lesion_pixels / max(leaf_pixels, 1)) * 100.0), 2)

    normalized_label = predicted_label.lower()
    if "healthy" in normalized_label:
        severity = "healthy"
        affected_pct = min(affected_pct, 5.0)
    elif affected_pct < 12.0:
        severity = "mild"
    elif affected_pct < 35.0:
        severity = "moderate"
    else:
        severity = "severe"

    return {
        "affected_area_pct": affected_pct,
        "severity_level": severity,
        "leaf_pixel_count": leaf_pixels,
        "lesion_pixel_count": lesion_pixels,
    }
