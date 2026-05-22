# save_data.py — Persists coins + powerup levels + ability unlocks
import json, os

_FILE    = "save_data.json"
_DEFAULT = {"coins": 0, "powerups": {}, "abilities": {}}

def load() -> dict:
    if os.path.exists(_FILE):
        try:
            data = json.load(open(_FILE))
            for k, v in _DEFAULT.items():
                if k not in data:
                    data[k] = v.copy() if isinstance(v, dict) else v
            return data
        except Exception:
            pass
    return {k: (v.copy() if isinstance(v, dict) else v) for k, v in _DEFAULT.items()}

def save(data: dict):
    try:
        json.dump(data, open(_FILE, "w"), indent=2)
    except Exception as e:
        print(f"[save_data] write error: {e}")

def get_coins() -> int:
    return load()["coins"]

def add_coins(amount: int):
    data = load()
    data["coins"] += amount
    save(data)
