# room.py - Room with procedural grid support, multiple room types
import pygame
import random
import math
from enemy import (Enemy, LowLevelEnemy, MediumLevelEnemy, HighLevelEnemy,
                   FastEnemy, TankEnemy, RangedEnemy, BossEnemy, FinalBoss)
from pickup import Pickup, DamageNumber
from procgen import get_walkable_positions, get_reachable_positions, TILE_SIZE, ROOM_COLS, ROOM_ROWS
import sound

# ── Coin drop ranges per enemy type ─────────────────────────────────────────
_COIN_DROP = {
    "LowLevelEnemy":    (1, 2),
    "MediumLevelEnemy": (2, 3),
    "HighLevelEnemy":   (2, 4),
    "FastEnemy":        (1, 2),
    "TankEnemy":        (4, 6),
    "RangedEnemy":      (2, 3),
    "BossEnemy":        (8, 12),
    "FinalBoss":        (15, 20),
}

# ── Enemy spawn weights ───────────────────────────────────────────────────────
_ENEMY_TYPES   = [LowLevelEnemy, MediumLevelEnemy, HighLevelEnemy,
                  FastEnemy, TankEnemy, RangedEnemy]
_FLOOR_WEIGHTS = [
    [75, 15,  0, 10,  0,  0],
    [45, 35,  5, 12,  2,  1],
    [20, 35, 18, 12,  8,  7],
    [10, 22, 26, 14, 13, 15],
]

def _pick_enemy_mix(floor_number, count):
    idx     = min(floor_number - 1, len(_FLOOR_WEIGHTS) - 1)
    weights = _FLOOR_WEIGHTS[idx]
    pool    = [(cls, w) for cls, w in zip(_ENEMY_TYPES, weights) if w > 0]
    if not pool:
        return [LowLevelEnemy] * count
    classes, ws = zip(*pool)
    for _ in range(20):
        result = random.choices(classes, weights=ws, k=count)
        if len(set(result)) >= min(2, len(pool)):
            return result
    return list(random.choices(classes, weights=ws, k=count))


# ── Door colours per room type ────────────────────────────────────────────────
_DOOR_LOCKED_COLORS = {
    "normal":   ((200, 30, 30, 160),  (255,  50,  50)),
    "boss":     ((180,  0,  0, 200),  (255,   0,   0)),
    "treasure": ((180, 160,  0, 160), (255, 220,  30)),
    "shop":     (( 30, 80, 180, 160), ( 60, 140, 255)),
    "safe":     (( 20, 150, 80, 160), ( 40, 220, 120)),
}

# ── Room type background tint ─────────────────────────────────────────────────
_ROOM_HEADER_COLORS = {
    "normal":   None,
    "boss":     (255,  60,  60),
    "treasure": (255, 220,  30),
    "shop":     ( 80, 160, 255),
    "safe":     ( 60, 220, 120),
}
_ROOM_TYPE_LABELS = {
    "treasure": "✦ TREASURE ROOM",
    "shop":     "$ SHOP ROOM",
    "safe":     "♥ SAFE ROOM",
}


class Door:
    """Virtual door — its rect is derived from the grid doorway position."""

    GAP = 3  # tiles — must match procgen.DOOR_GAP

    def __init__(self, direction: str, map_width: int, map_height: int):
        self.direction = direction
        mid_c = ROOM_COLS // 2
        mid_r = ROOM_ROWS // 2
        half  = self.GAP // 2

        if direction == "north":
            x = (mid_c - half) * TILE_SIZE
            y = 0
            w = self.GAP * TILE_SIZE
            h = TILE_SIZE
        elif direction == "south":
            x = (mid_c - half) * TILE_SIZE
            y = map_height - TILE_SIZE
            w = self.GAP * TILE_SIZE
            h = TILE_SIZE
        elif direction == "west":
            x = 0
            y = (mid_r - half) * TILE_SIZE
            w = TILE_SIZE // 4
            h = self.GAP * TILE_SIZE
        else:  # east
            x = map_width - TILE_SIZE // 4
            y = (mid_r - half) * TILE_SIZE
            w = TILE_SIZE // 4
            h = self.GAP * TILE_SIZE

        self.rect   = pygame.Rect(x, y, w, h)
        self.center = pygame.math.Vector2(x + w / 2, y + h / 2)

    def check_collision(self, player_pos, player_size):
        prect = pygame.Rect(player_pos.x - player_size, player_pos.y - player_size,
                            player_size * 2, player_size * 2)
        return self.rect.colliderect(prect)

    def get_opposite_direction(self):
        return {"north": "south", "south": "north",
                "east": "west",   "west": "east"}[self.direction]

    def get_spawn_offset(self):
        return {"north": pygame.math.Vector2(0,  96),
                "south": pygame.math.Vector2(0, -96),
                "east":  pygame.math.Vector2(-96, 0),
                "west":  pygame.math.Vector2( 96, 0)}[self.direction]


class Room:
    def __init__(self, tilemap, row=0, col=0,
                 room_type="normal", doors_set=None, grid=None):
        self.tilemap         = tilemap
        self.row             = row
        self.col             = col
        self.room_type       = room_type
        self.grid            = grid          # 2-D tile list from procgen
        self.doors_set       = doors_set or set()
        self.doors: dict     = {}            # direction -> Door
        self.enemies         = []
        self.enemies_spawned = False
        self.num_enemies_to_spawn = 0
        self.floor_number    = 1
        self.has_ladder      = False
        self.ladder_rect     = None
        self.pickups         = []
        self.damage_numbers  = []
        self._activated      = False

        self._build_doors()
        self._create_ladder_placeholder()

    # ── Setup ─────────────────────────────────────────────────────────────────

    def _build_doors(self):
        """Create Door objects from the doors_set."""
        w, h = self.tilemap.width, self.tilemap.height
        for d in self.doors_set:
            self.doors[d] = Door(d, w, h)

    def _create_ladder_placeholder(self):
        cx = self.tilemap.width  // 2
        cy = self.tilemap.height // 2
        self.ladder_rect = pygame.Rect(cx - 20, cy - 20, 40, 40)

    def activate(self, tilemap):
        """Called when the player enters this room for the first time."""
        if not self._activated:
            self._activated = True
            self.spawn_enemies(self.num_enemies_to_spawn)

    # ── Position helpers ──────────────────────────────────────────────────────

    def get_center_position(self):
        return pygame.math.Vector2(self.tilemap.width / 2,
                                   self.tilemap.height / 2)

    def get_spawn_position(self, from_direction: str):
        opp = {"north": "south", "south": "north",
               "east": "west",   "west": "east"}.get(from_direction)
        if opp and opp in self.doors:
            door      = self.doors[opp]
            spawn_pos = door.center + door.get_spawn_offset()
            for _ in range(10):
                if not self.tilemap.is_collision(spawn_pos.x, spawn_pos.y):
                    break
                nudge = {"north": (0, 10), "south": (0, -10),
                         "east": (-10, 0), "west": (10, 0)}.get(opp, (0, 0))
                spawn_pos.x += nudge[0]
                spawn_pos.y += nudge[1]
            return spawn_pos
        return self.get_center_position()

    def get_rect(self):
        """Used by ladder collision check in FloorManager."""
        return pygame.Rect(self.tilemap.width // 2 - 15,
                           self.tilemap.height // 2 - 15, 30, 30)

    # ── Enemy spawning ────────────────────────────────────────────────────────

    def spawn_enemies(self, num_enemies=3):
        if self.enemies_spawned:
            return
        self.enemies.clear()
        self.enemies_spawned = True

        if self.room_type in ("safe", "shop"):
            return  # no enemies in safe/shop rooms

        if self.room_type == "treasure":
            self._spawn_treasure_coins()
            return

        if self.room_type == "boss":
            self._spawn_boss()
            return

        walkable = get_reachable_positions(self.grid, margin=3) if self.grid else []
        if not walkable:
            # fallback grid-free spawn
            walkable = [(x, y) for x in range(150, self.tilemap.width - 150, 80)
                        for y in range(150, self.tilemap.height - 150, 80)]

        random.shuffle(walkable)
        enemy_classes = _pick_enemy_mix(self.floor_number, num_enemies)
        # filter walkable: avoid center (player spawn)
        cx, cy = self.tilemap.width // 2, self.tilemap.height // 2
        valid = [(x, y) for x, y in walkable
                 if abs(x - cx) > 100 or abs(y - cy) > 100]
        if not valid:
            valid = walkable

        for i, cls in enumerate(enemy_classes):
            if i >= len(valid):
                break
            px, py = valid[i]
            self.enemies.append(cls(px, py))

    def _spawn_treasure_coins(self):
        walkable = get_reachable_positions(self.grid, margin=3) if self.grid else []
        if not walkable:
            walkable = [(x, y) for x in range(150, self.tilemap.width - 150, 80)
                        for y in range(150, self.tilemap.height - 150, 80)]
        cx, cy = self.tilemap.width // 2, self.tilemap.height // 2
        valid = [(x, y) for x, y in walkable
                 if abs(x - cx) > 60 or abs(y - cy) > 60]
        if not valid:
            valid = walkable

        n_coins = min(10 + self.floor_number * 3, len(valid))
        positions = random.sample(valid, n_coins)
        for x, y in positions:
            jx = x + random.uniform(-10, 10)
            jy = y + random.uniform(-10, 10)
            self.spawn_pickup(jx, jy, Pickup.COIN)

        # One health pickup
        leftover = [p for p in valid if p not in positions]
        if leftover:
            hx, hy = random.choice(leftover)
            self.spawn_pickup(hx, hy, Pickup.HEALTH)

    def _spawn_boss(self):
        cx = self.tilemap.width  // 2
        cy = self.tilemap.height // 2
        if self.floor_number >= 5:
            self.enemies.append(FinalBoss(cx, cy))
        else:
            self.enemies.append(BossEnemy(cx, cy, self.floor_number))
        sound.play("boss_roar")

    # ── State ─────────────────────────────────────────────────────────────────

    def all_enemies_defeated(self):
        if not self.enemies_spawned or not self.enemies:
            return True
        return all(not e.health.is_alive() for e in self.enemies)

    def check_door_collision(self, player_pos, player_size):
        if not self.all_enemies_defeated():
            return None
        for direction, door in self.doors.items():
            if door.check_collision(player_pos, player_size):
                return direction
        return None

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, dt, player):
        for enemy in self.enemies:
            enemy.update(dt, player, self.tilemap)
            if hasattr(enemy, 'pending_minions') and enemy.pending_minions:
                self.enemies.extend(enemy.pending_minions)
                enemy.pending_minions.clear()
            if not enemy.health.is_alive() and not hasattr(enemy, 'death_handled'):
                enemy.death_handled = True
                player.add_kill()
                sound.play("enemy_die")
                if random.random() < 0.3:
                    self.spawn_pickup(enemy.pos.x, enemy.pos.y, Pickup.HEALTH)
                lo, hi = _COIN_DROP.get(type(enemy).__name__, (1, 2))
                n_coins = random.randint(lo, hi)
                for _ in range(n_coins):
                    jx = enemy.pos.x + random.uniform(-14, 14)
                    jy = enemy.pos.y + random.uniform(-14, 14)
                    self.spawn_pickup(jx, jy, Pickup.COIN)

        for pickup in self.pickups[:]:
            pickup.update(dt, player)
            if not pickup.alive:
                self.pickups.remove(pickup)

        for dmg in self.damage_numbers[:]:
            dmg.update(dt)
            if not dmg.is_alive():
                self.damage_numbers.remove(dmg)

    # ── Draw ──────────────────────────────────────────────────────────────────

    def draw(self, screen, camera):
        for enemy in self.enemies:
            enemy.draw(screen, camera)

        if not self.all_enemies_defeated():
            self._draw_locked_doors(screen, camera)

        if self.has_ladder:
            self._draw_ladder(screen, camera)

        if self.room_type == "shop":
            self._draw_shop_interior(screen, camera)

        self._draw_room_label(screen)
        if self.room_type == "shop":
            self._draw_shop_prompt(screen)

        for pickup in self.pickups:
            pickup.draw(screen, camera)
        for dmg in self.damage_numbers:
            dmg.draw(screen, camera)

    def _draw_locked_doors(self, screen, camera):
        colors = _DOOR_LOCKED_COLORS.get(
            self.room_type, _DOOR_LOCKED_COLORS["normal"])
        overlay_rgba, border_col = colors

        for door in self.doors.values():
            cam_rect = camera.apply_rect(door.rect)

            # Dark tinted overlay
            overlay = pygame.Surface((cam_rect.width, cam_rect.height),
                                      pygame.SRCALPHA)
            overlay.fill(overlay_rgba)
            screen.blit(overlay, (cam_rect.x, cam_rect.y))

            # Grate bars — perpendicular to wall
            bar_surf = pygame.Surface((cam_rect.width, cam_rect.height),
                                       pygame.SRCALPHA)
            bar_col  = (*border_col, 210)
            is_horiz = door.direction in ("north", "south")
            if is_horiz:
                spacing = max(6, cam_rect.width // 4)
                for bx in range(spacing, cam_rect.width, spacing):
                    pygame.draw.line(bar_surf, bar_col,
                                     (bx, 0), (bx, cam_rect.height), 2)
            else:
                spacing = max(6, cam_rect.height // 4)
                for by in range(spacing, cam_rect.height, spacing):
                    pygame.draw.line(bar_surf, bar_col,
                                     (0, by), (cam_rect.width, by), 2)
            screen.blit(bar_surf, (cam_rect.x, cam_rect.y))

            # Bright border outline
            pygame.draw.rect(screen, border_col, cam_rect, 2)

    def _draw_ladder(self, screen, camera):
        cam_rect = camera.apply_rect(self.ladder_rect)
        rail_col = (120, 80, 40)
        rung_col = (180, 130, 60)
        rail_w   = max(3, cam_rect.width // 8)
        # Left rail
        pygame.draw.rect(screen, rail_col,
                         (cam_rect.x + 2, cam_rect.y, rail_w, cam_rect.height))
        # Right rail
        pygame.draw.rect(screen, rail_col,
                         (cam_rect.right - 2 - rail_w, cam_rect.y, rail_w, cam_rect.height))
        # Rungs
        for i in range(4):
            ry = cam_rect.y + int((i + 0.5) * cam_rect.height / 4)
            pygame.draw.rect(screen, rung_col,
                             (cam_rect.x + 2 + rail_w, ry - 2,
                              cam_rect.width - 4 - rail_w * 2, 4))
        pygame.draw.rect(screen, (220, 170, 80), cam_rect, 2)

    def _draw_room_label(self, screen):
        label = _ROOM_TYPE_LABELS.get(self.room_type)
        if not label:
            return
        color = _ROOM_HEADER_COLORS.get(self.room_type, (255, 255, 255))
        font  = pygame.font.Font(None, 32)
        surf  = font.render(label, True, color)
        sw    = screen.get_width()
        # Draw with a dark backing strip
        backing = pygame.Surface((surf.get_width() + 20, surf.get_height() + 8),
                                  pygame.SRCALPHA)
        backing.fill((0, 0, 0, 140))
        bx = sw // 2 - backing.get_width() // 2
        screen.blit(backing, (bx, 58))
        screen.blit(surf, surf.get_rect(centerx=sw // 2, top=62))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _draw_shop_interior(self, screen, camera):
        cx = self.tilemap.width  // 2
        cy = self.tilemap.height // 2
        t  = pygame.time.get_ticks() / 1000.0

        stalls = [
            ((255, 200,  60), (255, 230, 100)),
            (( 80, 160, 255), (120, 200, 255)),
            ((255,  80,  80), (255, 120, 120)),
        ]
        for i, (sc, ic) in enumerate(stalls):
            sx = cx + (i - 1) * 100 - 30
            sy = cy - 90

            cam_stall = camera.apply_rect(pygame.Rect(sx, sy, 60, 28))
            pygame.draw.rect(screen, (40, 25, 55), cam_stall, border_radius=4)
            pygame.draw.rect(screen, sc, cam_stall, 2, border_radius=4)

            bob      = int(math.sin(t * 2.0 + i * 1.2) * 4)
            cam_orb  = camera.apply_rect(pygame.Rect(sx + 18, sy - 34 + bob, 24, 24))
            pulse    = int(180 + 60 * math.sin(t * 2.5 + i))
            orb_surf = pygame.Surface((cam_orb.width, cam_orb.height), pygame.SRCALPHA)
            pygame.draw.circle(orb_surf, (*ic, pulse),
                               (cam_orb.width // 2, cam_orb.height // 2),
                               cam_orb.width // 2)
            screen.blit(orb_surf, (cam_orb.x, cam_orb.y))

        # Shopkeeper counter
        cam_desk = camera.apply_rect(pygame.Rect(cx - 28, cy - 116, 56, 20))
        pygame.draw.rect(screen, (55, 30, 70), cam_desk, border_radius=3)
        pygame.draw.rect(screen, (200, 160, 255), cam_desk, 2, border_radius=3)

    def _draw_shop_prompt(self, screen):
        """Show [F] Shop prompt at centre of shop rooms."""
        from gui import _font
        sw = screen.get_width()
        sh = screen.get_height()
        f  = _font(18, bold=True)
        s  = f.render("[F]  Open Shop", True, (80, 160, 255))
        bg = pygame.Surface((s.get_width() + 20, s.get_height() + 8), pygame.SRCALPHA)
        bg.fill((8, 5, 14, 180))
        bx = sw//2 - bg.get_width()//2
        screen.blit(bg, (bx, sh - 120))
        screen.blit(s, s.get_rect(centerx=sw//2, top=sh - 116))

    def spawn_pickup(self, x, y, pickup_type):
        self.pickups.append(Pickup(x, y, pickup_type))

    def spawn_damage_number(self, x, y, damage):
        self.damage_numbers.append(DamageNumber(x, y, damage))


# ── Room Transition Fade ──────────────────────────────────────────────────────

class RoomTransition:
    def __init__(self):
        self.active   = False
        self.progress = 0.0
        self.duration = 0.25
        self.fade_out = True

    def start(self):
        self.active   = True
        self.progress = 0.0
        self.fade_out = True

    def update(self, dt):
        if not self.active:
            return False
        self.progress += dt / self.duration
        if self.progress >= 1.0:
            if self.fade_out:
                self.fade_out = False
                self.progress = 0.0
                return "switch"
            else:
                self.active = False
                return "complete"
        return "transitioning"

    def draw(self, screen):
        if not self.active:
            return
        alpha   = (int(255 * self.progress) if self.fade_out
                   else int(255 * (1 - self.progress)))
        overlay = pygame.Surface(screen.get_size())
        overlay.fill((0, 0, 0))
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))
