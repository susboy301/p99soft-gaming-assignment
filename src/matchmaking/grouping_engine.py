"""Grouping engine executing priority-based matchmaking calculations."""

import logging
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

from .exceptions import GroupingError

logger = logging.getLogger(__name__)


class GroupingEngine:
    """Executes the matchmaking grouping algorithm based on region, tier, ping, and skill."""

    def __init__(self, group_size: int = 5) -> None:
        """Initializes the GroupingEngine.

        Args:
            group_size: Recommended number of players per group.
        """
        self.group_size = group_size
        logger.info(f"GroupingEngine initialized with group_size={group_size}.")

    def generate_match_groups(
        self, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Generates matchmaking groups and lists unmatched players.

        Algorithm:
        1. Partition players by region and skill_tier.
        2. Inside each partition, group by ping_bucket.
        3. Sort by skill_score within subpartitions.
        4. Form complete groups of size N.
        5. Collect leftovers.
        6. Merge leftovers within the same region + skill tier.
        7. Create additional groups if possible.
        8. Remaining players become unmatched.

        Args:
            df: DataFrame containing player profiles (needs player_id, region,
                skill_tier, ping_bucket, skill_score, avg_ping).

        Returns:
            A tuple of:
            1. match_groups_df: Columns [group_id, region, skill_tier, players,
               average_skill_score, average_ping, group_skill_variance]
            2. unmatched_players_df: Columns [player_id, reason]

        Raises:
            GroupingError: If grouping calculations fail.
        """
        logger.info(f"Starting grouping algorithm on {len(df)} players.")
        if df.empty:
            logger.warning("Attempted to generate groups from empty DataFrame.")
            return (
                pd.DataFrame(
                    columns=[
                        "group_id",
                        "region",
                        "skill_tier",
                        "players",
                        "average_skill_score",
                        "average_ping",
                        "group_skill_variance",
                    ]
                ),
                pd.DataFrame(columns=["player_id", "reason"]),
            )

        # Verify required columns are present
        required = [
            "player_id",
            "region",
            "skill_tier",
            "ping_bucket",
            "skill_score",
            "avg_ping",
        ]
        missing = [col for col in required if col not in df.columns]
        if missing:
            msg = f"Missing required columns for grouping: {missing}"
            logger.error(msg)
            raise GroupingError(msg)

        try:
            groups_list = []
            unmatched_list = []
            group_counter = 1

            # 1. Partition players by region and skill_tier
            partitions = df.groupby(["region", "skill_tier"])

            for (region, skill_tier), partition_df in partitions:
                logger.info(
                    f"Processing partition: region='{region}', tier='{skill_tier}' "
                    f"with {len(partition_df)} players."
                )

                leftovers_df_list = []

                # 2. Inside each partition, group by ping_bucket
                ping_groups = partition_df.groupby("ping_bucket")

                for ping_bucket, ping_df in ping_groups:
                    # 3. Sort by skill_score
                    # We copy and sort by skill_score ascending to group closest players
                    ping_sorted = ping_df.sort_values("skill_score").copy()
                    
                    # 4. Form complete groups of size N
                    num_groups = len(ping_sorted) // self.group_size
                    
                    for i in range(num_groups):
                        start_idx = i * self.group_size
                        end_idx = start_idx + self.group_size
                        group_players = ping_sorted.iloc[start_idx:end_idx]

                        # Calculate group statistics
                        players_ids = group_players["player_id"].tolist()
                        avg_skill = float(group_players["skill_score"].mean())
                        avg_ping = float(group_players["avg_ping"].mean())
                        
                        # Calculate sample variance. If N=1 (trivial), var is 0.
                        if self.group_size > 1:
                            skill_variance = float(group_players["skill_score"].var(ddof=1))
                            if np.isnan(skill_variance):
                                skill_variance = 0.0
                        else:
                            skill_variance = 0.0

                        groups_list.append({
                            "group_id": f"G_{group_counter:03d}",
                            "region": region,
                            "skill_tier": skill_tier,
                            "players": players_ids,
                            "average_skill_score": avg_skill,
                            "average_ping": avg_ping,
                            "group_skill_variance": skill_variance,
                        })
                        group_counter += 1

                    # 5. Collect leftovers
                    leftover_start = num_groups * self.group_size
                    if leftover_start < len(ping_sorted):
                        leftovers_df_list.append(ping_sorted.iloc[leftover_start:])

                # 6. Merge leftovers within the same region + skill tier
                if leftovers_df_list:
                    region_tier_leftovers = pd.concat(leftovers_df_list)
                    
                    # Sort merged leftovers by skill_score
                    leftovers_sorted = region_tier_leftovers.sort_values("skill_score").copy()

                    # 7. Create additional groups if possible
                    num_extra_groups = len(leftovers_sorted) // self.group_size

                    for i in range(num_extra_groups):
                        start_idx = i * self.group_size
                        end_idx = start_idx + self.group_size
                        group_players = leftovers_sorted.iloc[start_idx:end_idx]

                        players_ids = group_players["player_id"].tolist()
                        avg_skill = float(group_players["skill_score"].mean())
                        avg_ping = float(group_players["avg_ping"].mean())
                        
                        if self.group_size > 1:
                            skill_variance = float(group_players["skill_score"].var(ddof=1))
                            if np.isnan(skill_variance):
                                skill_variance = 0.0
                        else:
                            skill_variance = 0.0

                        groups_list.append({
                            "group_id": f"G_{group_counter:03d}",
                            "region": region,
                            "skill_tier": skill_tier,
                            "players": players_ids,
                            "average_skill_score": avg_skill,
                            "average_ping": avg_ping,
                            "group_skill_variance": skill_variance,
                        })
                        group_counter += 1

                    # 8. Remaining players become unmatched
                    unmatched_start = num_extra_groups * self.group_size
                    if unmatched_start < len(leftovers_sorted):
                        final_leftovers = leftovers_sorted.iloc[unmatched_start:]
                        for _, row in final_leftovers.iterrows():
                            unmatched_list.append({
                                "player_id": str(row["player_id"]),
                                "reason": "Insufficient players in region and tier",
                            })
                else:
                    logger.info(f"No leftovers to merge for partition: region={region}, tier={skill_tier}")

            # Construct output dataframes
            if groups_list:
                match_groups_df = pd.DataFrame(groups_list)
            else:
                match_groups_df = pd.DataFrame(
                    columns=[
                        "group_id",
                        "region",
                        "skill_tier",
                        "players",
                        "average_skill_score",
                        "average_ping",
                        "group_skill_variance",
                    ]
                )

            if unmatched_list:
                unmatched_players_df = pd.DataFrame(unmatched_list)
            else:
                unmatched_players_df = pd.DataFrame(columns=["player_id", "reason"])

            logger.info(
                f"Matchmaking grouping completed: created {len(match_groups_df)} groups. "
                f"Left {len(unmatched_players_df)} players unmatched."
            )
            return match_groups_df, unmatched_players_df

        except Exception as e:
            msg = f"Failed to group players: {str(e)}"
            logger.error(msg, exc_info=True)
            raise GroupingError(msg) from e
