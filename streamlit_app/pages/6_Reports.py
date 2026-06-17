"""Streamlit page displaying markdown analysis reports and raw JSON metrics."""

import os
import streamlit as st

# Page config
st.set_page_config(page_title="Operations & Policy Reports", page_icon="📄", layout="wide")

from services.data_loader import check_outputs_exist, load_json_safe, load_text_safe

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
    <div class="header-container header-reports">
        <h1 class="header-title">📄 Operations & Policy Reports</h1>
        <p class="header-subtitle">Interactive reader for generated markdown documentation and raw JSON metrics</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "Some reports may fail to load."
    )

# Report Selector
report_option = st.selectbox(
    "Select Report to View:",
    [
        "System Diagnostic Report (system_report.json)",
        "Cheat Policy Comparison Report (policy_analysis_report.md)",
        "Policy Business Impact Analysis (policy_impact_analysis.md)",
        "Raw Anomaly Evaluation (anomaly_evaluation.json)"
    ]
)

st.markdown("---")

# Render selected report
if report_option == "System Diagnostic Report (system_report.json)":
    st.subheader("📋 system_report.json")
    st.write("Raw JSON execution runtimes and database persistence row counts:")
    report_data = load_json_safe(selected_folder, "system_report.json")
    if report_data:
        st.json(report_data)
    else:
        st.info("Report system_report.json is empty or not generated.")

elif report_option == "Cheat Policy Comparison Report (policy_analysis_report.md)":
    st.subheader("📋 policy_analysis_report.md")
    report_content = load_text_safe(selected_folder, "policy_analysis_report.md")
    if report_content:
        st.markdown(report_content)
    else:
        st.info("Report policy_analysis_report.md is empty or not generated.")

elif report_option == "Policy Business Impact Analysis (policy_impact_analysis.md)":
    st.subheader("📋 policy_impact_analysis.md")
    report_content = load_text_safe(selected_folder, "policy_impact_analysis.md")
    if report_content:
        st.markdown(report_content)
    else:
        st.info("Report policy_impact_analysis.md is empty or not generated.")

elif report_option == "Raw Anomaly Evaluation (anomaly_evaluation.json)":
    st.subheader("📋 anomaly_evaluation.json")
    st.write("Confusion matrix counts, precision, recall, and F1 metrics:")
    report_data = load_json_safe(selected_folder, "anomaly_evaluation.json")
    if report_data:
        st.json(report_data)
    else:
        st.info("Report anomaly_evaluation.json is empty or not generated.")
