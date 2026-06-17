"""Skill calculation and tier/ping bucketing engines."""

import logging
import numpy as np
import pandas as pd

from .exceptions import SkillCalculationError
from .constants import (
    PING_LOW,
    PING_MEDIUM,
    PING_HIGH,
    PING_VERY_HIGH,
)

logger = logging.getLogger(__name__)


class SkillEngine:
    """Computes skill scores and assigns players to categorical matchmaking buckets."""

    def __init__(self) -> None:
        """Initializes the SkillEngine."""
        logger.info("SkillEngine initialized.")

    def calculate_skill_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculates career skill score for players.

        Formula:
        skill_score = (leaderboard_score * 0.7) + (avg_efficiency_score * 0.3)

        Args:
            df: player_stats_df career DataFrame.

        Returns:
            A pandas Series of skill scores aligned with the index.

        Raises:
            SkillCalculationError: If required columns are missing.
        """
        logger.info("Calculating skill scores.")
        required = ["leaderboard_score", "avg_efficiency_score"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            msg = f"Missing required columns for skill calculation: {missing}"
            logger.error(msg)
            raise SkillCalculationError(msg)

        try:
            skill = (df["leaderboard_score"] * 0.7) + (
                df["avg_efficiency_score"] * 0.3
            )
            return skill
        except Exception as e:
            msg = f"Failed to calculate skill score: {str(e)}"
            logger.error(msg, exc_info=True)
            raise SkillCalculationError(msg) from e

    def assign_skill_tier(self, df: pd.DataFrame) -> pd.Series:
        """Assigns players to skill tiers (Bronze to Diamond) using quantiles.

        Employs percentile ranking method='first' to avoid crashing on duplicate values
        or small datasets.

        Tiers:
        - Bronze: Bottom 20% (pct <= 0.2)
        - Silver: 20-40% (0.2 < pct <= 0.4)
        - Gold: 40-60% (0.4 < pct <= 0.6)
        - Platinum: 60-80% (0.6 < pct <= 0.8)
        - Diamond: Top 20% (pct > 0.8)

        Args:
            df: DataFrame containing the 'skill_score' column.

        Returns:
            A pandas Series of skill tier strings aligned with the index.

        Raises:
            SkillCalculationError: If 'skill_score' column is missing.
        """
        logger.info("Assigning skill tiers based on percentile ranking.")
        if "skill_score" not in df.columns:
            msg = "Missing 'skill_score' column for tier assignment."
            logger.error(msg)
            raise SkillCalculationError(msg)

        if df.empty:
            logger.warning("Empty DataFrame passed for tier assignment.")
            return pd.Series(dtype=str, index=df.index)

        try:
            # Rank percentiles from 0 to 1
            # method='first' assigns unique percentiles to avoid ties collapsing bins
            pct = df["skill_score"].rank(pct=True, method="first")

            conditions = [
                pct <= 0.2,
                pct <= 0.4,
                pct <= 0.6,
                pct <= 0.8,
            ]
            choices = ["Bronze", "Silver", "Gold", "Platinum"]

            tiers = np.select(conditions, choices, default="Diamond")
            return pd.Series(tiers, index=df.index, dtype=str)

        except Exception as e:
            msg = f"Failed to assign skill tiers: {str(e)}"
            logger.error(msg, exc_info=True)
            raise SkillCalculationError(msg) from e

    def assign_ping_bucket(self, df: pd.DataFrame) -> pd.Series:
        """Categorizes average ping values into standard buckets.

        Buckets:
        - Low Ping: avg_ping <= 50
        - Medium Ping: 50 < avg_ping <= 100
        - High Ping: 100 < avg_ping <= 150
        - Very High Ping: avg_ping > 150

        Args:
            df: DataFrame containing the 'avg_ping' column.

        Returns:
            A pandas Series of ping bucket strings aligned with the index.

        Raises:
            SkillCalculationError: If 'avg_ping' column is missing.
        """
        logger.info("Assigning ping buckets.")
        if "avg_ping" not in df.columns:
            msg = "Missing 'avg_ping' column for ping bucket assignment."
            logger.error(msg)
            raise SkillCalculationError(msg)

        if df.empty:
            logger.warning("Empty DataFrame passed for ping bucketing.")
            return pd.Series(dtype=str, index=df.index)

        try:
            ping = df["avg_ping"]
            conditions = [
                ping <= 50,
                ping <= 100,
                ping <= 150,
            ]
            choices = [PING_LOW, PING_MEDIUM, PING_HIGH]

            buckets = np.select(conditions, choices, default=PING_VERY_HIGH)
            return pd.Series(buckets, index=df.index, dtype=str)

        except Exception as e:
            msg = f"Failed to assign ping buckets: {str(e)}"
            logger.error(msg, exc_info=True)
            raise SkillCalculationError(msg) from e
