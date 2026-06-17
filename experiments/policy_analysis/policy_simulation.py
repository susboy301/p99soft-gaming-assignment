"""Policy simulation logic for anti-cheat rules (Policies A-F)."""

import pandas as pd
import numpy as np

CRITICAL_RULES = ["unrealistic_kill_rate", "unrealistic_score_rate", "KillRateRule", "ScoreRateRule"]
HIGH_RULES = ["impossible_kills", "perfect_combat_performance", "KillCountRule", "PerfectCombatRule"]


def parse_triggered_rules(val) -> list:
    """Parses triggered_rules column from stringified list, comma-separated or list values.

    Args:
        val: The raw triggered rules value.

    Returns:
        A list of string rule names.
    """
    if isinstance(val, list):
        return val
    if not isinstance(val, str) or val.strip() in ("", "[]", "None", "nan"):
        return []
    
    val_clean = val.strip()
    if val_clean.startswith("[") and val_clean.endswith("]"):
        try:
            import json
            # Try parsing as JSON array
            return json.loads(val_clean.replace("'", '"'))
        except Exception:
            # Manual fallback
            items = val_clean[1:-1].split(",")
            return [i.strip().strip("'").strip('"') for i in items if i.strip()]
    else:
        # Check if comma-separated
        return [i.strip() for i in val_clean.split(",") if i.strip()]


def simulate_policy_a(df: pd.DataFrame) -> pd.Series:
    """Policy A (Current): suspicious = rule_trigger_count >= 2 or ml_prediction == -1 or risk_score >= 50."""
    return (
        (df["rule_trigger_count"] >= 2)
        | (df["ml_prediction"] == -1)
        | (df["risk_score"] >= 50)
    )


def simulate_policy_b(df: pd.DataFrame) -> pd.Series:
    """Policy B (Single Rule): suspicious = rule_trigger_count >= 1 or ml_prediction == -1."""
    return (
        (df["rule_trigger_count"] >= 1)
        | (df["ml_prediction"] == -1)
    )


def simulate_policy_c(df: pd.DataFrame) -> pd.Series:
    """Policy C (Critical Rules): suspicious = critical_rule_triggered or ml_prediction == -1."""
    # Parse and check for critical rules
    parsed_rules = df["triggered_rules"].apply(parse_triggered_rules)
    critical_triggered = parsed_rules.apply(
        lambda rules: any(rule in CRITICAL_RULES for rule in rules)
    )
    return critical_triggered | (df["ml_prediction"] == -1)


def simulate_policy_d(df: pd.DataFrame) -> pd.Series:
    """Policy D (Critical + High): suspicious = critical_triggered or high_triggered or ml == -1."""
    parsed_rules = df["triggered_rules"].apply(parse_triggered_rules)
    critical_triggered = parsed_rules.apply(
        lambda rules: any(rule in CRITICAL_RULES for rule in rules)
    )
    high_triggered = parsed_rules.apply(
        lambda rules: any(rule in HIGH_RULES for rule in rules)
    )
    return critical_triggered | high_triggered | (df["ml_prediction"] == -1)


def simulate_policy_e(df: pd.DataFrame) -> pd.Series:
    """Policy E (Risk Based): suspicious = risk_score >= 25."""
    return df["risk_score"] >= 25


def simulate_policy_f(df: pd.DataFrame) -> pd.Series:
    """Policy F (Hybrid Production Candidate): suspicious = critical_triggered or ml == -1 or risk_score >= 50."""
    parsed_rules = df["triggered_rules"].apply(parse_triggered_rules)
    critical_triggered = parsed_rules.apply(
        lambda rules: any(rule in CRITICAL_RULES for rule in rules)
    )
    return critical_triggered | (df["ml_prediction"] == -1) | (df["risk_score"] >= 50)
