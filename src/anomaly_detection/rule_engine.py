"""Rule engine for evaluation of deterministic anomaly rules."""

import logging
from abc import ABC, abstractmethod
from typing import List, Tuple
import pandas as pd

from .exceptions import RuleExecutionError

logger = logging.getLogger(__name__)


class BaseRule(ABC):
    """Abstract base class for all deterministic anomaly detection rules."""

    @property
    @abstractmethod
    def name(self) -> str:
        """The identifier name of the rule."""
        pass

    @property
    @abstractmethod
    def reason(self) -> str:
        """The explanation of why the rule was triggered."""
        pass

    @abstractmethod
    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        """Evaluates the rule against the DataFrame.

        Args:
            df: DataFrame containing match telemetry and engineered features.

        Returns:
            A boolean pandas Series where True indicates the rule was triggered.
        """
        pass


class ImpossibleScoreRule(BaseRule):
    """Rule 1: score > 50000."""

    @property
    def name(self) -> str:
        return "impossible_score"

    @property
    def reason(self) -> str:
        return "Impossible score threshold exceeded"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["score"] > 50000


class ImpossibleKillsRule(BaseRule):
    """Rule 2: kills > 100."""

    @property
    def name(self) -> str:
        return "impossible_kills"

    @property
    def reason(self) -> str:
        return "Impossible kill count"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["kills"] > 100


class UnrealisticKillRateRule(BaseRule):
    """Rule 3: kills_per_minute > 15."""

    @property
    def name(self) -> str:
        return "unrealistic_kill_rate"

    @property
    def reason(self) -> str:
        return "Unrealistic kill rate"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["kills_per_minute"] > 15


class UnrealisticScoreRateRule(BaseRule):
    """Rule 4: score_per_minute > 5000."""

    @property
    def name(self) -> str:
        return "unrealistic_score_rate"

    @property
    def reason(self) -> str:
        return "Unrealistic score rate"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["score_per_minute"] > 5000


class PerfectCombatPerformanceRule(BaseRule):
    """Rule 5: kills > 50 AND deaths == 0."""

    @property
    def name(self) -> str:
        return "perfect_combat_performance"

    @property
    def reason(self) -> str:
        return "Perfect combat performance anomaly"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return (df["kills"] > 50) & (df["deaths"] == 0)


class HighScoreShortMatchRule(BaseRule):
    """Rule 6: match_duration_seconds < 120 AND score > 10000."""

    @property
    def name(self) -> str:
        return "high_score_short_match"

    @property
    def reason(self) -> str:
        return "Score too high for match duration"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return (df["match_duration_seconds"] < 120) & (df["score"] > 10000)


class EfficiencyScoreAnomalyRule(BaseRule):
    """Rule 7: efficiency_score > 50000."""

    @property
    def name(self) -> str:
        return "efficiency_score_anomaly"

    @property
    def reason(self) -> str:
        return "Efficiency score anomaly"

    def evaluate(self, df: pd.DataFrame) -> pd.Series:
        return df["efficiency_score"] > 50000


class RuleEngine:
    """Orchestrates the evaluation of deterministic anomaly detection rules."""

    def __init__(self, rules: List[BaseRule] = None) -> None:
        """Initializes the RuleEngine with a list of rules.

        Args:
            rules: Initial list of rules. If None, registers default rules.
        """
        if rules is None:
            self.rules = [
                ImpossibleScoreRule(),
                ImpossibleKillsRule(),
                UnrealisticKillRateRule(),
                UnrealisticScoreRateRule(),
                PerfectCombatPerformanceRule(),
                HighScoreShortMatchRule(),
                EfficiencyScoreAnomalyRule(),
            ]
        else:
            self.rules = list(rules)
        logger.info(f"RuleEngine initialized with {len(self.rules)} rules.")

    def register_rule(self, rule: BaseRule) -> None:
        """Registers a new rule in the engine.

        Args:
            rule: Rule to add.
        """
        self.rules.append(rule)
        logger.info(f"Registered new rule: {rule.name}")

    def evaluate(self, df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """Evaluates all registered rules on the provided DataFrame.

        Args:
            df: Processed DataFrame.

        Returns:
            A tuple of (rule_trigger_count, triggered_rules) Series.

        Raises:
            RuleExecutionError: If evaluation fails.
        """
        logger.info(f"Evaluating {len(self.rules)} rules on {len(df)} rows.")
        if df.empty:
            logger.warning("Evaluating rules on an empty DataFrame.")
            return (
                pd.Series(0, index=df.index, dtype=int),
                pd.Series([[] for _ in range(len(df))], index=df.index, dtype=object),
            )

        try:
            # Evaluate each rule to get a boolean DataFrame
            results_dict = {}
            for rule in self.rules:
                # Ensure output is a boolean Series
                results_dict[rule.name] = rule.evaluate(df).astype(bool)

            df_results = pd.DataFrame(results_dict, index=df.index)

            # Sum horizontally to get total rules triggered per row
            rule_trigger_count = df_results.sum(axis=1).astype(int)

            # Generate list of triggered rule names for each row
            # Using lists is necessary since triggered_rules stores a collection
            triggered_rules = df_results.apply(
                lambda row: [col for col, val in row.items() if val], axis=1
            )

            logger.info("Deterministic rules evaluation completed.")
            return rule_trigger_count, triggered_rules

        except Exception as e:
            msg = f"Rule execution failed: {str(e)}"
            logger.error(msg, exc_info=True)
            raise RuleExecutionError(msg) from e
