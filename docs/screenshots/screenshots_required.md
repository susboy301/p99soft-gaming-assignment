# Dashboard Screenshots Checklist & Visual Guide

This document outlines the required screenshots for the GameOps Analytics System dashboard to verify the visual layout, charts, and metric alignment. It serves as a visual UAT checklist for deployment.

---

## Required Screenshots List

Save all captured screenshots in this folder (`docs/screenshots/`) with the designated filenames:

| Filename | Streamlit Page | Key UI Elements to Capture |
| :--- | :--- | :--- |
| `01_overview_dashboard.png` | **1. Overview Dashboard** | Overview KPIs (Total Players, Total Matches, Suspicious Matches, Clean Match Rate), Match Volume Line Chart, Regional Distribution Bar Chart, Device Split Donut Chart. |
| `02_anomaly_detection.png` | **2. Anomaly Detection** | Anti-Cheat KPIs (Suspicious Matches, Risk Profiles, Top Rule Triggered), Player Risk CSV Data Table, Rule Trigger Frequency Bar Chart, Interactive Player Search filter. |
| `03_leaderboards.png` | **3. Leaderboards** | Leaderboard KPIs (Ranked Players, Season ID, Highest Score), Global Leaderboard Standings Table, Career Stats scatter plot, Region Filter (e.g. SEA/India) view. |
| `04_matchmaking.png` | **4. Matchmaking** | Matchmaking KPIs (Groups Created, Matchmaking Rate, Avg ping), Matchmaking Groups Table, Skill Tier Filter, Unmatched Players list. |
| `05_system_health.png` | **5. System Health** | System Health KPIs (Database Status, System Audit confidence score), Pipeline Run Time Chart, Database Persistence Counts Table, Error Rate gauges. |
| `06_reports.png` | **6. Reports** | Policy Comparison KPIs (Policy A vs. Policy B metrics), Policy Impact Summary, Download Report buttons, Artifact Consistency status. |

---

## Detailed Visual Guidelines

### 1. Overview Dashboard (`01_overview_dashboard.png`)
* **URL**: `http://localhost:8501/` (Page: `1_Dashboard`)
* **Layout**:
  - Main title: "GameOps Telemetry & Operations Dashboard"
  - A row of 4 KPI cards:
    - **Total Players**: Should match `len(player_stats.csv)` (e.g. 500 in demo, 10,000 in production).
    - **Total Matches**: Should match total records (5,000 in demo, 100,000 in production).
    - **Suspicious Matches**: Total matches flagged (e.g. ~250 in demo under Policy B).
    - **Clean Match Rate**: Percentage of clean matches.
  - A two-column chart layout showing:
    - **Match Volume**: Line chart of matches over time.
    - **Regional Breakdown**: Horizontal bar chart.
  - Sidebar: "Pipeline Freshness" metadata, showing the last run timestamp and active policy version (Policy B).

### 2. Anomaly Detection (`02_anomaly_detection.png`)
* **URL**: `http://localhost:8501/Anomaly_Detection` (Page: `2_Anomaly_Detection`)
* **Layout**:
  - KPI Cards: "Anomaly Count", "High Risk Players", "Top Cheat Vector".
  - Scatter/Bar Chart showing the count of triggers per rule (Rules 1-7).
  - "Interactive Player Diagnostics": A text input search box. 
  - *Verification Action*: Enter a player ID (e.g., `P00001` or another ID) to show their specific match history and ML anomaly decision scores.

### 3. Leaderboards (`03_leaderboards.png`)
* **URL**: `http://localhost:8501/Leaderboards` (Page: `3_Leaderboards`)
* **Layout**:
  - Filter: Dropdown selector for Region (`All`, `India`, `SEA`, `Europe`, `US`, `LATAM`).
  - Table: Displaying rank, player ID, career score, average kills, average deaths, and avg ping.
  - Scatter plot of Career Score vs. Avg Kills.
  - *Verification Action*: Verify that no cheaters (marked `repeat_offender = 1` in `player_risk.csv`) appear on this list.

### 4. Matchmaking (`04_matchmaking.png`)
* **URL**: `http://localhost:8501/Matchmaking` (Page: `4_Matchmaking`)
* **Layout**:
  - KPI Cards: "Total Matchmaking Groups", "Matched Players", "Matchmaking Success Rate" (should be 90% in demo).
  - Table showing grouped players, regional assignments, and skill tiers (Bronze to Diamond).
  - List of unmatched players who didn't fit into standard groups.

### 5. System Health (`05_system_health.png`)
* **URL**: `http://localhost:8501/System_Health` (Page: `5_System_Health`)
* **Layout**:
  - Status indicator: `DB_CONNECTED` in green.
  - Audit status: `PASS` in green (confidence score `100.0%`).
  - Running times of the individual Modules (1 to 4).
  - SQL Database tables row count audit panel.

### 6. Reports (`06_reports.png`)
* **URL**: `http://localhost:8501/Reports` (Page: `6_Reports`)
* **Layout**:
  - policy comparison matrix (Policy A vs. Policy B metrics).
  - Download buttons for `system_report.json` and `leaderboard_evaluation.json`.
  - Artifact consistency validation badge.
