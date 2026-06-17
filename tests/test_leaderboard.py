"""Unit tests for the Leaderboard Service module."""

import pytest
import pandas as pd
import numpy as np
from src.leaderboard.leaderboard_service import LeaderboardService
from src.leaderboard.leaderboard_models import LeaderboardConfig
from src.leaderboard.exceptions import AggregationError, RankingError


@pytest.fixture
def clean_matches_telemetry():
    """Generates sample clean matches telemetry for aggregation and ranking."""
    # We will define 4 players:
    # P1: plays 3 matches in India region. Normal stats.
    # P2: plays 3 matches in India region. Slightly better stats than P1.
    # P3: plays 2 matches in SEA region. Meet score metrics but ineligible due to matches_played < 3.
    # P4: plays 3 matches in India region. High score but will be excluded via repeat offender risk profiling.
    return pd.DataFrame(
        {
            "player_id": [
                "P1", "P1", "P1",  # P1
                "P2", "P2", "P2",  # P2
                "P3", "P3",        # P3
                "P4", "P4", "P4",  # P4
            ],
            "match_id": [
                "M1", "M2", "M3",
                "M1", "M2", "M3",
                "M1", "M2",
                "M1", "M2", "M3",
            ],
            "region": [
                "India", "India", "India",
                "India", "India", "India",
                "SEA", "SEA",
                "India", "India", "India",
            ],
            "device": ["Android"] * 11,
            "ping": [
                50, 60, 40,        # P1 avg: 50
                70, 80, 60,        # P2 avg: 70
                90, 100,           # P3 avg: 95
                30, 40, 50,        # P4 avg: 40
            ],
            "score": [
                1000, 1200, 1100,  # P1 avg: 1100, total: 3300, max: 1200
                2000, 2200, 2400,  # P2 avg: 2200, total: 6600, max: 2400
                1500, 1700,        # P3 avg: 1600, total: 3200, max: 1700
                5000, 6000, 5500,  # P4 avg: 5500, total: 16500, max: 6000
            ],
            "kills": [
                5, 7, 6,           # P1 avg: 6, total: 18
                10, 12, 11,        # P2 avg: 11, total: 33
                8, 10,             # P3 avg: 9, total: 17
                20, 25, 21,        # P4 avg: 22, total: 66
            ],
            "deaths": [
                2, 2, 2,           # P1 avg: 2
                1, 1, 1,           # P2 avg: 1
                3, 1,              # P3 avg: 2
                0, 0, 0,           # P4 avg: 0
            ],
            "match_duration_seconds": [300] * 11,
            "efficiency_score": [100.0] * 11,
        }
    )


@pytest.fixture
def player_risk_profiles():
    """Generates player risk profiling mapping where P4 is a repeat cheater."""
    return pd.DataFrame(
        {
            "player_id": ["P1", "P2", "P3", "P4"],
            "suspicious_matches": [0, 0, 0, 3],
            "avg_risk_score": [0, 0, 10, 90],
            "repeat_offender": [False, False, False, True],
        }
    )


def test_player_stats_aggregation(clean_matches_telemetry):
    """Test Career Stats Aggregations for players."""
    service = LeaderboardService()
    agg = service.aggregate_players(clean_matches_telemetry)

    assert len(agg) == 4
    assert set(agg["player_id"]) == {"P1", "P2", "P3", "P4"}

    p1 = agg[agg["player_id"] == "P1"].iloc[0]
    assert p1["matches_played"] == 3
    assert p1["region"] == "India"
    assert p1["avg_score"] == pytest.approx(1100.0)
    assert p1["avg_kills"] == pytest.approx(6.0)
    assert p1["avg_deaths"] == pytest.approx(2.0)
    assert p1["avg_ping"] == pytest.approx(50.0)
    assert p1["total_score"] == 3300
    assert p1["total_kills"] == 18
    assert p1["best_match_score"] == 1200


def test_leaderboard_score_calculations(clean_matches_telemetry):
    """Test score calculations."""
    service = LeaderboardService()
    agg = service.aggregate_players(clean_matches_telemetry)
    scored = service.calculate_scores(agg)

    # Formula: score = avg_score + avg_kills * 50 - avg_deaths * 20
    # P1: 1100 + 6*50 - 2*20 = 1100 + 300 - 40 = 1360.0
    p1 = scored[scored["player_id"] == "P1"].iloc[0]
    assert p1["leaderboard_score"] == 1360.0

    # P2: 2200 + 11*50 - 1*20 = 2200 + 550 - 20 = 2730.0
    p2 = scored[scored["player_id"] == "P2"].iloc[0]
    assert p2["leaderboard_score"] == 2730.0


def test_minimum_matches_filter(clean_matches_telemetry):
    """Test filtering players with less than the minimum required matches."""
    config = LeaderboardConfig(min_matches=3)
    service = LeaderboardService(config=config)
    scored = service.calculate_scores(service.aggregate_players(clean_matches_telemetry))
    
    # Generate global leaderboard (P3 has only 2 matches, so should be filtered out)
    leaderboard = service.generate_global_leaderboard(scored)
    assert "P3" not in leaderboard["player_id"].tolist()
    assert len(leaderboard) == 3  # P1, P2, P4 (no repeat offender filter applied yet)


def test_tie_breaking_rules():
    """Test that ties are broken correctly in order: score, kills, deaths, ping."""
    # We create 4 players with matching leaderboard scores (all 2000):
    # P_A: kills=10, deaths=2, ping=50 (base case)
    # P_B: kills=12 (wins secondary), deaths=2, ping=50
    # P_C: kills=10, deaths=1 (wins tertiary), ping=50
    # P_D: kills=10, deaths=2, ping=30 (wins quaternary)
    df = pd.DataFrame(
        {
            "player_id": ["P_A", "P_B", "P_C", "P_D"],
            "region": ["India"] * 4,
            "matches_played": [3] * 4,
            "avg_score": [1000.0] * 4,
            "avg_kills": [10.0, 12.0, 10.0, 10.0],
            "avg_deaths": [2.0, 2.0, 1.0, 2.0],
            "avg_ping": [50.0, 50.0, 50.0, 30.0],
            "leaderboard_score": [2000.0] * 4,
            "avg_efficiency_score": [100.0] * 4,
            "total_score": [3000] * 4,
            "total_kills": [30] * 4,
            "best_match_score": [1000] * 4,
        }
    )

    service = LeaderboardService(config=LeaderboardConfig(min_matches=3))
    leaderboard = service.generate_global_leaderboard(df)

    # Expected order:
    # 1. P_B (Higher kills: 12.0 vs 10.0)
    # 2. P_C (Lower deaths: 1.0 vs 2.0)
    # 3. P_D (Lower ping: 30.0 vs 50.0)
    # 4. P_A
    order = leaderboard["player_id"].tolist()
    assert order == ["P_B", "P_C", "P_D", "P_A"]
    assert leaderboard["rank"].tolist() == [1, 2, 3, 4]


def test_repeat_offender_exclusions(clean_matches_telemetry, player_risk_profiles):
    """Test that cheaters flagged as repeat offenders are banned from rankings."""
    service = LeaderboardService()
    results = service.build(clean_matches_telemetry, player_risk_df=player_risk_profiles)

    global_board = results["global_leaderboard_df"]
    # P4 has repeat_offender = True, so should be excluded
    assert "P4" not in global_board["player_id"].tolist()
    # P3 has matches_played = 2, so should be filtered out by min matches (3)
    assert "P3" not in global_board["player_id"].tolist()
    
    # Valid ranked pool should only be P2 (Rank 1) and P1 (Rank 2)
    assert len(global_board) == 2
    assert global_board.iloc[0]["player_id"] == "P2"
    assert global_board.iloc[1]["player_id"] == "P1"

    # Summary Report verification
    summary = results["summary_report"]
    assert summary["total_players"] == 4
    assert summary["eligible_players"] == 2
    assert summary["excluded_players"] == 2  # P3 (under matches) and P4 (cheater)
    assert summary["repeat_offenders_excluded"] == 1  # P4
    assert summary["top_player"] == "P2"
    assert summary["top_score"] == 2730.0


def test_leaderboard_edge_cases():
    """Test leaderboard operations on empty or sparse datasets."""
    service = LeaderboardService()
    df_empty = pd.DataFrame(
        columns=[
            "player_id",
            "region",
            "match_id",
            "score",
            "kills",
            "deaths",
            "ping",
            "efficiency_score",
        ]
    )

    results = service.build(df_empty)
    assert len(results["global_leaderboard_df"]) == 0
    assert results["summary_report"]["total_players"] == 0
    assert results["summary_report"]["eligible_players"] == 0
    assert results["summary_report"]["top_player"] is None
    assert results["summary_report"]["top_score"] == 0.0
