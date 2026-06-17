"""Main orchestrator detector for anti-cheat and anomaly detection."""

import logging
from typing import Any, Dict, Tuple
import pandas as pd

from .constants import (
    RISK_LEVEL_HIGH,
    RISK_LEVEL_MEDIUM,
    RISK_LEVEL_LOW,
)
from .exceptions import AnomalyDetectionError
from .rule_engine import RuleEngine
from .isolation_forest_detector import BaseMLDetector, IsolationForestDetector
from .risk_scoring import (
    calculate_risk_scores,
    classify_risk_levels,
    determine_detection_sources,
)

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Orchestrates deterministic anti-cheat rules and machine learning outlier detection.

    Processes telemetry to identify high-risk players/matches and split the data
    into suspicious and trusted sets.
    """

    def __init__(
        self,
        ml_detector: BaseMLDetector = None,
        rule_engine: RuleEngine = None,
    ) -> None:
        """Initializes the AnomalyDetector with rules and ML models.

        Args:
            ml_detector: Replaceable machine learning detector. If None,
                         defaults to IsolationForestDetector.
            rule_engine: Extensible rule evaluation engine. If None,
                         defaults to RuleEngine with core rules.
        """
        self.ml_detector = (
            ml_detector if ml_detector is not None else IsolationForestDetector()
        )
        self.rule_engine = (
            rule_engine if rule_engine is not None else RuleEngine()
        )
        logger.info("AnomalyDetector orchestration engine initialized.")

    def run_rule_engine(self, df: pd.DataFrame) -> pd.DataFrame:
        """Runs the rule engine to append rule trigger analytics.

        Appends columns:
        - rule_trigger_count
        - triggered_rules

        Args:
            df: Input DataFrame.

        Returns:
            A new DataFrame with rule engine results appended.
        """
        logger.info("Executing Rule Engine step.")
        df_out = df.copy()
        
        # Rule engine evaluation
        counts, rules_list = self.rule_engine.evaluate(df_out)
        
        df_out["rule_trigger_count"] = counts
        df_out["triggered_rules"] = rules_list
        return df_out

    def run_ml_detector(self, df: pd.DataFrame) -> pd.DataFrame:
        """Runs the machine learning detector to flag outliers.

        Automatically fits the model first if it hasn't been trained yet.

        Appends columns:
        - ml_prediction
        - ml_anomaly_score

        Args:
            df: Input DataFrame.

        Returns:
            A new DataFrame with ML predictions appended.
        """
        logger.info("Executing ML Outlier Detection step.")
        df_out = df.copy()

        # If the model is an IsolationForestDetector wrapper, check if it's fitted.
        # Otherwise, attempt to fit it if possible.
        # Fit on this dataset if it hasn't been fitted.
        if hasattr(self.ml_detector, "_is_fitted") and not self.ml_detector._is_fitted:
            logger.info("ML detector model not trained yet. Training model on current batch.")
            self.ml_detector.fit(df_out)

        predictions, scores = self.ml_detector.predict(df_out)
        
        df_out["ml_prediction"] = predictions
        df_out["ml_anomaly_score"] = scores
        return df_out

    def calculate_risk_score(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculates final risk scores, risk levels, and detection sources.

        Appends columns:
        - risk_score
        - risk_level
        - detection_source
        - is_suspicious

        Args:
            df: DataFrame containing rule_trigger_count and ml_prediction.

        Returns:
            A new DataFrame with risk score fields appended.
        """
        logger.info("Executing Risk Score calculation step.")
        df_out = df.copy()

        # Verify required columns are present
        required = ["rule_trigger_count", "ml_prediction"]
        missing = [col for col in required if col not in df_out.columns]
        if missing:
            msg = f"Missing columns required for risk scoring: {missing}"
            logger.error(msg)
            raise AnomalyDetectionError(msg)

        # 1. Compute risk score
        risk_score = calculate_risk_scores(
            df_out["rule_trigger_count"], df_out["ml_prediction"]
        )

        # 2. Classify risk level
        risk_level = classify_risk_levels(risk_score)

        # 3. Determine detection source (any rule fired vs ml flag)
        detection_source = determine_detection_sources(
            df_out["rule_trigger_count"], df_out["ml_prediction"]
        )

        # 4. Flag suspicious matches
        # Suspicious if: rules >= 1 OR ml predicts anomaly (-1)
        is_suspicious = (
            (df_out["rule_trigger_count"] >= 1)
            | (df_out["ml_prediction"] == -1)
        )


        df_out["risk_score"] = risk_score
        df_out["risk_level"] = risk_level
        df_out["detection_source"] = detection_source
        df_out["is_suspicious"] = is_suspicious

        return df_out

    def split_datasets(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Splits the dataset into suspicious and clean match telemetry.

        Args:
            df: DataFrame containing the 'is_suspicious' flag.

        Returns:
            A tuple of (suspicious_matches_df, clean_matches_df).
        """
        logger.info("Splitting dataset into suspicious and clean records.")
        if "is_suspicious" not in df.columns:
            msg = "Missing 'is_suspicious' column in DataFrame to split datasets."
            logger.error(msg)
            raise AnomalyDetectionError(msg)

        suspicious_df = df[df["is_suspicious"]].copy()
        clean_df = df[~df["is_suspicious"]].copy()

        logger.info(
            f"Split dataset: suspicious_matches={len(suspicious_df)}, "
            f"clean_matches={len(clean_df)}"
        )
        return suspicious_df, clean_df

    def aggregate_player_risk(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates match anomaly telemetry per player.

        Computes cumulative player risk profiles, allowing for simple downstream
        flagging of repeat cheaters or suspicious matchmakers.

        Args:
            df: Processed DataFrame containing risk analytics columns.

        Returns:
            A pandas DataFrame aggregated by player_id.
        """
        logger.info("Aggregating player risk profiling helper.")
        if df.empty:
            return pd.DataFrame(
                columns=[
                    "player_id",
                    "total_matches",
                    "suspicious_matches",
                    "average_risk_score",
                    "max_risk_score",
                    "high_risk_matches",
                    "medium_risk_matches",
                    "low_risk_matches",
                    "repeat_offender",
                ]
            )

        # Ensure required columns exist
        required = ["player_id", "is_suspicious", "risk_score", "risk_level"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            msg = f"Missing columns required for player risk aggregation: {missing}"
            logger.error(msg)
            raise AnomalyDetectionError(msg)

        # Helper masks for risk levels
        df_working = df.copy()
        df_working["is_high_risk"] = df_working["risk_level"] == RISK_LEVEL_HIGH
        df_working["is_med_risk"] = df_working["risk_level"] == RISK_LEVEL_MEDIUM
        df_working["is_low_risk"] = df_working["risk_level"] == RISK_LEVEL_LOW

        # Group and aggregate
        agg_df = (
            df_working.groupby("player_id")
            .agg(
                total_matches=("match_id", "count"),
                suspicious_matches=("is_suspicious", "sum"),
                average_risk_score=("risk_score", "mean"),
                max_risk_score=("risk_score", "max"),
                high_risk_matches=("is_high_risk", "sum"),
                medium_risk_matches=("is_med_risk", "sum"),
                low_risk_matches=("is_low_risk", "sum"),
            )
            .reset_index()
        )

        # Ensure correct integer types
        for col in [
            "total_matches",
            "suspicious_matches",
            "high_risk_matches",
            "medium_risk_matches",
            "low_risk_matches",
        ]:
            agg_df[col] = agg_df[col].astype(int)

        # Repeat offender is True if player has > 1 suspicious matches
        agg_df["repeat_offender"] = agg_df["suspicious_matches"] > 1

        logger.info(f"Aggregated risk profiles for {len(agg_df)} unique players.")
        return agg_df

    def detect(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Orchestrates the end-to-end anomaly detection pipeline on match data.

        Args:
            df: Input processed DataFrame containing engineered features.

        Returns:
            A dictionary containing:
            - "full_results_df": DataFrame with rules, ML and risk score columns.
            - "suspicious_matches_df": Flagged records (anti-cheat pipeline outputs).
            - "clean_matches_df": Trusted records to feed matchmaking/leaderboard.
            - "summary_report": High-level detection dashboard metrics.
        """
        logger.info("Starting complete anomaly detection pipeline.")

        # 1. Run Rule Engine
        df_rules = self.run_rule_engine(df)

        # 2. Run ML Outlier Detection
        df_ml = self.run_ml_detector(df_rules)

        # 3. Calculate Risk Scoring & Suspicous Flags
        full_results_df = self.calculate_risk_score(df_ml)

        # 4. Split clean and suspicious datasets
        suspicious_df, clean_df = self.split_datasets(full_results_df)

        # 5. Compile Summary Report
        total_matches = len(full_results_df)
        suspicious_matches = len(suspicious_df)
        clean_matches = len(clean_df)
        
        high_risk = int((full_results_df["risk_level"] == RISK_LEVEL_HIGH).sum())
        med_risk = int((full_results_df["risk_level"] == RISK_LEVEL_MEDIUM).sum())
        low_risk = int((full_results_df["risk_level"] == RISK_LEVEL_LOW).sum())

        percentage_flagged = (
            (suspicious_matches / total_matches) * 100
            if total_matches > 0
            else 0.0
        )

        # Breakdowns of detection sources for suspicious matches
        flagged_rules_only = int(
            (suspicious_df["detection_source"] == "rules").sum()
        )
        flagged_ml_only = int(
            (suspicious_df["detection_source"] == "ml").sum()
        )
        flagged_both = int(
            (suspicious_df["detection_source"] == "both").sum()
        )

        summary_report = {
            "total_matches": total_matches,
            "suspicious_matches": suspicious_matches,
            "clean_matches": clean_matches,
            "high_risk_matches": high_risk,
            "medium_risk_matches": med_risk,
            "low_risk_matches": low_risk,
            "percentage_flagged": percentage_flagged,
            "flagged_by_rules_only": flagged_rules_only,
            "flagged_by_ml_only": flagged_ml_only,
            "flagged_by_both": flagged_both,
        }

        logger.info(
            f"Anomaly detection complete. Flagged {suspicious_matches} matches "
            f"({percentage_flagged:.2f}%) as suspicious."
        )

        return {
            "full_results_df": full_results_df,
            "suspicious_matches_df": suspicious_df,
            "clean_matches_df": clean_df,
            "summary_report": summary_report,
        }
