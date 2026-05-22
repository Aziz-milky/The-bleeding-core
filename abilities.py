# abilities.py — In-run active abilities bought from the shop
# Each ability has: name, key, cooldown, icon_color, effect function
import pygame
import math
import sound

# ── Ability definitions ────────────────────────────────────────────────────────
# Abilities are stored in ABILITIES dict (id -> config)
# Player carries a list of unlocked ability IDs each run (from shop purchases)

ABILITY_DEFS = {
    "dash": {
        "name":        "Ghost Dash",
        "key":         "Q",
        "key_const":   pygame.K_q,
        "cooldown":    3.0,
        "desc":        "Dash in move direction, brief invincibility",
        "icon_color":  (80, 200, 255),
        "icon_char":   "»",
    },
    "shield": {
        "name":        "Pulse Shield",
        "key":         "E",
        "key_const":   pygame.K_e,
        "cooldown":    6.0,
        "desc":        "Block all damage for 1.5s",
        "icon_color":  (100, 180, 255),
        "icon_char":   "◈",
    },
    "nova": {
        "name":        "Blood Nova",
        "key":         "R",
        "key_const":   pygame.K_r,
        "cooldown":    8.0,
        "desc":        "Explode outward — damages all nearby enemies",
        "icon_color":  (220, 40, 60),
        "icon_char":   "✦",
    },
    "drain": {
        "name":        "Life Drain",
        "key":         "F",
        "key_const":   pygame.K_f,
        "cooldown":    10.0,
        "desc":        "Drain 30 HP from nearest enemy",
        "icon_color":  (180, 30, 180),
        "icon_char":   "♥",
    },
    "slow": {
        "name":        "Corrupt Clock",
        "key":         "G",
        "key_const":   pygame.K_g,
        "cooldown":    12.0,
        "desc":        "Slow all enemies 60% for 3s",
        "icon_color":  (60, 220, 160),
        "icon_char":   "⧗",
    },
}

# ── Ability State tracker ──────────────────────────────────────────────────────

class AbilityInstance:
    """Tracks cooldown state for one ability on the player."""
    def __init__(self, ability_id: str):
        self.id        = ability_id
        self.defn      = ABILITY_DEFS[ability_id]
        self.cooldown  = self.defn["cooldown"]
        self._timer    = 0.0     # 0 = ready, >0 = on cooldown
        self.active    = False   # True during effect window
        self._eff_t    = 0.0     # effect duration timer

    @property
    def ready(self):
        return self._timer <= 0.0

    @property
    def cooldown_frac(self):
        """0 = full cooldown, 1 = ready."""
        return 1.0 - min(1.0, self._timer / self.cooldown)

    @property
    def cooldown_remaining(self):
        return max(0.0, self._timer)

    def trigger(self):
        if not self.ready:
            return False
        self._timer = self.cooldown
        return True

    def update(self, dt):
        if self._timer > 0:
            self._timer = max(0.0, self._timer - dt)


# ── Effect implementations ─────────────────────────────────────────────────────

def execute_ability(ability_id: str, player, enemies, room, tilemap):
    """
    Fire an ability's effect. Returns a list of VFX particles for the room.
    Called from game.py when the player presses the ability key.
    """
    sound.play("ability_use")
    vfx = []
    if ability_id == "dash":
        vfx = _dash(player, tilemap)
    elif ability_id == "shield":
        _shield(player)
    elif ability_id == "nova":
        vfx = _nova(player, enemies, room)
    elif ability_id == "drain":
        vfx = _drain(player, enemies)
    elif ability_id == "slow":
        _slow(enemies)
    return vfx


def _dash(player, tilemap):
    """Teleport player 120px in move direction, grant 0.4s invincibility."""
    dist = 120
    direction = player.move_direction
    if direction.length() == 0:
        direction = player.aim_direction
    if direction.length() == 0:
        return []

    new_x = player.pos.x + direction.x * dist
    new_y = player.pos.y + direction.y * dist
    # Try landing spot, walk back if collision
    for step in range(10):
        frac = (10 - step) / 10
        tx = player.pos.x + direction.x * dist * frac
        ty = player.pos.y + direction.y * dist * frac
        if not tilemap.is_collision(tx, ty):
            new_x, new_y = tx, ty
            break
    player.pos.x = new_x
    player.pos.y = new_y
    player.invincible_timer = getattr(player, 'invincible_timer', 0)
    player.invincible_timer = max(player.invincible_timer, 0.4)
    return [DashTrail(player.pos.copy(), player.color)]


def _shield(player):
    """Grant 1.5s of invincibility."""
    player.invincible_timer = getattr(player, 'invincible_timer', 0)
    player.invincible_timer = max(player.invincible_timer, 1.5)
    player.shield_flash = 1.5


def _nova(player, enemies, room):
    """Deal 60 damage to all enemies within 250px."""
    radius  = 250
    damage  = 60
    vfx     = [NovaRing(player.pos.copy(), radius)]
    for e in enemies:
        if e.health.is_alive():
            dist = player.pos.distance_to(e.pos)
            if dist < radius:
                e.health.take_damage(damage)
                room.spawn_damage_number(e.pos.x, e.pos.y, damage)
    return vfx


def _drain(player, enemies):
    """Drain 30 HP from closest alive enemy, heal player by same amount."""
    amount  = 30
    closest = None
    best_d  = float("inf")
    for e in enemies:
        if e.health.is_alive():
            d = player.pos.distance_to(e.pos)
            if d < best_d:
                best_d, closest = d, e
    if closest:
        actual = min(amount, closest.health.current_health)
        closest.health.take_damage(actual)
        player.health.heal(actual)
        return [DrainBeam(player.pos.copy(), closest.pos.copy())]
    return []


def _slow(enemies):
    """Apply 3s of 60% slow to all alive enemies."""
    for e in enemies:
        if e.health.is_alive():
            e.slow_timer  = 3.0
            e.slow_factor = 0.4   # multiply speed by this


# ── Visual Effects ─────────────────────────────────────────────────────────────

class DashTrail:
    def __init__(self, pos, color):
        self.pos     = pos
        self.color   = color
        self.life    = 0.35
        self._t      = 0.0

    def update(self, dt):
        self._t += dt

    def is_alive(self):
        return self._t < self.life

    def draw(self, screen, camera):
        frac    = 1.0 - self._t / self.life
        alpha   = int(180 * frac)
        radius  = int(15 * frac)
        cam     = camera.apply(self.pos)
        surf    = pygame.Surface((radius*2+2, radius*2+2), pygame.SRCALPHA)
        col     = (*self.color, alpha)
        pygame.draw.circle(surf, col, (radius+1, radius+1), radius)
        screen.blit(surf, (int(cam.x)-radius-1, int(cam.y)-radius-1))


class NovaRing:
    def __init__(self, pos, max_radius):
        self.pos        = pos
        self.max_radius = max_radius
        self.life       = 0.4
        self._t         = 0.0

    def update(self, dt):
        self._t += dt

    def is_alive(self):
        return self._t < self.life

    def draw(self, screen, camera):
        frac   = self._t / self.life
        radius = int(self.max_radius * frac)
        alpha  = int(220 * (1.0 - frac))
        cam    = camera.apply(self.pos)
        size   = radius * 2 + 4
        surf   = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (220, 40, 60, alpha),
                           (size//2, size//2), radius, max(2, int(6*(1-frac))))
        screen.blit(surf, (int(cam.x)-size//2, int(cam.y)-size//2))


class DrainBeam:
    def __init__(self, src, dst):
        self.src  = src
        self.dst  = dst
        self.life = 0.3
        self._t   = 0.0

    def update(self, dt):
        self._t += dt

    def is_alive(self):
        return self._t < self.life

    def draw(self, screen, camera):
        frac   = 1.0 - self._t / self.life
        alpha  = int(200 * frac)
        cs     = camera.apply(self.src)
        cd     = camera.apply(self.dst)
        surf   = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        pygame.draw.line(surf, (180, 30, 180, alpha),
                         (int(cs.x), int(cs.y)), (int(cd.x), int(cd.y)), 3)
        screen.blit(surf, (0, 0))
