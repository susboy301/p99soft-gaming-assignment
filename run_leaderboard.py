"""Combined pipeline runner executing Ingestion, Anomaly Detection, and Leaderboards."""

import os
import pandas as pd
from src.data_ingestion.processor import MatchDataProcessor
from src.anomaly_detection.detector import AnomalyDetector
from src.leaderboard.leaderboard_service import LeaderboardService
from src.leaderboard.leaderboard_models import LeaderboardConfig

SAMPLE_CSV_PATH = "sample_event_telemetry.csv"


def create_event_telemetry_csv() -> None:
    """Helper to write sample match telemetry containing clean data, invalid rows, and cheaters."""
    rows = []

    # Let's create a dataset where:
    # Players P1, P2, P3 play 4 matches each (all clean)
    # Player P4 plays only 1 match (ineligible due to matches_played < 3)
    # Player P5 is a cheater: plays 3 matches, but 2 of them trigger cheat rules (marked repeat_offender!)
    
    # 1. Honest players (P1, P2, P3)
    # P1 (India, Android) - plays 4 matches
    p1_matches = [
        ("P1", "M01", "India", "Android", 45, 1500, 5, 2, 300),
        ("P1", "M02", "India", "Android", 50, 1600, 6, 1, 300),
        ("P1", "M03", "India", "Android", 40, 1400, 4, 3, 300),
        ("P1", "M04", "India", "Android", 45, 1700, 8, 2, 300),
    ]
    # P2 (SEA, iOS) - plays 4 matches (High score, top rank!)
    p2_matches = [
        ("P2", "M01", "SEA", "iOS", 60, 3000, 12, 1, 300),
        ("P2", "M02", "SEA", "iOS", 55, 3200, 14, 0, 300),
        ("P2", "M03", "SEA", "iOS", 65, 2800, 10, 2, 300),
        ("P2", "M04", "SEA", "iOS", 50, 3400, 16, 1, 300),
    ]
    # P3 (Europe, PC) - plays 4 matches
    p3_matches = [
        ("P3", "M01", "Europe", "PC", 80, 2000, 8, 3, 300),
        ("P3", "M02", "Europe", "PC", 90, 2100, 9, 2, 300),
        ("P3", "M03", "Europe", "PC", 85, 1900, 7, 4, 300),
        ("P3", "M04", "Europe", "PC", 75, 2200, 11, 2, 300),
    ]
    
    for matches in [p1_matches, p2_matches, p3_matches]:
        for p, m, r, d, ping, sc, k, dt, dur in matches:
            rows.append(f"{p},{m},{r},{d},{ping},{sc},{k},{dt},{dur}")

    # 2. Underplayed player (P4) - plays only 1 match (ineligible)
    rows.append("P4,M01,SEA,iOS,70,1800,6,2,300")

    # 3. Banned cheater (P5) - plays 3 matches
    # Match 1: normal
    rows.append("P5,M01,India,Android,50,1500,4,2,300")
    # Match 2: triggers Rule 2 (kills = 120 > 100) and Rule 3 (kills_per_minute = 120/5 = 24 > 15)
    rows.append("P5,M02,India,Android,45,6000,120,1,300")
    # Match 3: triggers Rule 2 (kills = 110 > 100) and Rule 3 again
    rows.append("P5,M03,India,Android,40,5500,110,2,300")

    # Construct the final CSV content
    csv_content = (
        "player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds\n"
        + "\n".join(rows)
        + "\n"
    )

    with open(SAMPLE_CSV_PATH, "w") as f:
        f.write(csv_content)
    print(f"Created event telemetry file: {SAMPLE_CSV_PATH}")


def main() -> None:
    # 1. Create sample telemetry
    create_event_telemetry_csv()

    try:
        # 2. Run Module 1 Ingestion Pipeline
        print("\n=== RUNNING MODULE 1: INGESTION ===")
        processor = MatchDataProcessor()
        ingestion_results = processor.process(SAMPLE_CSV_PATH)
        processed_df = ingestion_results["processed_df"]
        print(f"Ingested matches count: {len(processed_df)}")

        # 3. Run Module 2 Anomaly Detection Pipeline
        print("\n=== RUNNING MODULE 2: ANOMALY DETECTION ===")
        detector = AnomalyDetector()
        detection_results = detector.detect(processed_df)
        clean_df = detection_results["clean_matches_df"]
        player_risk_df = detector.aggregate_player_risk(detection_results["full_results_df"])
        
        print(f"Clean matches count: {len(clean_df)}")
        print(f"Suspicious matches count: {len(detection_results['suspicious_matches_df'])}")
        print("\nPlayer Risk Profiles:")
        print(player_risk_df[["player_id", "total_matches", "suspicious_matches", "repeat_offender"]])

        # 4. Run Module 3 Leaderboard Service
        print("\n=== RUNNING MODULE 3: LEADERBOARD SERVICE ===")
        # Configure service: min_matches = 3, season = 'season_1'
        config = LeaderboardConfig(min_matches=3, season_id="event_championship_2026")
        leaderboard_service = LeaderboardService(config=config)
        
        # Build leaderboards
        results = leaderboard_service.build(clean_df, player_risk_df=player_risk_df)
        
        global_board = results["global_leaderboard_df"]
        regional_boards = results["regional_leaderboards"]
        summary = results["summary_report"]

        # 5. Output Standings
        print("\n--- Official Global Leaderboard ---")
        cols_to_print = [
            "rank",
            "player_id",
            "leaderboard_score",
            "matches_played",
            "avg_score",
            "avg_kills",
            "avg_deaths",
            "region",
        ]
        if not global_board.empty:
            print(global_board[cols_to_print])
        else:
            print("No players eligible for global leaderboard.")

        print("\n--- Regional Leaderboards ---")
        for region, df in regional_boards.items():
            print(f"\nRegion: {region}")
            if not df.empty:
                print(df[cols_to_print])
            else:
                print(f"No players eligible for region: {region}")

        # 6. Excluded Repeat Offenders Report
        print("\n--- Banned Repeat Offenders (Excluded from Standings) ---")
        cheater_ids = player_risk_df[player_risk_df["repeat_offender"]]["player_id"].tolist()
        print(f"Banned players identified: {cheater_ids}")

        # 7. Summary Report
        print("\n--- Leaderboard Summary Report ---")
        print(f"Season ID: {config.season_id}")
        for k, v in summary.items():
            print(f"{k}: {v}")

    finally:
        # Cleanup
        if os.path.exists(SAMPLE_CSV_PATH):
            os.remove(SAMPLE_CSV_PATH)
            print(f"\nCleaned up sample CSV file: {SAMPLE_CSV_PATH}")


if __name__ == "__main__":
    main()
