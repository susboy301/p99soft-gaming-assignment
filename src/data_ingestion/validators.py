"""Data validation functions and exceptions for the GameOps Analytics System."""

import logging
import os
from typing import Dict, Tuple
import pandas as pd
from .constants import (
    REQUIRED_COLUMNS,
    NON_NEGATIVE_COLUMNS,
    POSITIVE_COLUMNS,
    NON_NULLABLE_COLUMNS,
)

logger = logging.getLogger(__name__)


class DataIngestionError(Exception):
    """Base exception class for all data ingestion issues."""
    pass


class FileNotFoundError(DataIngestionError):
    """Raised when the specified CSV file does not exist."""
    pass


class MissingColumnsError(DataIngestionError):
    """Raised when the CSV file lacks one or more required columns."""
    pass


def validate_file_existence(csv_path: str) -> None:
    """Validates that the given file path exists and is a file.

    Args:
        csv_path: Path to the CSV file.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not os.path.exists(csv_path):
        logger.error(f"File not found at: {csv_path}")
        raise FileNotFoundError(f"The file '{csv_path}' does not exist.")
    if not os.path.isfile(csv_path):
        logger.error(f"Path is not a file: {csv_path}")
        raise DataIngestionError(f"The path '{csv_path}' is not a valid file.")


def validate_columns(df: pd.DataFrame) -> None:
    """Validates that all required columns are present in the DataFrame.

    Args:
        df: The pandas DataFrame to validate.

    Raises:
        MissingColumnsError: If any required column is missing.
    """
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        msg = f"Missing required columns in CSV: {missing_cols}"
        logger.error(msg)
        raise MissingColumnsError(msg)


def clean_and_validate_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Cleans the DataFrame and generates a validation report.

    Specifically:
    1. Removes duplicate rows.
    2. Validates that player_id and match_id are not null/empty.
    3. Validates numeric boundaries (score, kills, deaths, ping >= 0; match_duration_seconds > 0).
    4. Drops rows that fail validation.

    Args:
        df: The raw pandas DataFrame.

    Returns:
        A tuple of (cleaned_df, validation_report).
    """
    total_rows = len(df)
    logger.info(f"Starting data validation. Total raw rows: {total_rows}")

    # 1. Remove duplicate rows
    df_no_duplicates = df.drop_duplicates()
    duplicates_removed = total_rows - len(df_no_duplicates)
    logger.info(f"Removed {duplicates_removed} duplicate rows.")

    # 2. Build the validity mask
    # We will copy the df to avoid modify-in-place warnings
    df_working = df_no_duplicates.copy()

    # Cast IDs to strings and strip whitespace to check for empty strings
    valid_mask = pd.Series(True, index=df_working.index)

    for col in NON_NULLABLE_COLUMNS:
        # Must not be NaN/None
        not_null = df_working[col].notna()
        # Must not be empty string
        not_empty = df_working[col].astype(str).str.strip() != ""
        valid_mask &= not_null & not_empty

    # Validate numeric columns
    # We attempt to convert to numeric. Coercing to numeric will turn non-numeric values
    # (like text) into NaN, which will naturally fail the bounds checks.
    for col in NON_NEGATIVE_COLUMNS:
        numeric_series = pd.to_numeric(df_working[col], errors="coerce")
        valid_mask &= numeric_series.notna() & (numeric_series >= 0)

    for col in POSITIVE_COLUMNS:
        numeric_series = pd.to_numeric(df_working[col], errors="coerce")
        valid_mask &= numeric_series.notna() & (numeric_series > 0)

    # 3. Apply the mask to get clean data
    df_cleaned = df_working[valid_mask].copy()

    # Re-cast numeric columns to their proper types
    for col in NON_NEGATIVE_COLUMNS + POSITIVE_COLUMNS:
        try:
            df_cleaned[col] = pd.to_numeric(df_cleaned[col]).astype(int)
        except Exception as e:
            logger.warning(f"Could not convert column {col} to integer type: {e}")

    invalid_rows_removed = len(df_working) - len(df_cleaned)
    logger.info(f"Removed {invalid_rows_removed} invalid rows.")
    logger.info(f"Validation completed. Cleaned rows remaining: {len(df_cleaned)}")

    report = {
        "total_rows": total_rows,
        "duplicates_removed": duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
    }

    return df_cleaned, report
