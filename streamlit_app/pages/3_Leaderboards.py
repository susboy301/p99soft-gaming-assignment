"""Streamlit page displaying player rankings, regional leaderboards, and individual stats search."""

import os
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(page_title="Standings & Leaderboards", page_icon="🏆", layout="wide")

from services.data_loader import check_outputs_exist
from services.leaderboard_service import get_global_leaderboard, get_available_regions, search_player_stats
from services.anomaly_service import get_repeat_offenders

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
    <div class="header-container header-leaderboards">
        <h1 class="header-title">🏆 Standings & Leaderboards</h1>
        <p class="header-subtitle">Official Event Rankings, Regional standouts, and player statistics search</p>
    </div>
    """,
    unsafe_allow_html=True
)

if not is_healthy:
    st.warning(
        f"⚠️ Warning: Missing output files in '{selected_folder}'. "
        "Leaderboard rankings may not load correctly."
    )

# ---------------- SIDEBAR FILTERS -----------------
st.sidebar.subheader("Filter Rankings")
regions = get_available_regions(selected_folder)
region_filter = st.sidebar.selectbox("Select Region Filter", regions)

# Load global leaderboard
df_leaderboard = get_global_leaderboard(selected_folder, region_filter)

# ----------------- MAIN LAYOUT -----------------
col_standings, col_search = st.columns([5, 3])

with col_standings:
    st.subheader(f"🏆 Top Standings ({region_filter} Region)")
    
    if not df_leaderboard.empty:
        # Columns to display
        display_cols = [
            "rank", "player_id", "leaderboard_score", "matches_played",
            "avg_score", "avg_kills", "avg_deaths", "avg_ping", "region"
        ]
        cols_to_print = [col for col in display_cols if col in df_leaderboard.columns]
        
        # Display Top 100 ranking
        top_100 = df_leaderboard[cols_to_print].head(100)
        
        # Format columns for display
        df_display = top_100.copy()
        for col in ["leaderboard_score", "avg_score", "avg_kills", "avg_deaths", "avg_ping"]:
            if col in df_display.columns:
                df_display[col] = df_display[col].round(2)
                
        st.dataframe(df_display.set_index("rank"), use_container_width=True)
    else:
        st.info("No eligible leaderboard standings found.")

with col_search:
    st.subheader("🔍 Player Profile & Telemetry Search")
    st.write("Search for any player to inspect their average stats and eligibility status.")
    
    search_query = st.text_input("Enter Player ID (e.g. P00001, P01):")
    if search_query:
        player_id = search_query.strip()
        stats = search_player_stats(selected_folder, player_id)
        
        if stats:
            # Check if this player is banned/cheater
            cheaters_list = get_repeat_offenders(selected_folder)
            banned_ids = [str(c.get("player_id")) for c in cheaters_list]
            
            is_banned = player_id in banned_ids
            
            # Display status badge
            if is_banned:
                st.error("❌ BANNED: Repeat Offender / Suspicious telemetry detected.")
            else:
                st.success("✅ ELIGIBLE: Verified clean career telemetry standings.")
                
            st.markdown(f"#### Career Profile for `{player_id}`")
            
            # Show region and device
            col_reg, col_dev = st.columns(2)
            col_reg.metric("Region", stats.get("region", "N/A"))
            col_dev.metric("Device", stats.get("device", "N/A"))
            
            # Render stats in a grid
            st.markdown("---")
            col_sc, col_ki = st.columns(2)
            col_sc.metric("Average Score", f"{stats.get('avg_score', 0.0):,.1f}")
            col_ki.metric("Average Kills", f"{stats.get('avg_kills', 0.0):.2f}")
            
            col_de, col_pi = st.columns(2)
            col_de.metric("Average Deaths", f"{stats.get('avg_deaths', 0.0):.2f}")
            col_pi.metric("Average Ping", f"{stats.get('avg_ping', 0.0):.1f} ms")
            
            st.markdown("---")
            col_match, col_eff = st.columns(2)
            col_match.metric("Matches Played", int(stats.get("matches_played", 0)))
            
            # Calculate efficiency score
            # efficiency_score = score * 0.5 + kills * 30 - deaths * 10
            eff = stats.get("avg_efficiency_score")
            if eff is None:
                # Calculate manually
                sc = stats.get("avg_score", 0.0)
                ki = stats.get("avg_kills", 0.0)
                de = stats.get("avg_deaths", 0.0)
                eff = (sc * 0.5) + (ki * 30.0) - (de * 10.0)
                
            col_eff.metric("Avg Efficiency Score", f"{eff:,.1f}")
            
        else:
            st.warning(f"Player `{player_id}` not found in stats registry or ineligible due to minimum matches constraint.")
