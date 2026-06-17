"""Audit script for verifying database row consistency against generated CSV outputs."""

import json
import os
from typing import Dict, Any
import pandas as pd

from src.database.db import DatabaseManager


def run_audit(output_dir: str = "outputs") -> dict:
    """Executes the Database Consistency audit.

    Loads generated CSVs, queries the DB, and compares row counts.

    Args:
        output_dir: Directory containing CSVs.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # 1. Load CSVs
    clean_path = os.path.join(output_dir, "clean_matches.csv")
    suspicious_path = os.path.join(output_dir, "suspicious_matches.csv")
    player_risk_path = os.path.join(output_dir, "player_risk.csv")
    leaderboard_path = os.path.join(output_dir, "global_leaderboard.csv")
    match_groups_path = os.path.join(output_dir, "match_groups.csv")

    for path in [clean_path, suspicious_path, player_risk_path, leaderboard_path, match_groups_path]:
        if not os.path.exists(path):
            failures.append(f"Required CSV file not found: '{path}'")
            return {
                "status": "FAIL",
                "total_checks": 1,
                "passed_checks": 0,
                "failed_checks": 1,
                "failures": failures
            }

    try:
        df_clean = pd.read_csv(clean_path)
        df_susp = pd.read_csv(suspicious_path)
        df_risk = pd.read_csv(player_risk_path)
        df_leaderboard = pd.read_csv(leaderboard_path)
        df_groups = pd.read_csv(match_groups_path)
    except Exception as e:
        failures.append(f"Failed to load CSV files: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Expected counts from CSVs:
    # matches: clean matches count
    # anomaly_results: clean + suspicious matches count
    # player_risk_profiles: risk profiles count
    # leaderboard_results: global standings count
    # matchmaking_groups: match groups count
    expected_counts = {
        "matches": len(df_clean),
        "anomaly_results": len(df_clean) + len(df_susp),
        "player_risk_profiles": len(df_risk),
        "leaderboard_results": len(df_leaderboard),
        "matchmaking_groups": len(df_groups)
    }

    # 2. Connect to Database and Query Table Counts
    try:
        db_manager = DatabaseManager()
        db_counts = db_manager.get_table_counts()
    except Exception as e:
        failures.append(f"Database connection or querying failed: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Compare counts
    for table, expected_val in expected_counts.items():
        total_checks += 1
        db_val = db_counts.get(table, 0)
        
        if db_val == expected_val:
            passed_checks += 1
        else:
            failures.append(
                f"Table '{table}' count mismatch: database contains {db_val} rows, "
                f"CSV output contains {expected_val} rows."
            )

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
    with open(os.path.join(output_dir, "database_audit.json"), "w") as f:
        json.dump(report, f, indent=4)

    return report


def test_database_consistency_pytest():
    """Pytest wrapper for Database consistency audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Database consistency audit failed: {results['failures']}"
