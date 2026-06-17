"""SQLAlchemy database models for GameOps Analytics System."""

from sqlalchemy import Column, Integer, String, Float, Boolean, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class PlayerModel(Base):
    """Database model for player profiles."""

    __tablename__ = "players"

    player_id = Column(String(50), primary_key=True)
    region = Column(String(100), nullable=False)
    device = Column(String(50), nullable=False)


class MatchModel(Base):
    """Database model for individual telemetry match records."""

    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    player_id = Column(String(50), nullable=False)
    match_id = Column(String(50), nullable=False)
    region = Column(String(100), nullable=False)
    device = Column(String(50), nullable=False)
    ping = Column(Integer, nullable=False)
    score = Column(Integer, nullable=False)
    kills = Column(Integer, nullable=False)
    deaths = Column(Integer, nullable=False)
    match_duration_seconds = Column(Integer, nullable=False)


class AnomalyResultModel(Base):
    """Database model for anti-cheat and anomaly detection results."""

    __tablename__ = "anomaly_results"

    match_id = Column(String(50), primary_key=True)
    player_id = Column(String(50), primary_key=True)
    is_suspicious = Column(Boolean, nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(50), nullable=False)
    rule_trigger_count = Column(Integer, nullable=False)
    triggered_rules = Column(Text, nullable=False)  # Comma-separated or JSON list
    ml_prediction = Column(Integer, nullable=False)
    ml_anomaly_score = Column(Float, nullable=False)
    detection_source = Column(String(50), nullable=False)


class PlayerRiskProfileModel(Base):
    """Database model for aggregated player anti-cheat risk profiles."""

    __tablename__ = "player_risk_profiles"

    player_id = Column(String(50), primary_key=True)
    total_matches = Column(Integer, nullable=False)
    suspicious_matches = Column(Integer, nullable=False)
    average_risk_score = Column(Float, nullable=False)
    max_risk_score = Column(Float, nullable=False)
    high_risk_matches = Column(Integer, nullable=False)
    medium_risk_matches = Column(Integer, nullable=False)
    low_risk_matches = Column(Integer, nullable=False)
    repeat_offender = Column(Boolean, nullable=False)


class LeaderboardResultModel(Base):
    """Database model for ranked leaderboard standings."""

    __tablename__ = "leaderboard_results"

    rank = Column(Integer, primary_key=True)
    player_id = Column(String(50), primary_key=True)
    leaderboard_score = Column(Float, nullable=False)
    matches_played = Column(Integer, nullable=False)
    avg_score = Column(Float, nullable=False)
    avg_kills = Column(Float, nullable=False)
    avg_deaths = Column(Float, nullable=False)
    avg_ping = Column(Float, nullable=False)
    region = Column(String(100), nullable=False)
    avg_efficiency_score = Column(Float, nullable=False)
    total_score = Column(Integer, nullable=False)
    total_kills = Column(Integer, nullable=False)
    best_match_score = Column(Integer, nullable=False)


class MatchmakingGroupModel(Base):
    """Database model for recommended matchmaking groups."""

    __tablename__ = "matchmaking_groups"

    group_id = Column(String(50), primary_key=True)
    region = Column(String(100), nullable=False)
    skill_tier = Column(String(50), nullable=False)
    players = Column(Text, nullable=False)  # JSON-serialized list of player IDs
    average_skill_score = Column(Float, nullable=False)
    average_ping = Column(Float, nullable=False)
    group_skill_variance = Column(Float, nullable=False)
