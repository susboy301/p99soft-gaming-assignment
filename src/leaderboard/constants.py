"""Constants for the Leaderboard Service module."""

# Default configuration parameters
DEFAULT_MIN_MATCHES = 3
DEFAULT_SEASON_ID = "season_1"

# Leaderboard score weights
KILL_SCORE_WEIGHT = 50.0
DEATH_SCORE_WEIGHT = 20.0

# Tie breaking sort columns and orders
TIE_BREAK_COLUMNS = ["leaderboard_score", "avg_kills", "avg_deaths", "avg_ping"]
TIE_BREAK_ASCENDING = [False, False, True, True]
