"""Data structures and configuration models for the Leaderboard Service."""

from dataclasses import dataclass
from .constants import (
    DEFAULT_MIN_MATCHES,
    DEFAULT_SEASON_ID,
    KILL_SCORE_WEIGHT,
    DEATH_SCORE_WEIGHT,
)


@dataclass
class LeaderboardConfig:
    """Configuration class for ranking scoring and eligibility rules.

    Attributes:
        min_matches: Minimum clean matches a player must play to be ranked.
        kill_weight: Multiplier weight for average kills in leaderboard score.
        death_weight: Multiplier weight for average deaths in leaderboard score.
        season_id: Identifier for the current event season.
    """

    min_matches: int = DEFAULT_MIN_MATCHES
    kill_weight: float = KILL_SCORE_WEIGHT
    death_weight: float = DEATH_SCORE_WEIGHT
    season_id: str = DEFAULT_SEASON_ID
