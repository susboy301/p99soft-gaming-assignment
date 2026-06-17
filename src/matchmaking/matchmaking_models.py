"""Configuration models for matchmaking recommendation."""

from dataclasses import dataclass
from .constants import DEFAULT_GROUP_SIZE, DEFAULT_SEASON_ID


@dataclass
class MatchmakingConfig:
    """Configuration class for matchmaking grouping rules.

    Attributes:
        group_size: Number of players recommended per match group.
        season_id: Current telemetry season identifier.
    """

    group_size: int = DEFAULT_GROUP_SIZE
    season_id: str = DEFAULT_SEASON_ID
