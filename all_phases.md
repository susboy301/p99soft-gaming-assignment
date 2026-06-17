# Complete Beginner's Guide: Understanding the GameOps System Phase-by-Phase

This document is written for someone with **zero programming experience**. It breaks down the entire project phase-by-phase, explaining exactly what each Python file does, how the code logic works, and how all components connect.

---

## 0. Programming Concepts for Absolute Beginners

Before looking at the code, here are a few simple concepts to help you understand how programmers think:

1. **Variables**: Think of these as labeled boxes. If we write `score = 100`, we are putting the number `100` into a box labeled `score`.
2. **Functions (`def`)**: Think of these as recipes. A function takes ingredients (inputs), performs steps (logic), and returns a finished dish (output).
3. **DataFrames / Tables (Pandas)**: Think of a DataFrame as an Excel Spreadsheet. It has rows (records) and columns (headers).
4. **Lists (`[]`) and Dictionaries (`{}`)**: A List is a simple shopping list of items (e.g. `["Rule1", "Rule2"]`). A Dictionary is a labeled key-value map (e.g. `{"player_id": "P00001", "score": 500}`).
5. **Class (`class`)**: A template or blueprint to create objects that bundle data and functions together (e.g. a `MatchDataProcessor` class).

---

## Phase 1: Ingestion & Feature Engineering (Module 1)

**Goal**: Load raw game statistics, clean up empty rows, and calculate advanced metrics (feature engineering) so other services can analyze player behavior.

```mermaid
graph LR
    Raw[Raw CSV File] --> clean[Remove Empty Rows]
    clean --> calc[Calculate Math Formulas]
    calc --> bucket[ Ping & Duration Buckets ]
    bucket --> output[processed_matches.csv]
```

### Every Code File Explained in Phase 1:

#### 1. [src/data_ingestion/constants.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/constants.py)
* **What it is**: The system's configurations and settings.
* **How it works**: Instead of writing numbers like `50` (low ping threshold) or `150` (high ping threshold) inside the math code directly, we save them here as labels. If we need to change what constitutes a "high ping" in the future, we only change it in this file.

#### 2. [src/data_ingestion/validators.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/validators.py)
* **What it is**: The quality controller.
* **How it works**: When match logs are uploaded, this code inspects the rows to ensure columns like `score`, `kills`, and `match_duration_seconds` are positive numbers, and that there are no empty columns. Any corrupt rows are discarded.

#### 3. [src/data_ingestion/feature_engineering.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/feature_engineering.py)
* **What it is**: The calculator.
* **How it works**: It takes the raw columns and runs simple mathematical formulas for each row:
  - **Kills Per Minute**: $\text{kills} \div (\text{match duration in seconds} \div 60)$
  - **Score Per Minute**: $\text{score} \div (\text{match duration in seconds} \div 60)$
  - **Kill/Death Ratio**: $\text{kills} \div \text{deaths}$ (uses $1$ if deaths is $0$, to prevent division-by-zero errors).
  - **Performance Efficiency Score**: $(\text{score} \times 0.5) + (\text{kills} \times 30) - (\text{deaths} \times 10)$. This formula summarizes a player's combat effectiveness.
  - **Bucketing**: Groups pings and durations into text labels (e.g., if ping is $20\text{ms}$, it assigns the label `"Low"`).

#### 4. [src/data_ingestion/processor.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/processor.py)
* **What it is**: The manager.
* **How it works**: This file coordinates the entire Phase 1. It calls the validator to clean the raw data, feeds it to the calculator, and outputs the completed dataset as `processed_matches.csv`.

---

## Phase 2: Anti-Cheat & Anomaly Detection (Module 2)

**Goal**: Inspect player telemetry to catch cheaters. It checks matches against deterministic rules (e.g. speed hacks) and applies Machine Learning to identify outliers, classifying players into clean lists or bans.

```mermaid
graph TD
    Input[processed_matches.csv] --> Rules[7 Rules Checks]
    Input --> ML[Isolation Forest Outlier Model]
    Rules --> Combine[Combine Risk Scores]
    ML --> Combine
    Combine --> Agg[Aggregate Player Risks]
    Agg --> Split{Suspicious?}
    Split -->|Yes: offender| Ban[Outputs: suspicious_matches.csv & ban list]
    Split -->|No: clean| Clean[Outputs: clean_matches.csv]
```

### Every Code File Explained in Phase 2:

#### 1. [src/anomaly_detection/constants.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/constants.py)
* **What it is**: The cheat detection boundaries.
* **How it works**: Defines exact numerical limits above which performance is deemed physically impossible, such as:
  - `MAX_SCORE_THRESHOLD = 50000` (no player can score more than 50k in a match).
  - `MAX_KILLS_THRESHOLD = 100` (no player can score more than 100 kills in a match).
  - `MAX_KILL_RATE = 15` (no player can score more than 15 kills per minute).

#### 2. [src/anomaly_detection/rule_engine.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/rule_engine.py)
* **What it is**: The rule evaluator.
* **How it works**: It evaluates every match against 7 distinct rules:
  - **Rule 1**: Did the player exceed 50,000 score?
  - **Rule 2**: Did the player exceed 100 kills?
  - **Rule 3**: Is the kill rate $> 15$ kills per minute?
  - **Rule 4**: Is the score rate $> 5,000$ points per minute?
  - **Rule 5**: Perfect combat (did the player get $> 50$ kills and exactly $0$ deaths)?
  - **Rule 6**: High score, short match (did the match last $< 120$ seconds but player got $> 10,000$ score)?
  - **Rule 7**: Did the efficiency score exceed 50,000?

#### 3. [src/anomaly_detection/isolation_forest_detector.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/isolation_forest_detector.py)
* **What it is**: The Machine Learning outlier detector.
* **How it works**: Deterministic rules only catch things we tell them to look for. The **Isolation Forest** model takes all players' numerical metrics and automatically isolates data points that look vastly different from normal behavior (even if they don't violate an explicit rule threshold). It flags these anomalies as `-1`.

#### 4. [src/anomaly_detection/risk_scoring.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/risk_scoring.py)
* **What it is**: The risk calculator.
* **How it works**: It combines the rule engine triggers and the Machine Learning prediction to assign a risk score:
  - No rules triggered & ML clean = `10` risk (Low Risk).
  - ML flags it as outlier = `65` risk (High Risk).
  - Rules triggered = risk rises toward `100` (Critical Risk).

#### 5. [src/anomaly_detection/detector.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/detector.py)
* **What it is**: The supervisor.
* **How it works**:
  1. Runs the rules engine and the Isolation Forest model on the processed matches.
  2. Computes the risk score for each match.
  3. Under **Policy B**, a match is flagged as suspicious if `rule_triggers >= 1` OR `ml_prediction == -1`.
  4. Aggregates all matches per player. If a player has a suspicious match rate $>20\%$ OR has a match risk score $\ge 80$, they are marked as a `repeat_offender = 1` (a cheater).
  5. Splits the data: Clean matches are sent to `clean_matches.csv` (excluding all matches from cheaters), while cheaters' profiles are written to `player_risk.csv`.

---

## Phase 3: Career Stats & Leaderboards (Module 3)

**Goal**: Take the clean match data, aggregate total career stats for all clean players, make sure they are eligible to rank, and sort them into a global leaderboard.

```mermaid
graph TD
    Clean[clean_matches.csv] --> Agg[Sum Total Scores & Count Played Matches]
    Agg --> Filter[Filter out Players with < 3 matches]
    Filter --> Sort[Sort by: 1. Total Score, 2. KD Ratio, 3. Avg Ping]
    Sort --> Global[outputs/global_leaderboard.csv]
```

### Every Code File Explained in Phase 3:

#### 1. [src/leaderboard/leaderboard_models.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_models.py)
* **What it is**: Leaderboard templates.
* **How it works**: Defines configuration classes (such as `LeaderboardConfig` which stores parameters like the current `season_id` and the `min_matches` threshold of `3`).

#### 2. [src/leaderboard/aggregation.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/aggregation.py)
* **What it is**: The statistics accumulator.
* **How it works**: It groups all match records by player ID. It calculates career totals (e.g. sum of all scores, sum of all kills) and averages (e.g. average ping, average deaths) for each player.

#### 3. [src/leaderboard/ranking_engine.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/ranking_engine.py)
* **What it is**: The sorting machine.
* **How it works**:
  - Filters out players who played fewer than 3 matches.
  - Sorts players by total score in descending order (highest score gets Rank 1).
  - If two players have the exact same score, it resolves the tie by checking who has the higher career K/D ratio, and if still tied, who has the lower average ping.

#### 4. [src/leaderboard/leaderboard_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_service.py)
* **What it is**: The coordinator.
* **How it works**: Runs the aggregator, applies the sorting engine, saves the player career sheets (`player_stats.csv`), and publishes the final sorted, cheater-free rankings as `global_leaderboard.csv`.

---

## Phase 4: Matchmaking & Lobby Grouping (Module 4)

**Goal**: Group clean, eligible players of similar skill and region into fair match lobbies of exactly 5 players.

```mermaid
graph TD
    Stats[player_stats.csv] --> Skill[Assign Skill Tiers via Quantiles]
    Skill --> Partition[Split players by Region & Skill Tier]
    Partition --> Sort[Sort players in each bucket by Career Score]
    Sort --> Group[Chunk players into groups of 5]
    Group --> Output[outputs/match_groups.csv & unmatched_players.csv]
```

### Every Code File Explained in Phase 4:

#### 1. [src/matchmaking/matchmaking_models.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_models.py)
* **What it is**: Matchmaking configs.
* **How it works**: Stores settings like `group_size = 5` and the season ID.

#### 2. [src/matchmaking/skill_engine.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/skill_engine.py)
* **What it is**: The skill tier classifier.
* **How it works**: Takes players' scores and splits them globally using mathematical quantiles (percentiles):
  - Bottom 20% score = **Bronze**
  - 20% to 40% = **Silver**
  - 40% to 60% = **Gold**
  - 60% to 80% = **Platinum**
  - Top 20% = **Diamond**

#### 3. [src/matchmaking/grouping_engine.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/grouping_engine.py)
* **What it is**: The lobby builder.
* **How it works**:
  - Partitions players by Region (e.g. SEA) and Skill Tier (e.g. Gold).
  - Sorts players inside that partition.
  - Groups them in sequence into chunks of 5.
  - If there are leftover players (e.g., only 3 players in a bucket), it tries to merge them with similar skill levels in the same region. Any players still left unmatched are written to the leftover queue.

#### 4. [src/matchmaking/matchmaking_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_service.py)
* **What it is**: The matchmaking supervisor.
* **How it works**: Orchestrates the skill tiering, partitioning, grouping, and outputs the final rosters to `match_groups.csv` and `unmatched_players.csv`.

---

## Phase 5: Database Layer

**Goal**: Save all the intermediate reports, matchmaking lobbies, and rankings to database tables using structured relational columns.

### Every Code File Explained in Phase 5:

#### 1. [src/database/models.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/database/models.py)
* **What it is**: The database structure blueprints.
* **How it works**: Defines the columns, data types, and primary keys for our tables. For example, it specifies that the `matches` table must store `match_id` as text, `score` as integer, and `ping` as integer.

#### 2. [src/database/db.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/database/db.py)
* **What it is**: The database loader.
* **How it works**: Connects to the SQLite database file (`gameops.db` or `gameops_demo.db`). It converts Pandas DataFrames into SQL tables using vectorized bulk inserts (`to_sql` method), making it fast to save 100,000 matches.

---

## Phase 6: Streamlit Visualization Dashboard

**Goal**: Provide a clean web dashboard for stakeholders to view system performance, review cheaters, and check matchmaking groups.

```text
streamlit_app/
├── services/
│   ├── data_loader.py          # Safely reads CSV/JSON files, avoiding app crashes
│   ├── dashboard_service.py    # Pulls metrics and checks counts
│   ├── anomaly_service.py      # Pulls cheaters & rule trigger frequencies
│   ├── leaderboard_service.py  # Filters standings by region
│   └── matchmaking_service.py  # Sorts lobbies by skill tiers
├── app.py                      # Homepage rendering & dataset selector dropdown
```

### Every Code File Explained in Phase 6:

#### 1. [streamlit_app/services/data_loader.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/services/data_loader.py)
* **What it is**: The file reader.
* **How it works**: Opens files like `player_risk.csv` or `system_report.json` safely. If a file is missing, instead of crashing the dashboard, it returns empty data structures and logs a warning.

#### 2. [streamlit_app/services/dashboard_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/services/dashboard_service.py)
* **What it is**: The overview data provider.
* **How it works**: Queries player counts, average scores, and pipeline speeds to populate the dashboard metrics.

#### 3. [streamlit_app/services/anomaly_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/services/anomaly_service.py)
* **What it is**: The anti-cheat data provider.
* **How it works**: Fetches the cheater lists and counts rule violations to feed the charts.

#### 4. [streamlit_app/services/leaderboard_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/services/leaderboard_service.py)
* **What it is**: The rankings data provider.
* **How it works**: Loads global standings and filters them by region when users select options in the dropdown.

#### 5. [streamlit_app/services/matchmaking_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/services/matchmaking_service.py)
* **What it is**: The matchmaking data provider.
* **How it works**: Fetches the list of generated groups and separates them by skill tier for view grids.

#### 6. [streamlit_app/app.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/streamlit_app/app.py)
* **What it is**: The homepage.
* **How it works**: Shows the introduction, the system architecture flowchart, and displays the sidebar that lets users switch between production volume (`outputs/latest`) and demonstration volume (`outputs/demo`).

---

## Phase 7: Orchestration & Automation

**Goal**: Tie everything together into scripts that run the pipeline automatically.

#### 1. [experiments/run_full_system.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/experiments/run_full_system.py)
* **What it is**: The production pipeline controller.
* **How it works**: When executed, it calls the data generator to create 100,000 matches, feeds them to Module 1, sends outputs to Module 2 (anti-cheat), runs Module 3 (leaderboards), groups them in Module 4 (matchmaking), runs evaluations, and saves all records into `gameops.db`.

#### 2. [experiments/generate_demo_data.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/experiments/generate_demo_data.py)
* **What it is**: The demo pipeline controller.
* **How it works**: Does the exact same steps as the production pipeline controller, but is configured to generate a small demo dataset (500 players, 5,000 matches) and write to a separate SQLite database file `outputs/demo/gameops_demo.db` so you can experiment with it instantly.
