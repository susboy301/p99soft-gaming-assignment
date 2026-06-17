"""Feature engineering functions for GameOps Analytics System."""

import logging
import numpy as np
import pandas as pd
from .constants import (
    PING_BUCKET_THRESHOLDS,
    PING_BUCKET_DEFAULT,
    DURATION_BUCKET_THRESHOLDS,
    DURATION_BUCKET_DEFAULT,
)

logger = logging.getLogger(__name__)


def assign_ping_buckets(ping_series: pd.Series) -> pd.Series:
    """Categorizes ping values into discrete buckets.

    Buckets:
    - 0-50: ping <= 50
    - 51-100: 50 < ping <= 100
    - 101-150: 100 < ping <= 150
    - 150+: ping > 150

    Args:
        ping_series: A pandas Series containing ping values.

    Returns:
        A pandas Series of bucket labels.
    """
    conditions = []
    choices = []
    
    # Track the previous threshold to handle bounds correctly
    prev_threshold = -1
    for threshold, label in PING_BUCKET_THRESHOLDS:
        conditions.append((ping_series > prev_threshold) & (ping_series <= threshold))
        choices.append(label)
        prev_threshold = threshold

    return np.select(conditions, choices, default=PING_BUCKET_DEFAULT)


def assign_duration_buckets(duration_series: pd.Series) -> pd.Series:
    """Categorizes match duration values into discrete buckets.

    Buckets:
    - Short: duration <= 300 seconds
    - Medium: 300 < duration <= 600 seconds
    - Long: duration > 600 seconds

    Args:
        duration_series: A pandas Series containing match duration in seconds.

    Returns:
        A pandas Series of bucket labels.
    """
    conditions = []
    choices = []
    
    prev_threshold = -1
    for threshold, label in DURATION_BUCKET_THRESHOLDS:
        conditions.append((duration_series > prev_threshold) & (duration_series <= threshold))
        choices.append(label)
        prev_threshold = threshold

    return np.select(conditions, choices, default=DURATION_BUCKET_DEFAULT)


def engineer_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Creates derived features on the match dataset.

    Derived features:
    1. kills_per_minute: kills / (match_duration_seconds / 60)
    2. score_per_minute: score / (match_duration_seconds / 60)
    3. kd_ratio: kills / (deaths + 1)
    4. survival_ratio: kills / (deaths + 1)
    5. score_per_kill: score / (kills + 1)
    6. efficiency_score: (score * 0.5) + (kills * 30) - (deaths * 10)
    7. ping_bucket: Categorical label for ping
    8. duration_bucket: Categorical label for match duration

    Args:
        df: Cleaned pandas DataFrame.

    Returns:
        A new DataFrame with engineered features appended.
    """
    logger.info("Starting feature engineering process.")
    
    # Work on a copy of the dataframe to avoid setting with copy warnings
    engineered_df = df.copy()

    # Match duration in minutes for calculations
    duration_min = engineered_df["match_duration_seconds"] / 60.0

    # 1. Kills per minute
    engineered_df["kills_per_minute"] = engineered_df["kills"] / duration_min

    # 2. Score per minute
    engineered_df["score_per_minute"] = engineered_df["score"] / duration_min

    # 3. K/D ratio
    engineered_df["kd_ratio"] = engineered_df["kills"] / (engineered_df["deaths"] + 1)

    # 4. Survival ratio (formula is kills / (deaths + 1))
    engineered_df["survival_ratio"] = engineered_df["kills"] / (engineered_df["deaths"] + 1)

    # 5. Score per kill
    engineered_df["score_per_kill"] = engineered_df["score"] / (engineered_df["kills"] + 1)

    # 6. Efficiency score (subtraction-based formula)
    engineered_df["efficiency_score"] = (
        (engineered_df["score"] * 0.5)
        + (engineered_df["kills"] * 30.0)
        - (engineered_df["deaths"] * 10.0)
    )

    # 7. Ping bucket
    engineered_df["ping_bucket"] = assign_ping_buckets(engineered_df["ping"])

    # 8. Duration bucket
    engineered_df["duration_bucket"] = assign_duration_buckets(
        engineered_df["match_duration_seconds"]
    )

    logger.info("Feature engineering completed successfully.")
    return engineered_df
