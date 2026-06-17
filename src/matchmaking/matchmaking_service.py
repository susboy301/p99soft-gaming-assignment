"""Matchmaking Service coordinating skill profiling and group recommendations."""

import logging
from typing import Any, Dict, Optional, Tuple
import pandas as pd

from .exceptions import MatchmakingError
from .matchmaking_models import MatchmakingConfig
from .skill_engine import SkillEngine
from .grouping_engine import GroupingEngine

logger = logging.getLogger(__name__)


class MatchmakingService:
    """Orchestrates matchmaking skill calculations and player group recommendations."""

    def __init__(self, config: Optional[MatchmakingConfig] = None) -> None:
        """Initializes the MatchmakingService.

        Args:
            config: Optional MatchmakingConfig configuration settings.
        """
        self.config = config if config is not None else MatchmakingConfig()
        self.skill_engine = SkillEngine()
        self.grouping_engine = GroupingEngine(group_size=self.config.group_size)
        logger.info(
            f"MatchmakingService initialized for season: '{self.config.season_id}' "
            f"with group_size={self.config.group_size}."
        )

    def calculate_skill_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Computes skill scores and appends the column to the DataFrame.

        Args:
            df: Career statistics DataFrame.

        Returns:
            A new DataFrame containing the skill scores.
        """
        logger.info("Service: Calculating career skill scores.")
        df_out = df.copy()
        if df_out.empty:
            df_out["skill_score"] = pd.Series(dtype=float)
            return df_out

        scores = self.skill_engine.calculate_skill_score(df_out)
        df_out["skill_score"] = scores
        return df_out

    def assign_skill_tiers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Categorizes players into quantiles-based skill tiers.

        Args:
            df: DataFrame containing the 'skill_score' column.

        Returns:
            A new DataFrame containing the skill tiers.
        """
        logger.info("Service: Assigning career skill tiers.")
        df_out = df.copy()
        if df_out.empty:
            df_out["skill_tier"] = pd.Series(dtype=str)
            return df_out

        tiers = self.skill_engine.assign_skill_tier(df_out)
        df_out["skill_tier"] = tiers
        return df_out

    def assign_ping_buckets(self, df: pd.DataFrame) -> pd.DataFrame:
        """Categorizes players into ping buckets based on average ping.

        Args:
            df: DataFrame containing the 'avg_ping' column.

        Returns:
            A new DataFrame containing the ping buckets.
        """
        logger.info("Service: Assigning ping buckets.")
        df_out = df.copy()
        if df_out.empty:
            df_out["ping_bucket"] = pd.Series(dtype=str)
            return df_out

        buckets = self.skill_engine.assign_ping_bucket(df_out)
        df_out["ping_bucket"] = buckets
        return df_out

    def generate_match_groups(
        self, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Runs the grouping engine to partition players.

        Args:
            df: Fully profiled career statistics DataFrame (with skill score,
                tier, and ping bucket columns).

        Returns:
            A tuple of (match_groups_df, unmatched_players_df).
        """
        logger.info("Service: Triggering matchmaking grouping engine.")
        return self.grouping_engine.generate_match_groups(df)

    def build(self, player_stats_df: pd.DataFrame) -> Dict[str, Any]:
        """Orchestrates the entire matchmaking recommendation pipeline.

        1. Calculates skill scores.
        2. Assigns skill tiers.
        3. Assigns ping buckets.
        4. Invokes grouping engine to form match groups.
        5. Compiles summary stats report.

        Args:
            player_stats_df: Career statistics DataFrame (Module 3 output).

        Returns:
            A dictionary containing:
            - "player_skill_df": Profiled player stats with skill/ping columns.
            - "match_groups_df": Generated recommended match groups.
            - "unmatched_players_df": Leftover players pool.
            - "summary_report": Diagnostic matchmaking metrics.
        """
        logger.info("Service: Initiating matchmaking build pipeline.")
        
        # 1. Skill Scores
        df_scored = self.calculate_skill_scores(player_stats_df)

        # 2. Skill Tiers
        df_tiered = self.assign_skill_tiers(df_scored)

        # 3. Ping Buckets
        player_skill_df = self.assign_ping_buckets(df_tiered)

        # 4. Grouping
        match_groups_df, unmatched_players_df = self.generate_match_groups(
            player_skill_df
        )

        # 5. Compile Summary Report
        total_players = len(player_skill_df)
        
        matched_players = int(
            match_groups_df["players"].str.len().sum()
            if not match_groups_df.empty
            else 0
        )
        unmatched_players = len(unmatched_players_df)
        groups_created = len(match_groups_df)

        regions_processed = (
            sorted(list(player_skill_df["region"].unique()))
            if not player_skill_df.empty
            else []
        )
        
        tier_distribution = (
            player_skill_df["skill_tier"].value_counts().to_dict()
            if not player_skill_df.empty
            else {}
        )

        summary_report = {
            "total_players": total_players,
            "matched_players": matched_players,
            "unmatched_players": unmatched_players,
            "groups_created": groups_created,
            "regions_processed": regions_processed,
            "tier_distribution": tier_distribution,
        }

        logger.info(
            f"Matchmaking pipeline finished. Created {groups_created} match groups. "
            f"Matched {matched_players} players, left {unmatched_players} players unmatched."
        )

        return {
            "player_skill_df": player_skill_df,
            "match_groups_df": match_groups_df,
            "unmatched_players_df": unmatched_players_df,
            "summary_report": summary_report,
        }
