"""Policy evaluator for assessing anti-cheat metrics and operational review counts."""

import pandas as pd
from typing import Dict, Any
from .policy_simulation import (
    simulate_policy_a,
    simulate_policy_b,
    simulate_policy_c,
    simulate_policy_d,
    simulate_policy_e,
    simulate_policy_f,
)


def evaluate_policy(df: pd.DataFrame, policy_name: str, suspicious_pred: pd.Series) -> Dict[str, Any]:
    """Computes all validation, accuracy, and operational metrics for a policy.

    Args:
        df: The combined match DataFrame containing ground truth 'is_injected_anomaly'
            and 'player_id' columns.
        policy_name: Name of the policy.
        suspicious_pred: Boolean Series of the policy's suspicious designations.

    Returns:
        A dictionary containing the calculated metrics.
    """
    is_injected = df["is_injected_anomaly"].astype(bool)
    is_suspicious = suspicious_pred.astype(bool)

    total_records = len(df)
    tp = int((is_suspicious & is_injected).sum())
    fp = int((is_suspicious & ~is_injected).sum())
    fn = int((~is_suspicious & is_injected).sum())
    tn = int((~is_suspicious & ~is_injected).sum())

    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    f1_score = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    total_flagged = int(is_suspicious.sum())
    flag_rate_pct = float(total_flagged / total_records * 100.0) if total_records > 0 else 0.0

    # Operational metric: unique players flagged for manual moderator review
    flagged_players = df.loc[is_suspicious, "player_id"].nunique() if total_flagged > 0 else 0

    return {
        "policy_name": policy_name,
        "true_positives": tp,
        "false_positives": fp,
        "true_negatives": tn,
        "false_negatives": fn,
        "precision": float(round(precision, 4)),
        "recall": float(round(recall, 4)),
        "f1_score": float(round(f1_score, 4)),
        "total_flagged": total_flagged,
        "flag_rate_percentage": float(round(flag_rate_pct, 4)),
        "estimated_manual_reviews": int(flagged_players)
    }


def run_all_simulations(df: pd.DataFrame) -> list:
    """Simulates and evaluates Policies A to F.

    Args:
        df: Input combined DataFrame containing telemetry features, rules triggers and ML values.

    Returns:
        A list of evaluation results dicts.
    """
    policies = [
        ("Policy A (Current)", simulate_policy_a),
        ("Policy B (Single Rule)", simulate_policy_b),
        ("Policy C (Critical Rules)", simulate_policy_c),
        ("Policy D (Critical + High)", simulate_policy_d),
        ("Policy E (Risk Based)", simulate_policy_e),
        ("Policy F (Hybrid Candidate)", simulate_policy_f),
    ]

    results = []
    for name, sim_func in policies:
        pred = sim_func(df)
        metrics = evaluate_policy(df, name, pred)
        results.append(metrics)
        
    return results
