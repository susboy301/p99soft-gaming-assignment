"""Master policy analysis execution script."""

import logging
import os
import pandas as pd

from experiments.policy_analysis.policy_simulation import parse_triggered_rules
from experiments.policy_analysis.policy_evaluator import run_all_simulations
from experiments.policy_analysis.policy_report import generate_reports

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    """Orchestrates policy simulation, evaluation, and reporting."""
    logger.info("Initializing policy simulation and comparison analysis.")

    output_dir = "outputs"
    clean_path = os.path.join(output_dir, "clean_matches.csv")
    suspicious_path = os.path.join(output_dir, "suspicious_matches.csv")

    if not os.path.exists(clean_path) or not os.path.exists(suspicious_path):
        logger.error(
            f"Required files '{clean_path}' or '{suspicious_path}' not found. "
            "Please run the full system pipeline first (python -m experiments.run_full_system)."
        )
        return

    # Load clean and suspicious matches
    logger.info("Loading clean and suspicious matches...")
    df_clean = pd.read_csv(clean_path)
    df_susp = pd.read_csv(suspicious_path)

    # Combine clean and suspicious
    df_all = pd.concat([df_clean, df_susp], ignore_index=True)
    logger.info(f"Loaded {len(df_all)} matches for policy evaluation.")

    # Run simulations and evaluate
    results = run_all_simulations(df_all)

    # Generate output files (CSV, JSON, Markdown report, best policy JSON, update system report)
    recommendation = generate_reports(results, output_dir=output_dir)

    # Sort results by F1 score descending to present a ranked table
    sorted_results = sorted(
        results,
        key=lambda x: (x["f1_score"], x["recall"], -x["false_positives"]),
        reverse=True
    )

    # Print ranked comparison table
    print("\n" + "=" * 116)
    print("                                      RANKED ANTI-CHEAT POLICY COMPARISON TABLE")
    print("=" * 116)
    print(
        f"{'Policy Name':<28} | {'TP':<5} | {'FP':<5} | {'FN':<5} | "
        f"{'Precision':<9} | {'Recall':<7} | {'F1 Score':<8} | "
        f"{'Flag Rate':<9} | {'Est. Reviews (Players)':<22}"
    )
    print("-" * 116)
    for r in sorted_results:
        print(
            f"{r['policy_name']:<28} | {r['true_positives']:<5} | {r['false_positives']:<5} | "
            f"{r['false_negatives']:<5} | {r['precision']:<9.4f} | {r['recall']:<7.4f} | "
            f"{r['f1_score']:<8.4f} | {r['flag_rate_percentage']:<8.2f}% | "
            f"{r['estimated_manual_reviews']:<22}"
        )
    print("=" * 116)

    print("\n" + "=" * 60)
    print("                    RECOMMENDED CONFIGURATION")
    print("=" * 60)
    print(f"Recommended Policy: {recommendation['recommended_policy']}")
    print(f"Expected Precision: {recommendation['expected_precision']:.4f}")
    print(f"Expected Recall:    {recommendation['expected_recall']:.4f}")
    print(f"Expected F1 Score:  {recommendation['expected_f1']:.4f}")
    print(f"\nReasoning:\n{recommendation['reasoning']}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
