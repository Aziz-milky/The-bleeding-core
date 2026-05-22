# leaderboard.py
# Persists run history to a local JSON file and computes scores.

import json
import os
from datetime import datetime

LEADERBOARD_FILE = "leaderboard.json"
MAX_ENTRIES      = 20          # keep the top 20 runs

# Score formula weights
KILL_WEIGHT    = 150
DEALT_WEIGHT   = 0.5
ROOM_WEIGHT    = 200
TAKEN_PENALTY  = 0.2
VICTORY_BONUS  = 5000
TIME_WEIGHT    = 2             # points per second survived


def compute_score(stats_dict: dict, end_reason: str) -> int:
    kills        = stats_dict.get("enemies_killed", 0)
    dealt        = stats_dict.get("damage_dealt",   0)
    taken        = stats_dict.get("damage_taken",   0)
    rooms        = stats_dict.get("rooms_cleared",  0)
    time_s       = stats_dict.get("time_survived",  0.0)
    victory_bonus = VICTORY_BONUS if end_reason == "victory" else 0

    score = (
        kills  * KILL_WEIGHT
        + dealt  * DEALT_WEIGHT
        + rooms  * ROOM_WEIGHT
        + time_s * TIME_WEIGHT
        - taken  * TAKEN_PENALTY
        + victory_bonus
    )
    return max(0, int(score))


def load_leaderboard() -> list[dict]:
    """Return a list of run-entry dicts, sorted by score descending."""
    if not os.path.exists(LEADERBOARD_FILE):
        return []
    try:
        with open(LEADERBOARD_FILE, "r") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except (json.JSONDecodeError, IOError):
        pass
    return []


def save_run(stats, end_reason: str) -> int:
    """
    Compute a score from *stats* (RunStats instance), append to the
    leaderboard file, and return the computed score.
    """
    stats_dict = stats.to_dict()
    score      = compute_score(stats_dict, end_reason)

    entry = {
        "score":          score,
        "end_reason":     end_reason,
        "time_survived":  stats_dict["time_survived"],
        "enemies_killed": stats_dict["enemies_killed"],
        "damage_dealt":   stats_dict["damage_dealt"],
        "damage_taken":   stats_dict["damage_taken"],
        "rooms_cleared":  stats_dict["rooms_cleared"],
        "date":           datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    board = load_leaderboard()
    board.append(entry)
    board.sort(key=lambda e: e["score"], reverse=True)
    board = board[:MAX_ENTRIES]

    try:
        with open(LEADERBOARD_FILE, "w") as f:
            json.dump(board, f, indent=2)
    except IOError:
        pass

    return score


def format_time(seconds: float) -> str:
    total   = int(seconds)
    m, s    = divmod(total, 60)
    return f"{m:02d}:{s:02d}"
