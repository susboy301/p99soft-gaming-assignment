# Developer Reference & Onboarding Guide

Welcome! If you are new to the GameOps Analytics System codebase, this guide contains everything you need to know to understand the system, navigate the modules, trace the data lifecycle, and run or extend the system.

---

## 1. Directory Structure & Architecture

The project is structured as a clean, modular Python codebase with distinct separation of concerns:

```text
Game_dev_assignment/
├── src/                               # 1. CORE BACKEND BUSINESS LOGIC
│   ├── data_ingestion/                # Ingestion, validation, and feature engineering (Module 1)
│   ├── anomaly_detection/             # Anti-cheat rules engine and Isolation Forest ML model (Module 2)
│   ├── leaderboard/                   # Career stats aggregator and cheater-excluding ranking (Module 3)
│   ├── matchmaking/                   # Fair region-and-skill matchmaking bucket chunks of 5 (Module 4)
│   └── database/                      # SQLAlchemy models, repositories, and vectorized DB persistence
│
├── streamlit_app/                     # 2. PRESENTATION LAYER
│   ├── assets/                        # Custom CSS layouts and visual assets
│   ├── services/                      # Safe data loader services interfacing dashboard pages to outputs
│   ├── pages/                         # Multi-page analytics app views (Overview, Anti-Cheat, Leaderboards...)
│   └── app.py                         # App landing page and dataset toggle (latest vs. demo)
│
├── experiments/                       # 3. PIPELINE SCHEDULING, SIMULATION & VALIDATION
│   ├── run_full_system.py             # Master script running Modules 1-4 and database writes (100k dataset)
│   ├── generate_demo_data.py          # Demo pipeline script generating a 5k dataset in outputs/demo/
│   ├── consistency_audit.py           # Integrity script checking for stale files and mixed-run policies
│   ├── dashboard_validation.py        # Verifies 27 service functions, KPIs, and dashboard filters
│   ├── dashboard_smoke_test.py        # Validates headless Streamlit startup and page imports
│   ├── dashboard_render_test.py       # Simulates app rendering via Streamlit's AppTest
│   └── dependency_audit.py            # Codebase import scanner and environment package validator
│
├── tests/                             # 4. UNIT TESTING & MATHEMATICAL CORRECTNESS SUITE
│   ├── system_audit/                  # 150-check mathematical correctness validation suite
│   │   ├── run_system_audit.py        # Audit suite coordinator
│   │   └── ...
│   ├── test_processor.py              # Ingestion unit tests
│   ├── test_anomaly_detection.py      # Anomaly classification unit tests
│   ├── test_leaderboard.py            # Leaderboard standings unit tests
│   ├── test_matchmaking.py            # Matchmaking lobby constraints unit tests
│   └── test_database.py               # Database schemas and fallback unit tests
│
├── outputs/                           # 5. DATA PIPELINE ARTIFACTS (CSV, JSON, SQLITE DB)
│   ├── demo/                          # Lightweight demo runs
│   └── ...                            # Production runs (reports, comparison CSVs, audits)
│
├── requirements.txt                   # Verified package dependencies list
└── run_dashboard.py                   # Convenience runner to launch the Streamlit server
```

---

## 2. Complete Data Lifecycle

Every pipeline execution runs through the following sequence:

```mermaid
graph LR
    Raw[raw_data.csv] -->|1. Ingest| M1[MatchDataProcessor]
    M1 -->|2. Features| M2[AnomalyDetector]
    M2 -->|3. Split Clean| M3[LeaderboardService]
    M2 -->|4. Risk Profiles| M3
    M3 -->|5. Stats| M4[MatchmakingService]
    M4 -->|6. Lobbies| DB[SQL Database]
```

### Step 1: Ingestion & Feature Engineering (Module 1)
* **Code**: [processor.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/processor.py)
* **Input**: Path to raw CSV containing columns: `player_id`, `match_id`, `region`, `device`, `ping`, `score`, `kills`, `deaths`, `match_duration_seconds`.
* **Features Generated**:
  - `kills_per_minute` = $\frac{\text{kills}}{\text{duration} / 60}$
  - `score_per_minute` = $\frac{\text{score}}{\text{duration} / 60}$
  - `kd_ratio` = $\frac{\text{kills}}{\max(\text{deaths}, 1)}$
  - `score_per_kill` = $\frac{\text{score}}{\max(\text{kills}, 1)}$
  - `efficiency_score` = $(\text{score} \times 0.5) + (\text{kills} \times 30) - (\text{deaths} \times 10)$
  - `ping_bucket`: `Low` ($\le 50$), `Medium` ($50 < \text{ping} \le 150$), `High` ($> 150$).
  - `duration_bucket`: `Short` ($< 300\text{s}$), `Medium` ($300\text{s} \le \text{duration} \le 600\text{s}$), `Long` ($> 600\text{s}$).

### Step 2: Anti-Cheat Diagnostics (Module 2)
* **Code**: [detector.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/detector.py)
* **Logic**: Evaluates each match against 7 deterministic cheat boundaries (e.g. impossible kills $>100$, unrealistic score rates $>5000/\text{min}$). Concurrently, runs an unsupervised **Isolation Forest model** on the feature columns.
* **Suspicious Gating**: Under the active policy (**Policy B**), a match is flagged as anomalous if it triggers $\ge 1$ deterministic rule **OR** is flagged by the Isolation Forest (`ml_prediction = -1`).
* **Player Risk Profiles**: Aggregates match statistics per player. If a player has a suspicious match rate $>20\%$ **OR** has a match risk score $\ge 80$, they are permanently flagged as a `repeat_offender = 1`.
* **Output Split**: Generates `clean_matches.csv` (matches played by clean, non-suspicious players) and `suspicious_matches.csv` (flagged cheating matches).

### Step 3: Leaderboard Standings (Module 3)
* **Code**: [leaderboard_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_service.py)
* **Logic**: Loads `clean_matches.csv` and `player_risk.csv`.
* **Rules**:
  1. Aggregates career average and totals per player (avg score, avg kills, avg ping, best score).
  2. Filters out any player flagged as `repeat_offender = 1` in `player_risk.csv`.
  3. Applies eligibility criteria: Player must have completed at least **3 matches** to be ranked.
  4. Ranks standings by **Total Career Score** (descending). If scores are identical, applies tie-breakers: higher Average K/D Ratio, then lower Average Ping.
* **Output**: Generates `global_leaderboard.csv` and player stats sheets.

### Step 4: Matchmaking (Module 4)
* **Code**: [matchmaking_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_service.py)
* **Logic**: Loads `player_stats.csv` and excludes banned or ineligible players.
* **Rules**:
  1. Partitions players into pools based on **Region** and computed **Skill Tier** (Bronze, Silver, Gold, Platinum, Diamond) assigned via global career score quantiles.
  2. Sorts players within each pool by career score.
  3. Chunks sorted players into match groups of exactly **5 players**.
  4. If a leftover set of players remains in a pool, the engine tries to merge them with adjacent skill tiers in the same region. Any players still left are output to `unmatched_players.csv`.
* **Output**: Generates `match_groups.csv` and `unmatched_players.csv`.

### Step 5: Database Persistence
* **Code**: [db.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/database/db.py)
* **Logic**: Maps Pandas dataframes directly to database tables (`players`, `matches`, `anomaly_results`, `player_risk_profiles`, `leaderboard_results`, `matchmaking_groups`) using vectorized SQLAlchemy inserts. If database connection fails, the operation is skipped gracefully so local file verification remains functional.

---

## 3. Developer Workflows

### How to Add a New Anti-Cheat Rule
1. Open [constants.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/constants.py) to define your cheat boundary value (e.g. `MAX_SPEED_THRESHOLD = 50`).
2. Add your rule execution method in [rule_engine.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/rule_engine.py) under the `RuleEngine` class (similar to `_check_impossible_score`).
3. Register your new rule in the `RuleEngine.evaluate` method.
4. Update the test dataset in [test_module2_accuracy.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/tests/system_audit/test_module2_accuracy.py) and ensure you add corresponding system audit assertions.

### How to Run the Audits and Tests
Always run the validation suites before committing changes to ensure no calculations or downstream mappings have been broken:

```bash
# 1. Run all unit tests (pytest)
pytest

# 2. Run system audit calculations correctness checks (150 rules)
python tests/system_audit/run_system_audit.py

# 3. Run dashboard validation (service layer, filters, smoke & render tests)
python -m experiments.dashboard_validation
python -m experiments.dashboard_smoke_test
python -m experiments.dashboard_render_test

# 4. Check for mixed-run policy files or stale artifacts
python experiments/consistency_audit.py

# 5. Check for package installation and requirements.txt completeness
python -m experiments.dependency_audit
```

---

## 4. Key Configurations & Constants

* **Matchmaking Config**:
  - Default group size: `5` (configurable in [matchmaking_models.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_models.py))
* **Leaderboard Config**:
  - Minimum matches required: `3` (configurable in [leaderboard_models.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_models.py))
* **Database URL**:
  - Expose `DATABASE_URL` in the environment to connect to a live database (e.g. PostgreSQL). If not set, SQLAlchemy automatically falls back to local `gameops.db` (SQLite).
