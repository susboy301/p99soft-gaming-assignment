# Evaluation Consistency Audit Report (Phase D)

This report details the investigation into the discrepancies between the leaderboard evaluation outputs and the policy impact simulation analysis.

---

## 1. Finding Overview

A discrepancy was identified between:
1. `leaderboard_evaluation.json` reporting `removed_suspicious_players = []`.
2. `policy_impact_analysis.json` reporting `910` banned players removed and a completely purged Top 10.

### Root Cause Analysis
The discrepancy is classified as a **Defect in the evaluation harness** (`experiments/run_full_system.py`).

- **Lineage Bug**: In `run_full_system.py`, the unfiltered leaderboard standing was generated using:
  ```python
  unfiltered_results = leaderboard_service.build(clean_df, player_risk_df=None)
  ```
  `clean_df` contains matches that *already* had all suspicious telemetry filtered out by the anomaly detector. Thus, even without player-level repeat offender exclusions (`player_risk_df=None`), the cheaters' high-scoring matches were already missing, and they could not make it into the Top 10.
- **Correct Behavior**: The unfiltered leaderboard represents the state of the standings *without any anti-cheat active*. Thus, it must be built using the raw processed matches (`processed_df` / `processed_matches.csv`) which still contains all matches.

---

## 2. Lineage and Methodology

### Historical Lineage (Defect State)
```mermaid
graph TD
    Processed[processed_matches.csv] --> Detector[AnomalyDetector]
    Detector --> Clean[clean_matches.csv]
    Clean -->|Filtered| LB_Filtered[global_leaderboard.csv]
    Clean -->|Unfiltered| LB_Unfiltered[unfiltered_standings]
    LB_Filtered & LB_Unfiltered --> Eval[leaderboard_evaluation.json]
```

### Corrected Lineage (Fixed State)
```mermaid
graph TD
    Processed[processed_matches.csv] --> Detector[AnomalyDetector]
    Detector --> Clean[clean_matches.csv]
    Clean -->|Filtered| LB_Filtered[global_leaderboard.csv]
    Processed -->|Unfiltered| LB_Unfiltered[unfiltered_standings]
    LB_Filtered & LB_Unfiltered --> Eval[leaderboard_evaluation.json]
```

---

## 3. Resolution and Corrections

We applied the recommended correction to `experiments/run_full_system.py`:
- **Modified Line**: `unfiltered_results = leaderboard_service.build(processed_df, player_risk_df=None)`
- **Impact**: The unfiltered leaderboard now correctly includes cheaters' anomalous scores. The evaluation comparison now successfully detects that all **10 cheaters** are removed from the Top 10 standings, aligning it with the conclusions of `policy_impact_analysis.json`.
