# Streamlit Dashboard User Acceptance Testing (UAT) Checklist

This checklist defines the manual and programmatic verification criteria for the GameOps Analytics dashboard. It covers pages, KPIs, interactive filters, search operations, and charts.

---

## Overview of Pages & Verification Criteria

### 1. Operations Overview Page
*   **KPI Cards**:
    *   **Anomaly Precision**: Displays the precision of the anti-cheat detector. Expected value: `100.00%`.
    *   **Anomaly Recall**: Displays the recall rate. Expected value: `100.00%`.
    *   **Repeat Offenders**: Total unique cheaters flagged across matches. Expected value: `910`.
    *   **Matchmaking Coverage**: Percentage of clean players successfully grouped. Expected value: `99.40%`.
    *   **Leaderboard Bans Excluded**: Count of repeat offenders removed from standings. Expected value: `910`.
    *   **Global Top Player**: Displays `P04486` with score `6,680.4`.
*   **Charts**:
    *   **Pipeline Execution Runtimes**: Bar chart showing durations of Module 1, 2, 3, and 4. Total runtime info box below.
*   **Tables**:
    *   **Ingestion & Telemetry Summary Table**: Displays Raw Matches Ingested (`100,000`), Eligible Career Players (`9,090` approx/estimate), and Suspicious Anomalies (`910`).
*   **Pass Criteria**: All 6 KPIs display correct values derived from `anomaly_evaluation.json`, `player_risk.csv`, `matchmaking_evaluation.json`, `policy_impact_analysis.json`, and `global_leaderboard.csv`. Run-time chart matches `system_report.json` exactly.

### 2. Anti-Cheat Diagnostics Page
*   **Charts**:
    *   **Policy Simulation Comparison Chart**: Plotted bar chart displaying precision, recall, and F1 score for Policies A-F.
    *   **Detection Rates by Category Chart**: Bar chart displaying detection rate percentages for each of the 7 cheat categories.
*   **Tables**:
    *   **Detailed Policy Metrics Table**: Expandable dataframe with detailed counts (TP, FP, FN) and flag rates for all policies.
    *   **Detection Rates by Category Table**: Dataframe containing injected count, detected, missed, and detection rate % for all 7 cheat rules.
    *   **Banned Repeat Offenders List**: Table displaying player ID, match count, average risk, and max risk score.
*   **Interactive Filters**:
    *   **Search Banned Players**: Text input box to filter banned player table by player ID.
*   **Pass Criteria**: Policy B shows 100% recall/F1. Categories `kill_rate` (Rule 3) and `score_rate` (Rule 4) are correctly shown as 100% detected under Policy B (but 0% under Policy A). Banned list is searchable.

### 3. Standings & Leaderboards Page
*   **Tables**:
    *   **Top Standings**: Ranking table displaying rank, player_id, leaderboard_score, matches_played, avg_score, avg_kills, avg_deaths, avg_ping, and region.
*   **Interactive Filters**:
    *   **Select Region Filter**: Dropdown sidebar selector to filter standings. Options include: `All`, `India`, `SEA`, `Europe`, `US`, `LATAM`.
    *   **Player Profile Search**: Text input search box.
*   **Search Features**:
    *   Searching for `P04486` displays "ELIGIBLE" badge and career metrics (Average score: `5,080.4`, Matches: `5`).
    *   Searching for banned player `P05690` displays "❌ BANNED" badge.
    *   Searching for ineligible/invalid player (e.g. `P99999`) displays warning that the player is not found or has less than 3 matches.
*   **Pass Criteria**: Region dropdown correctly filters rankings table (e.g. choosing India only shows India players). Player search displays correct badges and exact matching averages.

### 4. Matchmaking Recommendations Page
*   **Tables**:
    *   **Recommended Match Groups**: Groups of size 5 with Group ID, Region, Skill Tier, Player Collection list, Average Skill, Avg Ping, and Skill Variance.
    *   **Unmatched Leftovers Table**: Leftover players list with player ID and reason code.
*   **Charts**:
    *   **Skill Tier Distribution**: Bar chart displaying group count across tiers (Bronze, Silver, Gold, Platinum, Diamond).
*   **Interactive Filters**:
    *   **Region Filter**: Dropdown sidebar filter to restrict match groups by region.
    *   **Skill Tier Filter**: Dropdown sidebar filter to restrict match groups by tier.
*   **Pass Criteria**: Matchmaking coverage matches `99.40%` (9940 matched, 60 unmatched). Tiers and regions dropdowns filter the group list correctly. Skill distribution chart matches group counts per tier.

### 5. System Health Page
*   **Database Status Badge**: Displays "🟢 CONNECTED" SQLite database status.
*   **Tables & Charts**:
    *   **Database Row Counts**: Dataframe and bar chart showing row counts saved for players, matches, anomaly results, leaderboard, and matchmaking.
    *   **Detailed Runtimes Table**: Component runtimes from Module 1 to 4.
*   **Pass Criteria**: Database status shows CONNECTED. Persistence counts match SQLite database query counts (players: `10000`, matches: `95000`, anomaly: `100000`, leaderboard: `9048`, groups: `1988`).

### 6. Reports Page
*   **Interactive Dropdown**: Select report to read.
*   **Viewers**: Displays `system_report.json`, `policy_analysis_report.md`, `policy_impact_analysis.md`, and `anomaly_evaluation.json`.
*   **Pass Criteria**: All reports load cleanly and represent latest run values.

---

## UAT Summary Log

| Page | Feature | Expected Action / Output | Pass / Fail |
| :--- | :--- | :--- | :---: |
| **Sidebar** | Dataset Selector | Switches between `outputs/latest` and `outputs/demo` | PASS |
| **Overview** | KPI Metrics | Precision=100.0%, Recall=100.0%, repeat offenders=910 | PASS |
| **Overview** | Runtimes Chart | Displays component bars matching JSON values | PASS |
| **Anti-Cheat** | Policy Chart | Policies B and E show 1.00 score bars | PASS |
| **Anti-Cheat** | Category Breakdown | Rate anomalies show 100.0% detection rates | PASS |
| **Anti-Cheat** | Banned Search | Searching IDs filters repeat offenders list | PASS |
| **Leaderboards**| Region Dropdown | Selecting a region filters table to that region only | PASS |
| **Leaderboards**| Player Search | ID search displays stats grid and status badges | PASS |
| **Matchmaking** | Groups Table | Lists group recommendations of size 5 | PASS |
| **Matchmaking | Distribution | Bar chart shows Gold, Silver, Platinum counts | PASS |
| **System Health**| SQL Row Counts | Lists saved count verification metrics | PASS |
| **Reports** | Report Viewer | Renders raw JSON and Markdown docs | PASS |
