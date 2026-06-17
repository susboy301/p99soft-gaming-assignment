"""Sample usage script demonstrating the GameOps Analytics pipeline."""

import os
import pandas as pd
from src.data_ingestion.processor import MatchDataProcessor

# Path to the sample CSV file we will create
SAMPLE_CSV_PATH = "sample_match_data.csv"


def create_sample_csv() -> None:
    """Helper function to write a sample CSV containing both valid and invalid data."""
    data = (
        "player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds\n"
        # Row 1: Normal valid row
        "P001,M001,India,Android,55,3200,18,4,420\n"
        # Row 2: Normal valid row
        "P002,M001,India,Android,70,2800,14,5,430\n"
        # Row 3: Valid row with high score and kills, 0 deaths
        "P003,M002,SEA,iOS,90,99000,250,0,600\n"
        # Row 4: Duplicate of Row 1 (should be removed)
        "P001,M001,India,Android,55,3200,18,4,420\n"
        # Row 5: Missing player_id (should be removed)
        ",M002,SEA,iOS,10,1200,5,1,300\n"
        # Row 6: Negative score (should be removed)
        "P004,M002,SEA,iOS,40,-500,2,2,300\n"
        # Row 7: Invalid duration <= 0 (should be removed)
        "P005,M003,US,PC,110,4000,10,3,0\n"
        # Row 8: Normal valid row with 0 kills
        "P006,M003,US,PC,120,1500,0,5,300\n"
    )
    with open(SAMPLE_CSV_PATH, "w") as f:
        f.write(data)
    print(f"Created sample CSV file: {SAMPLE_CSV_PATH}")


def main() -> None:
    # 1. Prepare sample data
    create_sample_csv()

    try:
        # 2. Instantiate the processor (writes to pipeline.log by default)
        processor = MatchDataProcessor()

        print("\n=== RUNNING PIPELINE ===")
        # 3. Process the CSV
        results = processor.process(SAMPLE_CSV_PATH)

        # 4. Extract and print results
        raw_df = results["raw_df"]
        processed_df = results["processed_df"]
        val_report = results["validation_report"]
        summary = results["summary_report"]

        print("\n--- Validation Report ---")
        for k, v in val_report.items():
            print(f"{k}: {v}")

        print("\n--- Raw Data (First 5 Rows) ---")
        print(raw_df.head())

        print("\n--- Processed Data with Engineered Features ---")
        cols_to_print = [
            "player_id",
            "match_id",
            "kills_per_minute",
            "kd_ratio",
            "score_per_kill",
            "efficiency_score",
            "ping_bucket",
            "duration_bucket",
        ]
        print(processed_df[cols_to_print])

        print("\n--- Summary Report ---")
        print(f"Total Matches: {summary['total_matches']}")
        print(f"Unique Players: {summary['unique_players']}")
        print(f"Average Score: {summary['average_score']:.2f}")
        print(f"Average Kills: {summary['average_kills']:.2f}")
        print(f"Average Deaths: {summary['average_deaths']:.2f}")
        print(f"Average Ping: {summary['average_ping']:.2f}")
        print("Region Distribution:", summary["region_distribution"])
        print("Device Distribution:", summary["device_distribution"])

        # 5. Run aggregated stats placeholder
        print("\n=== RUNNING PLAYER STATS AGGREGATION (PLACEHOLDER) ===")
        agg_df = processor.aggregate_player_stats(processed_df)
        print(agg_df)

        # 6. Show pipeline.log contents
        print("\n=== STRUCTURED LOGS (pipeline.log) ===")
        if os.path.exists("pipeline.log"):
            with open("pipeline.log", "r") as log_file:
                # Print the last 10 lines
                lines = log_file.readlines()
                for line in lines[-10:]:
                    print(line.strip())
        else:
            print("pipeline.log not found!")

    finally:
        # Cleanup sample data file
        if os.path.exists(SAMPLE_CSV_PATH):
            os.remove(SAMPLE_CSV_PATH)
            print(f"\nCleaned up sample CSV file: {SAMPLE_CSV_PATH}")


if __name__ == "__main__":
    main()
