# Architecture Diagrams

This document contains visual diagrams for the GameOps Analytics System architecture, detailing the modular structure, technology stack, and ingestion flow.

---

## 1. End-to-End System Architecture

This diagram illustrates how telemetry data flows from raw files/pipelines, through the feature engineering and analysis modules, persists in the database, and is visualized on the Streamlit dashboard.

```mermaid
graph TD
    subgraph "Data Source"
        RawData["Raw Match Telemetry (CSV)"]
    end

    subgraph "Analytics Pipeline (Modules 1-4)"
        M1["Module 1: MatchDataProcessor<br>(Feature Engineering)"]
        M2["Module 2: AnomalyDetector<br>(Rules + Isolation Forest)"]
        M3["Module 3: LeaderboardService<br>(Excludes Repeat Cheaters)"]
        M4["Module 4: MatchmakingService<br>(Fair Skill Partitioning)"]
    end

    subgraph "Storage Layer"
        DB[("SQL database (PostgreSQL / SQLite)")]
    end

    subgraph "Presentation & Verification"
        StApp["Streamlit Web App (6 Pages)"]
        ValSuite["Validation Suite<br>(dashboard_validation.py)"]
    end

    %% Data Flow Connections
    RawData -->|Ingestion| M1
    M1 -->|Engineered Data| M2
    M2 -->|Clean Matches| M3
    M2 -->|Player Risk Profiles| M3
    M3 -->|Player Stats| M4
    
    %% Storage Connections
    M1 -.->|Vector Write| DB
    M2 -->|Anomaly & Risk Data| DB
    M3 -->|Global Standings| DB
    M4 -->|Matchmaking Groups| DB

    %% Web Application Connections
    DB -->|Read telemetry & KPIs| StApp
    ValSuite -->|Assert accuracy| StApp
```

---

## 2. Data Ingestion & Feature Engineering Flow

This diagram details the data ingestion flow within [MatchDataProcessor](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/processor.py) (Module 1).

```mermaid
graph TD
    Start["Receive raw_data.csv path"] --> Load["Load CSV into Pandas DataFrame"]
    
    subgraph "Validations & Cleaning"
        Load --> NullCheck["Drop empty or null records"]
        NullCheck --> TypeCheck["Validate column types<br>(score, kills, deaths, duration)"]
    end
    
    subgraph "Feature Engineering Formulas"
        TypeCheck --> KPM["Calculate kills_per_minute<br>(kills / (duration/60))"]
        TypeCheck --> SPM["Calculate score_per_minute<br>(score / (duration/60))"]
        TypeCheck --> KD["Calculate kd_ratio<br>(kills / max(deaths, 1))"]
        TypeCheck --> SPK["Calculate score_per_kill<br>(score / max(kills, 1))"]
        TypeCheck --> EFF["Calculate efficiency_score<br>(score*0.5 + kills*30 - deaths*10)"]
    end
    
    subgraph "Bucketing & Categorization"
        KPM --> PB["Calculate ping_bucket<br>(Low/Medium/High)"]
        SPM --> DB["Calculate duration_bucket<br>(Short/Medium/Long)"]
    end

    PB --> Output["Return processed_matches.csv"]
    DB --> Output
```

---

## Code Reference Links
- Ingestion Module: [processor.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/processor.py)
- Ingestion Constants: [constants.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/constants.py)
- Ingestion Exceptions: [exceptions.py](file:///c:/Users/Mayoo/Downloads/Game_dev_assignment/src/data_ingestion/exceptions.py)
