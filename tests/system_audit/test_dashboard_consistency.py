"""Audit script for verifying dashboard service outputs against raw source files."""

import json
import os
from typing import Dict, Any

import pandas as pd
import numpy as np

from streamlit_app.services.dashboard_service import get_dashboard_kpis, get_runtime_metrics
from streamlit_app.services.anomaly_service import get_policy_comparison, get_error_analysis, get_repeat_offenders
from streamlit_app.services.leaderboard_service import get_global_leaderboard
from streamlit_app.services.matchmaking_service import get_match_groups, get_unmatched_players, get_skill_tier_counts


def run_audit(output_dir: str = "outputs") -> dict:
    """Executes the Dashboard Consistency audit.

    Verifies dashboard service methods against raw file metrics.

    Args:
        output_dir: Directory containing source files.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # 1. Verify get_dashboard_kpis() against source files
    total_checks += 1
    try:
        kpis = get_dashboard_kpis(output_dir)
        
        # Load raw files
        raw_anomaly = load_json(output_dir, "anomaly_evaluation.json")
        raw_risk = load_csv(output_dir, "player_risk.csv")
        raw_leaderboard = load_csv(output_dir, "global_leaderboard.csv")
        raw_matchmaking = load_json(output_dir, "matchmaking_evaluation.json")
        raw_impact = load_json(output_dir, "policy_impact_analysis.json")
        
        # Expected KPI values
        exp_precision = raw_anomaly.get("precision", 0.0)
        exp_recall = raw_anomaly.get("recall", 0.0)
        exp_repeat = int(raw_risk["repeat_offender"].sum()) if not raw_risk.empty else 0
        exp_coverage = raw_matchmaking.get("match_rate", 0.0) * 100.0
        exp_banned = raw_impact.get("leaderboard_impact", {}).get("leaderboard_players_removed", 0)
        
        exp_top_player = "N/A"
        exp_top_score = 0.0
        if not raw_leaderboard.empty:
            exp_top_player = str(raw_leaderboard.iloc[0]["player_id"])
            exp_top_score = float(raw_leaderboard.iloc[0]["leaderboard_score"])

        # Check precision
        assert np.isclose(kpis["precision"], exp_precision)
        # Check recall
        assert np.isclose(kpis["recall"], exp_recall)
        # Check repeat offenders
        assert kpis["repeat_offenders"] == exp_repeat
        # Check matchmaking coverage
        assert np.isclose(kpis["matchmaking_coverage_percentage"], exp_coverage)
        # Check banned players removed
        assert kpis["leaderboard_players_removed"] == exp_banned
        # Check top player
        assert kpis["top_player_id"] == exp_top_player
        assert np.isclose(kpis["top_player_score"], exp_top_score)
        
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard KPIs do not match source files: {e}")
    except Exception as e:
        failures.append(f"Dashboard KPIs audit crashed: {e}")

    # 2. Verify get_runtime_metrics() against system_report.json
    total_checks += 1
    try:
        runtimes = get_runtime_metrics(output_dir)
        raw_report = load_json(output_dir, "system_report.json")
        exp_metrics = raw_report.get("execution_metrics", {})
        
        assert np.isclose(runtimes["Module 1 (Ingestion)"], exp_metrics.get("module_1_seconds", 0.0))
        assert np.isclose(runtimes["Module 2 (Anti-Cheat)"], exp_metrics.get("module_2_seconds", 0.0))
        assert np.isclose(runtimes["Module 3 (Leaderboard)"], exp_metrics.get("module_3_seconds", 0.0))
        assert np.isclose(runtimes["Module 4 (Matchmaking)"], exp_metrics.get("module_4_seconds", 0.0))
        assert np.isclose(runtimes["Total Pipeline Time"], exp_metrics.get("total_seconds", 0.0))
        
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard runtime metrics do not match system_report.json: {e}")
    except Exception as e:
        failures.append(f"Dashboard runtime audit crashed: {e}")

    # 3. Verify get_policy_comparison() against policy_comparison.json
    total_checks += 1
    try:
        policies = get_policy_comparison(output_dir)
        raw_compare = load_json(output_dir, "policy_comparison.json")
        assert len(policies) == len(raw_compare)
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard policy comparison size does not match policy_comparison.json: {e}")
    except Exception as e:
        failures.append(f"Dashboard policy comparison audit crashed: {e}")

    # 4. Verify get_error_analysis() against error_analysis.json
    total_checks += 1
    try:
        errors = get_error_analysis(output_dir)
        raw_errors = load_json(output_dir, "error_analysis.json")
        assert errors.get("total_false_negatives") == raw_errors.get("total_false_negatives")
        assert errors.get("total_false_positives") == raw_errors.get("total_false_positives")
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard error analysis does not match error_analysis.json: {e}")
    except Exception as e:
        failures.append(f"Dashboard error analysis audit crashed: {e}")

    # 5. Verify get_repeat_offenders() against player_risk.csv
    total_checks += 1
    try:
        cheaters = get_repeat_offenders(output_dir)
        raw_risk = load_csv(output_dir, "player_risk.csv")
        exp_cheaters = int(raw_risk["repeat_offender"].sum()) if not raw_risk.empty else 0
        assert len(cheaters) == exp_cheaters
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard repeat offenders list size does not match player_risk.csv: {e}")
    except Exception as e:
        failures.append(f"Dashboard repeat offenders list audit crashed: {e}")

    # 6. Verify get_match_groups() against match_groups.csv
    total_checks += 1
    try:
        groups = get_match_groups(output_dir)
        raw_groups = load_csv(output_dir, "match_groups.csv")
        assert len(groups) == len(raw_groups)
        passed_checks += 1
    except AssertionError as e:
        failures.append(f"Dashboard match groups count does not match match_groups.csv: {e}")
    except Exception as e:
        failures.append(f"Dashboard match groups count audit crashed: {e}")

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
    with open(os.path.join(output_dir, "dashboard_audit.json"), "w") as f:
        json.dump(report, f, indent=4)

    return report


# Helper loaders
def load_json(folder: str, filename: str) -> dict:
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_csv(folder: str, filename: str) -> pd.DataFrame:
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        return pd.DataFrame()
    return pd.read_csv(path)


def test_dashboard_consistency_pytest():
    """Pytest wrapper for Dashboard consistency audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Dashboard consistency audit failed: {results['failures']}"
