"""Combined pipeline runner executing Modules 1, 2, 3, and 4 sequentially."""

import os
import pandas as pd
from src.data_ingestion.processor import MatchDataProcessor
from src.anomaly_detection.detector import AnomalyDetector
from src.leaderboard.leaderboard_service import LeaderboardService
from src.leaderboard.leaderboard_models import LeaderboardConfig
from src.matchmaking.matchmaking_service import MatchmakingService
from src.matchmaking.matchmaking_models import MatchmakingConfig

SAMPLE_CSV_PATH = "sample_full_event_data.csv"


def create_full_telemetry_csv() -> None:
    """Helper to generate a telemetry file containing honest players, underplayed players, and cheaters."""
    rows = []

    # 1. Honest players who play 3 matches (India: P1 to P7, SEA: P8 to P12)
    # Total of 12 honest players who will be eligible for leaderboards and matchmaking.
    honest_players = [
        # India Players (7 players)
        ("P01", "India", "Android", 30, 1500, 5, 1),
        ("P02", "India", "Android", 35, 1600, 6, 2),
        ("P03", "India", "Android", 25, 1400, 4, 1),
        ("P04", "India", "iOS", 70, 2000, 8, 2),
        ("P05", "India", "iOS", 75, 2100, 9, 3),
        ("P06", "India", "iOS", 65, 1900, 7, 2),
        ("P07", "India", "PC", 120, 2200, 10, 2),
        
        # SEA Players (5 players)
        ("P08", "SEA", "Android", 30, 2500, 10, 1),
        ("P09", "SEA", "Android", 35, 2600, 11, 2),
        ("P10", "SEA", "iOS", 70, 2800, 12, 1),
        ("P11", "SEA", "iOS", 75, 2700, 11, 3),
        ("P12", "SEA", "PC", 110, 3000, 14, 2),
    ]

    for p_id, region, dev, ping, score, kills, deaths in honest_players:
        # Write 3 matches for each player to satisfy min_matches = 3
        for m in range(1, 4):
            match_id = f"M{m:02d}"
            # Vary scores slightly per match
            sc = score + (m - 2) * 100
            k = kills + (m - 2)
            d = max(0, deaths + (m - 2))
            rows.append(f"{p_id},{match_id},{region},{dev},{ping},{sc},{k},{d},300")

    # 2. Underplayed player (P13) - plays only 1 match (excluded in Module 3)
    rows.append("P13,M01,India,Android,45,1500,4,2,300")

    # 3. Banned cheater (P14) - plays 3 matches (repeat offender in Module 2, excluded in Module 3)
    rows.append("P14,M01,India,Android,50,1500,4,2,300")
    rows.append("P14,M02,India,Android,45,8000,120,1,300")  # triggers cheat rules (kills > 100)
    rows.append("P14,M03,India,Android,40,7500,110,2,300")  # triggers cheat rules again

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
    # 1. Create sample CSV
    create_full_telemetry_csv()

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
        print(f"Banned players (repeat offenders): {player_risk_df[player_risk_df['repeat_offender']]['player_id'].tolist()}")

        # 4. Run Module 3 Leaderboard Service
        print("\n=== RUNNING MODULE 3: LEADERBOARD SERVICE ===")
        leaderboard_service = LeaderboardService(config=LeaderboardConfig(min_matches=3))
        leaderboard_results = leaderboard_service.build(clean_df, player_risk_df=player_risk_df)
        player_stats_df = leaderboard_results["player_stats_df"]
        print(f"Career profiles aggregated: {len(player_stats_df)} players")
        print(player_stats_df[["player_id", "region", "matches_played", "leaderboard_score"]])

        # 5. Run Module 4 Matchmaking Service
        print("\n=== RUNNING MODULE 4: MATCHMAKING SERVICE ===")
        # We configure group size = 3 for demonstration simplicity
        match_config = MatchmakingConfig(group_size=3, season_id="event_championship_2026")
        matchmaking_service = MatchmakingService(config=match_config)
        
        # Build matchmaking recommendations
        matchmaking_results = matchmaking_service.build(player_stats_df)
        
        player_skill_df = matchmaking_results["player_skill_df"]
        match_groups_df = matchmaking_results["match_groups_df"]
        unmatched_players_df = matchmaking_results["unmatched_players_df"]
        summary = matchmaking_results["summary_report"]

        # 6. Print Player Skill Profiles
        print("\n--- 1. Player Skill Profiles ---")
        cols_skill = ["player_id", "region", "leaderboard_score", "avg_efficiency_score", "skill_score", "skill_tier", "ping_bucket"]
        print(player_skill_df[cols_skill])

        # 7. Print Tier Distribution
        print("\n--- 2. Skill Tier Distribution ---")
        for tier, count in summary["tier_distribution"].items():
            print(f"{tier}: {count}")

        # 8. Print Match Groups
        print("\n--- 3. Match Groups (Recommended Standings) ---")
        cols_groups = ["group_id", "region", "skill_tier", "players", "average_skill_score", "average_ping", "group_skill_variance"]
        if not match_groups_df.empty:
            print(match_groups_df[cols_groups])
        else:
            print("No match groups could be formed.")

        # 9. Print Unmatched Players
        print("\n--- 4. Unmatched Players ---")
        if not unmatched_players_df.empty:
            print(unmatched_players_df)
        else:
            print("No unmatched players remaining.")

        # 10. Print Summary Report
        print("\n--- 5. Matchmaking Summary Report ---")
        for k, v in summary.items():
            if k != "tier_distribution":
                print(f"{k}: {v}")

    finally:
        # Cleanup
        if os.path.exists(SAMPLE_CSV_PATH):
            os.remove(SAMPLE_CSV_PATH)
            print(f"\nCleaned up sample CSV file: {SAMPLE_CSV_PATH}")


if __name__ == "__main__":
    main()
