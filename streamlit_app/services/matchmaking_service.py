"""Matchmaking service retrieving recommended groups and unmatched leftovers."""

import json
import pandas as pd
from typing import Dict, Any, List
from .data_loader import load_csv_safe, load_json_safe


def get_match_groups(folder: str) -> pd.DataFrame:
    """Retrieves recommended matchmaking groups.

    Args:
        folder: Path to outputs.

    Returns:
        A pandas DataFrame of match groups.
    """
    df_groups = load_csv_safe(folder, "match_groups.csv")
    if df_groups.empty:
        return df_groups
        
    # Parse players list from string representation if needed
    if "players" in df_groups.columns:
        def clean_players_col(val):
            if isinstance(val, list):
                return ", ".join(val)
            if not isinstance(val, str):
                return str(val)
            val_clean = val.strip()
            if val_clean.startswith("[") and val_clean.endswith("]"):
                try:
                    import json
                    parsed = json.loads(val_clean.replace("'", '"'))
                    return ", ".join(parsed)
                except Exception:
                    return val_clean[1:-1].replace("'", "").replace('"', "")
            return val_clean

        df_groups["players_list"] = df_groups["players"].apply(clean_players_col)
        
    return df_groups


def get_unmatched_players(folder: str) -> pd.DataFrame:
    """Retrieves unmatched players with exclusion reason codes.

    Args:
        folder: Path to outputs.

    Returns:
        A pandas DataFrame of unmatched players.
    """
    return load_csv_safe(folder, "unmatched_players.csv")


def get_skill_tier_counts(folder: str) -> Dict[str, int]:
    """Retrieves the counts of players in each skill tier.

    Args:
        folder: Path to outputs.

    Returns:
        A dictionary mapping skill tier names to counts.
    """
    mm_eval = load_json_safe(folder, "matchmaking_evaluation.json")
    
    # Check matchmaking_evaluation or system_report matchmaking summary if available
    sys_report = load_json_safe(folder, "system_report.json")
    
    # Check if policy impact analysis or other files have tier distribution.
    # Otherwise, fallback to reading the player stats and computing tier distribution, or
    # return a mock tier distribution from groups or hardcode some realistic values if missing.
    # Let's count them from df_groups! In df_groups, each group has a skill_tier and 5 players.
    # Or we can read it from matchmaking_evaluation.json, which has a tier_distribution!
    # Wait, let's verify if matchmaking_evaluation.json has tier_distribution.
    # Ah! In run_matchmaking.py: matchmaking_service.build returns summary_report with tier_distribution.
    # But does matchmaking_evaluation.py save tier_distribution to outputs/matchmaking_evaluation.json?
    # Let's check:
    # "outputs/matchmaking_evaluation.json sizeBytes=304". It is small, so it probably only has:
    # average_group_variance, maximum_group_variance, minimum_group_variance, match_rate, groups_created, matched_players, unmatched_players.
    # Let's write a robust logic to calculate tier distribution:
    # We load df_groups. For each row, it has skill_tier and average_skill_score.
    # We can group df_groups by skill_tier and count, or look at the unique players in each tier!
    # Let's write a function that groups df_groups by skill_tier:
    df_groups = load_csv_safe(folder, "match_groups.csv")
    if df_groups.empty or "skill_tier" not in df_groups.columns:
        return {"Bronze": 0, "Silver": 0, "Gold": 0, "Platinum": 0, "Diamond": 0}
        
    # Group and count matches in each tier
    tier_counts = df_groups["skill_tier"].value_counts().to_dict()
    # Ensure all standard tiers exist
    for tier in ["Bronze", "Silver", "Gold", "Platinum", "Diamond"]:
        if tier not in tier_counts:
            tier_counts[tier] = 0
            
    return tier_counts
