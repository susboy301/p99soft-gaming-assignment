"""Unit tests for DatabaseManager and SQLAlchemy models."""

import json
import pytest
import pandas as pd
from sqlalchemy import text
from src.database.db import DatabaseManager


@pytest.fixture
def db_manager():
    """Initializes a DatabaseManager with an in-memory SQLite database."""
    manager = DatabaseManager(database_url="sqlite:///:memory:")
    manager.initialize_database(drop_first=True)
    return manager


def test_initialize_database(db_manager):
    """Tests that tables are created successfully and can be queried."""
    counts = db_manager.get_table_counts()
    assert isinstance(counts, dict)
    assert counts["players"] == 0
    assert counts["matches"] == 0
    assert counts["anomaly_results"] == 0
    assert counts["player_risk_profiles"] == 0
    assert counts["leaderboard_results"] == 0
    assert counts["matchmaking_groups"] == 0


def test_save_players(db_manager):
    """Tests saving unique players to the database."""
    # Create sample match data containing player details
    data = {
        "player_id": ["P001", "P002", "P001"],
        "region": ["India", "SEA", "India"],
        "device": ["Android", "iOS", "Android"],
        "ping": [50, 60, 55],
        "score": [1000, 2000, 1500]
    }
    df = pd.DataFrame(data)
    
    # Save players (should deduplicate based on player_id)
    db_manager.save_players(df)
    
    counts = db_manager.get_table_counts()
    assert counts["players"] == 2
    
    # Verify rows can be queried
    with db_manager.engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM players ORDER BY player_id")).fetchall()
        assert len(result) == 2
        assert result[0][0] == "P001"  # player_id
        assert result[0][1] == "India" # region
        assert result[0][2] == "Android" # device
        assert result[1][0] == "P002"
        assert result[1][1] == "SEA"
        assert result[1][2] == "iOS"


def test_save_matches(db_manager):
    """Tests saving matches to the database."""
    data = {
        "player_id": ["P001", "P002"],
        "match_id": ["M001", "M002"],
        "region": ["India", "SEA"],
        "device": ["Android", "iOS"],
        "ping": [50, 60],
        "score": [1200, 1500],
        "kills": [5, 6],
        "deaths": [2, 1],
        "match_duration_seconds": [300, 400]
    }
    df = pd.DataFrame(data)
    
    db_manager.save_matches(df)
    
    counts = db_manager.get_table_counts()
    assert counts["matches"] == 2


def test_save_anomaly_results(db_manager):
    """Tests saving anomaly results to the database."""
    data = {
        "match_id": ["M001", "M002"],
        "player_id": ["P001", "P002"],
        "is_suspicious": [True, False],
        "risk_score": [75.5, 10.0],
        "risk_level": ["HIGH", "LOW"],
        "rule_trigger_count": [2, 0],
        "triggered_rules": [["impossible_kills", "unrealistic_kill_rate"], []],
        "ml_prediction": [-1, 1],
        "ml_anomaly_score": [0.85, 0.05],
        "detection_source": ["both", "none"]
    }
    df = pd.DataFrame(data)
    
    db_manager.save_anomaly_results(df)
    
    counts = db_manager.get_table_counts()
    assert counts["anomaly_results"] == 2
    
    # Verify serialization of rules list
    with db_manager.engine.connect() as conn:
        result = conn.execute(text("SELECT match_id, triggered_rules FROM anomaly_results ORDER BY match_id")).fetchall()
        assert result[0][0] == "M001"
        assert "impossible_kills" in result[0][1]
        assert result[1][0] == "M002"
        assert result[1][1] == "" or result[1][1] == "[]"


def test_save_player_risk_profiles(db_manager):
    """Tests saving player risk profiles."""
    data = {
        "player_id": ["P001", "P002"],
        "total_matches": [10, 5],
        "suspicious_matches": [3, 0],
        "average_risk_score": [45.2, 5.0],
        "max_risk_score": [90.0, 12.0],
        "high_risk_matches": [2, 0],
        "medium_risk_matches": [1, 0],
        "low_risk_matches": [7, 5],
        "repeat_offender": [True, False]
    }
    df = pd.DataFrame(data)
    
    db_manager.save_player_risk_profiles(df)
    
    counts = db_manager.get_table_counts()
    assert counts["player_risk_profiles"] == 2


def test_save_leaderboard_results(db_manager):
    """Tests saving leaderboard results."""
    data = {
        "rank": [1, 2],
        "player_id": ["P002", "P001"],
        "leaderboard_score": [95.5, 80.0],
        "matches_played": [12, 10],
        "avg_score": [4500.0, 3800.0],
        "avg_kills": [15.2, 10.5],
        "avg_deaths": [2.1, 4.3],
        "avg_ping": [45.0, 55.0],
        "region": ["SEA", "India"],
        "avg_efficiency_score": [850.5, 650.0],
        "total_score": [54000, 38000],
        "total_kills": [182, 105],
        "best_match_score": [5200, 4200]
    }
    df = pd.DataFrame(data)
    
    db_manager.save_leaderboard_results(df)
    
    counts = db_manager.get_table_counts()
    assert counts["leaderboard_results"] == 2


def test_save_matchmaking_results(db_manager):
    """Tests saving matchmaking results."""
    data = {
        "group_id": ["G001", "G002"],
        "region": ["India", "SEA"],
        "skill_tier": ["Gold", "Silver"],
        "players": [["P001", "P003", "P005"], ["P002", "P004", "P006"]],
        "average_skill_score": [78.5, 65.2],
        "average_ping": [42.1, 58.9],
        "group_skill_variance": [12.4, 8.5]
    }
    df = pd.DataFrame(data)
    
    db_manager.save_matchmaking_results(df)
    
    counts = db_manager.get_table_counts()
    assert counts["matchmaking_groups"] == 2
    
    # Verify player list JSON serialization
    with db_manager.engine.connect() as conn:
        result = conn.execute(text("SELECT group_id, players FROM matchmaking_groups ORDER BY group_id")).fetchall()
        assert result[0][0] == "G001"
        players_list = json.loads(result[0][1])
        assert isinstance(players_list, list)
        assert len(players_list) == 3
        assert "P001" in players_list
