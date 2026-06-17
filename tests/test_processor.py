"""Unit tests for MatchDataProcessor and data ingestion pipeline."""

import os
import json
import pytest
import pandas as pd
import numpy as np
from src.data_ingestion.processor import MatchDataProcessor
from src.data_ingestion.validators import (
    FileNotFoundError,
    MissingColumnsError,
    DataIngestionError,
)


@pytest.fixture
def temp_csv(tmp_path):
    """Fixture to generate a temporary valid CSV file for testing."""
    csv_file = tmp_path / "valid_matches.csv"
    data = (
        "player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds\n"
        "P001,M001,India,Android,55,3200,18,4,420\n"
        "P002,M001,India,Android,70,2800,14,5,430\n"
        "P003,M002,SEA,iOS,90,99000,250,0,60\n"
    )
    csv_file.write_text(data)
    return str(csv_file)


@pytest.fixture
def temp_dirty_csv(tmp_path):
    """Fixture to generate a temporary CSV file with dirty/invalid data."""
    csv_file = tmp_path / "dirty_matches.csv"
    # Row 1: Valid
    # Row 2: Duplicate of Row 1
    # Row 3: Missing player_id (invalid)
    # Row 4: Negative score (invalid)
    # Row 5: Negative duration (invalid)
    # Row 6: Zero duration (invalid)
    # Row 7: Valid with 0 deaths (test kd_ratio, survival_ratio, efficiency_score)
    # Row 8: Valid with 0 kills (test score_per_kill)
    data = (
        "player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds\n"
        "P001,M001,India,Android,55,3200,18,4,420\n"
        "P001,M001,India,Android,55,3200,18,4,420\n"
        ",M001,India,Android,55,3200,18,4,420\n"
        "P002,M001,India,Android,55,-10,18,4,420\n"
        "P003,M001,India,Android,55,3200,18,4,-60\n"
        "P004,M001,India,Android,55,3200,18,4,0\n"
        "P005,M002,SEA,iOS,30,5000,10,0,600\n"
        "P006,M003,US,PC,120,4000,0,10,300\n"
    )
    csv_file.write_text(data)
    return str(csv_file)


@pytest.fixture
def processor(tmp_path):
    """Fixture to initialize processor with a temporary log file."""
    log_file = tmp_path / "test_pipeline.log"
    return MatchDataProcessor(log_file=str(log_file))


def test_load_data_success(processor, temp_csv):
    """Tests loading a valid CSV file."""
    df = processor.load_data(temp_csv)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3
    assert list(df.columns) == [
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


def test_load_data_file_not_found(processor):
    """Tests that FileNotFoundError is raised if CSV doesn't exist."""
    with pytest.raises(FileNotFoundError):
        processor.load_data("non_existent_file.csv")


def test_load_data_missing_columns(processor, tmp_path):
    """Tests that MissingColumnsError is raised if required columns are missing."""
    bad_csv = tmp_path / "bad_columns.csv"
    bad_csv.write_text("player_id,match_id,score\nP001,M001,100\n")
    with pytest.raises(MissingColumnsError):
        processor.load_data(str(bad_csv))


def test_validate_data(processor, temp_dirty_csv):
    """Tests the validation and cleaning phase."""
    raw_df = processor.load_data(temp_dirty_csv)
    cleaned_df, report = processor.validate_data(raw_df)

    # 8 raw rows of data
    assert report["total_rows"] == 8
    # 1 duplicate row removed (row 2 is copy of row 1)
    assert report["duplicates_removed"] == 1
    # 4 invalid rows removed:
    #   - Row 3: Missing player_id
    #   - Row 4: Negative score
    #   - Row 5: Negative duration
    #   - Row 6: Zero duration
    assert report["invalid_rows_removed"] == 4
    # Remaining valid rows: Row 1, Row 7, Row 8
    assert len(cleaned_df) == 3
    assert set(cleaned_df["player_id"]) == {"P001", "P005", "P006"}


def test_engineer_features(processor, temp_dirty_csv):
    """Tests that features are calculated correctly including division checks."""
    raw_df = processor.load_data(temp_dirty_csv)
    cleaned_df, _ = processor.validate_data(raw_df)
    processed_df = processor.engineer_features(cleaned_df)

    # Check for correct columns
    assert "kills_per_minute" in processed_df.columns
    assert "score_per_minute" in processed_df.columns
    assert "kd_ratio" in processed_df.columns
    assert "survival_ratio" in processed_df.columns
    assert "score_per_kill" in processed_df.columns
    assert "efficiency_score" in processed_df.columns
    assert "ping_bucket" in processed_df.columns
    assert "duration_bucket" in processed_df.columns

    # Verify Row 1: P001,M001,India,Android,55,3200,18,4,420
    # duration_min = 420/60 = 7.0
    # kills_per_min = 18 / 7.0 = 2.5714...
    # score_per_min = 3200 / 7.0 = 457.14...
    # kd_ratio = 18 / (4 + 1) = 3.6
    # survival_ratio = 18 / (4 + 1) = 3.6
    # score_per_kill = 3200 / (18 + 1) = 168.421...
    # efficiency = (3200 * 0.5) + (18 * 30) - (4 * 10) = 1600 + 540 - 40 = 2100
    p001 = processed_df[processed_df["player_id"] == "P001"].iloc[0]
    assert pytest.approx(p001["kills_per_minute"], 0.001) == 2.5714
    assert pytest.approx(p001["score_per_minute"], 0.001) == 457.1428
    assert pytest.approx(p001["kd_ratio"], 0.001) == 3.6
    assert pytest.approx(p001["survival_ratio"], 0.001) == 3.6
    assert pytest.approx(p001["score_per_kill"], 0.001) == 168.421
    assert p001["efficiency_score"] == 2100.0
    assert p001["ping_bucket"] == "51-100"  # 55 is in 51-100
    assert p001["duration_bucket"] == "Medium"  # 420 is in 300 < x <= 600

    # Verify Row 7 (P005): 0 deaths
    # kd_ratio = 10 / (0 + 1) = 10.0
    # efficiency = (5000 * 0.5) + (10 * 30) - (0 * 10) = 2500 + 300 - 0 = 2800.0
    p005 = processed_df[processed_df["player_id"] == "P005"].iloc[0]
    assert p005["kd_ratio"] == 10.0
    assert p005["efficiency_score"] == 2800.0
    assert p005["ping_bucket"] == "0-50"
    assert p005["duration_bucket"] == "Medium"

    # Verify Row 8 (P006): 0 kills
    # score_per_kill = 4000 / (0 + 1) = 4000.0
    p006 = processed_df[processed_df["player_id"] == "P006"].iloc[0]
    assert p006["score_per_kill"] == 4000.0
    assert p006["ping_bucket"] == "101-150"  # 120 is in 101-150


def test_get_summary(processor, temp_csv):
    """Tests calculating summary metrics on processed data."""
    raw_df = processor.load_data(temp_csv)
    cleaned_df, _ = processor.validate_data(raw_df)
    processed_df = processor.engineer_features(cleaned_df)
    summary = processor.get_summary(processed_df)

    assert summary["total_matches"] == 2  # M001, M002
    assert summary["unique_players"] == 3  # P001, P002, P003
    assert summary["average_score"] == pytest.approx(35000.0)  # (3200 + 2800 + 99000)/3
    assert summary["average_kills"] == pytest.approx(94.0)  # (18 + 14 + 250)/3
    assert summary["average_deaths"] == pytest.approx(3.0)  # (4 + 5 + 0)/3
    assert summary["average_ping"] == pytest.approx(71.6666, 0.001)  # (55 + 70 + 90)/3
    assert summary["region_distribution"] == {"India": 2, "SEA": 1}
    assert summary["device_distribution"] == {"Android": 2, "iOS": 1}


def test_aggregate_player_stats(processor, temp_csv):
    """Tests the placeholder player statistics aggregation method."""
    raw_df = processor.load_data(temp_csv)
    cleaned_df, _ = processor.validate_data(raw_df)
    processed_df = processor.engineer_features(cleaned_df)
    agg_df = processor.aggregate_player_stats(processed_df)

    assert isinstance(agg_df, pd.DataFrame)
    assert len(agg_df) == 3
    assert "player_id" in agg_df.columns
    assert "total_matches_played" in agg_df.columns
    assert "average_efficiency" in agg_df.columns
    assert "overall_kd_ratio" in agg_df.columns

    p001_agg = agg_df[agg_df["player_id"] == "P001"].iloc[0]
    assert p001_agg["total_matches_played"] == 1
    assert p001_agg["total_score"] == 3200


def test_full_pipeline_process(processor, temp_csv):
    """Tests running the entire end-to-end pipeline."""
    result = processor.process(temp_csv)

    assert "raw_df" in result
    assert "processed_df" in result
    assert "validation_report" in result
    assert "summary_report" in result

    assert len(result["raw_df"]) == 3
    assert len(result["processed_df"]) == 3
    assert result["validation_report"]["duplicates_removed"] == 0
    assert result["summary_report"]["total_matches"] == 2


def test_structured_logging_file(tmp_path):
    """Tests that logging writes JSON format records to the designated log file."""
    log_file = tmp_path / "test_run.log"
    processor = MatchDataProcessor(log_file=str(log_file))
    
    # Trigger some logs
    try:
        processor.load_data("invalid_file_name_xyz.csv")
    except FileNotFoundError:
        pass
    
    # Read the log file and verify JSON format
    assert os.path.exists(str(log_file))
    with open(log_file, "r") as f:
        lines = f.readlines()
        
    assert len(lines) > 0
    # Attempt to parse the last log line as JSON
    last_log = json.loads(lines[-1])
    assert "timestamp" in last_log
    assert "level" in last_log
    assert "message" in last_log
    assert "logger" in last_log
