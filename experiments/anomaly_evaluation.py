"""Anomaly detection evaluation module."""

import json
import logging
import os
from typing import Dict, Any
import pandas as pd

logger = logging.getLogger(__name__)


def evaluate_anomalies(df_results: pd.DataFrame, output_dir: str = "outputs") -> Dict[str, Any]:
    """Evaluates the anomaly detection performance.

    Compares detected anomalies ('is_suspicious') against ground truth ('is_injected_anomaly').

    Args:
        df_results: DataFrame containing anomaly detection results.
        output_dir: Directory where the evaluation JSON report will be saved.

    Returns:
        A dictionary containing counts and metrics.
    """
    logger.info("Evaluating anomaly detection performance.")

    # Ensure required columns are present. If not, default to 0 to prevent crashes.
    is_detected = df_results["is_suspicious"] if "is_suspicious" in df_results.columns else pd.Series(False, index=df_results.index)
    is_injected = df_results["is_injected_anomaly"] if "is_injected_anomaly" in df_results.columns else pd.Series(False, index=df_results.index)

    # Cast to boolean
    is_detected = is_detected.astype(bool)
    is_injected = is_injected.astype(bool)

    total_records = len(df_results)
    total_injected = int(is_injected.sum())
    total_detected = int(is_detected.sum())

    tp = int((is_detected & is_injected).sum())
    fp = int((is_detected & ~is_injected).sum())
    fn = int((~is_detected & is_injected).sum())
    tn = int((~is_detected & ~is_injected).sum())

    precision = float(tp / total_detected) if total_detected > 0 else 0.0
    recall = float(tp / total_injected) if total_injected > 0 else 0.0
    detection_rate = recall
    f1_score = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    metrics = {
        "total_records": total_records,
        "total_injected_anomalies": total_injected,
        "total_detected_anomalies": total_detected,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": precision,
        "recall": recall,
        "detection_rate": detection_rate,
        "f1_score": f1_score
    }

    # Save to JSON
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "anomaly_evaluation.json")
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=4)
        
    logger.info(f"Anomaly evaluation metrics saved to {output_path}")
    logger.info(f"Anomaly metrics: Precision={precision:.4f}, Recall={recall:.4f}, F1={f1_score:.4f}")
    return metrics
