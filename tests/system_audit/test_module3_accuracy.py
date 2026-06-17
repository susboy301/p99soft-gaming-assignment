"""Audit script for verifying Module 3 leaderboard scoring, ranking, tie-breaking, and exclusions."""

import json
import os
from typing import Dict, Any
import pandas as pd

from src.leaderboard.leaderboard_service import LeaderboardService
from src.leaderboard.leaderboard_models import LeaderboardConfig


def run_audit(output_dir: str = "outputs") -> dict:
    """Executes the Module 3 leaderboard accuracy audit.

    Args:
        output_dir: Directory where reports will be saved.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # 1. Create a deterministic matches dataset
    # Columns: player_id, match_id, region, device, ping, score, kills, deaths, match_duration_seconds, efficiency_score
    # We will write 3 matches for P1, P2, P3, P4, P5, and 2 matches for P6.
    match_rows = [
        # P1 (India): 3 matches. Avg score=1000, avg_kills=10, avg_deaths=5, avg_ping=50. Score = 1400.
        ("P1", "M01", "India", "PC", 50, 1000, 10, 5, 300, 500),
        ("P1", "M02", "India", "PC", 50, 1000, 10, 5, 300, 500),
        ("P1", "M03", "India", "PC", 50, 1000, 10, 5, 300, 500),

        # P2 (India): 3 matches. Avg score=1100, avg_kills=8, avg_deaths=5, avg_ping=50. Score = 1400.
        # Ties P1 on score, but has lower kills (8 < 10). Should rank below P1.
        ("P2", "M01", "India", "PC", 50, 1100, 8, 5, 300, 500),
        ("P2", "M02", "India", "PC", 50, 1100, 8, 5, 300, 500),
        ("P2", "M03", "India", "PC", 50, 1100, 8, 5, 300, 500),

        # P3 (Europe): 3 matches. Avg score=1000, avg_kills=10, avg_deaths=5, avg_ping=50. Score = 1400.
        # Ranks in Europe region (Rank 1).
        ("P3", "M01", "Europe", "PC", 50, 1000, 10, 5, 300, 500),
        ("P3", "M02", "Europe", "PC", 50, 1000, 10, 5, 300, 500),
        ("P3", "M03", "Europe", "PC", 50, 1000, 10, 5, 300, 500),

        # P4 (India): 3 matches. Avg score=1020, avg_kills=10, avg_deaths=6, avg_ping=50. Score = 1400.
        # Ties P1 on score and kills, but has more deaths (6 > 5). Should rank below P1.
        ("P4", "M01", "India", "PC", 50, 1020, 10, 6, 300, 500),
        ("P4", "M02", "India", "PC", 50, 1020, 10, 6, 300, 500),
        ("P4", "M03", "India", "PC", 50, 1020, 10, 6, 300, 500),

        # P5 (India): 3 matches. High score (2000), but is a repeat offender!
        # Should be completely excluded from standings.
        ("P5", "M01", "India", "PC", 40, 2000, 20, 2, 300, 500),
        ("P5", "M02", "India", "PC", 40, 2000, 20, 2, 300, 500),
        ("P5", "M03", "India", "PC", 40, 2000, 20, 2, 300, 500),

        # P6 (India): 2 matches. Underplayed.
        # Should be filtered out by min_matches=3 filter.
        ("P6", "M01", "India", "PC", 50, 1500, 12, 4, 300, 500),
        ("P6", "M02", "India", "PC", 50, 1500, 12, 4, 300, 500),
    ]
    df_matches = pd.DataFrame(
        match_rows,
        columns=["player_id", "match_id", "region", "device", "ping", "score", "kills", "deaths", "match_duration_seconds", "efficiency_score"]
    )

    # Player Risk profiles
    # P5 is repeat_offender
    risk_rows = [
        ("P1", 3, 0, False),
        ("P2", 3, 0, False),
        ("P3", 3, 0, False),
        ("P4", 3, 0, False),
        ("P5", 3, 2, True),
        ("P6", 2, 0, False)
    ]
    df_risk = pd.DataFrame(
        risk_rows,
        columns=["player_id", "total_matches", "suspicious_matches", "repeat_offender"]
    )

    # 2. Build Leaderboard using Service
    try:
        config = LeaderboardConfig(min_matches=3, season_id="audit_season")
        service = LeaderboardService(config=config)
        results = service.build(df_matches, player_risk_df=df_risk)
        df_player_stats = results["player_stats_df"]
        df_global = results["global_leaderboard_df"]
        df_regional = results["regional_leaderboards"]
    except Exception as e:
        failures.append(f"Leaderboard build crashed: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Verify Leaderboard Score Calculation
    # P1 score = 1000 + 10*50 - 5*20 = 1400.
    total_checks += 1
    p1_stats = df_player_stats[df_player_stats["player_id"] == "P1"]
    if not p1_stats.empty:
        score_val = float(p1_stats.iloc[0]["leaderboard_score"])
        if score_val == 1400.0:
            passed_checks += 1
        else:
            failures.append(f"Player P1 score: expected 1400.0, got {score_val}")
    else:
        failures.append("Player P1 stats missing from aggregation output.")

    # Verify Repeat Offender Exclusion
    # P5 should NOT be in global leaderboard
    total_checks += 1
    if "P5" not in df_global["player_id"].values:
        passed_checks += 1
    else:
        failures.append("Repeat offender P5 was not filtered out of global standings.")

    # Verify Underplayed Player Exclusion
    # P6 should NOT be in global leaderboard
    total_checks += 1
    if "P6" not in df_global["player_id"].values:
        passed_checks += 1
    else:
        failures.append("Underplayed player P6 was not filtered out of global standings.")

    # Verify sorting and tie-breaking order:
    # Expected global ranks:
    # Rank 1: P1 (India, score=1400, kills=10, deaths=5) or P3 (Europe, score=1400, kills=10, deaths=5) - since they have identical tie-breakers, either is fine.
    # Rank 2: P1 or P3
    # Rank 3: P4 (India, score=1400, kills=10, deaths=6)
    # Rank 4: P2 (India, score=1400, kills=8, deaths=5)
    total_checks += 1
    if len(df_global) == 4:
        passed_checks += 1
    else:
        failures.append(f"Global leaderboard size: expected 4, got {len(df_global)}")

    # Check rank order manually
    expected_ranking = ["P1", "P3", "P4", "P2"] # P1 and P3 are interchangeable at index 0 and 1
    actual_ranking = df_global["player_id"].tolist()
    
    total_checks += 1
    # Check that P4 is behind P1 and P3, and P2 is behind P4
    try:
        idx_p1 = actual_ranking.index("P1")
        idx_p3 = actual_ranking.index("P3")
        idx_p4 = actual_ranking.index("P4")
        idx_p2 = actual_ranking.index("P2")
        
        # P4 must be below P1 and P3
        check_p4_below = idx_p4 > idx_p1 and idx_p4 > idx_p3
        # P2 must be below P4
        check_p2_below = idx_p2 > idx_p4
        
        if check_p4_below and check_p2_below:
            passed_checks += 1
        else:
            failures.append(
                f"Tie-breaking order failed. Actual order: {actual_ranking}, "
                f"expected P1/P3 before P4, and P4 before P2."
            )
    except Exception as e:
        failures.append(f"Ranking checks crashed: {e}")

    # Verify Regional Leaderboards
    total_checks += 1
    if "India" in df_regional and "Europe" in df_regional:
        passed_checks += 1
    else:
        failures.append(f"Regional standings keys missing: {list(df_regional.keys())}")

    # Top player check
    total_checks += 1
    top_player = df_global.iloc[0]["player_id"]
    if top_player in ["P1", "P3"]:
        passed_checks += 1
    else:
        failures.append(f"Top player: expected 'P1' or 'P3', got '{top_player}'")

    status = "PASS" if not failures else "FAIL"
    report = {
        "status": status,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": len(failures),
        "failures": failures
    }

    # Save to JSON
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "module3_audit.json"), "w") as f:
        json.dump(report, f, indent=4)

    return report


def test_module3_accuracy_pytest():
    """Pytest wrapper for Module 3 audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Module 3 audit failed: {results['failures']}"
