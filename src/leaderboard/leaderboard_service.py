"""Leaderboard Service coordinating player career stats aggregations and rankings."""

import logging
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from .exceptions import LeaderboardError
from .leaderboard_models import LeaderboardConfig
from .aggregation import PlayerStatsAggregator
from .ranking_engine import RankingEngine

logger = logging.getLogger(__name__)


class LeaderboardService:
    """Orchestrates aggregation, ranking, and regional breakdowns of player telemetry."""

    def __init__(self, config: Optional[LeaderboardConfig] = None) -> None:
        """Initializes the LeaderboardService.

        Args:
            config: Optional LeaderboardConfig configuration settings.
        """
        self.config = config if config is not None else LeaderboardConfig()
        self.aggregator = PlayerStatsAggregator()
        self.ranking_engine = RankingEngine(
            kill_weight=self.config.kill_weight,
            death_weight=self.config.death_weight,
        )
        logger.info(
            f"LeaderboardService initialized for season: '{self.config.season_id}'."
        )

    def aggregate_players(self, clean_matches_df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates player metrics across all clean matches.

        Args:
            clean_matches_df: DataFrame of verified clean match records.

        Returns:
            DataFrame containing aggregated player statistics.
        """
        logger.info("Service: Running player aggregation.")
        return self.aggregator.aggregate(clean_matches_df)

    def calculate_scores(self, player_stats_df: pd.DataFrame) -> pd.DataFrame:
        """Calculates leaderboard scores for the aggregated player statistics.

        Args:
            player_stats_df: Aggregated player statistics DataFrame.

        Returns:
            A new DataFrame containing the scores.
        """
        logger.info("Service: Calculating career leaderboard scores.")
        df_scored = player_stats_df.copy()
        if df_scored.empty:
            df_scored["leaderboard_score"] = pd.Series(dtype=float)
            return df_scored

        scores = self.ranking_engine.calculate_leaderboard_score(df_scored)
        df_scored["leaderboard_score"] = scores
        return df_scored

    def generate_global_leaderboard(self, scored_df: pd.DataFrame) -> pd.DataFrame:
        """Generates the official global leaderboard.

        Args:
            scored_df: Scored player statistics DataFrame (repeat offenders already filtered).

        Returns:
            Ranked global leaderboard DataFrame.
        """
        logger.info("Service: Generating global leaderboard standings.")
        return self.ranking_engine.rank_players(scored_df, self.config.min_matches)

    def generate_region_leaderboards(
        self, scored_df: pd.DataFrame
    ) -> Dict[str, pd.DataFrame]:
        """Generates separate regional leaderboards.

        Args:
            scored_df: Scored player statistics DataFrame (repeat offenders already filtered).

        Returns:
            A dictionary mapping region names to ranked leaderboards.
        """
        logger.info("Service: Generating region-wise leaderboards.")
        regional_leaderboards = {}
        if scored_df.empty:
            return regional_leaderboards

        # Get unique regions
        regions = scored_df["region"].unique()
        for region in regions:
            region_name = str(region)
            logger.info(f"Processing region leaderboard for: '{region_name}'")
            region_players = scored_df[scored_df["region"] == region].copy()
            
            # Rank within region
            region_ranks = self.ranking_engine.rank_players(
                region_players, self.config.min_matches
            )
            regional_leaderboards[region_name] = region_ranks

        return regional_leaderboards

    def generate_top_players_report(
        self,
        global_leaderboard_df: pd.DataFrame,
        regional_leaderboards: Dict[str, pd.DataFrame],
        top_n: int = 10,
    ) -> Dict[str, Any]:
        """Compiles a report showing the top N players globally and regionally.

        Args:
            global_leaderboard_df: Ranked global standings.
            regional_leaderboards: Dictionary of regional standings.
            top_n: Number of leading standings to extract.

        Returns:
            A dictionary containing the report breakdowns.
        """
        logger.info(f"Service: Compiling Top {top_n} Players report.")
        top_global = global_leaderboard_df.head(top_n).copy()
        top_regional = {
            region: r_df.head(top_n).copy()
            for region, r_df in regional_leaderboards.items()
        }

        return {"top_global": top_global, "top_regional": top_regional}

    def build(
        self, clean_matches_df: pd.DataFrame, player_risk_df: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """Orchestrates the entire leaderboard building pipeline.

        1. Aggregates clean telemetry by player.
        2. Calculates leaderboard scores.
        3. Identifies and filters out repeat offender cheaters (if risk profiles provided).
        4. Applies minimum match requirements to generate global and regional leaderboards.
        5. Generates the final metrics dashboard.

        Args:
            clean_matches_df: DataFrame of verified clean match telemetry.
            player_risk_df: Optional DataFrame of player risk profiles.

        Returns:
            A dictionary containing:
            - "player_stats_df": Career stats for ALL players.
            - "global_leaderboard_df": Ranked global standings of eligible players.
            - "regional_leaderboards": Dictionary of regional ranked standings.
            - "summary_report": Career statistics summary metrics.
        """
        logger.info("Service: Initiating leaderboard build pipeline.")
        
        # 1. Aggregate career telemetry
        player_stats_df = self.aggregate_players(clean_matches_df)

        # 2. Score career metrics
        scored_df = self.calculate_scores(player_stats_df)

        # 3. Handle repeat cheaters
        repeat_offender_ids = set()
        if player_risk_df is not None and not player_risk_df.empty:
            cheaters = player_risk_df[player_risk_df["repeat_offender"]]
            repeat_offender_ids = set(cheaters["player_id"].unique())
            logger.info(f"Identified {len(repeat_offender_ids)} repeat offenders to exclude.")

        # Filter out repeat offenders from official ranking standings
        active_rank_pool = scored_df[~scored_df["player_id"].isin(repeat_offender_ids)].copy()

        # Count repeat offenders who had clean matches but were banned from rankings
        # (Must have played at least one clean match to be aggregated)
        cheaters_excluded_count = int(
            scored_df["player_id"].isin(repeat_offender_ids).sum()
        )

        # 4. Generate official global and regional leaderboards
        global_leaderboard_df = self.generate_global_leaderboard(active_rank_pool)
        regional_leaderboards = self.generate_region_leaderboards(active_rank_pool)

        # 5. Compile Summary Report
        total_players = len(scored_df)
        eligible_players = len(global_leaderboard_df)
        excluded_players = total_players - eligible_players

        unique_regions = (
            sorted(list(scored_df["region"].unique()))
            if not scored_df.empty
            else []
        )

        # Top player details
        top_player = None
        top_score = 0.0
        if not global_leaderboard_df.empty:
            # First row in global leaderboard represents Rank 1
            top_row = global_leaderboard_df.iloc[0]
            top_player = str(top_row["player_id"])
            top_score = float(top_row["leaderboard_score"])

        summary_report = {
            "total_players": total_players,
            "eligible_players": eligible_players,
            "excluded_players": excluded_players,
            "repeat_offenders_excluded": cheaters_excluded_count,
            "regions_processed": unique_regions,
            "top_player": top_player,
            "top_score": top_score,
        }

        logger.info(
            f"Leaderboard build complete. Ranked {eligible_players} players globally. "
            f"Banned {cheaters_excluded_count} cheaters from rankings. "
            f"Top score: {top_score:.2f} by player '{top_player}'."
        )

        return {
            "player_stats_df": scored_df,
            "global_leaderboard_df": global_leaderboard_df,
            "regional_leaderboards": regional_leaderboards,
            "summary_report": summary_report,
        }
