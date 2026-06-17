"""Audit script for verifying Module 2 anomaly detection logic and rule trigger accuracy."""

import json
import os
from typing import Dict, Any
import pandas as pd

from src.anomaly_detection.detector import AnomalyDetector
from src.data_ingestion.feature_engineering import engineer_derived_features


def run_audit(output_dir: str = "outputs") -> dict:
    """Executes the Module 2 anti-cheat logic audit.

    Args:
        output_dir: Directory where reports will be saved.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # 1. Prepare deterministic input samples (7 triggering, 7 non-triggering)
    # columns: player_id, match_id, region, device, ping, score, kills, deaths, match_duration_seconds
    rows = [
        # Rule 1: impossible_score
        ("P1_T", "M01_T", "India", "Android", 50, 55000, 10, 5, 600), # Trigger: score=55000 > 50000 (also triggers Rule 4)
        ("P1_N", "M01_N", "India", "Android", 50, 45000, 10, 5, 600), # Normal

        # Rule 2: impossible_kills
        ("P2_T", "M02_T", "India", "Android", 50, 5000, 120, 5, 600), # Trigger: kills=120 > 100
        ("P2_N", "M02_N", "India", "Android", 50, 5000, 80, 5, 600),  # Normal

        # Rule 3: unrealistic_kill_rate (KPM > 15)
        ("P3_T", "M03_T", "India", "Android", 50, 2000, 90, 5, 300),  # Trigger: KPM = 90 / 5 = 18 > 15
        ("P3_N", "M03_N", "India", "Android", 50, 2000, 50, 5, 300),  # Normal (KPM = 10)

        # Rule 4: unrealistic_score_rate (SPM > 5000)
        ("P4_T", "M04_T", "India", "Android", 50, 30000, 10, 5, 300), # Trigger: SPM = 30000 / 5 = 6000 > 5000
        ("P4_N", "M04_N", "India", "Android", 50, 10000, 10, 5, 300), # Normal (SPM = 2000)

        # Rule 5: perfect_combat_performance (kills > 50 and deaths == 0)
        ("P5_T", "M05_T", "India", "Android", 50, 5000, 55, 0, 600),  # Trigger: kills=55 > 50, deaths=0
        ("P5_N", "M05_N", "India", "Android", 50, 5000, 45, 0, 600),  # Normal (kills <= 50)

        # Rule 6: high_score_short_match (duration < 120 and score > 10000)
        ("P6_T", "M06_T", "India", "Android", 50, 15000, 10, 5, 90),  # Trigger: duration=90 < 120, score=15000 > 10000 (also triggers Rule 4)
        ("P6_N", "M06_N", "India", "Android", 50, 7000, 10, 5, 90),   # Normal (score <= 10000)

        # Rule 7: efficiency_score_anomaly (efficiency_score > 50000)
        # efficiency_score = (score * 0.5) + (kills * 30) - (deaths * 10)
        ("P7_T", "M07_T", "India", "Android", 50, 99000, 60, 2, 600),  # Trigger: eff_score = 49500 + 1800 - 20 = 51280 > 50000 (also triggers Rule 1 and 4)
        ("P7_N", "M07_N", "India", "Android", 50, 40000, 10, 2, 600),  # Normal (eff_score = 20000 + 300 - 20 = 20280)
    ]
    df = pd.DataFrame(
        rows,
        columns=["player_id", "match_id", "region", "device", "ping", "score", "kills", "deaths", "match_duration_seconds"]
    )

    # 2. Run Feature Engineering & Detector
    try:
        df_feat = engineer_derived_features(df)
        detector = AnomalyDetector()
        results_dict = detector.detect(df_feat)
        df_results = results_dict["full_results_df"]
    except Exception as e:
        failures.append(f"Detector crashed during audit: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Expected Rule Triggers for each row:
    # 0 (M01_T): Rule 1 ("impossible_score"), Rule 4 ("unrealistic_score_rate") -> count = 2
    # 1 (M01_N): Normal -> count = 0
    # 2 (M02_T): Rule 2 ("impossible_kills") -> count = 1
    # 3 (M02_N): Normal -> count = 0
    # 4 (M03_T): Rule 3 ("unrealistic_kill_rate") -> count = 1
    # 5 (M03_N): Normal -> count = 0
    # 6 (M04_T): Rule 4 ("unrealistic_score_rate") -> count = 1
    # 7 (M04_N): Normal -> count = 0
    # 8 (M05_T): Rule 5 ("perfect_combat_performance") -> count = 1
    # 9 (M05_N): Normal -> count = 0
    # 10 (M06_T): Rule 6 ("high_score_short_match"), Rule 4 ("unrealistic_score_rate") -> count = 2
    # 11 (M06_N): Normal -> count = 0
    # 12 (M07_T): Rule 7 ("efficiency_score_anomaly"), Rule 1 ("impossible_score"), Rule 4 ("unrealistic_score_rate") -> count = 3
    # 13 (M07_N): Normal -> count = 0

    expected_rules = [
        {"count": 2, "rules": ["impossible_score", "unrealistic_score_rate"], "is_suspicious": True},
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 1, "rules": ["impossible_kills"], "is_suspicious": False}, # suspicious=False because rule count < 2 and ML didn't fit outlier on this tiny dataset.
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 1, "rules": ["unrealistic_kill_rate"], "is_suspicious": False},
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 1, "rules": ["unrealistic_score_rate"], "is_suspicious": False},
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 1, "rules": ["perfect_combat_performance"], "is_suspicious": False},
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 2, "rules": ["unrealistic_score_rate", "high_score_short_match"], "is_suspicious": True},
        {"count": 0, "rules": [], "is_suspicious": False},
        {"count": 3, "rules": ["impossible_score", "unrealistic_score_rate", "efficiency_score_anomaly"], "is_suspicious": True},
        {"count": 0, "rules": [], "is_suspicious": False}
    ]

    for idx, exp in enumerate(expected_rules):
        row = df_results.iloc[idx]
        match_id = row["match_id"]
        
        # Verify counts
        total_checks += 1
        cnt = int(row["rule_trigger_count"])
        if cnt == exp["count"]:
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} rule count: expected {exp['count']}, got {cnt}")

        # Verify triggered rule contents
        total_checks += 1
        triggered = row["triggered_rules"]
        if set(triggered) == set(exp["rules"]):
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} triggered rules list: expected {exp['rules']}, got {triggered}")

        # Verify risk score calculations
        # risk_score = rule_count * 25 + ml_anomaly * 40
        total_checks += 1
        ml_prediction = int(row["ml_prediction"])
        ml_anomaly_val = 40 if ml_prediction == -1 else 0
        expected_score = float(exp["count"] * 25 + ml_anomaly_val)
        score = float(row["risk_score"])
        if score == expected_score:
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} risk score: expected {expected_score}, got {score}")

        # Verify risk level mapping
        # 0 -> LOW_RISK, 25 -> MEDIUM_RISK, >=50 -> HIGH_RISK
        total_checks += 1
        expected_level = "LOW_RISK"
        if expected_score >= 50:
            expected_level = "HIGH_RISK"
        elif expected_score >= 25:
            expected_level = "MEDIUM_RISK"
        level = row["risk_level"]
        if level == expected_level:
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} risk level: expected '{expected_level}', got '{level}'")

        # Verify detection source
        # count > 0 & ML anomaly -> "both"
        # count > 0 & normal ML -> "rules"
        # count == 0 & ML anomaly -> "ml"
        # count == 0 & normal ML -> "none"
        total_checks += 1
        if exp["count"] > 0 and ml_prediction == -1:
            expected_source = "both"
        elif exp["count"] > 0 and ml_prediction != -1:
            expected_source = "rules"
        elif exp["count"] == 0 and ml_prediction == -1:
            expected_source = "ml"
        else:
            expected_source = "none"

        source = row["detection_source"]
        if source == expected_source:
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} detection source: expected '{expected_source}', got '{source}'")

        # Verify suspicious classification
        # suspicious if rules >= 1 or ML == -1 (Policy B)
        total_checks += 1
        expected_susp = (exp["count"] >= 1) or (ml_prediction == -1)
        susp = bool(row["is_suspicious"])
        if susp == expected_susp:
            passed_checks += 1
        else:
            failures.append(f"Match {match_id} suspicious status: expected {expected_susp}, got {susp}")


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
    with open(os.path.join(output_dir, "module2_audit.json"), "w") as f:
        json.dump(report, f, indent=4)

    return report


def test_module2_accuracy_pytest():
    """Pytest wrapper for Module 2 audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Module 2 audit failed: {results['failures']}"
