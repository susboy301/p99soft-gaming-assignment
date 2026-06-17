"""Streamlit page displaying operations metrics, business KPIs, and module execution runtimes."""

import os
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(page_title="Operations Dashboard", page_icon="📈", layout="wide")

from services.data_loader import check_outputs_exist
from services.dashboard_service import get_dashboard_kpis, get_runtime_metrics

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
    <div class="header-container header-overview">
        <h1 class="header-title">📈 Operations Dashboard</h1>
        <p class="header-subtitle">General System Health and Key Business Metrics</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "Dashboard is showing mock/partial data. Run the system pipeline to populate."
    )

# Retrieve KPIs
kpis = get_dashboard_kpis(selected_folder)

# Display 3x2 KPI Grid
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Anomaly Precision</div>
            <div class="kpi-value">{kpis['precision'] * 100.0:.2f}%</div>
            <div class="kpi-subtitle">Precision rate of detector matches</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with col2:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Anomaly Recall</div>
            <div class="kpi-value">{kpis['recall'] * 100.0:.2f}%</div>
            <div class="kpi-subtitle">Percentage of cheats detected</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with col3:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Repeat Offenders</div>
            <div class="kpi-value">{kpis['repeat_offenders']:,}</div>
            <div class="kpi-subtitle">Banned cheaters (multiple anomalies)</div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

col4, col5, col6 = st.columns(3)
with col4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Matchmaking Coverage</div>
            <div class="kpi-value">{kpis['matchmaking_coverage_percentage']:.2f}%</div>
            <div class="kpi-subtitle">Percentage of players successfully grouped</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with col5:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Leaderboard Bans Excluded</div>
            <div class="kpi-value">{kpis['leaderboard_players_removed']:,}</div>
            <div class="kpi-subtitle">Cheaters excluded from official rankings</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with col6:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">Global Top Player</div>
            <div class="kpi-value" style="font-size: 26px !important;">{kpis['top_player_id']}</div>
            <div class="kpi-subtitle">Score: {kpis['top_player_score']:,.1f}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

# System Summary & Runtimes
st.markdown("---")
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📊 Ingestion & Telemetry Summary")
    st.write("Summary counts of processed telemetry logs under the active dataset:")
    
    # Calculate some helper counts from CSVs
    raw_df = get_dashboard_kpis(selected_folder)
    
    summary_data = {
        "Metric": [
            "Total Raw Matches Ingested",
            "Eligible Career Players",
            "Suspicious Anomalies Found"
        ],
        "Count": [
            kpis["total_matches"],
            kpis["total_matches"] - kpis["leaderboard_players_removed"],  # Estimate
            kpis["repeat_offenders"]
        ]
    }
    st.table(pd.DataFrame(summary_data))

with col_right:
    st.subheader("⏱️ Pipeline Execution Metrics")
    st.write("Processing runtime duration for each system module (in seconds):")
    
    runtimes = get_runtime_metrics(selected_folder)
    
    if runtimes["Total Pipeline Time"] > 0:
        df_runtimes = pd.DataFrame(
            list(runtimes.items()),
            columns=["System Component", "Runtime (seconds)"]
        )
        # Filter out the total sum row for bar chart presentation
        df_chart = df_runtimes[df_runtimes["System Component"] != "Total Pipeline Time"]
        st.bar_chart(df_chart.set_index("System Component"))
        st.info(f"Total Pipeline Runtime: **{runtimes['Total Pipeline Time']:.4f} seconds**")
    else:
        st.write("No execution metrics available in system_report.json.")
