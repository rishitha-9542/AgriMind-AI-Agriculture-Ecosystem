"""Custom exceptions for AgriMind local ML training and inference."""


class ModelNotTrainedError(RuntimeError):
    """Raised when no trained local model artifact is available for inference."""


class InvalidImageError(ValueError):
    """Raised when an uploaded image cannot be decoded or fails quality checks."""


class DatasetValidationError(ValueError):
    """Raised when a local training dataset is missing required columns or samples."""
