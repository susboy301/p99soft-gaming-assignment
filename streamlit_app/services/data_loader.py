"""Safe data loader service for the Streamlit dashboard, supporting dataset switching."""

import json
import logging
import os
import shutil
import pandas as pd
from typing import Dict, Any, List, Tuple

logger = logging.getLogger(__name__)

# List of required pipeline output files to verify health status
REQUIRED_FILES = [
    "raw_data.csv",
    "processed_matches.csv",
    "clean_matches.csv",
    "suspicious_matches.csv",
    "player_risk.csv",
    "player_stats.csv",
    "global_leaderboard.csv",
    "match_groups.csv",
    "unmatched_players.csv",
    "anomaly_evaluation.json",
    "leaderboard_evaluation.json",
    "matchmaking_evaluation.json",
    "system_report.json",
    "policy_comparison.json",
    "best_policy.json",
    "policy_analysis_report.md",
    "policy_impact_analysis.json",
    "policy_impact_analysis.md"
]


def check_outputs_exist(folder: str) -> List[str]:
    """Checks if all required pipeline output files exist in the target folder.

    Args:
        folder: Path to the outputs folder.

    Returns:
        A list of missing filenames.
    """
    missing = []
    for filename in REQUIRED_FILES:
        path = os.path.join(folder, filename)
        if not os.path.exists(path):
            missing.append(filename)
    return missing


def initialize_demo_dataset(outputs_root: str = "outputs", demo_root: str = "outputs/demo") -> None:
    """Helper to initialize the demo dataset by copying files from the outputs root.

    Args:
        outputs_root: Path to the main outputs folder.
        demo_root: Path to the demo outputs folder.
    """
    if not os.path.exists(outputs_root):
        logger.warning(f"Outputs root '{outputs_root}' does not exist. Cannot copy to demo.")
        return

    os.makedirs(demo_root, exist_ok=True)
    
    # Check if demo_root is empty or missing files
    is_demo_complete = True
    for filename in REQUIRED_FILES:
        demo_path = os.path.join(demo_root, filename)
        if not os.path.exists(demo_path):
            is_demo_complete = False
            break

    if not is_demo_complete:
        logger.info(f"Initializing demo dataset in '{demo_root}' from '{outputs_root}'...")
        for filename in REQUIRED_FILES:
            src_path = os.path.join(outputs_root, filename)
            dest_path = os.path.join(demo_root, filename)
            if os.path.exists(src_path):
                try:
                    shutil.copy2(src_path, dest_path)
                except Exception as e:
                    logger.error(f"Failed to copy '{filename}' to demo folder: {e}")
            else:
                logger.warning(f"Source file '{src_path}' not found. Skipping copy.")


def load_csv_safe(folder: str, filename: str) -> pd.DataFrame:
    """Safely loads a CSV file as a pandas DataFrame. Returns an empty DataFrame on failure.

    Args:
        folder: Path to the target folder.
        filename: Filename to load.

    Returns:
        A pandas DataFrame.
    """
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        logger.warning(f"CSV file not found: {path}. Returning empty DataFrame.")
        return pd.DataFrame()
    try:
        # Load in read-only mode, without index
        return pd.read_csv(path)
    except Exception as e:
        logger.error(f"Error reading CSV '{path}': {e}")
        return pd.DataFrame()


def load_json_safe(folder: str, filename: str) -> Dict[str, Any]:
    """Safely loads a JSON file. Returns an empty dictionary on failure.

    Args:
        folder: Path to the target folder.
        filename: Filename to load.

    Returns:
        A dictionary representation of the JSON file.
    """
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        logger.warning(f"JSON file not found: {path}. Returning empty dictionary.")
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error reading JSON '{path}': {e}")
        return {}


def load_text_safe(folder: str, filename: str) -> str:
    """Safely loads a text or markdown file. Returns an empty string on failure.

    Args:
        folder: Path to the target folder.
        filename: Filename to load.

    Returns:
        The content of the file.
    """
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        logger.warning(f"Text file not found: {path}. Returning empty string.")
        return ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error reading text file '{path}': {e}")
        return ""
