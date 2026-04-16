# powerups.py — Permanent stat upgrades (lobby) + per-run ability system
import random
from abilities import ABILITY_DEFS

# ── Permanent stat upgrades — lobby shop only ─────────────────────────────────
POWERUPS = {
    "max_health": {
        "name":       "Reinforced Core",
        "desc":       "+25 Max HP per level",
        "max_level":  4,
        "cost":       [30, 50, 75, 100],
        "icon_color": (220, 50, 50),
    },
    "speed": {
        "name":       "Overclocked Legs",
        "desc":       "+20 Move Speed per level",
        "max_level":  3,
        "cost":       [40, 70, 100],
        "icon_color": (50, 200, 255),
    },
    "damage": {
        "name":       "Sharpened Edge",
        "desc":       "+5 Melee/Bullet Dmg per level",
        "max_level":  4,
        "cost":       [35, 55, 80, 120],
        "icon_color": (255, 150, 50),
    },
    "armor": {
        "name":       "Iron Skin",
        "desc":       "-2 Damage Taken per hit / level",
        "max_level":  3,
        "cost":       [50, 80, 120],
        "icon_color": (150, 150, 210),
    },
    "vampire": {
        "name":       "Blooddrain",
        "desc":       "Heal 2 HP per kill per level",
        "max_level":  2,
        "cost":       [60, 100],
        "icon_color": (180, 30, 180),
    },
}

# ── Per-run ability pool — in-run shop only ───────────────────────────────────
# Each run randomly offers 3 of these 5 at the in-run shop.
# They are NOT saved to disk — they reset on every run.
ABILITY_COSTS = {
    "dash":   7,
    "shield": 5,
    "nova":   8,
    "drain":  8,
    "slow":   3,
}


def get_run_ability_pool(seed: int = None, count: int = 3) -> list[str]:
    """
    Return a random subset of `count` ability IDs for this run.
    Seeded by run start time so it's fixed for the whole run.
    """
    rng  = random.Random(seed)
    pool = list(ABILITY_DEFS.keys())
    rng.shuffle(pool)
    return pool[:count]


def apply_powerups(player, powerup_levels: dict):
    """Apply permanent stat upgrades to a fresh player."""
    def lvl(key): return powerup_levels.get(key, 0)

    bonus_hp = lvl("max_health") * 25
    player.health.max_health     = 100 + bonus_hp
    player.health.current_health = player.health.max_health

    player.speed        = 250 + lvl("speed") * 20
    player.damage_bonus = lvl("damage") * 5
    player.armor        = lvl("armor") * 2
    player.vampire_heal = lvl("vampire") * 2


def apply_purchased_abilities(player, purchased_ids: list[str]):
    """
    Give the player AbilityInstance objects for abilities bought this run.
    Called from the in-run shop after a purchase.
    """
    from abilities import AbilityInstance
    if not hasattr(player, "abilities"):
        player.abilities = []
    for ab_id in purchased_ids:
        if not any(a.id == ab_id for a in player.abilities):
            player.abilities.append(AbilityInstance(ab_id))
