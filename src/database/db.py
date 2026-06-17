"""Database manager orchestrating table initialization and persistence."""

import json
import logging
import os
from typing import Any, Dict, Optional
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from .models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages connections, schema initialization, and vectorized table persistence."""

    def __init__(self, database_url: Optional[str] = None) -> None:
        """Initializes the DatabaseManager.

        Args:
            database_url: Connection string. If None, checks DATABASE_URL environment
                          variable, and falls back to a local SQLite database file.
        """
        if database_url is None:
            database_url = os.environ.get("DATABASE_URL")
        
        if database_url is None:
            # Fallback to local SQLite file for portability and testing
            database_url = "sqlite:///gameops.db"
            logger.warning(
                f"No DATABASE_URL provided. Falling back to local SQLite: '{database_url}'"
            )

        self.database_url = database_url
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        logger.info(f"DatabaseManager initialized for: '{self.database_url.split('@')[-1]}'")

    def initialize_database(self, drop_first: bool = False) -> None:
        """Creates all registered database tables.

        Args:
            drop_first: If True, drops all existing tables before recreating them.
        """
        try:
            if drop_first:
                logger.info("Dropping existing database tables.")
                Base.metadata.drop_all(self.engine)
            
            logger.info("Creating database tables.")
            Base.metadata.create_all(self.engine)
            logger.info("Database initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}", exc_info=True)
            raise

    def get_table_counts(self) -> Dict[str, int]:
        """Queries the database to verify stored row counts for all tables.

        Returns:
            A dictionary mapping table name to row counts.
        """
        tables = [
            "players",
            "matches",
            "anomaly_results",
            "player_risk_profiles",
            "leaderboard_results",
            "matchmaking_groups",
        ]
        counts = {}
        
        # We use a session to query counts
        session = self.SessionLocal()
        try:
            for table in tables:
                query = text(f"SELECT COUNT(*) FROM {table}")
                result = session.execute(query).scalar()
                counts[table] = int(result) if result is not None else 0
            return counts
        except Exception as e:
            logger.error(f"Failed to fetch table counts: {e}", exc_info=True)
            raise
        finally:
            session.close()

    def save_players(self, df: pd.DataFrame) -> None:
        """Saves unique player records to the players table.

        Args:
            df: DataFrame containing player telemetry.
        """
        logger.info("Saving unique player profiles.")
        if df.empty:
            return

        cols = ["player_id", "region", "device"]
        # De-duplicate player records before inserting
        df_players = df[cols].drop_duplicates(subset=["player_id"]).copy()
        
        df_players.to_sql(
            "players",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info(f"Saved {len(df_players)} unique players.")

    def save_matches(self, df: pd.DataFrame) -> None:
        """Saves clean match telemetry records.

        Args:
            df: Clean matches DataFrame.
        """
        logger.info(f"Saving {len(df)} matches to database.")
        if df.empty:
            return

        cols = [
            "player_id",
            "match_id",
            "region",
            "device",
            "ping",
            "score",
            "kills",
            "deaths",
            "match_duration_seconds",
        ]
        df_db = df[cols].copy()
        
        df_db.to_sql(
            "matches",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info("Matches saved successfully.")

    def save_anomaly_results(self, df: pd.DataFrame) -> None:
        """Saves telemetry anomalies checks results.

        Args:
            df: Anomaly detection outputs DataFrame.
        """
        logger.info(f"Saving {len(df)} anomaly results to database.")
        if df.empty:
            return

        cols = [
            "match_id",
            "player_id",
            "is_suspicious",
            "risk_score",
            "risk_level",
            "rule_trigger_count",
            "triggered_rules",
            "ml_prediction",
            "ml_anomaly_score",
            "detection_source",
        ]
        df_db = df[cols].copy()
        
        # Serialize list values to a string representation for SQL storage compatibility
        df_db["triggered_rules"] = df_db["triggered_rules"].apply(
            lambda x: ",".join(x) if isinstance(x, list) else str(x)
        )

        df_db.to_sql(
            "anomaly_results",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info("Anomaly results saved successfully.")

    def save_player_risk_profiles(self, df: pd.DataFrame) -> None:
        """Saves player risk profiles.

        Args:
            df: Player risk aggregation profiles DataFrame.
        """
        logger.info(f"Saving {len(df)} player risk profiles to database.")
        if df.empty:
            return

        cols = [
            "player_id",
            "total_matches",
            "suspicious_matches",
            "average_risk_score",
            "max_risk_score",
            "high_risk_matches",
            "medium_risk_matches",
            "low_risk_matches",
            "repeat_offender",
        ]
        df_db = df[cols].copy()

        df_db.to_sql(
            "player_risk_profiles",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info("Player risk profiles saved successfully.")

    def save_leaderboard_results(self, df: pd.DataFrame) -> None:
        """Saves ranked event standings.

        Args:
            df: Ranked global standings DataFrame.
        """
        logger.info(f"Saving {len(df)} leaderboard ranks to database.")
        if df.empty:
            return

        cols = [
            "rank",
            "player_id",
            "leaderboard_score",
            "matches_played",
            "avg_score",
            "avg_kills",
            "avg_deaths",
            "avg_ping",
            "region",
            "avg_efficiency_score",
            "total_score",
            "total_kills",
            "best_match_score",
        ]
        df_db = df[cols].copy()

        df_db.to_sql(
            "leaderboard_results",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info("Leaderboard results saved successfully.")

    def save_matchmaking_results(self, df: pd.DataFrame) -> None:
        """Saves recommended matchmaking groups.

        Args:
            df: Match groups DataFrame.
        """
        logger.info(f"Saving {len(df)} match groups to database.")
        if df.empty:
            return

        cols = [
            "group_id",
            "region",
            "skill_tier",
            "players",
            "average_skill_score",
            "average_ping",
            "group_skill_variance",
        ]
        df_db = df[cols].copy()
        
        # Serialize list values to a JSON string representation for SQL storage
        df_db["players"] = df_db["players"].apply(
            lambda x: json.dumps(x) if isinstance(x, list) else str(x)
        )

        df_db.to_sql(
            "matchmaking_groups",
            self.engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        logger.info("Matchmaking groups saved successfully.")
