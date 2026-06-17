"""Machine learning anomaly detector wrapper using Isolation Forest."""

import logging
from abc import ABC, abstractmethod
from typing import Tuple
import pandas as pd
from sklearn.ensemble import IsolationForest

from .constants import ML_FEATURES, ISOLATION_FOREST_PARAMS
from .exceptions import ModelTrainingError, ModelInferenceError

logger = logging.getLogger(__name__)


class BaseMLDetector(ABC):
    """Abstract base class for machine learning anomaly detectors.

    This interface guarantees that the Isolation Forest model can be replaced
    later with a different machine learning model if required.
    """

    @abstractmethod
    def fit(self, df: pd.DataFrame) -> None:
        """Trains the machine learning model.

        Args:
            df: DataFrame containing the training data.
        """
        pass

    @abstractmethod
    def predict(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """Runs anomaly detection inference.

        Args:
            df: DataFrame containing the inference data.

        Returns:
            A tuple of (ml_prediction, ml_anomaly_score) Series.
        """
        pass


class IsolationForestDetector(BaseMLDetector):
    """Anomaly detector wrapper that encapsulates scikit-learn's Isolation Forest."""

    def __init__(self, contamination: float = None, random_state: int = None) -> None:
        """Initializes the IsolationForestDetector.

        Args:
            contamination: Contamination parameter (proportion of outliers).
                           If None, loads default from constants.
            random_state: Random state for reproducibility.
                          If None, loads default from constants.
        """
        params = ISOLATION_FOREST_PARAMS.copy()
        if contamination is not None:
            params["contamination"] = contamination
        if random_state is not None:
            params["random_state"] = random_state

        self.model = IsolationForest(**params)
        self._is_fitted = False
        logger.info(
            f"IsolationForestDetector initialized with parameters: {params}"
        )

    def fit(self, df: pd.DataFrame) -> None:
        """Fits the Isolation Forest model using the designated ML features.

        Args:
            df: DataFrame containing match telemetry and engineered features.

        Raises:
            ModelTrainingError: If training fails.
        """
        logger.info(f"Fitting Isolation Forest on {len(df)} rows.")
        if df.empty:
            msg = "Cannot fit Isolation Forest on an empty DataFrame."
            logger.error(msg)
            raise ModelTrainingError(msg)

        # Check that all required ML features are present
        missing_features = [f for f in ML_FEATURES if f not in df.columns]
        if missing_features:
            msg = f"Missing required ML features in input DataFrame: {missing_features}"
            logger.error(msg)
            raise ModelTrainingError(msg)

        try:
            # Extract features and fit model
            X = df[ML_FEATURES].copy()
            self.model.fit(X)
            self._is_fitted = True
            logger.info("Isolation Forest fitted successfully.")
        except Exception as e:
            msg = f"Failed to train Isolation Forest model: {str(e)}"
            logger.error(msg, exc_info=True)
            raise ModelTrainingError(msg) from e

    def predict(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """Runs predictions on the input DataFrame.

        Args:
            df: DataFrame containing match telemetry and engineered features.

        Returns:
            A tuple of two pandas Series aligned with the input df's index:
            1. ml_prediction (1 = normal, -1 = anomaly)
            2. ml_anomaly_score (raw decision function output, lower = more anomalous)

        Raises:
            ModelInferenceError: If model is not fitted or inference fails.
        """
        if not self._is_fitted:
            msg = "Isolation Forest model must be fitted before running predictions."
            logger.error(msg)
            raise ModelInferenceError(msg)

        if df.empty:
            logger.warning("Predicting on an empty DataFrame.")
            return (
                pd.Series(dtype=int, index=df.index),
                pd.Series(dtype=float, index=df.index),
            )

        # Check features
        missing_features = [f for f in ML_FEATURES if f not in df.columns]
        if missing_features:
            msg = f"Missing required ML features in input DataFrame: {missing_features}"
            logger.error(msg)
            raise ModelInferenceError(msg)

        try:
            X = df[ML_FEATURES].copy()
            
            # Predict outlier flag (1 = normal, -1 = outlier)
            predictions = self.model.predict(X)
            
            # Decision function score (lower values are more anomalous)
            anomaly_scores = self.model.decision_function(X)

            ml_prediction = pd.Series(predictions, index=df.index, dtype=int)
            ml_anomaly_score = pd.Series(anomaly_scores, index=df.index, dtype=float)

            logger.info(
                f"Isolation Forest inference completed. "
                f"Flagged {(ml_prediction == -1).sum()} anomalies out of {len(df)} rows."
            )
            return ml_prediction, ml_anomaly_score

        except Exception as e:
            msg = f"Inference failed: {str(e)}"
            logger.error(msg, exc_info=True)
            raise ModelInferenceError(msg) from e
