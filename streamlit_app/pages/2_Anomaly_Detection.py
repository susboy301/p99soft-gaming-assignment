"""Streamlit page displaying anti-cheat metrics, policy evaluations, and flagged repeat offenders."""

import os
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(page_title="Anti-Cheat Diagnostics", page_icon="🛡️", layout="wide")

from services.data_loader import check_outputs_exist
from services.anomaly_service import get_policy_comparison, get_error_analysis, get_repeat_offenders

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
    <div class="header-container header-anti-cheat">
        <h1 class="header-title">🛡️ Anti-Cheat Diagnostics</h1>
        <p class="header-subtitle">Cheat Policy Evaluations, Simulation comparison, and Banned Profiles</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "Anti-Cheat details may not load correctly."
    )

# Retrieve Policy Comparison
policies = get_policy_comparison(selected_folder)

if policies:
    st.subheader("📊 Policy Simulation & Accuracy Comparison")
    st.write(
        "Accuracy metrics (Precision, Recall, F1 Score) plotted across Policies A–F. "
        "Policy B and Policy E achieve 100% detection coverage of rule-violating cheaters."
    )
    
    # Render grouped bar chart
    df_compare = pd.DataFrame(policies)
    df_chart = df_compare.set_index("policy_name")[["precision", "recall", "f1_score"]]
    st.bar_chart(df_chart)

    # Detailed statistics
    with st.expander("View Full Policy Metrics Table"):
        df_table = df_compare[[
            "policy_name", "true_positives", "false_positives", "false_negatives", 
            "precision", "recall", "f1_score", "total_flagged", "flag_rate_percentage", "estimated_manual_reviews"
        ]].copy()
        st.dataframe(df_table, use_container_width=True)

st.markdown("---")

# Retrieve Error Analysis and Category breakdown
error_analysis = get_error_analysis(selected_folder)
if error_analysis and "false_negatives_by_category" in error_analysis:
    st.subheader("🔍 Detection Rates by Rule Category")
    st.write(
        "Diagnostic counts and detection rate percentages grouped by deterministic rule category. "
        "Rate-based metrics (kill_rate and score_rate) were completely missed under Policy A but recovered under Policy B."
    )
    
    fn_by_cat = error_analysis["false_negatives_by_category"]
    
    cat_list = []
    for category, stats in fn_by_cat.items():
        cat_list.append({
            "Anomaly Category": category,
            "Injected Count": stats["injected_count"],
            "Detected": stats["detected_count"],
            "Missed": stats["missed_count"],
            "Detection Rate": f"{stats['detection_rate_percentage']:.2f}%"
        })
        
    df_cats = pd.DataFrame(cat_list)
    
    col_table, col_chart = st.columns([3, 2])
    with col_table:
        st.dataframe(df_cats.set_index("Anomaly Category"), use_container_width=True)
    with col_chart:
        # Plot detection rate bar chart
        df_chart_cat = pd.DataFrame([
            {"Category": stats_dict["Anomaly Category"], "Detection Rate (%)": float(stats_dict["Detection Rate"][:-1])}
            for stats_dict in cat_list
        ])
        st.bar_chart(df_chart_cat.set_index("Category"))

st.markdown("---")

# Retrieve Banned Repeat Offenders Table
cheaters = get_repeat_offenders(selected_folder)
st.subheader("🚨 Banned Repeat Offenders List")
st.write(
    "List of high-risk cheaters flagged by the pipeline. A player is flagged as a repeat offender "
    "if they trigger cheat rules across multiple matches."
)

if cheaters:
    df_cheaters = pd.DataFrame(cheaters)
    
    # Clean up column names for readability
    display_cols = {
        "player_id": "Player ID",
        "total_matches": "Matches Played",
        "suspicious_matches": "Suspicious Matches",
        "average_risk_score": "Average Risk",
        "max_risk_score": "Max Risk Score",
        "repeat_offender": "Banned Status"
    }
    
    cols_to_keep = [col for col in display_cols.keys() if col in df_cheaters.columns]
    df_cheaters_display = df_cheaters[cols_to_keep].rename(columns=display_cols)
    
    # Search box for finding specific repeat offenders
    search_query = st.text_input("🔍 Search Banned Players by Player ID:")
    if search_query:
        df_cheaters_display = df_cheaters_display[
            df_cheaters_display["Player ID"].astype(str).str.contains(search_query.strip(), case=False)
        ]
        
    st.dataframe(df_cheaters_display.set_index("Player ID"), use_container_width=True)
else:
    st.info("No repeat offenders found in the active dataset.")
