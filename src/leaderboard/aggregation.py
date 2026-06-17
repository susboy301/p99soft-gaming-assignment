"""Aggregation engine for calculating player statistics from clean match data."""

import logging
import pandas as pd

from .exceptions import AggregationError

logger = logging.getLogger(__name__)


class PlayerStatsAggregator:
    """Aggregates individual clean match records into career player statistics."""

    def __init__(self) -> None:
        """Initializes the PlayerStatsAggregator."""
        logger.info("PlayerStatsAggregator initialized.")

    def aggregate(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates clean matches to generate per-player statistics.

        Aggregates:
        - player_id: Group key.
        - region: Dominant region (mode region of the matches).
        - matches_played: Count of clean matches.
        - avg_score: Mean score.
        - avg_kills: Mean kills.
        - avg_deaths: Mean deaths.
        - avg_ping: Mean ping.
        - avg_efficiency_score: Mean efficiency score.
        - total_score: Sum of score.
        - total_kills: Sum of kills.
        - best_match_score: Max score in a single match.

        Args:
            df: Clean matches DataFrame.

        Returns:
            A pandas DataFrame with one row per player and aggregated metrics.

        Raises:
            AggregationError: If the aggregation fails or inputs are missing columns.
        """
        logger.info(f"Aggregating stats for {len(df)} clean match records.")
        if df.empty:
            logger.warning("Attempted to aggregate player stats from an empty DataFrame.")
            return pd.DataFrame(
                columns=[
                    "player_id",
                    "region",
                    "matches_played",
                    "avg_score",
                    "avg_kills",
                    "avg_deaths",
                    "avg_ping",
                    "avg_efficiency_score",
                    "total_score",
                    "total_kills",
                    "best_match_score",
                ]
            )

        # Check required columns are present
        required_cols = [
            "player_id",
            "region",
            "match_id",
            "score",
            "kills",
            "deaths",
            "ping",
            "efficiency_score",
        ]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            msg = f"Missing columns in clean matches DataFrame for aggregation: {missing_cols}"
            logger.error(msg)
            raise AggregationError(msg)

        try:
            # We will use a custom function for dominant region (mode)
            def get_mode_region(series: pd.Series) -> str:
                modes = series.mode()
                if not modes.empty:
                    return str(modes.iloc[0])
                return "Unknown"

            # Execute group by and aggregate
            agg_df = (
                df.groupby("player_id")
                .agg(
                    region=("region", get_mode_region),
                    matches_played=("match_id", "count"),
                    avg_score=("score", "mean"),
                    avg_kills=("kills", "mean"),
                    avg_deaths=("deaths", "mean"),
                    avg_ping=("ping", "mean"),
                    avg_efficiency_score=("efficiency_score", "mean"),
                    total_score=("score", "sum"),
                    total_kills=("kills", "sum"),
                    best_match_score=("score", "max"),
                )
                .reset_index()
            )

            # Enforce integer types where appropriate
            agg_df["matches_played"] = agg_df["matches_played"].astype(int)
            agg_df["total_score"] = agg_df["total_score"].astype(int)
            agg_df["total_kills"] = agg_df["total_kills"].astype(int)
            agg_df["best_match_score"] = agg_df["best_match_score"].astype(int)

            logger.info(f"Aggregated statistics for {len(agg_df)} unique players.")
            return agg_df

        except Exception as e:
            msg = f"Failed to aggregate player stats: {str(e)}"
            logger.error(msg, exc_info=True)
            raise AggregationError(msg) from e
