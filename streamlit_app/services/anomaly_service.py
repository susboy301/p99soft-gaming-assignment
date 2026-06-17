"""Anomaly service retrieving policy evaluation and false positive/negative analytics."""

from typing import Dict, Any, List
from .data_loader import load_csv_safe, load_json_safe


def get_policy_comparison(folder: str) -> List[Dict[str, Any]]:
    """Loads all simulated policy comparison metrics.

    Args:
        folder: Path to outputs.

    Returns:
        List of policy performance metrics dictionaries.
    """
    return load_json_safe(folder, "policy_comparison.json")  # List of dicts


def get_error_analysis(folder: str) -> Dict[str, Any]:
    """Loads false negatives by category and false positive breakdowns.

    Args:
        folder: Path to outputs.

    Returns:
        Dictionary of error analysis metrics.
    """
    return load_json_safe(folder, "error_analysis.json")


def get_repeat_offenders(folder: str) -> List[Dict[str, Any]]:
    """Retrieves flagged cheaters/repeat offenders from player risk profiles.

    Args:
        folder: Path to outputs.

    Returns:
        List of dictionaries of repeat offenders.
    """
    df_risk = load_csv_safe(folder, "player_risk.csv")
    if df_risk.empty:
        return []
    
    # Filter to repeat offenders
    if "repeat_offender" in df_risk.columns:
        df_cheaters = df_risk[df_risk["repeat_offender"]].copy()
    else:
        df_cheaters = df_risk
        
    # Sort by risk score descending
    if "max_risk_score" in df_cheaters.columns:
        df_cheaters = df_cheaters.sort_values(by="max_risk_score", ascending=False)
        
    return df_cheaters.to_dict(orient="records")
