"""Constants for the Anomaly Detection module."""

# ML Features to use in the Isolation Forest model
ML_FEATURES = [
    "score",
    "kills",
    "deaths",
    "ping",
    "kills_per_minute",
    "score_per_minute",
    "kd_ratio",
    "score_per_kill",
    "efficiency_score",
]

# Default parameters for Isolation Forest
ISOLATION_FOREST_PARAMS = {
    "contamination": 0.02,
    "random_state": 42,
}

# Risk Scoring parameters
RULE_SCORE_WEIGHT = 25
ML_ANOMALY_WEIGHT = 40

# Risk Thresholds
HIGH_RISK_THRESHOLD = 50
MEDIUM_RISK_THRESHOLD = 25

# Risk Level labels
RISK_LEVEL_HIGH = "HIGH_RISK"
RISK_LEVEL_MEDIUM = "MEDIUM_RISK"
RISK_LEVEL_LOW = "LOW_RISK"

# Detection Source labels
SOURCE_BOTH = "both"
SOURCE_RULES = "rules"
SOURCE_ML = "ml"
SOURCE_NONE = "none"
