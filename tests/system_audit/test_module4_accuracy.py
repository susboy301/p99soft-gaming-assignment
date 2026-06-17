"""Audit script for verifying Module 4 matchmaking skill tiering, group size, and uniqueness constraints."""

import json
import os
import sys
from typing import Dict, Any
import pandas as pd

from src.matchmaking.matchmaking_service import MatchmakingService
from src.matchmaking.matchmaking_models import MatchmakingConfig


def run_audit(output_dir: str = "outputs") -> dict:
    """Executes the Module 4 matchmaking accuracy audit.

    Args:
        output_dir: Directory where reports will be saved.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # 1. Create a deterministic set of players
    # Since skill tiering uses global quantiles:
    # - Bronze: bottom 20%
    # - Silver: 20-40%
    # - Gold: 40-60%
    # - Platinum: 60-80%
    # - Diamond: top 20%
    # If we have 55 players, we can have exactly 11 players in each tier.
    # Each tier will form 2 groups of 5 and leave 1 player unmatched.
    # Total groups = 10, total unmatched = 5.
    players_data = []
    
    # Tier 1 (Bronze): P_IND_01 to P_IND_11
    # skill_score = 400 * 0.7 + 100 * 0.3 = 310.0
    for i in range(1, 12):
        players_data.append((
            f"P_IND_{i:02d}", "India", 10, 500.0, 3.0, 3.0, 30.0, 100.0, 5000, 30, 800, 400.0
        ))
        
    # Tier 2 (Silver): P_IND_12 to P_IND_22
    # skill_score = 800 * 0.7 + 150 * 0.3 = 605.0
    for i in range(12, 23):
        players_data.append((
            f"P_IND_{i:02d}", "India", 10, 1000.0, 5.0, 3.0, 30.0, 150.0, 10000, 50, 1200, 800.0
        ))

    # Tier 3 (Gold): P_IND_23 to P_IND_33
    # skill_score = 1200 * 0.7 + 200 * 0.3 = 900.0
    for i in range(23, 34):
        players_data.append((
            f"P_IND_{i:02d}", "India", 10, 1500.0, 7.0, 3.0, 30.0, 200.0, 15000, 70, 1800, 1200.0
        ))

    # Tier 4 (Platinum): P_IND_34 to P_IND_44
    # skill_score = 1600 * 0.7 + 250 * 0.3 = 1195.0
    for i in range(34, 45):
        players_data.append((
            f"P_IND_{i:02d}", "India", 10, 2000.0, 9.0, 3.0, 30.0, 250.0, 20000, 90, 2400, 1600.0
        ))

    # Tier 5 (Diamond): P_IND_45 to P_IND_55
    # skill_score = 2000 * 0.7 + 300 * 0.3 = 1490.0
    for i in range(45, 56):
        players_data.append((
            f"P_IND_{i:02d}", "India", 10, 2500.0, 11.0, 3.0, 30.0, 300.0, 25000, 110, 3000, 2000.0
        ))
    
    df_players = pd.DataFrame(
        players_data,
        columns=[
            "player_id", "region", "matches_played", "avg_score", "avg_kills", "avg_deaths", 
            "avg_ping", "avg_efficiency_score", "total_score", "total_kills", "best_match_score", "leaderboard_score"
        ]
    )

    # 2. Build Matchmaking Recommendations
    try:
        config = MatchmakingConfig(group_size=5, season_id="audit_season")
        service = MatchmakingService(config=config)
        results = service.build(df_players)
        df_skill = results["player_skill_df"]
        df_groups = results["match_groups_df"]
        df_unmatched = results["unmatched_players_df"]
    except Exception as e:
        failures.append(f"Matchmaking build crashed: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Verify Skill Score Formula:
    # skill_score = leaderboard_score * 0.7 + avg_efficiency_score * 0.3
    # P_IND_55 skill score = 2000 * 0.7 + 300 * 0.3 = 1400 + 90 = 1490.0
    total_checks += 1
    p55_skill = df_skill[df_skill["player_id"] == "P_IND_55"]
    if not p55_skill.empty:
        skill_val = float(p55_skill.iloc[0]["skill_score"])
        if skill_val == 1490.0:
            passed_checks += 1
        else:
            failures.append(f"Player P_IND_55 skill score: expected 1490.0, got {skill_val}")
    else:
        failures.append("Player P_IND_55 missing from skill profiling output.")

    # Verify Ping Buckets
    # avg_ping = 30 -> "Low Ping" (<= 50)
    total_checks += 1
    if not p55_skill.empty:
        bucket = p55_skill.iloc[0]["ping_bucket"]
        if bucket == "Low Ping":
            passed_checks += 1
        else:
            failures.append(f"Player P_IND_55 ping bucket: expected 'Low Ping', got '{bucket}'")

    # Verify Groups Formed
    # Expected: 10 groups formed (2 groups in each of the 5 tiers)
    total_checks += 1
    if len(df_groups) == 10:
        passed_checks += 1
    else:
        failures.append(f"Match groups count: expected 10, got {len(df_groups)}")

    # Verify Group Size
    # Each group must contain exactly 5 players
    for idx, row in df_groups.iterrows():
        total_checks += 1
        group_players = row["players"]
        if len(group_players) == 5:
            passed_checks += 1
        else:
            failures.append(f"Group {row['group_id']} size: expected 5, got {len(group_players)}")

    # Verify Group Skill Variance Calculation
    # Since all players within each tier have identical stats, their skill scores are identical.
    # Thus variance must be exactly 0.0!
    for idx, row in df_groups.iterrows():
        total_checks += 1
        var = float(row["group_skill_variance"])
        if var == 0.0:
            passed_checks += 1
        else:
            failures.append(f"Group {row['group_id']} skill variance: expected 0.0, got {var}")

    # Verify Unmatched Player count
    # 55 players total. 10 groups of 5 = 50 matched. Leftovers = 5 unmatched.
    total_checks += 1
    if len(df_unmatched) == 5:
        passed_checks += 1
    else:
        failures.append(f"Unmatched leftovers count: expected 5, got {len(df_unmatched)}")

    # Verify Uniqueness Constraints:
    # 1. No player belongs to multiple groups
    # 2. Every matched player belongs to exactly one group
    total_checks += 1
    matched_player_ids = []
    has_duplicates = False
    for idx, row in df_groups.iterrows():
        for pid in row["players"]:
            if pid in matched_player_ids:
                has_duplicates = True
            matched_player_ids.append(pid)
            
    if not has_duplicates:
        passed_checks += 1
    else:
        failures.append("Overlap detected: some player IDs belong to multiple match groups.")

    # 3. No matched player is also in the unmatched pool
    total_checks += 1
    unmatched_player_ids = df_unmatched["player_id"].tolist()
    overlap = set(matched_player_ids).intersection(set(unmatched_player_ids))
    if not overlap:
        passed_checks += 1
    else:
        failures.append(f"Overlap detected: players present in both matched and unmatched sets: {overlap}")

    # 4. Matched + Unmatched equals total players
    total_checks += 1
    total_accounted = len(matched_player_ids) + len(unmatched_player_ids)
    if total_accounted == 55:
        passed_checks += 1
    else:
        failures.append(f"Accountability check: expected 55 total players, got {total_accounted}")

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
    with open(os.path.join(output_dir, "module4_audit.json"), "w") as f:
        json.dump(report, f, indent=4)

    return report


def test_module4_accuracy_pytest():
    """Pytest wrapper for Module 4 audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Module 4 audit failed: {results['failures']}"

