# powerups.py — Permanent stat upgrades + active abilities catalogue
from abilities import ABILITY_DEFS

# ── Permanent stat upgrades (lobby shop) ──────────────────────────────────────
POWERUPS = {
    "max_health": {
        "name":       "Reinforced Core",
        "desc":       "+25 Max HP per level",
        "max_level":  4,
        "cost":       [30, 50, 75, 100],
        "icon_color": (220, 50, 50),
        "kind":       "stat",
    },
    "speed": {
        "name":       "Overclocked Legs",
        "desc":       "+20 Move Speed per level",
        "max_level":  3,
        "cost":       [40, 70, 100],
        "icon_color": (50, 200, 255),
        "kind":       "stat",
    },
    "damage": {
        "name":       "Sharpened Edge",
        "desc":       "+5 Melee/Bullet Dmg per level",
        "max_level":  4,
        "cost":       [35, 55, 80, 120],
        "icon_color": (255, 150, 50),
        "kind":       "stat",
    },
    "armor": {
        "name":       "Iron Skin",
        "desc":       "-2 Damage Taken per hit / level",
        "max_level":  3,
        "cost":       [50, 80, 120],
        "icon_color": (150, 150, 210),
        "kind":       "stat",
    },
    "vampire": {
        "name":       "Blooddrain",
        "desc":       "Heal 2 HP per kill per level",
        "max_level":  2,
        "cost":       [60, 100],
        "icon_color": (180, 30, 180),
        "kind":       "stat",
    },
}

# ── Active abilities (lobby shop, used in-run) ────────────────────────────────
ABILITY_SHOP = {
    "dash": {
        "name":       ABILITY_DEFS["dash"]["name"],
        "desc":       ABILITY_DEFS["dash"]["desc"],
        "key_hint":   f"[{ABILITY_DEFS['dash']['key']}]",
        "max_level":  1,
        "cost":       [8],
        "icon_color": ABILITY_DEFS["dash"]["icon_color"],
        "kind":       "ability",
    },
    "shield": {
        "name":       ABILITY_DEFS["shield"]["name"],
        "desc":       ABILITY_DEFS["shield"]["desc"],
        "key_hint":   f"[{ABILITY_DEFS['shield']['key']}]",
        "max_level":  1,
        "cost":       [10],
        "icon_color": ABILITY_DEFS["shield"]["icon_color"],
        "kind":       "ability",
    },
    "nova": {
        "name":       ABILITY_DEFS["nova"]["name"],
        "desc":       ABILITY_DEFS["nova"]["desc"],
        "key_hint":   f"[{ABILITY_DEFS['nova']['key']}]",
        "max_level":  1,
        "cost":       [12],
        "icon_color": ABILITY_DEFS["nova"]["icon_color"],
        "kind":       "ability",
    },
    "drain": {
        "name":       ABILITY_DEFS["drain"]["name"],
        "desc":       ABILITY_DEFS["drain"]["desc"],
        "key_hint":   f"[{ABILITY_DEFS['drain']['key']}]",
        "max_level":  1,
        "cost":       [9],
        "icon_color": ABILITY_DEFS["drain"]["icon_color"],
        "kind":       "ability",
    },
    "slow": {
        "name":       ABILITY_DEFS["slow"]["name"],
        "desc":       ABILITY_DEFS["slow"]["desc"],
        "key_hint":   f"[{ABILITY_DEFS['slow']['key']}]",
        "max_level":  1,
        "cost":       [11],
        "icon_color": ABILITY_DEFS["slow"]["icon_color"],
        "kind":       "ability",
    },
}


def apply_powerups(player, powerup_levels: dict):
    """Mutate a freshly-created Player to reflect purchased stat upgrades."""
    def lvl(key): return powerup_levels.get(key, 0)

    bonus_hp = lvl("max_health") * 25
    player.health.max_health     = 100 + bonus_hp
    player.health.current_health = player.health.max_health

    player.speed        = 250 + lvl("speed") * 20
    player.damage_bonus = lvl("damage") * 5
    player.melee_weapon.damage  = 30 + player.damage_bonus
    player.ranged_weapon.damage = 15 + player.damage_bonus
    player.armor        = lvl("armor") * 2
    player.vampire_heal = lvl("vampire") * 2


def apply_abilities(player, ability_levels: dict):
    """
    Give the player AbilityInstance objects for each purchased ability.
    Called from Game.init_game() after apply_powerups.
    """
    from abilities import AbilityInstance
    player.abilities = []
    for ab_id in ABILITY_DEFS:        # keep fixed key order
        if ability_levels.get(ab_id, 0) > 0:
            player.abilities.append(AbilityInstance(ab_id))
