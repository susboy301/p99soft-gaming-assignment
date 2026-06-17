"""Risk scoring and classification functions for anomaly detection."""

import logging
import numpy as np
import pandas as pd

from .constants import (
    RULE_SCORE_WEIGHT,
    ML_ANOMALY_WEIGHT,
    HIGH_RISK_THRESHOLD,
    MEDIUM_RISK_THRESHOLD,
    RISK_LEVEL_HIGH,
    RISK_LEVEL_MEDIUM,
    RISK_LEVEL_LOW,
    SOURCE_BOTH,
    SOURCE_RULES,
    SOURCE_ML,
    SOURCE_NONE,
)

logger = logging.getLogger(__name__)


def calculate_risk_scores(
    rule_trigger_count: pd.Series, ml_prediction: pd.Series
) -> pd.Series:
    """Calculates a numerical risk score for each match record.

    Formula:
    risk_score = (rule_trigger_count * 25) + (ml_anomaly_flag * 40)
    where ml_anomaly_flag = 1 if ml_prediction == -1, else 0.

    Args:
        rule_trigger_count: Series of rule trigger counts.
        ml_prediction: Series of ML predictions (1 = normal, -1 = anomaly).

    Returns:
        A pandas Series of risk scores aligned with the index.
    """
    logger.info("Calculating risk scores.")
    ml_anomaly_flag = (ml_prediction == -1).astype(int)
    risk_score = (rule_trigger_count * RULE_SCORE_WEIGHT) + (
        ml_anomaly_flag * ML_ANOMALY_WEIGHT
    )
    return risk_score


def classify_risk_levels(risk_score: pd.Series) -> pd.Series:
    """Classifies numerical risk scores into qualitative risk levels.

    Levels:
    - HIGH_RISK: score >= 50
    - MEDIUM_RISK: score >= 25
    - LOW_RISK: score < 25

    Args:
        risk_score: Series of numerical risk scores.

    Returns:
        A pandas Series containing risk level strings aligned with the index.
    """
    logger.info("Classifying risk levels.")
    conditions = [
        risk_score >= HIGH_RISK_THRESHOLD,
        risk_score >= MEDIUM_RISK_THRESHOLD,
    ]
    choices = [RISK_LEVEL_HIGH, RISK_LEVEL_MEDIUM]
    
    # Cast output from np.select to pandas Series
    risk_levels = np.select(conditions, choices, default=RISK_LEVEL_LOW)
    return pd.Series(risk_levels, index=risk_score.index, dtype=str)


def determine_detection_sources(
    rule_trigger_count: pd.Series, ml_prediction: pd.Series
) -> pd.Series:
    """Determines the source that triggered the anomaly designation.

    Categorization:
    - both: if rule_trigger_count > 0 AND ml_prediction == -1
    - rules: if rule_trigger_count > 0 AND ml_prediction != -1
    - ml: if rule_trigger_count == 0 AND ml_prediction == -1
    - none: otherwise (no rules and no ML flag)

    Args:
        rule_trigger_count: Series of rule trigger counts.
        ml_prediction: Series of ML predictions.

    Returns:
        A pandas Series of detection source strings aligned with the index.
    """
    logger.info("Determining detection sources.")
    rule_fired = rule_trigger_count > 0
    ml_anomaly = ml_prediction == -1

    conditions = [
        rule_fired & ml_anomaly,
        rule_fired & ~ml_anomaly,
        ~rule_fired & ml_anomaly,
    ]
    choices = [SOURCE_BOTH, SOURCE_RULES, SOURCE_ML]

    sources = np.select(conditions, choices, default=SOURCE_NONE)
    return pd.Series(sources, index=rule_trigger_count.index, dtype=str)
