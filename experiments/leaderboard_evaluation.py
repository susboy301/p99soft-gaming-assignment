"""Leaderboard evaluation module."""

import json
import logging
import os
from typing import Dict, Any, List
import pandas as pd

logger = logging.getLogger(__name__)


def evaluate_leaderboards(
    global_leaderboard_unfiltered: pd.DataFrame,
    global_leaderboard_filtered: pd.DataFrame,
    output_dir: str = "outputs"
) -> Dict[str, Any]:
    """Evaluates the impact of anti-cheat bans on the leaderboard.

    Compares global top 10 standings with and without cheater exclusions.

    Args:
        global_leaderboard_unfiltered: Global leaderboard without repeat offender filtering.
        global_leaderboard_filtered: Official global leaderboard (with repeat offender filtering).
        output_dir: Directory where the evaluation JSON report will be saved.

    Returns:
        A dictionary containing the evaluation results.
    """
    logger.info("Evaluating leaderboard cheater exclusions.")

    # Get top 10 players
    unfiltered_top_10_df = global_leaderboard_unfiltered.head(10)
    filtered_top_10_df = global_leaderboard_filtered.head(10)

    unfiltered_top_10 = []
    for _, row in unfiltered_top_10_df.iterrows():
        unfiltered_top_10.append({
            "player_id": str(row["player_id"]),
            "rank": int(row["rank"]),
            "leaderboard_score": float(row["leaderboard_score"])
        })

    filtered_top_10 = []
    for _, row in filtered_top_10_df.iterrows():
        filtered_top_10.append({
            "player_id": str(row["player_id"]),
            "rank": int(row["rank"]),
            "leaderboard_score": float(row["leaderboard_score"])
        })

    unfiltered_player_ids = [p["player_id"] for p in unfiltered_top_10]
    filtered_player_ids = [p["player_id"] for p in filtered_top_10]

    # Identify removed players: in unfiltered top 10 but not in filtered top 10
    removed_suspicious_players = [p for p in unfiltered_player_ids if p not in filtered_player_ids]

    evaluation_report = {
        "unfiltered_top_10": unfiltered_top_10,
        "filtered_top_10": filtered_top_10,
        "removed_suspicious_players": removed_suspicious_players,
        "total_removed_from_top_10": len(removed_suspicious_players)
    }

    # Save to JSON
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "leaderboard_evaluation.json")
    with open(output_path, "w") as f:
        json.dump(evaluation_report, f, indent=4)

    logger.info(f"Leaderboard evaluation report saved to {output_path}")
    logger.info(f"Leaderboard metrics: Removed suspicious players from top 10 = {removed_suspicious_players}")
    return evaluation_report
