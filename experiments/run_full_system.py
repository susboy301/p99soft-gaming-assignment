"""Master pipeline execution script orchestrating Modules 1-4 and database persistence."""

import json
import logging
import os
import time
from typing import Dict, Any

import pandas as pd

from src.data_ingestion.processor import MatchDataProcessor
from src.anomaly_detection.detector import AnomalyDetector
from src.leaderboard.leaderboard_service import LeaderboardService
from src.leaderboard.leaderboard_models import LeaderboardConfig
from src.matchmaking.matchmaking_service import MatchmakingService
from src.matchmaking.matchmaking_models import MatchmakingConfig
from src.database.db import DatabaseManager

from experiments.synthetic_data_generator import SyntheticDataGenerator
from experiments.anomaly_evaluation import evaluate_anomalies
from experiments.leaderboard_evaluation import evaluate_leaderboards
from experiments.matchmaking_evaluation import evaluate_matchmaking

# Configure structured logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    """Runs the full system pipeline validation and database persistence."""
    logger.info("Initializing full system pipeline execution.")

    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)

    # 1. Generate Synthetic Data
    logger.info("Step 1: Generating 100,000 synthetic match records...")
    generator = SyntheticDataGenerator(random_seed=42)
    raw_df = generator.generate_dataset(num_players=10000, num_matches=100000)
    
    raw_csv_path = os.path.join(output_dir, "raw_data.csv")
    raw_df.to_csv(raw_csv_path, index=False)
    logger.info(f"Raw synthetic data saved to {raw_csv_path}")

    # Initialize timing metrics
    execution_metrics = {}
    
    # 2. Module 1: Ingestion & Feature Engineering
    logger.info("Step 2: Executing Module 1 (Ingestion & Feature Engineering)...")
    processor = MatchDataProcessor()
    
    start_time = time.time()
    ingestion_results = processor.process(raw_csv_path)
    module_1_time = time.time() - start_time
    
    processed_df = ingestion_results["processed_df"]
    processed_df.to_csv(os.path.join(output_dir, "processed_matches.csv"), index=False)
    execution_metrics["module_1_seconds"] = float(round(module_1_time, 4))
    logger.info(f"Module 1 completed in {module_1_time:.4f} seconds.")

    # 3. Module 2: Anomaly Detection
    logger.info("Step 3: Executing Module 2 (Anomaly Detection)...")
    detector = AnomalyDetector()
    
    start_time = time.time()
    detection_results = detector.detect(processed_df)
    module_2_time = time.time() - start_time
    
    full_results_df = detection_results["full_results_df"]
    suspicious_df = detection_results["suspicious_matches_df"]
    clean_df = detection_results["clean_matches_df"]
    
    player_risk_df = detector.aggregate_player_risk(full_results_df)
    
    clean_df.to_csv(os.path.join(output_dir, "clean_matches.csv"), index=False)
    suspicious_df.to_csv(os.path.join(output_dir, "suspicious_matches.csv"), index=False)
    player_risk_df.to_csv(os.path.join(output_dir, "player_risk.csv"), index=False)
    
    execution_metrics["module_2_seconds"] = float(round(module_2_time, 4))
    logger.info(f"Module 2 completed in {module_2_time:.4f} seconds.")

    # 4. Module 3: Leaderboard Service
    logger.info("Step 4: Executing Module 3 (Leaderboard Service)...")
    # Use min_matches = 3 as specified in context
    leaderboard_config = LeaderboardConfig(min_matches=3, season_id="event_championship_2026")
    leaderboard_service = LeaderboardService(config=leaderboard_config)
    
    start_time = time.time()
    leaderboard_results = leaderboard_service.build(clean_df, player_risk_df=player_risk_df)
    module_3_time = time.time() - start_time
    
    player_stats_df = leaderboard_results["player_stats_df"]
    global_leaderboard_df = leaderboard_results["global_leaderboard_df"]
    
    player_stats_df.to_csv(os.path.join(output_dir, "player_stats.csv"), index=False)
    global_leaderboard_df.to_csv(os.path.join(output_dir, "global_leaderboard.csv"), index=False)
    
    execution_metrics["module_3_seconds"] = float(round(module_3_time, 4))
    logger.info(f"Module 3 completed in {module_3_time:.4f} seconds.")

    # 5. Module 4: Matchmaking Service
    logger.info("Step 5: Executing Module 4 (Matchmaking Service)...")
    match_config = MatchmakingConfig(group_size=5, season_id="event_championship_2026")
    matchmaking_service = MatchmakingService(config=match_config)
    
    start_time = time.time()
    matchmaking_results = matchmaking_service.build(player_stats_df)
    module_4_time = time.time() - start_time
    
    match_groups_df = matchmaking_results["match_groups_df"]
    unmatched_players_df = matchmaking_results["unmatched_players_df"]
    
    match_groups_df.to_csv(os.path.join(output_dir, "match_groups.csv"), index=False)
    unmatched_players_df.to_csv(os.path.join(output_dir, "unmatched_players.csv"), index=False)
    
    execution_metrics["module_4_seconds"] = float(round(module_4_time, 4))
    logger.info(f"Module 4 completed in {module_4_time:.4f} seconds.")

    # Set total execution time
    execution_metrics["total_seconds"] = float(round(
        execution_metrics["module_1_seconds"] +
        execution_metrics["module_2_seconds"] +
        execution_metrics["module_3_seconds"] +
        execution_metrics["module_4_seconds"],
        4
    ))

    # 6. Evaluation Phases
    logger.info("Step 6: Executing Evaluations...")
    # Anomaly evaluation
    evaluate_anomalies(full_results_df, output_dir=output_dir)
    
    # Leaderboard evaluation (requires unfiltered top 10)
    logger.info("Generating unfiltered leaderboard for cheater impact evaluation...")
    unfiltered_results = leaderboard_service.build(processed_df, player_risk_df=None)
    evaluate_leaderboards(
        unfiltered_results["global_leaderboard_df"],
        global_leaderboard_df,
        output_dir=output_dir
    )
    
    # Matchmaking evaluation
    evaluate_matchmaking(match_groups_df, unmatched_players_df, output_dir=output_dir)

    # 7. Non-blocking Database Persistence
    logger.info("Step 7: Persisting pipeline outputs to Database...")
    db_status = "FAILED_UNAVAILABLE"
    counts = {
        "players": 0,
        "matches": 0,
        "anomaly_results": 0,
        "player_risk_profiles": 0,
        "leaderboard_results": 0,
        "matchmaking_groups": 0
    }
    
    try:
        # Initialize manager - uses DATABASE_URL if set, else sqlite:///gameops.db
        db_manager = DatabaseManager()
        # Initialize tables (drop if exist to make validation clean)
        db_manager.initialize_database(drop_first=True)
        
        # vector saves
        db_manager.save_players(processed_df)
        db_manager.save_matches(clean_df)
        db_manager.save_anomaly_results(full_results_df)
        db_manager.save_player_risk_profiles(player_risk_df)
        db_manager.save_leaderboard_results(global_leaderboard_df)
        db_manager.save_matchmaking_results(match_groups_df)
        
        # Verify counts
        counts = db_manager.get_table_counts()
        db_status = "CONNECTED"
        logger.info("Successfully persisted all datasets to database.")
    except Exception as e:
        logger.error(f"Database persistence FAILED: {e}", exc_info=True)
        logger.warning("Continuing execution gracefully as database persistence is non-blocking.")

    # 8. Compile and Save System Report
    system_report = {
        "execution_metrics": execution_metrics,
        "database_persistence_metrics": {
            "database_status": db_status,
            "players_saved": counts.get("players", 0),
            "matches_saved": counts.get("matches", 0),
            "anomaly_results_saved": counts.get("anomaly_results", 0),
            "leaderboard_rows_saved": counts.get("leaderboard_results", 0),
            "matchmaking_groups_saved": counts.get("matchmaking_groups", 0)
        }
    }

    report_path = os.path.join(output_dir, "system_report.json")
    with open(report_path, "w") as f:
        json.dump(system_report, f, indent=4)
        
    logger.info(f"System Report saved successfully to {report_path}")
    logger.info("Pipeline execution finalized.")


if __name__ == "__main__":
    main()
