"""Dashboard service aggregating high-level system KPIs and pipeline runtimes."""

import os
from typing import Dict, Any
from .data_loader import load_csv_safe, load_json_safe


def get_dashboard_kpis(folder: str) -> Dict[str, Any]:
    """Retrieves standard business KPIs from the loaded reports.

    Args:
        folder: Path to the selected outputs folder.

    Returns:
        A dictionary of KPI names and values.
    """
    # 1. Anomaly metrics
    anomaly_eval = load_json_safe(folder, "anomaly_evaluation.json")
    precision = anomaly_eval.get("precision", 0.0)
    recall = anomaly_eval.get("recall", 0.0)

    # 2. Banned cheaters
    player_risk = load_csv_safe(folder, "player_risk.csv")
    repeat_offenders = 0
    if not player_risk.empty and "repeat_offender" in player_risk.columns:
        repeat_offenders = int(player_risk["repeat_offender"].sum())

    # 3. Matchmaking Coverage
    mm_eval = load_json_safe(folder, "matchmaking_evaluation.json")
    # match_rate is a decimal (e.g. 0.9960). Return percentage.
    matchmaking_coverage = mm_eval.get("match_rate", 0.0) * 100.0

    # 4. Leaderboard players removed
    impact_eval = load_json_safe(folder, "policy_impact_analysis.json")
    leaderboard_removed = impact_eval.get("leaderboard_impact", {}).get("leaderboard_players_removed", 0)

    # 5. Top Player details
    global_leaderboard = load_csv_safe(folder, "global_leaderboard.csv")
    top_player = "N/A"
    top_score = 0.0
    if not global_leaderboard.empty:
        # First row is Rank 1
        top_row = global_leaderboard.iloc[0]
        if "player_id" in top_row:
            top_player = str(top_row["player_id"])
        if "leaderboard_score" in top_row:
            top_score = float(top_row["leaderboard_score"])

    # 6. Row counts summary
    raw_df = load_csv_safe(folder, "raw_data.csv")
    total_matches = len(raw_df) if not raw_df.empty else 0

    return {
        "precision": precision,
        "recall": recall,
        "repeat_offenders": repeat_offenders,
        "matchmaking_coverage_percentage": matchmaking_coverage,
        "leaderboard_players_removed": leaderboard_removed,
        "top_player_id": top_player,
        "top_player_score": top_score,
        "total_matches": total_matches
    }


def get_runtime_metrics(folder: str) -> Dict[str, float]:
    """Retrieves pipeline runtime execution times.

    Args:
        folder: Path to outputs.

    Returns:
        A dictionary mapping module names to runtime in seconds.
    """
    sys_report = load_json_safe(folder, "system_report.json")
    metrics = sys_report.get("execution_metrics", {})
    return {
        "Module 1 (Ingestion)": metrics.get("module_1_seconds", 0.0),
        "Module 2 (Anti-Cheat)": metrics.get("module_2_seconds", 0.0),
        "Module 3 (Leaderboard)": metrics.get("module_3_seconds", 0.0),
        "Module 4 (Matchmaking)": metrics.get("module_4_seconds", 0.0),
        "Total Pipeline Time": metrics.get("total_seconds", 0.0),
    }
