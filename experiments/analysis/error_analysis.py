"""Error analysis script for diagnosing anomaly detection performance."""

import json
import logging
import os
from typing import Dict, Any
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_error_analysis(output_dir: str = "outputs") -> Dict[str, Any]:
    """Runs false negative and false positive diagnostics on pipeline outputs.

    Args:
        output_dir: Directory containing pipeline CSVs and where results will be saved.

    Returns:
        A dictionary containing error analysis summary statistics.
    """
    logger.info("Starting diagnostic error analysis.")

    # Load outputs
    clean_path = os.path.join(output_dir, "clean_matches.csv")
    suspicious_path = os.path.join(output_dir, "suspicious_matches.csv")

    if not os.path.exists(clean_path) or not os.path.exists(suspicious_path):
        raise FileNotFoundError(
            f"Required files '{clean_path}' or '{suspicious_path}' not found. "
            "Please run the full system pipeline first."
        )

    df_clean = pd.read_csv(clean_path)
    df_susp = pd.read_csv(suspicious_path)

    # Combine clean and suspicious to reconstruct full results
    df_all = pd.concat([df_clean, df_susp], ignore_index=True)

    # Reconstruct the original index and map injected anomaly types
    anomaly_type_map = {
        1: "score_threshold",
        2: "kill_count",
        3: "kill_rate",
        4: "score_rate",
        5: "perfect_combat",
        6: "short_match_score",
        7: "efficiency_score"
    }

    def get_anomaly_type(row) -> str:
        if not row["is_injected_anomaly"]:
            return "none"
        try:
            # Reconstruct generator index from match_id (e.g. M012345 -> 12345)
            idx = int(str(row["match_id"])[1:])
            rule_type = (idx % 7) + 1
            return anomaly_type_map.get(rule_type, "unknown")
        except Exception as e:
            logger.warning(f"Failed to parse match_id {row['match_id']}: {e}")
            return "unknown"

    df_all["injected_anomaly_type"] = df_all.apply(get_anomaly_type, axis=1)

    # Required columns for output CSVs
    output_cols = [
        "player_id",
        "match_id",
        "score",
        "kills",
        "deaths",
        "ping",
        "match_duration_seconds",
        "rule_trigger_count",
        "triggered_rules",
        "ml_prediction",
        "risk_score",
        "risk_level",
        "injected_anomaly_type"
    ]

    # Calculate False Negatives (FN): Injected but not detected
    fn_mask = (df_all["is_injected_anomaly"] == True) & (df_all["is_suspicious"] == False)
    df_fn = df_all[fn_mask].copy()

    # Calculate False Positives (FP): Detected but not injected
    fp_mask = (df_all["is_injected_anomaly"] == False) & (df_all["is_suspicious"] == True)
    df_fp = df_all[fp_mask].copy()

    # Save FN and FP records
    fn_path = os.path.join(output_dir, "missed_anomalies.csv")
    fp_path = os.path.join(output_dir, "false_positives.csv")

    df_fn[output_cols].to_csv(fn_path, index=False)
    df_fp[output_cols].to_csv(fp_path, index=False)
    logger.info(f"Saved missed anomalies to {fn_path}")
    logger.info(f"Saved false positives to {fp_path}")

    # Aggregate total injected counts per category to compute category-specific miss rates
    injected_counts = df_all[df_all["is_injected_anomaly"] == True]["injected_anomaly_type"].value_counts().to_dict()
    fn_counts = df_fn["injected_anomaly_type"].value_counts().to_dict()

    false_negatives_by_category = {}
    for rule_num, category in anomaly_type_map.items():
        total_inj = injected_counts.get(category, 0)
        missed = fn_counts.get(category, 0)
        miss_rate = (missed / total_inj * 100) if total_inj > 0 else 0.0
        false_negatives_by_category[category] = {
            "injected_count": int(total_inj),
            "missed_count": int(missed),
            "detected_count": int(total_inj - missed),
            "miss_rate_percentage": float(round(miss_rate, 2)),
            "detection_rate_percentage": float(round(100.0 - miss_rate, 2))
        }

    # Analyze False Positives by detection source (ml, rules, both)
    fp_by_source = df_fp["detection_source"].value_counts().to_dict()
    # Ensure all sources are represented
    for source in ["ml", "rules", "both"]:
        if source not in fp_by_source:
            fp_by_source[source] = 0

    # Risk scores average
    avg_risk_fn = float(df_fn["risk_score"].mean()) if not df_fn.empty else 0.0
    avg_risk_fp = float(df_fp["risk_score"].mean()) if not df_fp.empty else 0.0

    summary_report = {
        "total_false_negatives": int(len(df_fn)),
        "total_false_positives": int(len(df_fp)),
        "false_negatives_by_category": false_negatives_by_category,
        "false_positives_by_detection_source": {
            k: int(v) for k, v in fp_by_source.items()
        },
        "average_risk_score_false_negatives": float(round(avg_risk_fn, 2)),
        "average_risk_score_false_positives": float(round(avg_risk_fp, 2))
    }

    # Save summary report to JSON
    report_path = os.path.join(output_dir, "error_analysis.json")
    with open(report_path, "w") as f:
        json.dump(summary_report, f, indent=4)
    logger.info(f"Saved summary report to {report_path}")

    return summary_report


if __name__ == "__main__":
    run_error_analysis()
