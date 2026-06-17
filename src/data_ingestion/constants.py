"""Constants used across the data ingestion and feature engineering modules."""

# Required CSV columns
REQUIRED_COLUMNS = [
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

# Non-negative validation columns (value must be >= 0)
NON_NEGATIVE_COLUMNS = ["score", "kills", "deaths", "ping"]

# Positive validation columns (value must be > 0)
POSITIVE_COLUMNS = ["match_duration_seconds"]

# Non-nullable columns (cannot be NaN or empty)
NON_NULLABLE_COLUMNS = ["player_id", "match_id"]

# Ping bucket definitions
# Formatted as (upper_bound, bucket_name)
# e.g., (50, "0-50") means <= 50 -> "0-50"
PING_BUCKET_THRESHOLDS = [
    (50, "0-50"),
    (100, "51-100"),
    (150, "101-150"),
]
PING_BUCKET_DEFAULT = "150+"

# Duration bucket definitions
# Formatted as (upper_bound, bucket_name)
# e.g., (300, "Short") means <= 300 -> "Short"
DURATION_BUCKET_THRESHOLDS = [
    (300, "Short"),
    (600, "Medium"),
]
DURATION_BUCKET_DEFAULT = "Long"
