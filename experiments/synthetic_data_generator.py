"""Synthetic data generator for full system validation."""

import logging
import random
import numpy as np
import pandas as pd
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class SyntheticDataGenerator:
    """Generates reproducible, realistic multiplayer telemetry with anomaly injection.

    Attributes:
        random_seed (int): The seed used to initialize Python's random and NumPy's random.
    """

    def __init__(self, random_seed: int = 42) -> None:
        """Initializes the generator with a random seed.

        Args:
            random_seed: The seed to ensure reproducibility.
        """
        self.random_seed = random_seed
        self._set_seeds()

    def _set_seeds(self) -> None:
        """Sets seeds for reproducibility."""
        random.seed(self.random_seed)
        np.random.seed(self.random_seed)
        logger.info(f"Initialized SyntheticDataGenerator with random_seed={self.random_seed}")

    def generate_dataset(
        self, num_players: int = 10000, num_matches: int = 100000, anomaly_rate: float = 0.05
    ) -> pd.DataFrame:
        """Generates a synthetic dataset of players and matches.

        Args:
            num_players: Number of unique players to generate.
            num_matches: Number of match rows to generate.
            anomaly_rate: Proportion of records that should be injected anomalies.

        Returns:
            A pandas DataFrame containing telemetry data.
        """
        self._set_seeds()  # Re-apply to ensure exact reproducibility when called
        logger.info(f"Generating synthetic dataset: players={num_players}, matches={num_matches}, anomaly_rate={anomaly_rate}")

        # 1. Generate unique player profiles
        regions = ["India", "SEA", "Europe", "US", "LATAM"]
        devices = ["Android", "iOS", "PC", "Console"]
        
        # Player attributes cache to ensure player_id consistently maps to same region/device
        players_db = []
        for i in range(1, num_players + 1):
            player_id = f"P{i:05d}"
            # Weighted choice for regions and devices to look realistic
            region = np.random.choice(regions, p=[0.3, 0.25, 0.2, 0.15, 0.1])
            device = np.random.choice(devices, p=[0.4, 0.3, 0.2, 0.1])
            players_db.append({
                "player_id": player_id,
                "region": region,
                "device": device
            })
            
        df_players = pd.DataFrame(players_db)
        
        # 2. Determine anomaly injection indices
        num_anomalies = int(num_matches * anomaly_rate)
        anomaly_indices = set(random.sample(range(num_matches), num_anomalies))
        
        # 3. Generate matches
        rows = []
        # Pre-generate match IDs so we don't have to string format in the loop if possible
        # but match_id formatting is cheap enough
        
        for idx in range(num_matches):
            # Pick a player at random
            player_idx = np.random.randint(0, num_players)
            player = players_db[player_idx]
            player_id = player["player_id"]
            region = player["region"]
            device = player["device"]
            
            match_id = f"M{idx:06d}"
            
            is_anomaly = idx in anomaly_indices
            
            if is_anomaly:
                # Inject one of the 7 rules
                rule_type = (idx % 7) + 1
                ping = np.random.randint(20, 200)
                
                if rule_type == 1:
                    # Rule 1: impossible_score (score > 50000)
                    score = np.random.randint(50001, 100000)
                    kills = np.random.randint(5, 30)
                    deaths = np.random.randint(1, 10)
                    duration = np.random.randint(300, 900)
                elif rule_type == 2:
                    # Rule 2: impossible_kills (kills > 100)
                    score = np.random.randint(2000, 8000)
                    kills = np.random.randint(101, 150)
                    deaths = np.random.randint(1, 10)
                    duration = np.random.randint(300, 900)
                elif rule_type == 3:
                    # Rule 3: unrealistic_kill_rate (kills_per_minute > 15)
                    # e.g., duration = 180s (3 min), kills = 48 (KPM = 16 > 15)
                    duration = np.random.randint(120, 240)
                    duration_min = duration / 60.0
                    kills = int(np.ceil(15.5 * duration_min))
                    score = np.random.randint(1000, 5000)
                    deaths = np.random.randint(1, 10)
                elif rule_type == 4:
                    # Rule 4: unrealistic_score_rate (score_per_minute > 5000)
                    # e.g., duration = 180s (3 min), score = 16000 (SPM = 5333 > 5000)
                    duration = np.random.randint(120, 240)
                    duration_min = duration / 60.0
                    score = int(np.ceil(5100 * duration_min))
                    kills = np.random.randint(5, 20)
                    deaths = np.random.randint(1, 10)
                elif rule_type == 5:
                    # Rule 5: perfect_combat_performance (kills > 50 AND deaths == 0)
                    score = np.random.randint(4000, 15000)
                    kills = np.random.randint(51, 80)
                    deaths = 0
                    duration = np.random.randint(300, 900)
                elif rule_type == 6:
                    # Rule 6: high_score_short_match (duration < 120 AND score > 10000)
                    duration = np.random.randint(60, 119)
                    score = np.random.randint(10001, 20000)
                    kills = np.random.randint(5, 20)
                    deaths = np.random.randint(1, 5)
                else:
                    # Rule 7: efficiency_score_anomaly (efficiency_score > 50000)
                    # efficiency_score = score * 0.5 + kills * 30 - deaths * 10
                    # Let's set score = 99000, kills = 60, deaths = 2
                    # eff = 49500 + 1800 - 20 = 51280 > 50000
                    score = np.random.randint(98000, 100000)
                    kills = np.random.randint(50, 70)
                    deaths = np.random.randint(0, 5)
                    duration = np.random.randint(300, 900)
            else:
                # Normal clean match
                # Standard ranges to ensure no cheat rules are triggered:
                # - score <= 20000
                # - kills <= 40
                # - kills_per_minute <= 8
                # - score_per_minute <= 2000
                # - deaths >= 1 (if kills > 40, but kills is <= 40, so Rule 5 won't trigger anyway)
                # - duration >= 180
                # - efficiency_score <= 15000
                duration = np.random.randint(180, 900)
                duration_min = duration / 60.0
                
                # Pick realistic values
                kills = np.random.randint(0, 25)
                # Ensure unrealistic_kill_rate is not triggered: kills/duration_min <= 15
                if kills / duration_min > 12:
                    kills = int(10 * duration_min)
                
                deaths = np.random.randint(1, 15)
                
                score = np.random.randint(200, 5000) + (kills * 100)
                # Ensure unrealistic_score_rate is not triggered: score/duration_min <= 5000
                if score / duration_min > 4000:
                    score = int(3000 * duration_min)
                    
                # Ensure efficiency score is not anomalous: score * 0.5 + kills * 30 < 50000
                # score <= 20000 and kills <= 25 guarantees this.
                
                ping = np.random.randint(5, 150)

            rows.append({
                "player_id": player_id,
                "match_id": match_id,
                "region": region,
                "device": device,
                "ping": ping,
                "score": score,
                "kills": kills,
                "deaths": deaths,
                "match_duration_seconds": duration,
                "is_injected_anomaly": is_anomaly
            })

        df = pd.DataFrame(rows)
        logger.info(f"Dataset generated successfully with {len(df)} rows.")
        return df
