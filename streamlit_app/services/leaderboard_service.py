"""Leaderboard service loading rankings and player stats."""

import pandas as pd
from typing import Dict, Any, List
from .data_loader import load_csv_safe


def get_global_leaderboard(folder: str, region_filter: str = "All") -> pd.DataFrame:
    """Retrieves ranked player standings, optionally filtered by region.

    Args:
        folder: Path to outputs.
        region_filter: Specific region name, or 'All'.

    Returns:
        A pandas DataFrame of rankings.
    """
    df_board = load_csv_safe(folder, "global_leaderboard.csv")
    if df_board.empty:
        return df_board
        
    if region_filter != "All" and "region" in df_board.columns:
        df_board = df_board[df_board["region"] == region_filter].copy()
        # Re-index rank if filtered, or keep original rank?
        # Let's keep original rank to show their global rank standing!
        
    return df_board


def get_available_regions(folder: str) -> List[str]:
    """Retrieves all distinct region names from the standings.

    Args:
        folder: Path to outputs.

    Returns:
        A list of region strings.
    """
    df_board = load_csv_safe(folder, "global_leaderboard.csv")
    if df_board.empty or "region" not in df_board.columns:
        return ["All"]
    regions = sorted(df_board["region"].dropna().unique().tolist())
    return ["All"] + regions


def search_player_stats(folder: str, player_id: str) -> Dict[str, Any]:
    """Finds a player's stats by player_id.

    Args:
        folder: Path to outputs.
        player_id: Player ID to search.

    Returns:
        Dictionary of stats or empty dict.
    """
    df_stats = load_csv_safe(folder, "player_stats.csv")
    if df_stats.empty or "player_id" not in df_stats.columns:
        return {}
        
    df_player = df_stats[df_stats["player_id"].astype(str).str.strip() == player_id.strip()]
    if df_player.empty:
        return {}
        
    return df_player.iloc[0].to_dict()
