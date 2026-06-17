"""Custom exceptions for the Leaderboard Service module."""


class LeaderboardError(Exception):
    """Base exception class for all leaderboard and ranking errors."""
    pass


class AggregationError(LeaderboardError):
    """Raised when player statistics aggregation fails."""
    pass


class RankingError(LeaderboardError):
    """Raised when ranking or score calculation fails."""
    pass
