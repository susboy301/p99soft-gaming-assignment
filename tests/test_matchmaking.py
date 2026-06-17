"""Unit tests for the Matchmaking Service module."""

import pytest
import pandas as pd
import numpy as np
from src.matchmaking.matchmaking_service import MatchmakingService
from src.matchmaking.matchmaking_models import MatchmakingConfig
from src.matchmaking.exceptions import SkillCalculationError, GroupingError


@pytest.fixture
def sample_player_stats():
    """Generates a dummy player_stats_df containing career stats for 12 players."""
    # We will define:
    # 7 players in India region (6 Gold, 1 Silver)
    # 5 players in SEA region (all Gold)
    # Ping values: mix of low (30), medium (70), and high (120)
    # This will allow us to test exact ping matching, leftover merging, and unmatched players.
    data = {
        "player_id": [f"P{i:02d}" for i in range(1, 13)],
        "region": [
            "India", "India", "India", "India", "India", "India", "India",  # 7 in India
            "SEA", "SEA", "SEA", "SEA", "SEA",                             # 5 in SEA
        ],
        "matches_played": [4] * 12,
        "avg_score": [1000 + i * 100 for i in range(1, 13)],
        "avg_kills": [5.0 + (i % 3) for i in range(1, 13)],
        "avg_deaths": [2.0] * 12,
        "avg_ping": [
            30, 30, 30, 70, 70, 70, 120,      # India pings: 3 low, 3 medium, 1 high
            30, 30, 70, 70, 70,               # SEA pings: 2 low, 3 medium
        ],
        "avg_efficiency_score": [500.0 + i * 20 for i in range(1, 13)],
        "total_score": [4000] * 12,
        "total_kills": [20] * 12,
        "best_match_score": [1500] * 12,
        "leaderboard_score": [1200.0 + i * 100.0 for i in range(1, 13)],
    }
    return pd.DataFrame(data)


def test_skill_score_calculation(sample_player_stats):
    """Test skill score calculation formula."""
    service = MatchmakingService()
    df_scored = service.calculate_skill_scores(sample_player_stats)

    # Formula: skill_score = leaderboard_score * 0.7 + avg_efficiency_score * 0.3
    # P01: leaderboard_score = 1300.0, avg_efficiency = 520.0
    # skill = 1300 * 0.7 + 520 * 0.3 = 910 + 156 = 1066.0
    p01 = df_scored[df_scored["player_id"] == "P01"].iloc[0]
    assert p01["skill_score"] == 1066.0


def test_skill_tier_percentile_assignment(sample_player_stats):
    """Test skill tier percentile bucketing."""
    service = MatchmakingService()
    df_scored = service.calculate_skill_scores(sample_player_stats)
    df_tiered = service.assign_skill_tiers(df_scored)

    # With 12 players, ranks are 1 to 12. Percentiles: 1/12 (8.3%), 2/12 (16.6%), etc.
    # Bottom 20% (Bronze): 2 players (8.3% and 16.6%)
    # 20-40% (Silver): 2 players (25.0% and 33.3%)
    # 40-60% (Gold): 3 players (41.6%, 50.0%, 58.3%)
    # 60-80% (Platinum): 2 players (66.6% and 75.0%)
    # Top 20% (Diamond): 3 players (83.3%, 91.6%, 100.0%)
    tiers = df_tiered["skill_tier"].tolist()
    assert tiers.count("Bronze") == 2
    assert tiers.count("Silver") == 2
    assert tiers.count("Gold") == 3
    assert tiers.count("Platinum") == 2
    assert tiers.count("Diamond") == 3


def test_ping_bucket_assignment(sample_player_stats):
    """Test average ping categorization."""
    service = MatchmakingService()
    df_ping = service.assign_ping_buckets(sample_player_stats)

    # pings: 30 -> Low Ping, 70 -> Medium Ping, 120 -> High Ping
    p1 = df_ping[df_ping["player_id"] == "P01"].iloc[0]
    p4 = df_ping[df_ping["player_id"] == "P04"].iloc[0]
    p7 = df_ping[df_ping["player_id"] == "P07"].iloc[0]

    assert p1["ping_bucket"] == "Low Ping"
    assert p4["ping_bucket"] == "Medium Ping"
    assert p7["ping_bucket"] == "High Ping"


def test_grouping_priorities_and_leftovers():
    """Test matchmaking groupings priority rules, leftover merging, and variance."""
    # We will configure group size N = 3
    # Let's define 7 players in India / Gold:
    # 3 players with Low Ping (P1, P2, P3) -> Should form an exact group G1
    # 3 players with Medium Ping (P4, P5, P6) -> Should form an exact group G2
    # 1 player with High Ping (P7) -> Leftover
    # P8 is Silver/India -> Incompatible tier, leftover
    # P9 to P11 are SEA / Gold / Low Ping -> 3 players -> Should form an exact group G3
    data = {
        "player_id": ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10", "P11"],
        "region": [
            "India", "India", "India", "India", "India", "India", "India", "India",
            "SEA", "SEA", "SEA",
        ],
        "skill_tier": [
            "Gold", "Gold", "Gold", "Gold", "Gold", "Gold", "Gold", "Silver",
            "Gold", "Gold", "Gold",
        ],
        "ping_bucket": [
            "Low Ping", "Low Ping", "Low Ping",
            "Medium Ping", "Medium Ping", "Medium Ping",
            "High Ping",
            "Low Ping",
            "Low Ping", "Low Ping", "Low Ping",
        ],
        "skill_score": [1000, 1050, 1100, 1020, 1070, 1120, 1080, 800, 1000, 1020, 1040],
        "avg_ping": [30.0, 35.0, 25.0, 70.0, 65.0, 75.0, 120.0, 30.0, 30.0, 35.0, 25.0],
    }
    df = pd.DataFrame(data)

    config = MatchmakingConfig(group_size=3)
    service = MatchmakingService(config=config)
    
    groups, unmatched = service.generate_match_groups(df)

    # Expected groups:
    # G1: P1, P2, P3 (India, Gold, Low Ping)
    # G2: P4, P5, P6 (India, Gold, Medium Ping)
    # G3: P9, P10, P11 (SEA, Gold, Low Ping)
    assert len(groups) == 3
    
    # Check G1 players
    g1 = groups[groups["group_id"] == "G_001"].iloc[0]
    assert set(g1["players"]) == {"P1", "P2", "P3"}
    assert g1["region"] == "India"
    assert g1["skill_tier"] == "Gold"
    assert g1["average_skill_score"] == pytest.approx(1050.0)
    assert g1["average_ping"] == pytest.approx(30.0)
    # skill score variance of [1000, 1050, 1100]: mean=1050. var = ((1000-1050)^2 + (1100-1050)^2)/2 = (2500+2500)/2 = 2500
    assert g1["group_skill_variance"] == pytest.approx(2500.0)

    # Leftover players:
    # P7 (India, Gold, High Ping) - only 1 player leftover in India/Gold, cannot form a group of size 3. Unmatched!
    # P8 (India, Silver, Low Ping) - only 1 player in partition India/Silver, cannot form group. Unmatched!
    assert len(unmatched) == 2
    assert set(unmatched["player_id"]) == {"P7", "P8"}
    assert unmatched.iloc[0]["reason"] == "Insufficient players in region and tier"


def test_grouping_merges_leftovers_successfully():
    """Test that leftovers from different ping buckets in the same region/tier are merged."""
    # Group size N = 3
    # 4 players in India/Gold:
    # 2 players with Low Ping (P1, P2) -> Leftovers
    # 2 players with Medium Ping (P3, P4) -> Leftovers
    # Total of 4 players. When merged, they should form 1 group of size 3, leaving 1 player unmatched.
    data = {
        "player_id": ["P1", "P2", "P3", "P4"],
        "region": ["India"] * 4,
        "skill_tier": ["Gold"] * 4,
        "ping_bucket": ["Low Ping", "Low Ping", "Medium Ping", "Medium Ping"],
        "skill_score": [1000.0, 1020.0, 1040.0, 1060.0],
        "avg_ping": [30.0, 35.0, 70.0, 75.0],
    }
    df = pd.DataFrame(data)

    config = MatchmakingConfig(group_size=3)
    service = MatchmakingService(config=config)
    groups, unmatched = service.generate_match_groups(df)

    assert len(groups) == 1
    # Check that 3 players are matched, 1 unmatched
    assert len(groups.iloc[0]["players"]) == 3
    assert len(unmatched) == 1


def test_matchmaking_edge_cases_empty_df():
    """Test matchmaking on an empty DataFrame."""
    service = MatchmakingService()
    df_empty = pd.DataFrame(
        columns=["player_id", "region", "avg_ping", "leaderboard_score", "avg_efficiency_score"]
    )

    results = service.build(df_empty)
    assert len(results["player_skill_df"]) == 0
    assert len(results["match_groups_df"]) == 0
    assert len(results["unmatched_players_df"]) == 0
    
    summary = results["summary_report"]
    assert summary["total_players"] == 0
    assert summary["matched_players"] == 0
    assert summary["unmatched_players"] == 0
    assert summary["groups_created"] == 0
