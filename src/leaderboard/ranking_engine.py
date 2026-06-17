"""Ranking engine for calculating leaderboard scores and generating player ranks."""

import logging
import numpy as np
import pandas as pd
from typing import List

from .constants import TIE_BREAK_COLUMNS, TIE_BREAK_ASCENDING
from .exceptions import RankingError

logger = logging.getLogger(__name__)


class RankingEngine:
    """Calculates event leaderboard scores and assigns player standings."""

    def __init__(self, kill_weight: float = 50.0, death_weight: float = 20.0) -> None:
        """Initializes the RankingEngine.

        Args:
            kill_weight: Multiplier weight for average kills.
            death_weight: Multiplier weight for average deaths.
        """
        self.kill_weight = kill_weight
        self.death_weight = death_weight
        logger.info(
            f"RankingEngine initialized with weights: kill_weight={kill_weight}, "
            f"death_weight={death_weight}"
        )

    def calculate_leaderboard_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculates career event leaderboard score.

        Formula:
        leaderboard_score = avg_score + (avg_kills * kill_weight) - (avg_deaths * death_weight)

        Args:
            df: Career player stats DataFrame.

        Returns:
            A pandas Series containing career scores aligned with the index.

        Raises:
            RankingError: If calculation fails due to missing columns.
        """
        logger.info("Calculating player leaderboard scores.")
        required = ["avg_score", "avg_kills", "avg_deaths"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            msg = f"Missing required columns for score calculation: {missing}"
            logger.error(msg)
            raise RankingError(msg)

        try:
            score_series = (
                df["avg_score"]
                + (df["avg_kills"] * self.kill_weight)
                - (df["avg_deaths"] * self.death_weight)
            )
            return score_series
        except Exception as e:
            msg = f"Failed to compute leaderboard score: {str(e)}"
            logger.error(msg, exc_info=True)
            raise RankingError(msg) from e

    def rank_players(self, df: pd.DataFrame, min_matches: int) -> pd.DataFrame:
        """Filters, sorts, and ranks players.

        Applies:
        1. Minimum matches played filter.
        2. Tie breaking sorting rules.
        3. Rank assignment.

        Args:
            df: Scored player career statistics DataFrame.
            min_matches: Minimum match threshold for eligibility.

        Returns:
            A new DataFrame containing sorted and ranked eligible players.

        Raises:
            RankingError: If ranking fails.
        """
        logger.info(f"Ranking players. Minimum matches required: {min_matches}")
        if df.empty:
            logger.warning("Attempting to rank players from an empty DataFrame.")
            empty_df = df.copy()
            empty_df["rank"] = pd.Series(dtype=int)
            return empty_df

        # Verify required columns for sorting are present
        missing_sort_cols = [col for col in TIE_BREAK_COLUMNS if col not in df.columns]
        if missing_sort_cols:
            msg = f"Missing columns required for sorting: {missing_sort_cols}"
            logger.error(msg)
            raise RankingError(msg)

        try:
            # 1. Filter by minimum matches played
            eligible_mask = df["matches_played"] >= min_matches
            eligible_df = df[eligible_mask].copy()
            logger.info(
                f"Filtered {len(df) - len(eligible_df)} players who did not meet "
                f"the minimum matches threshold of {min_matches}."
            )

            if eligible_df.empty:
                logger.warning("No players met the eligibility criteria.")
                eligible_df["rank"] = pd.Series(dtype=int)
                return eligible_df

            # 2. Sort by tie breaking rules
            ranked_df = eligible_df.sort_values(
                by=TIE_BREAK_COLUMNS,
                ascending=TIE_BREAK_ASCENDING,
            ).reset_index(drop=True)

            # 3. Assign ranks based on sorted order (1-indexed)
            ranked_df["rank"] = np.arange(len(ranked_df)) + 1
            ranked_df["rank"] = ranked_df["rank"].astype(int)

            # Reorder columns to place rank first
            cols = ["rank"] + [col for col in ranked_df.columns if col != "rank"]
            ranked_df = ranked_df[cols]

            logger.info(f"Successfully ranked {len(ranked_df)} players.")
            return ranked_df

        except Exception as e:
            msg = f"Failed to rank players: {str(e)}"
            logger.error(msg, exc_info=True)
            raise RankingError(msg) from e
