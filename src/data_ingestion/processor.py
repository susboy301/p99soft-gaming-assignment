"""Data ingestion and feature engineering processor module."""

import json
import logging
import os
from typing import Any, Dict, Optional, Tuple
import pandas as pd

from .constants import REQUIRED_COLUMNS
from .validators import (
    validate_file_existence,
    validate_columns,
    clean_and_validate_data,
    DataIngestionError,
)
from .feature_engineering import engineer_derived_features

# Base logger for the ingestion module
logger = logging.getLogger(__name__)


class JsonFormatter(logging.Formatter):
    """Custom logging formatter that outputs logs in structured JSON format."""

    def format(self, record: logging.LogRecord) -> str:
        log_record = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # If exception details are present, add them to the log record
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_record)


def configure_structured_logging(
    log_file: str = "pipeline.log", level: int = logging.INFO
) -> None:
    """Configures structured logging to a file and console output.

    Args:
        log_file: Path to the log file.
        level: Logging level (e.g. logging.INFO).
    """
    loggers_to_configure = [
        "src.data_ingestion",
        "data_ingestion",
        "src.anomaly_detection",
        "anomaly_detection",
        "src.leaderboard",
        "leaderboard",
        "src.matchmaking",
        "matchmaking",
    ]
    for logger_name in loggers_to_configure:
        pkg_logger = logging.getLogger(logger_name)
        pkg_logger.setLevel(level)
        pkg_logger.propagate = False  # Avoid duplicating output to root stream handler

        # Remove existing FileHandlers so we can change the log file target dynamically
        for h in list(pkg_logger.handlers):
            if isinstance(h, logging.FileHandler):
                h.close()
                pkg_logger.removeHandler(h)

        # File Handler for structured logging (JSON)
        file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
        file_handler.setLevel(level)
        file_formatter = JsonFormatter(datefmt="%Y-%m-%dT%H:%M:%S")
        file_handler.setFormatter(file_formatter)
        pkg_logger.addHandler(file_handler)

        # Remove existing StreamHandlers to avoid duplication
        for h in list(pkg_logger.handlers):
            if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler):
                pkg_logger.removeHandler(h)

        # Console Handler for human-readable output
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_handler.setFormatter(console_formatter)
        pkg_logger.addHandler(console_handler)


class MatchDataProcessor:
    """Orchestrates data ingestion, validation, feature engineering, and reporting.

    This class serves as the entry point for processing raw multiplayer match telemetry.
    """

    def __init__(self, log_file: str = "pipeline.log") -> None:
        """Initializes the MatchDataProcessor and configures structured logging.

        Args:
            log_file: File path for the pipeline logs.
        """
        configure_structured_logging(log_file=log_file)
        logger.info("MatchDataProcessor initialized.")

    def load_data(self, csv_path: str) -> pd.DataFrame:
        """Loads and parses raw match data from a CSV file.

        Args:
            csv_path: Absolute or relative path to the CSV file.

        Returns:
            A pandas DataFrame with raw matches.

        Raises:
            FileNotFoundError: If the CSV file does not exist.
            MissingColumnsError: If the CSV lacks mandatory columns.
            DataIngestionError: If pandas cannot read the file.
        """
        logger.info(f"Loading data from: {csv_path}")
        try:
            # 1. Validate file exists
            validate_file_existence(csv_path)

            # 2. Read the CSV file
            df = pd.read_csv(csv_path)
            logger.info(f"Successfully loaded CSV. Raw row count: {len(df)}")

            # 3. Validate column structure
            validate_columns(df)

            return df
        except DataIngestionError:
            # Re-raise known custom ingestion exceptions directly
            raise
        except Exception as e:
            # Wrap standard exceptions in DataIngestionError
            msg = f"Failed to load CSV file: {str(e)}"
            logger.error(msg, exc_info=True)
            raise DataIngestionError(msg) from e

    def validate_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
        """Cleans telemetry data by validating boundaries and dropping bad/duplicate rows.

        Args:
            df: Raw pandas DataFrame.

        Returns:
            A tuple of (cleaned_dataframe, validation_report_dict).
        """
        logger.info("Executing validate_data pipeline step.")
        cleaned_df, report = clean_and_validate_data(df)
        logger.info(f"Validation step report: {report}")
        return cleaned_df, report

    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculates derived features and bins numerical telemetry fields.

        Args:
            df: Cleaned pandas DataFrame.

        Returns:
            DataFrame with additional feature engineering columns.
        """
        logger.info("Executing engineer_features pipeline step.")
        return engineer_derived_features(df)

    def get_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculates aggregate metrics and distributions from processed match telemetry.

        Args:
            df: Processed pandas DataFrame.

        Returns:
            A dictionary of summary statistics.
        """
        logger.info("Calculating summary statistics report.")
        if df.empty:
            logger.warning("Attempted to generate summary statistics on an empty DataFrame.")
            return {
                "total_matches": 0,
                "unique_players": 0,
                "average_score": 0.0,
                "average_kills": 0.0,
                "average_deaths": 0.0,
                "average_ping": 0.0,
                "region_distribution": {},
                "device_distribution": {},
            }

        total_matches = int(df["match_id"].nunique())
        unique_players = int(df["player_id"].nunique())
        average_score = float(df["score"].mean())
        average_kills = float(df["kills"].mean())
        average_deaths = float(df["deaths"].mean())
        average_ping = float(df["ping"].mean())
        region_dist = df["region"].value_counts().to_dict()
        device_dist = df["device"].value_counts().to_dict()

        summary = {
            "total_matches": total_matches,
            "unique_players": unique_players,
            "average_score": average_score,
            "average_kills": average_kills,
            "average_deaths": average_deaths,
            "average_ping": average_ping,
            "region_distribution": region_dist,
            "device_distribution": device_dist,
        }

        logger.info(
            f"Summary calculated: matches={total_matches}, players={unique_players}, "
            f"avg_score={average_score:.2f}, avg_ping={average_ping:.2f}"
        )
        return summary

    def aggregate_player_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates match telemetry per player.

        This is a placeholder method to support future leaderboard and matchmaking modules.

        Args:
            df: Processed DataFrame containing individual match telemetry.

        Returns:
            Aggregated pandas DataFrame grouped by player_id.
        """
        logger.info("Placeholder aggregate_player_stats() invoked.")
        if df.empty:
            return pd.DataFrame(
                columns=[
                    "player_id",
                    "total_matches_played",
                    "total_score",
                    "total_kills",
                    "total_deaths",
                    "average_score",
                    "average_kills",
                    "average_deaths",
                    "average_ping",
                    "average_efficiency",
                    "overall_kd_ratio",
                ]
            )

        # Aggregate key performance statistics by player
        agg_df = (
            df.groupby("player_id")
            .agg(
                total_matches_played=("match_id", "nunique"),
                total_score=("score", "sum"),
                total_kills=("kills", "sum"),
                total_deaths=("deaths", "sum"),
                average_score=("score", "mean"),
                average_kills=("kills", "mean"),
                average_deaths=("deaths", "mean"),
                average_ping=("ping", "mean"),
                average_efficiency=("efficiency_score", "mean"),
            )
            .reset_index()
        )

        # Compute overall KD ratio for players across all matches
        agg_df["overall_kd_ratio"] = agg_df["total_kills"] / (agg_df["total_deaths"] + 1)

        logger.info(f"Aggregated statistics for {len(agg_df)} players.")
        return agg_df

    def process(self, csv_path: str) -> Dict[str, Any]:
        """Orchestrates the full data ingestion pipeline from CSV load to summary generation.

        Args:
            csv_path: Path to the raw CSV data.

        Returns:
            A dictionary containing:
            - "raw_df": The initial raw DataFrame.
            - "processed_df": The fully cleaned and engineered DataFrame.
            - "validation_report": Statistics on data quality checks.
            - "summary_report": Performance summary of the players and matches.
        """
        logger.info("Executing full ingestion and engineering pipeline.")
        
        # 1. Load data
        raw_df = self.load_data(csv_path)

        # 2. Validate data
        cleaned_df, val_report = self.validate_data(raw_df)

        # 3. Engineer features
        processed_df = self.engineer_features(cleaned_df)

        # 4. Generate summary report
        summary_report = self.get_summary(processed_df)

        return {
            "raw_df": raw_df,
            "processed_df": processed_df,
            "validation_report": val_report,
            "summary_report": summary_report,
        }
