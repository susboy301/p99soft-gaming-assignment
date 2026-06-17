"""Script to perform consistency audit across all GameOps pipeline outputs."""

import json
import os
import sys
import datetime
import pandas as pd

# Ensure project root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def get_file_metadata(path: str) -> dict:
    """Gets creation time, modification time, and size of a file."""
    if not os.path.exists(path):
        return {"exists": False}
    stat = os.stat(path)
    # On Windows, st_ctime is creation time, on Unix it is metadata change time.
    # st_mtime is modification time.
    mtime = datetime.datetime.fromtimestamp(stat.st_mtime, datetime.timezone.utc).isoformat()
    ctime = datetime.datetime.fromtimestamp(stat.st_ctime, datetime.timezone.utc).isoformat()
    return {
        "exists": True,
        "size_bytes": stat.st_size,
        "modified_at": mtime,
        "created_at": ctime
    }


def analyze_policy_version(filename: str, path: str) -> str:
    """Deduces the policy version used in the file based on row counts or specific values."""
    if not os.path.exists(path):
        return "UNKNOWN (File Missing)"

    try:
        if filename == "clean_matches.csv":
            df = pd.read_csv(path)
            # Policy A leaves 97,159 clean matches (100,000 - 2,841 flagged)
            # Policy B leaves 95,000 clean matches (100,000 - 5,000 flagged)
            count = len(df)
            if count == 97159:
                return "Policy A"
            elif count == 95000:
                return "Policy B"
            else:
                return f"UNKNOWN (Row count: {count})"

        elif filename == "suspicious_matches.csv":
            df = pd.read_csv(path)
            count = len(df)
            if count == 2841:
                return "Policy A"
            elif count == 5000:
                return "Policy B"
            else:
                return f"UNKNOWN (Row count: {count})"

        elif filename == "player_risk.csv":
            df = pd.read_csv(path)
            # Repeat offenders count: Policy A = 358, Policy B = 910
            repeat_offenders = int(df["repeat_offender"].sum()) if "repeat_offender" in df.columns else 0
            if repeat_offenders == 358:
                return "Policy A"
            elif repeat_offenders == 910:
                return "Policy B"
            else:
                return f"UNKNOWN (Repeat offenders: {repeat_offenders})"

        elif filename == "global_leaderboard.csv":
            df = pd.read_csv(path)
            # Leaderboard size: Policy A = 9607 (10000 players - 358 repeat offenders - 35 underplayed)
            # Policy B = 9048 (10000 players - 910 repeat offenders - 42 underplayed)
            count = len(df)
            if count == 9607:
                return "Policy A"
            elif count == 9048:
                return "Policy B"
            else:
                return f"UNKNOWN (Leaderboard size: {count})"

        elif filename == "match_groups.csv":
            df = pd.read_csv(path)
            count = len(df)
            if count == 1992:
                return "Policy A"
            elif count == 1988:
                return "Policy B"
            else:
                return f"UNKNOWN (Match groups: {count})"

        elif filename == "anomaly_evaluation.json":
            with open(path, "r") as f:
                data = json.load(f)
            tps = data.get("true_positives", 0)
            if tps == 2841:
                return "Policy A"
            elif tps == 5000:
                return "Policy B"
            else:
                return f"UNKNOWN (TP: {tps})"

        elif filename == "leaderboard_evaluation.json":
            with open(path, "r") as f:
                data = json.load(f)
            top10 = data.get("filtered_top_10", [])
            if top10:
                top_score = top10[0].get("leaderboard_score", 0.0)
                if top_score > 10000.0:
                    return "Policy A"
                else:
                    return "Policy B"
            return "UNKNOWN (No top 10 data)"


        elif filename == "matchmaking_evaluation.json":
            with open(path, "r") as f:
                data = json.load(f)
            matched = data.get("matched_players", 0)
            # Policy A matched = 9960, Policy B matched = 9940
            if matched == 9960:
                return "Policy A"
            elif matched == 9940:
                return "Policy B"
            else:
                return f"UNKNOWN (Matched players: {matched})"

        elif filename == "system_report.json":
            with open(path, "r") as f:
                data = json.load(f)
            saved = data.get("database_persistence_metrics", {}).get("matches_saved", 0)
            if saved == 97159:
                return "Policy A"
            elif saved == 95000:
                return "Policy B"
            else:
                return f"UNKNOWN (Matches saved: {saved})"

        elif filename == "policy_impact_analysis.json":
            # This is a comparison/simulation file containing both, but we label it as both/simulation
            return "Policy A & Policy B Simulation"

        elif filename == "best_policy.json":
            return "Policy Simulation Output"

        elif filename == "error_analysis.json":
            # Based on false negatives (Policy A has 2159 FN, Policy B has 0 FN)
            with open(path, "r") as f:
                data = json.load(f)
            fn = data.get("total_false_negatives", 0)
            if fn == 2159:
                return "Policy A"
            elif fn == 0:
                return "Policy B"
            else:
                return f"UNKNOWN (False negatives: {fn})"

        else:
            return "Neutral / Independent"

    except Exception as e:
        return f"ERROR (Failed to analyze: {e})"


def perform_consistency_audit(output_dir: str = "outputs") -> dict:
    """Performs the full consistency audit and writes reports."""
    print("=" * 60)
    print("RUNNING OUTPUT CONSISTENCY AUDIT")
    print("=" * 60)

    files_to_audit = [
        "raw_data.csv",
        "processed_matches.csv",
        "clean_matches.csv",
        "suspicious_matches.csv",
        "player_risk.csv",
        "player_stats.csv",
        "global_leaderboard.csv",
        "match_groups.csv",
        "unmatched_players.csv",
        "system_report.json",
        "anomaly_evaluation.json",
        "leaderboard_evaluation.json",
        "matchmaking_evaluation.json",
        "policy_impact_analysis.json",
        "best_policy.json",
        "error_analysis.json"
    ]

    source_file_lineage = {}
    policy_versions = {}
    timestamps = {}

    for f_name in files_to_audit:
        f_path = os.path.join(output_dir, f_name)
        meta = get_file_metadata(f_path)
        
        if meta["exists"]:
            timestamps[f_name] = meta["modified_at"]
            policy_version = analyze_policy_version(f_name, f_path)
            policy_versions[f_name] = policy_version
            
            # Simple lineage description
            if f_name == "raw_data.csv":
                lineage = "Generated by SyntheticDataGenerator (random_seed=42)"
            elif f_name == "processed_matches.csv":
                lineage = "Derived from raw_data.csv via MatchDataProcessor (Module 1)"
            elif f_name in ("clean_matches.csv", "suspicious_matches.csv"):
                lineage = f"Derived from processed_matches.csv via AnomalyDetector (Module 2) using {policy_version}"
            elif f_name == "player_risk.csv":
                lineage = "Aggregated from clean and suspicious matches via AnomalyDetector.aggregate_player_risk()"
            elif f_name == "player_stats.csv":
                lineage = "Aggregated from clean_matches.csv and player_risk.csv via LeaderboardService"
            elif f_name == "global_leaderboard.csv":
                lineage = "Filtered, sorted, and ranked from player_stats.csv via LeaderboardService (Module 3)"
            elif f_name in ("match_groups.csv", "unmatched_players.csv"):
                lineage = "Generated from player_stats.csv via MatchmakingService (Module 4)"
            elif f_name == "system_report.json":
                lineage = "Generated by run_full_system.py pipeline run"
            elif f_name in ("anomaly_evaluation.json", "leaderboard_evaluation.json", "matchmaking_evaluation.json"):
                lineage = "Generated by evaluation modules comparing pipeline outputs to ground truth"
            elif f_name == "policy_impact_analysis.json":
                lineage = "Generated by policy_impact_analysis.py simulation comparing Policy A and Policy B"
            elif f_name == "best_policy.json":
                lineage = "Generated by policy simulation running Policies A-F"
            elif f_name == "error_analysis.json":
                lineage = "Generated by error_analysis.py evaluating missed anomalies of current run"
            else:
                lineage = "Downstream pipeline output"
                
            source_file_lineage[f_name] = lineage
        else:
            timestamps[f_name] = "MISSING"
            policy_versions[f_name] = "MISSING"
            source_file_lineage[f_name] = "MISSING"

    # Detect mismatched outputs
    mismatched_outputs = []
    # Major check: clean_matches, suspicious_matches, global_leaderboard, and system_report MUST match!
    active_versions = {
        k: v for k, v in policy_versions.items() 
        if v not in ("Neutral / Independent", "Policy A & Policy B Simulation", "Policy Simulation Output", "MISSING") 
        and not v.startswith("UNKNOWN")
    }
    
    unique_active_policies = set(active_versions.values())
    
    # If we have mixed policies, list them
    if len(unique_active_policies) > 1:
        mismatched_outputs.append({
            "type": "MIXED_ACTIVE_POLICIES",
            "description": f"Outputs are derived from a mixture of policies: {unique_active_policies}",
            "file_mapping": active_versions
        })

    # Detect stale outputs based on modified times
    # If a file is significantly older than the raw_data or processed_matches, flag it
    stale_outputs = []
    try:
        if "raw_data.csv" in timestamps and timestamps["raw_data.csv"] != "MISSING":
            raw_time = datetime.datetime.fromisoformat(timestamps["raw_data.csv"])
            for f_name, t_str in timestamps.items():
                if t_str != "MISSING" and f_name != "raw_data.csv":
                    f_time = datetime.datetime.fromisoformat(t_str)
                    # If file is older than raw data by more than 1 minute (allowing minor differences)
                    if (raw_time - f_time).total_seconds() > 60:
                        stale_outputs.append({
                            "file": f_name,
                            "modified_at": t_str,
                            "raw_data_modified_at": timestamps["raw_data.csv"],
                            "reason": "File is older than raw_data.csv, indicating it is from a previous run."
                        })
    except Exception as e:
        print(f"Error checking stale outputs: {e}")

    # Detect dashboard conflicts
    # Dashboard uses dashboard_service.py get_dashboard_kpis() which loads leaderboard_players_removed
    # from policy_impact_analysis.json (which is 910 - Policy B value)
    # but clean_matches/global_leaderboard might be Policy A (where only 358 were removed)
    dashboard_conflicts = []
    active_policy = active_versions.get("clean_matches.csv", "Unknown")
    
    # Load policy_impact_analysis.json if exists
    impact_path = os.path.join(output_dir, "policy_impact_analysis.json")
    if os.path.exists(impact_path) and active_policy == "Policy A":
        try:
            with open(impact_path, "r") as f:
                impact_data = json.load(f)
            policy_b_removed = impact_data.get("leaderboard_impact", {}).get("leaderboard_players_removed", 0)
            
            # Load actual player risk to see how many were repeat offenders
            risk_path = os.path.join(output_dir, "player_risk.csv")
            if os.path.exists(risk_path):
                df_risk = pd.read_csv(risk_path)
                policy_a_removed = int(df_risk["repeat_offender"].sum()) if "repeat_offender" in df_risk.columns else 0
                
                # Conflict!
                dashboard_conflicts.append({
                    "conflict_type": "DASHBOARD_KPI_MISMATCH",
                    "description": "Dashboard KPI card 'Leaderboard Players Excluded' shows simulated Policy B count while active data is Policy A.",
                    "value_shown_on_dashboard": policy_b_removed,
                    "actual_value_in_active_data": policy_a_removed,
                    "active_policy": active_policy,
                    "source_conflict": "policy_impact_analysis.json (Policy B count) vs player_risk.csv (Policy A count)"
                })
        except Exception as e:
            print(f"Error checking dashboard conflicts: {e}")

    # Final Audit Compilation
    audit_report = {
        "status": "FAIL" if mismatched_outputs or dashboard_conflicts else "PASS",
        "chosen_policy": active_policy if len(unique_active_policies) == 1 else "MIXED",
        "source_file_lineage": source_file_lineage,
        "generation_timestamps": timestamps,
        "policy_version_used_by_each_artifact": policy_versions,
        "mismatched_outputs": mismatched_outputs,
        "stale_outputs": stale_outputs,
        "dashboard_data_source_conflicts": dashboard_conflicts
    }

    # Save to outputs/consistency_audit.json
    audit_path = os.path.join(output_dir, "consistency_audit.json")
    with open(audit_path, "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=4)

    print("=" * 60)
    print("CONSISTENCY AUDIT COMPLETED")
    print(f"Audit report saved to: {audit_path}")
    print(f"Status: {audit_report['status']}")
    print(f"Detected Mismatches: {len(mismatched_outputs)}")
    print(f"Detected Stale Files: {len(stale_outputs)}")
    print(f"Detected Dashboard Conflicts: {len(dashboard_conflicts)}")
    print("=" * 60)

    return audit_report


if __name__ == "__main__":
    perform_consistency_audit()
