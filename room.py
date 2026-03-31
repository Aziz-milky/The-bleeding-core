# room.py - Enhanced door detection with debugging
import pygame
import random
from enemy import (Enemy, LowLevelEnemy, MediumLevelEnemy, HighLevelEnemy,
                   FastEnemy, TankEnemy, RangedEnemy)

# ── spawn weight tables  [Low, Medium, High, Fast, Tank, Ranged] ─────────────
# Indexed by floor number (clamped to last entry for floors beyond the table).
_ENEMY_TYPES = [LowLevelEnemy, MediumLevelEnemy, HighLevelEnemy,
                FastEnemy, TankEnemy, RangedEnemy]

_FLOOR_WEIGHTS = [
    # Floor 1: almost all low-tier; a chance of fast to keep players alert
    [75, 15,  0, 10,  0,  0],
    # Floor 2: medium enemies appear; fast more common
    [45, 35,  5, 12,  2,  1],
    # Floor 3: high-tier, tanks and ranged introduced
    [20, 35, 18, 12,  8,  7],
    # Floor 4+: full mix, higher-tier enemies dominate
    [10, 22, 26, 14, 13, 15],
]


def _pick_enemy_mix(floor_number: int, count: int) -> list:
    """
    Return `count` enemy classes weighted by floor difficulty,
    guaranteeing at least 2 different types whenever possible.
    Retries up to 20 times to get a mixed result.
    """
    idx    = min(floor_number - 1, len(_FLOOR_WEIGHTS) - 1)
    weights = _FLOOR_WEIGHTS[idx]

    # Only consider types with non-zero weight for this floor
    pool = [(cls, w) for cls, w in zip(_ENEMY_TYPES, weights) if w > 0]

    if len(pool) <= 1 or count <= 1:
        classes, ws = zip(*pool) if pool else ((_ENEMY_TYPES[0],), (1,))
        return list(random.choices(classes, weights=ws, k=count))

    classes, ws = zip(*pool)
    min_variety = min(2, len(pool))

    for _ in range(20):
        result = random.choices(classes, weights=ws, k=count)
        if len(set(result)) >= min_variety:
            return result

    return result  # fallback after retries


class Door:
    def __init__(self, name, x, y, width, height):
        self.rect   = pygame.Rect(x, y, width, height)
        self.center = pygame.math.Vector2(x + width / 2, y + height / 2)

        name_lower = name.lower()

        # Check "west" before "east" to avoid substring match on "est"
        if   "north" in name_lower or "nord"  in name_lower or "top"    in name_lower:
            self.direction = "north"
        elif "south" in name_lower or "sud"   in name_lower or "bottom" in name_lower:
            self.direction = "south"
        elif "west"  in name_lower or "ouest" in name_lower or "left"   in name_lower:
            self.direction = "west"
        elif "east"  in name_lower or "est"   in name_lower or "right"  in name_lower:
            self.direction = "east"
        else:
            self.direction = None
            print(f"⚠️ WARNING: Could not determine direction for door: {name}")

        if self.direction:
            print(f"✓ Loaded door: '{name}' → {self.direction} "
                  f"at ({x}, {y}) size ({width}x{height})")

    def check_collision(self, player_pos, player_size):
        player_rect = pygame.Rect(
            player_pos.x - player_size, player_pos.y - player_size,
            player_size * 2, player_size * 2,
        )
        return self.rect.colliderect(player_rect)

    def get_opposite_direction(self):
        opposites = {"north": "south", "south": "north",
                     "east": "west",   "west": "east"}
        return opposites.get(self.direction)

    def get_spawn_offset(self):
        offsets = {
            "north": pygame.math.Vector2(  0,  80),
            "south": pygame.math.Vector2(  0, -80),
            "east":  pygame.math.Vector2(-80,   0),
            "west":  pygame.math.Vector2( 80,   0),
        }
        return offsets.get(self.direction, pygame.math.Vector2(0, 0))


class Room:
    def __init__(self, tilemap, row=0, col=0):
        self.tilemap           = tilemap
        self.row               = row
        self.col               = col
        self.doors             = {}
        self.enemies: list[Enemy] = []
        self.enemies_spawned   = False
        self.num_enemies_to_spawn = 0
        self.floor_number      = 1    # set by Floor.generate_floor()
        self.has_ladder        = False
        self.ladder_rect       = None

        self.load_doors()
        self.create_ladder_placeholder()

    # ── door loading ──────────────────────────────────────────────────────────

    def load_doors(self):
        if not hasattr(self.tilemap.tmx_data, 'objects'):
            print("⚠️ No objects found in tilemap")
            return

        door_count = 0
        for obj in self.tilemap.tmx_data.objects:
            if obj.type == "door" or "door" in obj.name.lower() or "porte" in obj.name.lower():
                door = Door(obj.name, obj.x, obj.y, obj.width, obj.height)
                if door.direction:
                    self.doors[door.direction] = door
                    door_count += 1

        print(f"Total doors loaded: {door_count}")

    # ── ladder ────────────────────────────────────────────────────────────────

    def create_ladder_placeholder(self):
        cx = self.tilemap.width  // 2
        cy = self.tilemap.height // 2
        self.ladder_rect = pygame.Rect(cx - 20, cy - 20, 40, 40)

    # ── position helpers ──────────────────────────────────────────────────────

    def get_center_position(self):
        return pygame.math.Vector2(self.tilemap.width / 2, self.tilemap.height / 2)

    def get_spawn_position(self, from_direction):
        tmp = Door("", 0, 0, 0, 0)
        tmp.direction = from_direction
        opposite_dir  = tmp.get_opposite_direction()

        print(f"Looking for spawn: came from '{from_direction}' → need '{opposite_dir}' door")

        if opposite_dir in self.doors:
            door      = self.doors[opposite_dir]
            spawn_pos = door.center + door.get_spawn_offset()

            for _ in range(10):
                if not self.tilemap.is_collision(spawn_pos.x, spawn_pos.y):
                    break
                nudge = {"north": (0, 10), "south": (0, -10),
                         "east": (-10, 0), "west": (10, 0)}.get(opposite_dir, (0, 0))
                spawn_pos.x += nudge[0]
                spawn_pos.y += nudge[1]

            print(f"Spawning at: ({spawn_pos.x:.0f}, {spawn_pos.y:.0f})")
            return spawn_pos

        print(f"⚠️ WARNING: Could not find '{opposite_dir}' door, spawning at center")
        return self.get_center_position()

    # ── enemy spawning ────────────────────────────────────────────────────────

    def spawn_enemies(self, num_enemies=3):
        """
        Lazily spawn enemies the first time a room is entered.
        Enemy types are chosen by floor_number using weighted probability tables.
        """
        if self.enemies_spawned:
            return

        self.enemies.clear()
        self.enemies_spawned = True

        # Pre-generate the full type list so every room gets a guaranteed mix
        enemy_classes = _pick_enemy_mix(self.floor_number, num_enemies)

        attempts = 0
        spawned  = 0

        while spawned < num_enemies and attempts < 150:
            x = random.randint(100, self.tilemap.width  - 100)
            y = random.randint(100, self.tilemap.height - 100)
            attempts += 1

            if self.tilemap.is_collision(x, y):
                continue

            # Reject positions too close to walls
            near_wall = False
            for ox, oy in [(0,0),(20,0),(-20,0),(0,20),(0,-20)]:
                if self.tilemap.is_collision(x + ox, y + oy):
                    near_wall = True
                    break
            if near_wall:
                continue

            EnemyClass = enemy_classes[spawned]
            self.enemies.append(EnemyClass(x, y))
            spawned += 1

        if spawned < num_enemies:
            print(f"⚠️ Room ({self.row},{self.col}): only spawned {spawned}/{num_enemies} enemies")

    # ── enemy state ───────────────────────────────────────────────────────────

    def all_enemies_defeated(self) -> bool:
        """True when the room is clear (no enemies, or all are dead)."""
        if not self.enemies_spawned or not self.enemies:
            return True
        return all(not e.health.is_alive() for e in self.enemies)

    # ── door collision ────────────────────────────────────────────────────────

    def check_door_collision(self, player_pos, player_size):
        # Doors are locked while enemies are alive
        if not self.all_enemies_defeated():
            return None
        for direction, door in self.doors.items():
            if door.check_collision(player_pos, player_size):
                print(f"Player entered {direction} door")
                return direction
        return None

    # ── update & draw ─────────────────────────────────────────────────────────

    def update(self, dt, player):
        for enemy in self.enemies:
            enemy.update(dt, player, self.tilemap)

    def draw(self, screen, camera):
        for enemy in self.enemies:
            enemy.draw(screen, camera)

        if not self.all_enemies_defeated():
            self._draw_locked_doors(screen, camera)

        if self.has_ladder:
            self.draw_ladder(screen, camera)

    def _draw_locked_doors(self, screen, camera):
        """Draw a red barrier over each door while enemies are alive."""
        font = pygame.font.Font(None, 20)
        for door in self.doors.values():
            cam_rect = camera.apply_rect(door.rect)

            # Semi-transparent red fill
            overlay = pygame.Surface((cam_rect.width, cam_rect.height), pygame.SRCALPHA)
            overlay.fill((200, 30, 30, 160))
            screen.blit(overlay, (cam_rect.x, cam_rect.y))

            # Solid red border
            pygame.draw.rect(screen, (255, 50, 50), cam_rect, 3)

            # "LOCKED" label
            label = font.render("LOCKED", True, (255, 200, 200))
            screen.blit(label, label.get_rect(center=cam_rect.center))

    def draw_ladder(self, screen, camera):
        cam_rect = camera.apply_rect(self.ladder_rect)
        pygame.draw.rect(screen, (150, 100, 50), cam_rect)
        pygame.draw.rect(screen, (200, 150, 100), cam_rect, 3)

        font = pygame.font.Font(None, 24)
        text = font.render("LADDER", True, (255, 255, 255))
        screen.blit(text, text.get_rect(center=cam_rect.center))


# ─────────────────────────────────────────────────────────────────────────────
# Room transition fade
# ─────────────────────────────────────────────────────────────────────────────

class RoomTransition:
    def __init__(self):
        self.active   = False
        self.progress = 0.0
        self.duration = 0.3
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
        alpha   = int(255 * self.progress) if self.fade_out else int(255 * (1 - self.progress))
        overlay = pygame.Surface(screen.get_size())
        overlay.fill((0, 0, 0))
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))
