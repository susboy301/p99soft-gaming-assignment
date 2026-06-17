# Data Flow Diagrams

This document contains detailed Mermaid data flow diagrams for the analytics, anti-cheat, leaderboard, and matchmaking engines of the GameOps Analytics System.

---

## 1. Anti-Cheat Pipeline (Module 2)

This diagram outlines how the [AnomalyDetector](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/detector.py) combines deterministic rules (Rules 1–7) with an Isolation Forest Machine Learning model to evaluate match telemetry and aggregate player risk.

```mermaid
graph TD
    Input["Input: processed_matches.csv"] --> RE["1. RuleEngine Evaluation"]
    
    subgraph "Rule Engine (Rules 1-7)"
        RE --> R1["Rule 1: impossible_score (>50k)"]
        RE --> R2["Rule 2: impossible_kills (>100)"]
        RE --> R3["Rule 3: unrealistic_kill_rate (>15/min)"]
        RE --> R4["Rule 4: unrealistic_score_rate (>5k/min)"]
        RE --> R5["Rule 5: perfect_combat (>50 kills, 0 deaths)"]
        RE --> R6["Rule 6: short_match (<2 min, >10k score)"]
        RE --> R7["Rule 7: efficiency_anomaly (>50k score)"]
    end
    
    subgraph "Machine Learning Outlier Detection"
        Input --> IF["2. Isolation Forest Model"]
        IF --> FitCheck{"Model Trained?"}
        FitCheck -->|No| Train["Fit model on clean/historical data"]
        Train --> Pred["Predict outlier flag (-1 = Anomaly, 1 = Clean)"]
        FitCheck -->|Yes| Pred
    end
    
    R1 & R2 & R3 & R4 & R5 & R6 & R7 --> RuleResults["Rule Triggers Count"]
    Pred --> MLResults["ML Outlier Flag & Score"]
    
    RuleResults & MLResults --> Agg["3. Aggregate Player Risk Profile"]
    
    subgraph "Risk Profile Aggregation"
        Agg --> RiskScore["Compute average & max risk scores"]
        Agg --> OffenderCheck{"Suspicious match rate > 20% OR Max risk >= 80?"}
        OffenderCheck -->|Yes| Offender["Mark repeat_offender = 1"]
        OffenderCheck -->|No| Offender["Mark repeat_offender = 0"]
    end
    
    RiskScore & Offender --> Split["4. Dataset Split"]
    Split --> Clean["outputs/clean_matches.csv"]
    Split --> Suspicious["outputs/suspicious_matches.csv"]
```

---

## 2. Leaderboard Generation Flow (Module 3)

This diagram shows how [LeaderboardService](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_service.py) computes player statistics, excludes repeat offenders, and ranks fair players.

```mermaid
graph TD
    Clean["clean_matches.csv"] --> Agg["Aggregate Player Matches"]
    Risk["player_risk.csv"] --> FilterOffenders{"Filter out repeat_offender == 1?"}
    
    subgraph "Player Stats Aggregation"
        Agg --> TotalScore["Sum total_score"]
        Agg --> MatchCount["Count matches_played"]
        Agg --> Averages["Compute avg_score, avg_kills, avg_deaths, avg_ping"]
    end
    
    FilterOffenders -->|Yes: Filtered Run| Exclude["Exclude Banned Players"]
    FilterOffenders -->|No: Unfiltered Run (Evaluation)| Keep["Keep All Players"]
    
    TotalScore & MatchCount & Averages --> CheckMatches{"Matches Played >= 3?"}
    CheckMatches -->|No| Disqualify["Discard from Standings"]
    CheckMatches -->|Yes| Standings["Included in Standings"]
    
    Exclude & Standings --> RankEngine["Rank Standings by Career Leaderboard Score"]
    Keep & Standings --> RankEngine
    
    RankEngine --> Global["outputs/global_leaderboard.csv"]
```

---

## 3. Matchmaking Generation Flow (Module 4)

This diagram details the matchmaking grouping engine inside [MatchmakingService](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_service.py).

```mermaid
graph TD
    Input["player_stats.csv"] --> Filter{"Exclude Banned & Low Match Players"}
    Filter --> Partition["1. Group by Region & Skill Tier"]
    
    subgraph "Region & Tier Bucketing"
        Partition --> SEA["SEA Bucket"]
        Partition --> India["India Bucket"]
        Partition --> Europe["Europe Bucket"]
    end
    
    subgraph "Skill Tier Calculation"
        SEA & India & Europe --> Tiering["Assign Skill Tier (Bronze, Silver, Gold, Platinum, Diamond)"]
    end
    
    Tiering --> Sort["2. Sort Players by Leaderboard Score"]
    Sort --> Chunk["3. Group into Chunks of 5 Players"]
    
    subgraph "Group Output Creation"
        Chunk --> GroupSuccess{"Full group of 5 created?"}
        GroupSuccess -->|Yes| CreateGroup["Form Match Group<br>Compute Avg Skill, Avg Ping, Group Skill Variance"]
        GroupSuccess -->|No: leftover| Remerge{"Attempt merging with adjacent tier?"}
        Remerge -->|Success| CreateGroup
        Remerge -->|Failed| Unmatched["outputs/unmatched_players.csv"]
    end
    
    CreateGroup --> MatchGroups["outputs/match_groups.csv"]
```

---

## Code Reference Links
- Anomaly Detection: [detector.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/anomaly_detection/detector.py)
- Leaderboard Service: [leaderboard_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/leaderboard/leaderboard_service.py)
- Matchmaking Service: [matchmaking_service.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/matchmaking/matchmaking_service.py)
