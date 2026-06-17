"""Custom exceptions for the Matchmaking Service module."""


class MatchmakingError(Exception):
    """Base exception class for all matchmaking errors."""
    pass


class SkillCalculationError(MatchmakingError):
    """Raised when skill score or tier calculations fail."""
    pass


class GroupingError(MatchmakingError):
    """Raised when grouping logic or algorithms fail."""
    pass
