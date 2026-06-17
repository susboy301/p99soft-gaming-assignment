"""Streamlit page displaying system runtime health and database persistence counts."""

import os
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(page_title="System & Database Health", page_icon="⚙️", layout="wide")

from services.data_loader import check_outputs_exist, load_json_safe
from services.dashboard_service import get_runtime_metrics

# Load CSS styling
css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "custom.css")
if os.path.exists(css_path):
    with open(css_path, "r") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Retrieve selected folder path
selected_folder = st.session_state.get("selected_folder", "outputs")

# Check folder health
missing_files = check_outputs_exist(selected_folder)
is_healthy = len(missing_files) == 0

# Gradient Header
st.markdown(
    f"""
    <div class="header-container header-system-health">
        <h1 class="header-title">⚙️ System & Database Health</h1>
        <p class="header-subtitle">Relational database persistence metrics, table row verifications, and runtimes</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "System health data may be missing."
    )

# Retrieve system report
sys_report = load_json_safe(selected_folder, "system_report.json")
db_metrics = sys_report.get("database_persistence_metrics", {})

# 1. Database Status
st.subheader("🗄️ Relational Database Status")

db_status = db_metrics.get("database_status", "FAILED_UNAVAILABLE")

if db_status == "CONNECTED":
    st.success("🟢 CONNECTED: PostgreSQL / SQLite active. Vectorized bulk insertions successfully synchronized.")
else:
    st.error(
        "🔴 OFFLINE / FAILED_UNAVAILABLE: Graceful fallback active. "
        "Pipeline executed successfully; local files saved, database writing ignored."
    )

# 2. Database Row Counts Table and Chart
if db_metrics:
    st.write("Verifications of row counts written to SQL tables during the last transactional pipeline run:")
    
    rows_data = {
        "Database Table": [
            "players (Unique Profiles)",
            "matches (Telemetry Logs)",
            "anomaly_results (Detector Flags)",
            "leaderboard_results (standings)",
            "matchmaking_groups (Recommendations)"
        ],
        "Rows Saved": [
            db_metrics.get("players_saved", 0),
            db_metrics.get("matches_saved", 0),
            db_metrics.get("anomaly_results_saved", 0),
            db_metrics.get("leaderboard_rows_saved", 0),
            db_metrics.get("matchmaking_groups_saved", 0)
        ]
    }
    df_rows = pd.DataFrame(rows_data)
    
    col_tbl, col_cht = st.columns([3, 2])
    with col_tbl:
        st.dataframe(df_rows.set_index("Database Table"), use_container_width=True)
    with col_cht:
        # Render a bar chart of counts
        df_chart_rows = df_rows.copy()
        df_chart_rows["Count"] = df_chart_rows["Rows Saved"]
        st.bar_chart(df_chart_rows.set_index("Database Table")["Count"])

st.markdown("---")

# 3. Detailed Runtime Metrics
st.subheader("⏱️ Detailed Module Runtimes")
runtimes = get_runtime_metrics(selected_folder)

if runtimes["Total Pipeline Time"] > 0:
    st.write("Processing duration for each step of the pipeline (seconds):")
    
    table_runtimes = []
    for comp, sec in runtimes.items():
        table_runtimes.append({
            "Component Name": comp,
            "Execution Time (seconds)": f"{sec:.4f}s"
        })
    st.table(pd.DataFrame(table_runtimes))
else:
    st.info("No runtime metrics available.")
