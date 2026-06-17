"""Sample usage script demonstrating Module 1 and Module 2 integration."""

import os
import pandas as pd
from src.data_ingestion.processor import MatchDataProcessor
from src.anomaly_detection.detector import AnomalyDetector

SAMPLE_CSV_PATH = "sample_telemetry_data.csv"


def create_mixed_telemetry_csv() -> None:
    """Creates a sample telemetry CSV file with normal records and outliers."""
    # Columns: player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds
    rows = []

    # 1. Normal matches (about 25 rows to train the ML detector properly)
    for i in range(25):
        pid = f"N{i:03d}"
        mid = f"M{i:03d}"
        # Stats within normal range
        score = 1000 + (i % 5) * 500
        kills = 2 + (i % 4) * 2
        deaths = 1 + (i % 3)
        ping = 30 + (i % 5) * 15
        duration = 300 + (i % 3) * 60
        rows.append(f"{pid},{mid},India,Android,{ping},{score},{kills},{deaths},{duration}")

    # 2. Duplicate rows (should be dropped by Module 1)
    rows.append("N001,M001,India,Android,45,1500,4,2,360")
    
    # 3. Invalid rows (should be dropped by Module 1 validation)
    rows.append(",M099,India,Android,50,2000,5,1,300")  # Missing player_id
    rows.append("N099,M099,India,Android,50,-1000,5,1,300")  # Negative score
    rows.append("N099,M099,India,Android,50,1000,5,1,0")  # Invalid duration

    # 4. Anomaly cases (should pass Module 1, but flagged by Module 2 Rules/ML)
    # Player A: triggers Rule 1 (score > 50000)
    rows.append("P_A,M_ANOM,US,PC,100,55000,5,1,600")
    # Player B: triggers Rule 2 (kills > 100) and Rule 3 (kills_per_minute > 15)
    rows.append("P_B,M_ANOM,US,PC,100,8000,120,4,300")
    # Player C: triggers Rule 5 (kills > 50 and deaths == 0)
    rows.append("P_C,M_ANOM,SEA,iOS,40,6500,60,0,600")
    # Player D: triggers Rule 6 (short match < 120s with score > 10000)
    rows.append("P_D,M_SHORT,SEA,iOS,45,15000,10,1,90")
    # Player E: triggers Rule 7 (efficiency score > 50000)
    # efficiency_score = (score * 0.5) + (kills * 30) - (deaths * 10)
    # e.g., score=99000 -> 49500 + kills*30... -> triggers
    rows.append("P_E,M_EFF,India,Android,30,95000,10,2,600")

    # Repeat offender telemetry: Player B plays another suspicious match!
    # Triggers Rule 2 and 3 again
    rows.append("P_B,M_ANOM2,US,PC,90,7000,110,2,300")

    # Construct the final CSV content
    csv_content = (
        "player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds\n"
        + "\n".join(rows)
        + "\n"
    )

    with open(SAMPLE_CSV_PATH, "w") as f:
        f.write(csv_content)
    print(f"Created sample telemetry file: {SAMPLE_CSV_PATH}")


def main() -> None:
    # 1. Prepare sample telemetry data
    create_mixed_telemetry_csv()

    try:
        # 2. Run Module 1 Ingestion Pipeline
        print("\n=== RUNNING MODULE 1: INGESTION & FEATURE ENGINEERING ===")
        processor = MatchDataProcessor()
        ingestion_results = processor.process(SAMPLE_CSV_PATH)
        processed_df = ingestion_results["processed_df"]
        val_report = ingestion_results["validation_report"]
        
        print("\n--- Ingestion Data Cleaning Report ---")
        for k, v in val_report.items():
            print(f"{k}: {v}")

        # 3. Run Module 2 Anomaly Detection Pipeline
        print("\n=== RUNNING MODULE 2: ANOMALY DETECTION ENGINE ===")
        detector = AnomalyDetector()
        detection_results = detector.detect(processed_df)

        full_results_df = detection_results["full_results_df"]
        suspicious_df = detection_results["suspicious_matches_df"]
        clean_df = detection_results["clean_matches_df"]
        summary = detection_results["summary_report"]

        print("\n--- Anomaly Summary Dashboard ---")
        for k, v in summary.items():
            print(f"{k}: {v}")

        print("\n--- Flagged Suspicious Matches (Outliers) ---")
        cols_to_show = [
            "player_id",
            "match_id",
            "score",
            "kills",
            "rule_trigger_count",
            "triggered_rules",
            "ml_prediction",
            "risk_score",
            "risk_level",
            "detection_source",
        ]
        print(suspicious_df[cols_to_show])

        # 4. Run Player Risk Profiling Aggregation
        print("\n=== RUNNING PLAYER RISK AGGREGATION & ANTI-CHEAT PROFILES ===")
        player_risk_df = detector.aggregate_player_risk(full_results_df)
        print(player_risk_df)

        print("\n--- Identified Repeat Offenders (Cheaters with >1 suspicious match) ---")
        repeat_offenders = player_risk_df[player_risk_df["repeat_offender"]]
        if not repeat_offenders.empty:
            print(repeat_offenders[["player_id", "total_matches", "suspicious_matches", "max_risk_score"]])
        else:
            print("No repeat offenders identified.")

        # 5. Review pipeline.log structured entries
        print("\n=== STRUCTURED PIPELINE LOG ENTRIES (pipeline.log) ===")
        if os.path.exists("pipeline.log"):
            with open("pipeline.log", "r") as log_file:
                lines = log_file.readlines()
                # Print the last 15 lines from the log
                for line in lines[-15:]:
                    print(line.strip())
        else:
            print("pipeline.log not found!")

    finally:
        # Cleanup
        if os.path.exists(SAMPLE_CSV_PATH):
            os.remove(SAMPLE_CSV_PATH)
            print(f"\nCleaned up sample CSV file: {SAMPLE_CSV_PATH}")


if __name__ == "__main__":
    main()
