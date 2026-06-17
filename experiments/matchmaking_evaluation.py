"""Matchmaking evaluation module."""

import json
import logging
import os
from typing import Dict, Any
import pandas as pd

logger = logging.getLogger(__name__)


def evaluate_matchmaking(
    match_groups_df: pd.DataFrame,
    unmatched_players_df: pd.DataFrame,
    output_dir: str = "outputs"
) -> Dict[str, Any]:
    """Evaluates the matchmaking quality.

    Computes group variance statistics and player matching rates.

    Args:
        match_groups_df: DataFrame containing formed match groups.
        unmatched_players_df: DataFrame containing unmatched players.
        output_dir: Directory where the evaluation JSON report will be saved.

    Returns:
        A dictionary containing the evaluation metrics.
    """
    logger.info("Evaluating matchmaking recommendations.")

    groups_created = len(match_groups_df)
    
    # Calculate total matched players
    if not match_groups_df.empty and "players" in match_groups_df.columns:
        # players column could be JSON string or list.
        # Let's count them safely.
        first_val = match_groups_df["players"].iloc[0]
        if isinstance(first_val, list):
            matched_players = int(match_groups_df["players"].apply(len).sum())
        elif isinstance(first_val, str):
            try:
                matched_players = int(match_groups_df["players"].apply(lambda x: len(json.loads(x))).sum())
            except Exception:
                # Fallback to splitting if it's a comma-separated list
                matched_players = int(match_groups_df["players"].apply(lambda x: len(x.split(","))).sum())
        else:
            matched_players = 0
    else:
        matched_players = 0

    unmatched_players = len(unmatched_players_df)
    total_pool_players = matched_players + unmatched_players

    match_rate = float(matched_players / total_pool_players) if total_pool_players > 0 else 0.0

    if not match_groups_df.empty and "group_skill_variance" in match_groups_df.columns:
        avg_variance = float(match_groups_df["group_skill_variance"].mean())
        max_variance = float(match_groups_df["group_skill_variance"].max())
        min_variance = float(match_groups_df["group_skill_variance"].min())
    else:
        avg_variance = 0.0
        max_variance = 0.0
        min_variance = 0.0

    evaluation_report = {
        "groups_created": groups_created,
        "matched_players": matched_players,
        "unmatched_players": unmatched_players,
        "total_pool_players": total_pool_players,
        "match_rate": match_rate,
        "average_group_variance": avg_variance,
        "maximum_group_variance": max_variance,
        "minimum_group_variance": min_variance
    }

    # Save to JSON
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "matchmaking_evaluation.json")
    with open(output_path, "w") as f:
        json.dump(evaluation_report, f, indent=4)

    logger.info(f"Matchmaking evaluation report saved to {output_path}")
    logger.info(f"Matchmaking metrics: Match Rate={match_rate:.4f}, Avg Variance={avg_variance:.4f}")
    return evaluation_report
