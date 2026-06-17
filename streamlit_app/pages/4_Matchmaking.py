"""Streamlit page displaying matchmaking groups, skill tier distributions, and leftovers analysis."""

import os
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(page_title="Matchmaking Recommendations", page_icon="⚖️", layout="wide")

from services.data_loader import check_outputs_exist
from services.matchmaking_service import get_match_groups, get_unmatched_players, get_skill_tier_counts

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
    <div class="header-container header-matchmaking">
        <h1 class="header-title">⚖️ Matchmaking Recommendations</h1>
        <p class="header-subtitle">Recommended Match Groups, Skill variance assessments, and unmatched backups</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "Matchmaking recommendations may not load correctly."
    )

# Load matchmaking datasets
df_groups = get_match_groups(selected_folder)
df_unmatched = get_unmatched_players(selected_folder)

# ----------------- SIDEBAR FILTERS -----------------
st.sidebar.subheader("Filter Match Groups")

# Extract unique options for filtering
if not df_groups.empty:
    regions = ["All"] + sorted(df_groups["region"].unique().tolist())
    tiers = ["All"] + sorted(df_groups["skill_tier"].unique().tolist())
else:
    regions = ["All"]
    tiers = ["All"]

selected_region = st.sidebar.selectbox("Region Filter", regions)
selected_tier = st.sidebar.selectbox("Skill Tier Filter", tiers)

# Filter groups
df_filtered = df_groups.copy()
if not df_filtered.empty:
    if selected_region != "All":
        df_filtered = df_filtered[df_filtered["region"] == selected_region]
    if selected_tier != "All":
        df_filtered = df_filtered[df_filtered["skill_tier"] == selected_tier]

# ----------------- MAIN CONTENT -----------------
col_groups, col_dist = st.columns([5, 3])

with col_groups:
    st.subheader("👥 Recommended Match Groups")
    st.write(
        f"Displaying {len(df_filtered)} groups. Matches are formed based on Region-aware, "
        f"Ping-aware, and Skill-balanced constraints (group size = 5)."
    )
    
    if not df_filtered.empty:
        # Display columns
        display_cols = [
            "group_id", "region", "skill_tier", "players_list", 
            "average_skill_score", "average_ping", "group_skill_variance"
        ]
        cols_to_print = [col for col in display_cols if col in df_filtered.columns]
        
        df_disp = df_filtered[cols_to_print].copy()
        
        # Round averages
        for col in ["average_skill_score", "average_ping", "group_skill_variance"]:
            if col in df_disp.columns:
                df_disp[col] = df_disp[col].round(2)
                
        df_disp = df_disp.rename(columns={
            "group_id": "Group ID",
            "region": "Region",
            "skill_tier": "Skill Tier",
            "players_list": "Players Collection",
            "average_skill_score": "Average Skill",
            "average_ping": "Avg Ping (ms)",
            "group_skill_variance": "Skill Variance"
        })
        
        st.dataframe(df_disp.set_index("Group ID"), use_container_width=True)
    else:
        st.info("No matchmaking groups match the selected filters.")

with col_dist:
    st.subheader("📊 Skill Tier Distribution")
    st.write("Distribution of recommended match groups by skill tier:")
    
    tier_counts = get_skill_tier_counts(selected_folder)
    df_chart = pd.DataFrame(
        list(tier_counts.items()),
        columns=["Skill Tier", "Recommended Groups Count"]
    )
    # Reorder according to standard rank ordering
    tier_order = ["Bronze", "Silver", "Gold", "Platinum", "Diamond"]
    df_chart["order"] = df_chart["Skill Tier"].apply(lambda x: tier_order.index(x) if x in tier_order else 9)
    df_chart = df_chart.sort_values("order").drop(columns=["order"])
    
    st.bar_chart(df_chart.set_index("Skill Tier"))

st.markdown("---")

# Leftovers Section
st.subheader("⏳ Unmatched Leftover Players")
st.write(
    "Players who could not form an exact group of 5 within their Region and Skill Tier. "
    "These players are put into backup queue pools."
)

if not df_unmatched.empty:
    df_unmatched_display = df_unmatched.copy()
    if "player_id" in df_unmatched_display.columns:
        df_unmatched_display = df_unmatched_display.rename(columns={
            "player_id": "Player ID",
            "reason": "Reason Code"
        })
        st.dataframe(df_unmatched_display.set_index("Player ID"), use_container_width=True)
    else:
        st.dataframe(df_unmatched_display, use_container_width=True)
else:
    st.success("Perfect Matching Coverage: 0 leftover players remaining unmatched!")
