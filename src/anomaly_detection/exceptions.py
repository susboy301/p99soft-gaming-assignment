"""Custom exceptions for the Anomaly Detection module."""


class AnomalyDetectionError(Exception):
    """Base exception class for all anomaly detection issues."""
    pass


class ModelTrainingError(AnomalyDetectionError):
    """Raised when the ML model training process fails."""
    pass


class ModelInferenceError(AnomalyDetectionError):
    """Raised when the ML model inference or scoring fails."""
    pass


class RuleExecutionError(AnomalyDetectionError):
    """Raised when the rule engine fails to evaluate the rules."""
    pass
