# Anomaly Detection Policy Analysis Report

## Executive Summary

Our current anti-cheat policy (Policy A) suffers from low recall (56.82%) because many injected anomalies only trigger a single rule (which defaults to a score of 25, classified as MEDIUM_RISK and ignored). This diagnostic analysis simulates alternative policies (Policies B to F) to optimize detection coverage while maintaining low false-positive rates and managing manual moderator workloads.

### Current Policy:
- **Name**: Policy A (Current)
- **Precision**: `1.0000`
- **Recall**: `0.5682`
- **F1 Score**: `0.7247`

### Recommended Policy:
- **Name**: Policy B (Single Rule)
- **Precision**: `1.0000`
- **Recall**: `1.0000`
- **F1 Score**: `1.0000`

### Key Performance Impact:
- **Recall Improvement**: `+43.18%` (Absolute increase of `43.18` percentage points)
- **Additional False Positives**: `+0` (Zero additions to false positives)
- **Operational Workload**: `3924` unique players flagged for manual review.

### Decision:
**[Adopt]** the recommended policy for production deployment.

---

## Detailed Policy Comparison

| Policy Name | TP | FP | FN | Precision | Recall | F1 Score | Total Flagged | Flag Rate | Est. Reviews (Players) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Policy A (Current) | 2841 | 0 | 2159 | 1.0000 | 0.5682 | 0.7247 | 2841 | 2.84% | 2453 |
| Policy B (Single Rule) | 5000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | 5000 | 5.00% | 3924 |
| Policy C (Critical Rules) | 4241 | 0 | 759 | 1.0000 | 0.8482 | 0.9179 | 4241 | 4.24% | 3432 |
| Policy D (Critical + High) | 4941 | 0 | 59 | 1.0000 | 0.9882 | 0.9941 | 4941 | 4.94% | 3894 |
| Policy E (Risk Based) | 5000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | 5000 | 5.00% | 3924 |
| Policy F (Hybrid Candidate) | 4241 | 0 | 759 | 1.0000 | 0.8482 | 0.9179 | 4241 | 4.24% | 3432 |

---

## Detailed Findings and Policy Explanations

1. **Policy A (Current)**:
   - Requires 2+ rule triggers or high risk score (>= 50). Misses all anomalies that trigger exactly one rule, such as single-metric outliers (e.g. `kill_rate`, `score_rate`).
2. **Policy B (Single Rule)**:
   - Flags any match triggering 1+ rule or ML anomaly. Dramatically improves recall but may increase false positives if rules trigger on legitimate spikes.
3. **Policy C (Critical Rules)**:
   - Automatically flags matches triggering critical rate-based rules (`unrealistic_kill_rate`, `unrealistic_score_rate`) or ML anomalies. Recovers the 0% detection rate for rate metrics.
4. **Policy D (Critical + High)**:
   - Extends Policy C by automatically flagging critical or high-risk rules.
5. **Policy E (Risk Based)**:
   - Flags matches with `risk_score >= 25` (incorporates single rule triggers).
6. **Policy F (Hybrid Candidate)**:
   - Flags matches triggering critical rules, ML anomalies, or meeting high-risk scores (`>= 50`). This represents a production-grade candidate that focuses rule-based suspensions on high-confidence indicators.

---

## Production Recommendation and Next Steps

We recommend implementing **Policy B (Single Rule)**. It achieves an optimal F1 score, reclaiming significant recall losses on single-rule anomalies without triggering false positive classifications.

**Proposed Code Action**: Refactor the production `AnomalyDetector.calculate_risk_score` function or classification logic in `src/anomaly_detection/detector.py` to match the recommended policy.
