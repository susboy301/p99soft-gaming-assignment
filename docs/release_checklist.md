# Production Release Checklist

This checklist outlines the steps required to transition the GameOps Analytics System from testing/demo to a production environment. 

---

## Pre-Release Prerequisites
- [ ] **Python Version Verification**: Ensure Python `3.8+` (recommended `3.10.x`) is installed in the target production environment.
- [ ] **Dependencies Installation**: Install packages using:
  ```bash
  pip install -r requirements.txt
  ```
- [ ] **Security Review**: Check that database connection strings, passwords, and API keys are managed as environment variables rather than hardcoded in files.

---

## 1. Database Configuration
- [ ] **Production Database Selection**: Select PostgreSQL (or similar production database engine) instead of SQLite.
- [ ] **Set Environment Variables**: Define `DATABASE_URL` in the environment:
  ```bash
  # Example for PostgreSQL
  export DATABASE_URL="postgresql://user:password@prod-host:5432/gameops"
  ```
- [ ] **Initial DB Migration**: Initialize database tables by running the setup script or run `python -m src.database.db` (which initializes tables using SQLAlchemy schemas).

---

## 2. Telemetry Pipeline Verification
- [ ] **Source Telemetry File**: Ensure the ingestion service points to the live production telemetry stream or ingestion directory.
- [ ] **Run Ingestion & Anomaly Detection**: Execute the master system runner:
  ```bash
  python -m experiments.run_full_system
  ```
- [ ] **Check Execution Log**: Verify that `pipeline.log` contains no `ERROR` or `CRITICAL` logs and exits with status code `0`.
- [ ] **Verify Outputs Freshness**: Confirm that all outputs under `outputs/` are fresh and reflect the current pipeline run.

---

## 3. Automated Validation Suite Run
- [ ] **Pytest Unit Tests**: Ensure all 44 unit tests pass successfully:
  ```bash
  pytest
  ```
- [ ] **System Audit Verification**: Ensure all 150 system audit checks pass (100% confidence score):
  ```bash
  python tests/system_audit/run_system_audit.py
  ```
- [ ] **Dashboard Verification**: Ensure all service layer validations, KPIs, and page imports pass:
  ```bash
  python -m experiments.dashboard_validation
  python -m experiments.dashboard_smoke_test
  python -m experiments.dashboard_render_test
  ```
- [ ] **Check Reports**: Check that `outputs/dashboard_validation_report.json` and `outputs/dependency_audit.json` both report `"overall_status": "PASS"`.

---

## 4. Dashboard Deployment Checks
- [ ] **Headless Streamlit Server Check**: Verify that Streamlit starts successfully in headless mode:
  ```bash
  streamlit run streamlit_app/app.py --server.headless true --server.port 8501
  ```
- [ ] **Port Bindings**: Verify firewall rules allow external traffic on port `8501` (or the mapped reverse-proxy port like `80/443`).
- [ ] **Reverse Proxy (Optional)**: Configure Nginx or Apache as a reverse proxy with SSL termination.
- [ ] **Resource Allocations**: Allocate at least `1 GB` of RAM and `1 vCPU` to the dashboard container/process.

---

## 5. Post-Release Sanity Checks (UAT)
- [ ] **Landing Page KPIs**: Check that Overview Dashboard page renders and matches the database count.
- [ ] **Region / Matchmaking Filters**: Interact with filters on the Leaderboards and Matchmaking pages to ensure data updates instantly.
- [ ] **Player Search**: Perform search queries on the Anomaly page to verify player detail retrieval.
- [ ] **Download Links**: Test download buttons on the Reports page to ensure files are downloadable.
