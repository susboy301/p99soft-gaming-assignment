"""Audit script for verifying Module 1 feature engineering accuracy."""

import pandas as pd
import numpy as np
from src.data_ingestion.feature_engineering import engineer_derived_features


def run_audit() -> dict:
    """Executes the Module 1 mathematical correctness audit.

    Returns:
        A dictionary containing audit results, counts, and failure details.
    """
    failures = []
    total_checks = 0
    passed_checks = 0

    # Create a small deterministic dataset with known expected values
    # Cols: player_id, match_id, region, device, ping, score, kills, deaths, match_duration_seconds
    data = {
        "player_id": ["P001", "P002", "P003"],
        "match_id": ["M001", "M002", "M003"],
        "region": ["India", "SEA", "Europe"],
        "device": ["Android", "iOS", "PC"],
        "ping": [45, 85, 160],  # Buckets: 0-50, 51-100, 150+
        "score": [3000, 9000, 450],
        "kills": [15, 45, 0],
        "deaths": [2, 0, 5],
        "match_duration_seconds": [300, 180, 720]  # Buckets: Short, Short, Long
    }
    df = pd.DataFrame(data)

    try:
        df_feat = engineer_derived_features(df)
    except Exception as e:
        failures.append(f"Feature engineering crashed: {e}")
        return {
            "status": "FAIL",
            "total_checks": 1,
            "passed_checks": 0,
            "failed_checks": 1,
            "failures": failures
        }

    # Expected values calculations:
    # Row 0 (P001):
    # - duration_min = 5.0
    # - kills_per_minute = 15 / 5 = 3.0
    # - score_per_minute = 3000 / 5 = 600.0
    # - kd_ratio = 15 / (2 + 1) = 5.0
    # - score_per_kill = 3000 / (15 + 1) = 187.5
    # - efficiency_score = (3000 * 0.5) + (15 * 30) - (2 * 10) = 1500 + 450 - 20 = 1930.0
    # - ping_bucket = "0-50"
    # - duration_bucket = "Short"
    
    # Row 1 (P002):
    # - duration_min = 3.0
    # - kills_per_minute = 45 / 3 = 15.0
    # - score_per_minute = 9000 / 3 = 3000.0
    # - kd_ratio = 45 / (0 + 1) = 45.0
    # - score_per_kill = 9000 / (45 + 1) = 195.65217...
    # - efficiency_score = (9000 * 0.5) + (45 * 30) - (0 * 10) = 4500 + 1350 = 5850.0
    # - ping_bucket = "51-100"
    # - duration_bucket = "Short"

    # Row 2 (P003):
    # - duration_min = 12.0
    # - kills_per_minute = 0 / 12 = 0.0
    # - score_per_minute = 450 / 12 = 37.5
    # - kd_ratio = 0 / (5 + 1) = 0.0
    # - score_per_kill = 450 / (0 + 1) = 450.0
    # - efficiency_score = (450 * 0.5) + (0 * 30) - (5 * 10) = 225 - 50 = 175.0
    # - ping_bucket = "150+"
    # - duration_bucket = "Long"

    expected = [
        {
            "kills_per_minute": 3.0,
            "score_per_minute": 600.0,
            "kd_ratio": 5.0,
            "score_per_kill": 187.5,
            "efficiency_score": 1930.0,
            "ping_bucket": "0-50",
            "duration_bucket": "Short"
        },
        {
            "kills_per_minute": 15.0,
            "score_per_minute": 3000.0,
            "kd_ratio": 45.0,
            "score_per_kill": 9000.0 / 46.0,
            "efficiency_score": 5850.0,
            "ping_bucket": "51-100",
            "duration_bucket": "Short"
        },
        {
            "kills_per_minute": 0.0,
            "score_per_minute": 37.5,
            "kd_ratio": 0.0,
            "score_per_kill": 450.0,
            "efficiency_score": 175.0,
            "ping_bucket": "150+",
            "duration_bucket": "Long"
        }
    ]

    for i in range(3):
        row = df_feat.iloc[i]
        exp = expected[i]
        player = row["player_id"]

        for col, exp_val in exp.items():
            total_checks += 1
            val = row[col]
            
            # Use np.isclose for floats, otherwise exact match
            is_correct = False
            if isinstance(exp_val, float):
                is_correct = bool(np.isclose(val, exp_val))
            else:
                is_correct = (val == exp_val)

            if is_correct:
                passed_checks += 1
            else:
                failures.append(
                    f"Row index {i} ({player}) column '{col}': expected {exp_val}, got {val}"
                )

    status = "PASS" if not failures else "FAIL"
    return {
        "status": status,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": len(failures),
        "failures": failures
    }


def test_module1_accuracy_pytest():
    """Pytest wrapper for Module 1 audit."""
    results = run_audit()
    assert results["status"] == "PASS", f"Module 1 audit failed: {results['failures']}"
