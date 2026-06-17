"""Unit tests for the Anomaly Detection engine."""

import pytest
import pandas as pd
import numpy as np
from src.anomaly_detection.rule_engine import (
    RuleEngine,
    ImpossibleScoreRule,
    ImpossibleKillsRule,
    UnrealisticKillRateRule,
    UnrealisticScoreRateRule,
    PerfectCombatPerformanceRule,
    HighScoreShortMatchRule,
    EfficiencyScoreAnomalyRule,
)
from src.anomaly_detection.isolation_forest_detector import (
    IsolationForestDetector,
)
from src.anomaly_detection.detector import AnomalyDetector
from src.anomaly_detection.exceptions import (
    ModelTrainingError,
    ModelInferenceError,
    RuleExecutionError,
)
from src.anomaly_detection.constants import (
    ML_FEATURES,
    RISK_LEVEL_HIGH,
    RISK_LEVEL_MEDIUM,
    RISK_LEVEL_LOW,
    SOURCE_BOTH,
    SOURCE_RULES,
    SOURCE_ML,
    SOURCE_NONE,
)


@pytest.fixture
def base_match_data():
    """Generates a base valid processed dataframe containing required features."""
    return pd.DataFrame(
        {
            "player_id": ["P001", "P002", "P003"],
            "match_id": ["M001", "M001", "M002"],
            "region": ["India", "India", "SEA"],
            "device": ["Android", "Android", "iOS"],
            "ping": [50, 70, 90],
            "score": [2000, 1500, 3000],
            "kills": [5, 2, 8],
            "deaths": [2, 3, 1],
            "match_duration_seconds": [300, 300, 300],
            "kills_per_minute": [1.0, 0.4, 1.6],
            "score_per_minute": [400.0, 300.0, 600.0],
            "kd_ratio": [1.666, 0.5, 4.0],
            "survival_ratio": [1.666, 0.5, 4.0],
            "score_per_kill": [333.3, 500.0, 333.3],
            "efficiency_score": [1130.0, 780.0, 1730.0],
        }
    )


def test_rules_individually(base_match_data):
    """Test individual rule evaluation logic."""
    df = base_match_data.copy()

    # Rule 1: score > 50000
    r1 = ImpossibleScoreRule()
    df.loc[0, "score"] = 60000
    assert r1.evaluate(df).tolist() == [True, False, False]
    df.loc[0, "score"] = 2000  # Reset

    # Rule 2: kills > 100
    r2 = ImpossibleKillsRule()
    df.loc[1, "kills"] = 120
    assert r2.evaluate(df).tolist() == [False, True, False]
    df.loc[1, "kills"] = 2  # Reset

    # Rule 3: kills_per_minute > 15
    r3 = UnrealisticKillRateRule()
    df.loc[2, "kills_per_minute"] = 18.0
    assert r3.evaluate(df).tolist() == [False, False, True]
    df.loc[2, "kills_per_minute"] = 1.6  # Reset

    # Rule 4: score_per_minute > 5000
    r4 = UnrealisticScoreRateRule()
    df.loc[0, "score_per_minute"] = 6000.0
    assert r4.evaluate(df).tolist() == [True, False, False]
    df.loc[0, "score_per_minute"] = 400.0  # Reset

    # Rule 5: kills > 50 AND deaths == 0
    r5 = PerfectCombatPerformanceRule()
    df.loc[1, "kills"] = 55
    df.loc[1, "deaths"] = 0
    assert r5.evaluate(df).tolist() == [False, True, False]
    df.loc[1, "kills"] = 2  # Reset
    df.loc[1, "deaths"] = 3  # Reset

    # Rule 6: match_duration_seconds < 120 AND score > 10000
    r6 = HighScoreShortMatchRule()
    df.loc[2, "match_duration_seconds"] = 90
    df.loc[2, "score"] = 12000
    assert r6.evaluate(df).tolist() == [False, False, True]
    df.loc[2, "match_duration_seconds"] = 300  # Reset
    df.loc[2, "score"] = 3000  # Reset

    # Rule 7: efficiency_score > 50000
    r7 = EfficiencyScoreAnomalyRule()
    df.loc[0, "efficiency_score"] = 60000.0
    assert r7.evaluate(df).tolist() == [True, False, False]


def test_rule_engine_evaluate(base_match_data):
    """Test rule engine execution and aggregated outputs."""
    df = base_match_data.copy()
    
    # Trigger score rule on Row 0 and kills rule on Row 1
    df.loc[0, "score"] = 60000
    df.loc[1, "kills"] = 150

    engine = RuleEngine()
    counts, triggered = engine.evaluate(df)

    assert counts.tolist() == [1, 1, 0]
    assert triggered.iloc[0] == ["impossible_score"]
    assert triggered.iloc[1] == ["impossible_kills"]
    assert triggered.iloc[2] == []


def test_isolation_forest_unfitted_raises_exception(base_match_data):
    """Test that predicting on an unfitted model raises ModelInferenceError."""
    detector = IsolationForestDetector()
    with pytest.raises(ModelInferenceError):
        detector.predict(base_match_data)


def test_isolation_forest_empty_fit_raises_exception():
    """Test that fitting on empty dataset raises ModelTrainingError."""
    detector = IsolationForestDetector()
    with pytest.raises(ModelTrainingError):
        detector.fit(pd.DataFrame())


def test_isolation_forest_fit_predict(base_match_data):
    """Test ML model training and outlier flagging on clean/dirty dataset."""
    detector = IsolationForestDetector(contamination=0.1)

    # Let's generate a slightly larger dataset to avoid singular model issues
    # Row 0 to 18: normal data
    # Row 19: outlier (extremely high scores/kills)
    rows = []
    for i in range(19):
        rows.append({
            "score": 1000 + i * 50,
            "kills": 2 + (i % 3),
            "deaths": 1 + (i % 2),
            "ping": 40 + (i % 5) * 10,
            "kills_per_minute": 0.5,
            "score_per_minute": 200.0,
            "kd_ratio": 2.0,
            "survival_ratio": 2.0,
            "score_per_kill": 500.0,
            "efficiency_score": 500.0,
        })
    # Add outlier
    rows.append({
        "score": 999999,
        "kills": 999,
        "deaths": 0,
        "ping": 999,
        "kills_per_minute": 99.0,
        "score_per_minute": 99999.0,
        "kd_ratio": 999.0,
        "survival_ratio": 999.0,
        "score_per_kill": 999999.0,
        "efficiency_score": 999999.0,
    })

    df = pd.DataFrame(rows)
    detector.fit(df)
    predictions, scores = detector.predict(df)

    assert len(predictions) == 20
    assert len(scores) == 20
    # Predictions must be 1 (normal) or -1 (anomaly)
    assert set(predictions).issubset({1, -1})
    # Outlier (Row 19) should be flagged as anomaly (-1)
    assert predictions.iloc[19] == -1


def test_detector_scoring_and_classification(base_match_data):
    """Test risk scoring, level mapping, detection source logic."""
    detector = AnomalyDetector()
    
    # We will pass a DataFrame directly to calculate_risk_score
    df = base_match_data.copy()
    
    # Row 0: 0 rules, Normal ML prediction (1)
    # Row 1: 1 rule, Anomaly ML prediction (-1)
    # Row 2: 2 rules, Normal ML prediction (1)
    df["rule_trigger_count"] = [0, 1, 2]
    df["ml_prediction"] = [1, -1, 1]

    processed_df = detector.calculate_risk_score(df)

    # Risk Score:
    # Row 0: (0 * 25) + (0 * 40) = 0
    # Row 1: (1 * 25) + (1 * 40) = 65
    # Row 2: (2 * 25) + (0 * 40) = 50
    assert processed_df["risk_score"].tolist() == [0, 65, 50]

    # Risk Levels:
    # Row 0: LOW_RISK
    # Row 1: HIGH_RISK
    # Row 2: HIGH_RISK
    assert processed_df["risk_level"].tolist() == [
        RISK_LEVEL_LOW,
        RISK_LEVEL_HIGH,
        RISK_LEVEL_HIGH,
    ]

    # Detection Sources (rule_trigger_count > 0, ml_prediction == -1):
    # Row 0: rule_trigger_count=0, ml_prediction=1 -> none
    # Row 1: rule_trigger_count=1, ml_prediction=-1 -> both
    # Row 2: rule_trigger_count=2, ml_prediction=1 -> rules
    assert processed_df["detection_source"].tolist() == [
        SOURCE_NONE,
        SOURCE_BOTH,
        SOURCE_RULES,
    ]

    # Suspicious matches:
    # Row 0: False (0 rules, Normal ML, risk score 0)
    # Row 1: True (ML predictions is -1, risk score 65)
    # Row 2: True (rules >= 2, risk score 50)
    assert processed_df["is_suspicious"].tolist() == [False, True, True]


def test_dataset_split(base_match_data):
    """Test splitting telemetry data into clean and suspicious frames."""
    detector = AnomalyDetector()
    df = base_match_data.copy()
    df["is_suspicious"] = [True, False, False]

    suspicious, clean = detector.split_datasets(df)

    assert len(suspicious) == 1
    assert len(clean) == 2
    assert suspicious["player_id"].tolist() == ["P001"]
    assert clean["player_id"].tolist() == ["P002", "P003"]


def test_aggregate_player_risk():
    """Test player risk aggregation profiling and repeat_offender logic."""
    detector = AnomalyDetector()
    
    # Player 1 (P001): 3 matches, 0 suspicious, low risk
    # Player 2 (P002): 2 matches, 2 suspicious, high risk -> repeat offender!
    # Player 3 (P003): 1 match, 1 suspicious, medium risk -> NOT repeat offender
    df = pd.DataFrame(
        {
            "player_id": ["P001", "P001", "P001", "P002", "P002", "P003"],
            "match_id": ["M01", "M02", "M03", "M01", "M02", "M01"],
            "is_suspicious": [False, False, False, True, True, True],
            "risk_score": [0, 10, 0, 65, 50, 25],
            "risk_level": [
                RISK_LEVEL_LOW,
                RISK_LEVEL_LOW,
                RISK_LEVEL_LOW,
                RISK_LEVEL_HIGH,
                RISK_LEVEL_HIGH,
                RISK_LEVEL_MEDIUM,
            ],
        }
    )

    agg = detector.aggregate_player_risk(df)

    # Verify aggregates
    assert len(agg) == 3
    
    p001 = agg[agg["player_id"] == "P001"].iloc[0]
    assert p001["total_matches"] == 3
    assert p001["suspicious_matches"] == 0
    assert p001["repeat_offender"] == False
    assert p001["max_risk_score"] == 10

    p002 = agg[agg["player_id"] == "P002"].iloc[0]
    assert p002["total_matches"] == 2
    assert p002["suspicious_matches"] == 2
    assert p002["repeat_offender"] == True
    assert p002["high_risk_matches"] == 2

    p003 = agg[agg["player_id"] == "P003"].iloc[0]
    assert p003["total_matches"] == 1
    assert p003["suspicious_matches"] == 1
    assert p003["repeat_offender"] == False
    assert p003["medium_risk_matches"] == 1


def test_edge_cases_empty_df():
    """Test evaluating on an empty DataFrame."""
    detector = AnomalyDetector()
    df_empty = pd.DataFrame(columns=["score", "kills", "deaths", "ping"])
    
    # Rules execution should handle empty dataframe gracefully
    counts, triggered = detector.rule_engine.evaluate(df_empty)
    assert len(counts) == 0
    assert len(triggered) == 0

    # Player risk aggregation on empty dataframe
    agg = detector.aggregate_player_risk(df_empty)
    assert len(agg) == 0


def test_edge_case_single_row(base_match_data):
    """Test evaluating on a single row dataframe."""
    detector = AnomalyDetector()
    df_single = base_match_data.iloc[[0]].copy()
    
    # Complete detect run (with fitting)
    results = detector.detect(df_single)
    
    assert results["summary_report"]["total_matches"] == 1
    assert len(results["full_results_df"]) == 1
