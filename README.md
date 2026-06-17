# GameOps Analytics & Anti-Cheat System

A complete data engineering pipeline and Streamlit-based operations dashboard for multiplayer game telemetry ingestion, anomaly detection, cheater removal, and fair matchmaking.

> [!TIP]
> **New to the project?** Choose your guide:
> * **[Beginner's Phase-by-Phase Guide](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/all_phases.md)**: Perfect if you don't know code! Explains every single file and mathematical flow in plain English with diagrams.
> * **[Developer Onboarding Guide](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/docs/developer_guide.md)**: Technical reference detailing codebase architectures, package structures, and command instructions.

---

## 1. Project Overview & Objectives

The GameOps Analytics System is designed to ingest raw player telemetry, calculate key performance indicators (KPIs), detect in-game cheating anomalies, purge repeat offenders from leaderboards, and group fair players into balanced matchmaking lobbies.

The core objective is absolute **mathematical correctness, internal consistency, and production readiness**. Every module, database operation, and dashboard indicator has been programmatically cross-verified against clean source data.

---

## 2. Modular Architecture & Data Flow

The system consists of four primary analytical modules, a database persistence layer, a visualization dashboard, and an automated verification suite:

```mermaid
graph TD
    A[Raw Telemetry Ingestion] -->|Module 1: Processor| B[Engineered Telemetry]
    B -->|Module 2: Anti-Cheat Detector| C{Anomaly Split}
    C -->|Suspicious Matches| D[Risk Profiles & Repeat Offenders Banned]
    C -->|Clean Matches| E[Leaderboard Service]
    E -->|Eligible Standings| F[Matchmaking Service]
    F -->|Recommended Match Groups| G[Streamlit Visualization Dashboard]
    D -->|Banned Profiles| E
```

### Module Descriptions
1. **Module 1: Ingestion & Feature Engineering** ([MatchDataProcessor](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/processor.py))
   - Ingests raw telemetries, cleans missing fields, and calculates key metrics: KPM (Kills Per Minute), SPM (Score Per Minute), K/D Ratio, Score Per Kill, and a custom composite Performance Efficiency Score.
2. **Module 2: Anti-Cheat Diagnostics** ([AnomalyDetector](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/detector.py))
   - Executes 7 deterministic anti-cheat rule checks (e.g., impossible scores, unrealistic kill rates, perfect combat ratios) and runs an unsupervised machine learning Isolation Forest model to detect outlier behavior.
3. **Module 3: Leaderboard standing** ([LeaderboardService](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_service.py))
   - Aggregates career statistics, applies eligibility rules (minimum 3 matches played), and filters out repeat cheaters from the global rankings.
4. **Module 4: Grouping & Matchmaking** ([MatchmakingService](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_service.py))
   - Groups eligible, fair players into competitive lobbies of 5 based on region, device compatibility, and skill tier.
5. **Database Manager** ([DatabaseManager](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/database/db.py))
   - Persists all outputs to SQL tables utilizing vectorized inserts with SQLAlchemy.

---

## 3. Technology Stack

- **Core**: Python `3.10`
- **Data Processing**: Pandas, NumPy
- **Machine Learning**: Scikit-Learn (Isolation Forest)
- **Database**: SQLAlchemy, SQLite (Development), PostgreSQL (Production)
- **Web UI & Dashboard**: Streamlit
- **Testing & Verification**: Pytest, Streamlit `AppTest`

---

## 4. Validation Results Summary

The system is fully audited and passing:
* **Unit Tests**: **44 / 44** passing.
* **System Audit Checks**: **150 / 150** checks passing (100.0% confidence score).
* **Dashboard Validation**: **PASS** (Zero mismatches, 27 service methods verified).
* **Dashboard Startup Smoke Test**: **PASS** (Successful port bind on 8501).
* **Dashboard Page Render Test**: **PASS** (No render exceptions on all 6 subpages).
* **Dependency Audit**: **PASS** (No missing modules in `requirements.txt` or local environment).

---

## 5. Dashboard Preview & Screenshots

Refer to the [Screenshots Guide](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/docs/screenshots/screenshots_required.md) for a checklist of the 6 core analytics pages:
1. **Overview Dashboard**: General player counts, match rates, regional distributions.
2. **Anomaly Detection**: Highlighted cheaters, triggered rules breakdown, player searches.
3. **Leaderboards**: Policy-filtered fair rankings and career score scatter plots.
4. **Matchmaking**: Lobbies created, skill variance, unmatched player queues.
5. **System Health**: Pipeline execution times, database persistence counts, audit checks.
6. **Reports**: Policy A vs. Policy B comparisons, validation status indicators.

---

## 6. Installation & Execution Instructions

### Installation
1. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
2. Install the verified package dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the System
* **Run Master Pipeline (Production Volume)**:
  ```bash
  python -m experiments.run_full_system
  ```
  Runs the pipeline on 100,000 matches, saves files to `outputs/`, and writes to `gameops.db`.

* **Run Lightweight Demo Generator**:
  ```bash
  python -m experiments.generate_demo_data
  ```
  Generates a quick demo dataset (500 players, 5,000 matches) under `outputs/demo/` and `outputs/demo/gameops_demo.db`. See the [Demo Walkthrough](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/docs/demo_walkthrough.md) for details.

* **Run the Streamlit Dashboard**:
  ```bash
  python run_dashboard.py
  ```

* **Run Verification & Auditing**:
  ```bash
  # Run pytests
  pytest

  # Run system correctness audits
  python tests/system_audit/run_system_audit.py

  # Run dashboard validation and smoke tests
  python -m experiments.dashboard_validation
  python -m experiments.dashboard_smoke_test
  python -m experiments.dashboard_render_test
  ```

---

## 7. Future Improvements
- **Streaming Telemetry Ingestion**: Transition from CSV/file batch loads to Apache Kafka.
- **Active WebSocket Banning**: Inject active player bans directly into running match sessions when rule thresholds are breached.
- **Redis Matchmaking Pool**: Migrate the grouping algorithm to Redis for fast, sub-second matchmaking operations.
