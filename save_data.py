# save_data.py — Persists coins + powerup levels (abilities are per-run only)
import json, os

# Always save next to this script, not the cwd
_FILE    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save_data.json")
_DEFAULT = {"coins": 0, "powerups": {}}

def load() -> dict:
    if os.path.exists(_FILE):
        try:
            data = json.load(open(_FILE, "r", encoding="utf-8"))
            # back-fill any missing keys
            for k, v in _DEFAULT.items():
                if k not in data:
                    data[k] = v.copy() if isinstance(v, dict) else v
            # strip stale "abilities" key if present from old saves
            data.pop("abilities", None)
            return data
        except Exception as e:
            print(f"[save_data] read error: {e}")
    return {k: (v.copy() if isinstance(v, dict) else v) for k, v in _DEFAULT.items()}

def save(data: dict):
    # Never write abilities key to disk
    clean = {k: v for k, v in data.items() if k != "abilities"}
    try:
        json.dump(clean, open(_FILE, "w", encoding="utf-8"), indent=2)
    except Exception as e:
        print(f"[save_data] write error: {e}")

def get_coins() -> int:
    return load()["coins"]

def add_coins(amount: int):
    data = load()
    data["coins"] += amount
    save(data)
