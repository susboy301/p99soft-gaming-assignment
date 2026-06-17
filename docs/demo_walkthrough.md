# Demo Walkthrough Guide

This walkthrough guides you through generating the lightweight demo dataset, inspecting its schemas, launching the dashboard, and verifying that the demo data is displayed correctly.

---

## Step 1: Run the Demo Dataset Generator

To generate the lightweight demo dataset, run the following command in your terminal:

```bash
# Verify virtual environment is active, then execute:
python -m experiments.generate_demo_data
```

This script will run the full analytics pipeline using a reduced volume:
* **Unique Players**: 500
* **Total Match Telemetry Records**: 5,000
* **Output Folder**: `outputs/demo/`
* **Isolated Database**: `outputs/demo/gameops_demo.db`

---

## Step 2: Verify the Generated Outputs

Check that the following files have been created in the `outputs/demo/` folder:

* **Raw & Processed Data**:
  - `raw_data.csv`: 5,000 rows of raw match records.
  - `processed_matches.csv`: Match records with engineered features (KPM, SPM, KD, SPK, efficiency score, buckets).
* **Anti-Cheat Outputs**:
  - `clean_matches.csv`: Matches that passed all Policy B rules and Isolation Forest check.
  - `suspicious_matches.csv`: Flagged anomalous matches.
  - `player_risk.csv`: Risk metrics aggregated per player.
* **Leaderboard & Matchmaking**:
  - `player_stats.csv`: Aggregated career metrics per clean player.
  - `global_leaderboard.csv`: Standings of players who played at least 3 matches, excluding repeat offenders.
  - `match_groups.csv`: Matchmaking groups of size 5 (90 groups created in demo).
  - `unmatched_players.csv`: Players who could not be grouped.
* **Evaluations & Database**:
  - `anomaly_evaluation.json`, `leaderboard_evaluation.json`, `matchmaking_evaluation.json`.
  - `system_report.json`: Execution runtimes and database persistence metrics.
  - `gameops_demo.db`: SQLite database file populated with demo records.

---

## Step 3: Launch the Dashboard

Start the Streamlit application using the launch wrapper:

```bash
python run_dashboard.py
```

The terminal will print the local URL: `http://localhost:8501`. Open it in your web browser.

---

## Step 4: Toggle the Demo Dataset in the Dashboard

By default, the dashboard loads the production-volume dataset (`outputs/latest`). Follow these steps to switch to the demo data:

1. Locate the **🎮 GameOps Control** sidebar panel on the left.
2. Click the **Select Dataset** dropdown.
3. Select **outputs/demo**.
4. The dashboard will reload. The green badge should say **● Pipeline Outputs Healthy**.

---

## Step 5: Verify Visual KPIs

Navigate through the pages in the sidebar to verify the demo metrics:

1. **1. Overview Dashboard**:
   - Check the **Total Players** KPI card: It should display **500** (instead of 10,000).
   - Check the **Total Matches** card: It should display **5,000** (instead of 100,000).
2. **3. Leaderboards**:
   - Check the **Ranked Players** card: It should show the number of players with at least 3 matches (around **498**).
3. **4. Matchmaking**:
   - Check the **Total Groups** card: It should display **90** (instead of 1,800+).
4. **5. System Health**:
   - Verify the SQL database tables audit counts correspond to the demo database.
