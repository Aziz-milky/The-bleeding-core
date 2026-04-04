# procgen.py - Procedural room layout generator
# Generates tile grids in pure Python/pygame — no TMX required.
# Each room is a 2D grid where:
#   0 = floor
#   1 = wall (solid)
#   2 = pillar
#   3 = obstacle / cover

import random
import pygame

# Room dimensions in tiles
ROOM_COLS = 44   # tiles wide  (44 * 32 = 1408 px)
ROOM_ROWS = 24   # tiles tall  (24 * 32 = 768  px)
TILE_SIZE  = 32

# Door gap in tiles (centered on each wall)
DOOR_GAP  = 3   # tiles wide per doorway

# ── Tile color palette ────────────────────────────────────────────────────────
TILE_COLORS = {
    # floor colors vary per room_type — injected at draw time
    0: (40, 40, 45),        # floor default
    1: (20, 20, 25),        # wall
    2: (35, 35, 40),        # pillar base  (darker square)
    3: (55, 45, 40),        # obstacle
}

ROOM_TYPE_FLOOR_COLOR = {
    "normal":   (38, 32, 38),
    "boss":     (50, 18, 18),
    "treasure": (32, 38, 20),
    "shop":     (20, 30, 50),
    "safe":     (20, 45, 35),
}

ROOM_TYPE_WALL_COLOR = {
    "normal":   (25, 20, 30),
    "boss":     (45, 10, 10),
    "treasure": (20, 30, 12),
    "shop":     (10, 18, 40),
    "safe":     (10, 30, 22),
}

ROOM_TYPE_ACCENT_COLOR = {
    "normal":   (90, 40, 80),
    "boss":     (180, 30, 30),
    "treasure": (160, 140, 30),
    "shop":     (60, 100, 200),
    "safe":     (40, 180, 100),
}


# ── helpers ───────────────────────────────────────────────────────────────────

def _blank_grid():
    """All walls."""
    return [[1] * ROOM_COLS for _ in range(ROOM_ROWS)]


def _carve_floor(grid):
    """Carve the interior (leaving a 1-tile border of walls)."""
    for r in range(1, ROOM_ROWS - 1):
        for c in range(1, ROOM_COLS - 1):
            grid[r][c] = 0


def _carve_doorways(grid, doors: set):
    """
    doors is a subset of {"north","south","east","west"}.
    Carve a gap in the border wall so the player can walk through.
    """
    mid_c = ROOM_COLS // 2
    mid_r = ROOM_ROWS // 2
    half  = DOOR_GAP // 2

    if "north" in doors:
        for c in range(mid_c - half, mid_c + half + 1):
            grid[0][c] = 0
    if "south" in doors:
        for c in range(mid_c - half, mid_c + half + 1):
            grid[ROOM_ROWS - 1][c] = 0
    if "west" in doors:
        for r in range(mid_r - half, mid_r + half + 1):
            grid[r][0] = 0
    if "east" in doors:
        for r in range(mid_r - half, mid_r + half + 1):
            grid[r][ROOM_COLS - 1] = 0


def _place_pillars(grid, count=6, size=2):
    """Scatter pillars (2×2 blocks of tile type 2) avoiding center & borders."""
    placed = 0
    attempts = 0
    while placed < count and attempts < 200:
        attempts += 1
        r = random.randint(3, ROOM_ROWS - 4 - size)
        c = random.randint(3, ROOM_COLS - 4 - size)
        # avoid dead-center (player spawn area)
        if abs(r - ROOM_ROWS // 2) < 4 and abs(c - ROOM_COLS // 2) < 6:
            continue
        # check clear
        if any(grid[r + dr][c + dc] != 0
               for dr in range(size) for dc in range(size)):
            continue
        for dr in range(size):
            for dc in range(size):
                grid[r + dr][c + dc] = 2
        placed += 1


def _place_obstacles(grid, count=8):
    """Scatter single obstacle tiles."""
    placed = 0
    attempts = 0
    while placed < count and attempts < 300:
        attempts += 1
        r = random.randint(2, ROOM_ROWS - 3)
        c = random.randint(2, ROOM_COLS - 3)
        if abs(r - ROOM_ROWS // 2) < 3 and abs(c - ROOM_COLS // 2) < 5:
            continue
        if grid[r][c] != 0:
            continue
        grid[r][c] = 3
        placed += 1


def _place_inner_walls(grid, segments=3):
    """Add short L-shaped or straight inner walls for cover."""
    for _ in range(segments):
        r = random.randint(3, ROOM_ROWS - 5)
        c = random.randint(4, ROOM_COLS - 8)
        length = random.randint(3, 6)
        horiz  = random.random() < 0.5
        for i in range(length):
            nr = r + (0 if horiz else i)
            nc = c + (i if horiz else 0)
            if 1 < nr < ROOM_ROWS - 1 and 1 < nc < ROOM_COLS - 1:
                if abs(nr - ROOM_ROWS // 2) < 3 and abs(nc - ROOM_COLS // 2) < 5:
                    continue
                grid[nr][nc] = 1


def _place_alcoves(grid, count=4):
    """Carve small alcoves into the border walls."""
    for _ in range(count):
        wall = random.choice(["north", "south", "east", "west"])
        depth = random.randint(1, 2)
        if wall == "north":
            c = random.randint(5, ROOM_COLS - 6)
            if abs(c - ROOM_COLS // 2) < DOOR_GAP + 2:
                continue
            for d in range(depth):
                grid[d][c] = 0
        elif wall == "south":
            c = random.randint(5, ROOM_COLS - 6)
            if abs(c - ROOM_COLS // 2) < DOOR_GAP + 2:
                continue
            for d in range(depth):
                grid[ROOM_ROWS - 1 - d][c] = 0
        elif wall == "west":
            r = random.randint(4, ROOM_ROWS - 5)
            if abs(r - ROOM_ROWS // 2) < DOOR_GAP + 2:
                continue
            for d in range(depth):
                grid[r][d] = 0
        elif wall == "east":
            r = random.randint(4, ROOM_ROWS - 5)
            if abs(r - ROOM_ROWS // 2) < DOOR_GAP + 2:
                continue
            for d in range(depth):
                grid[r][ROOM_COLS - 1 - d] = 0


# ── Layout templates ─────────────────────────────────────────────────────────

def _layout_open(doors):
    """Mostly open with scattered pillars."""
    grid = _blank_grid()
    _carve_floor(grid)
    _place_pillars(grid, count=random.randint(4, 8), size=2)
    _place_obstacles(grid, count=random.randint(4, 8))
    _carve_doorways(grid, doors)
    return grid


def _layout_corridors(doors):
    """Cross-shaped corridors with closed corners."""
    grid = _blank_grid()
    mid_r = ROOM_ROWS // 2
    mid_c = ROOM_COLS // 2
    # horizontal corridor
    for r in range(mid_r - 3, mid_r + 4):
        for c in range(1, ROOM_COLS - 1):
            grid[r][c] = 0
    # vertical corridor
    for r in range(1, ROOM_ROWS - 1):
        for c in range(mid_c - 4, mid_c + 5):
            grid[r][c] = 0
    # carve corners open partially
    for r in range(2, ROOM_ROWS - 2):
        for c in range(2, ROOM_COLS - 2):
            if random.random() < 0.25:
                grid[r][c] = 0
    _place_pillars(grid, count=random.randint(3, 6))
    _carve_doorways(grid, doors)
    return grid


def _layout_pillared(doors):
    """Symmetric pillar grid."""
    grid = _blank_grid()
    _carve_floor(grid)
    # place pillars in a grid pattern
    for r in range(4, ROOM_ROWS - 4, 4):
        for c in range(5, ROOM_COLS - 5, 6):
            if random.random() < 0.7:
                for dr in range(2):
                    for dc in range(2):
                        if 0 < r + dr < ROOM_ROWS - 1 and 0 < c + dc < ROOM_COLS - 1:
                            grid[r + dr][c + dc] = 2
    _place_obstacles(grid, count=random.randint(3, 6))
    _carve_doorways(grid, doors)
    return grid


def _layout_bunker(doors):
    """Inner walls creating cover bunkers."""
    grid = _blank_grid()
    _carve_floor(grid)
    _place_inner_walls(grid, segments=random.randint(4, 7))
    _place_obstacles(grid, count=random.randint(5, 10))
    _carve_doorways(grid, doors)
    return grid


def _layout_arena(doors):
    """Open center arena with alcoves around the edges."""
    grid = _blank_grid()
    _carve_floor(grid)
    _place_alcoves(grid, count=random.randint(4, 8))
    # ring of pillars near center
    mid_r = ROOM_ROWS // 2
    mid_c = ROOM_COLS // 2
    radius_r = ROOM_ROWS // 4
    radius_c = ROOM_COLS // 4
    for angle_step in range(8):
        import math
        angle = angle_step * math.pi / 4
        r = int(mid_r + radius_r * math.sin(angle))
        c = int(mid_c + radius_c * math.cos(angle))
        if 2 <= r <= ROOM_ROWS - 3 and 2 <= c <= ROOM_COLS - 3:
            grid[r][c] = 2
            if c + 1 < ROOM_COLS - 1:
                grid[r][c + 1] = 2
    _carve_doorways(grid, doors)
    return grid


def _layout_maze_lite(doors):
    """Maze-lite: several random short walls create winding paths."""
    grid = _blank_grid()
    _carve_floor(grid)
    _place_inner_walls(grid, segments=random.randint(6, 10))
    _place_pillars(grid, count=random.randint(2, 4))
    _carve_doorways(grid, doors)
    return grid


_LAYOUTS = [
    _layout_open,
    _layout_corridors,
    _layout_pillared,
    _layout_bunker,
    _layout_arena,
    _layout_maze_lite,
]

# Boss room always uses arena layout
_BOSS_LAYOUTS = [_layout_arena, _layout_open]

# Special room layouts
def _layout_safe(doors):
    grid = _blank_grid()
    _carve_floor(grid)
    _place_pillars(grid, count=4, size=1)
    _carve_doorways(grid, doors)
    return grid

def _layout_treasure(doors):
    grid = _blank_grid()
    _carve_floor(grid)
    _place_pillars(grid, count=6, size=2)
    _place_obstacles(grid, count=4)
    _carve_doorways(grid, doors)
    return grid

_SPECIAL_LAYOUTS = {
    "safe":     _layout_safe,
    "treasure": _layout_treasure,
    "shop":     _layout_open,
    "boss":     lambda d: random.choice(_BOSS_LAYOUTS)(d),
}


# ── Public API ────────────────────────────────────────────────────────────────

def generate_room_grid(room_type: str, doors: set, seed: int = None) -> list:
    """
    Returns a 2D list (ROOM_ROWS × ROOM_COLS) of tile IDs.
    doors: set of directions that have openings e.g. {"north", "east"}
    """
    if seed is not None:
        random.seed(seed)

    if room_type in _SPECIAL_LAYOUTS:
        grid = _SPECIAL_LAYOUTS[room_type](doors)
    else:
        layout_fn = random.choice(_LAYOUTS)
        grid = layout_fn(doors)

    return grid


def get_walkable_positions(grid, margin=2):
    """Return list of (pixel_x, pixel_y) for all floor tiles away from edges."""
    positions = []
    for r in range(margin, ROOM_ROWS - margin):
        for c in range(margin, ROOM_COLS - margin):
            if grid[r][c] == 0:
                positions.append((c * TILE_SIZE + TILE_SIZE // 2,
                                   r * TILE_SIZE + TILE_SIZE // 2))
    return positions


def is_walkable(grid, px, py):
    """Check if pixel coordinate is on a walkable tile."""
    c = int(px) // TILE_SIZE
    r = int(py) // TILE_SIZE
    if 0 <= r < ROOM_ROWS and 0 <= c < ROOM_COLS:
        return grid[r][c] == 0
    return False


# ── Renderer ─────────────────────────────────────────────────────────────────

class ProceduralTileRenderer:
    """
    Renders a generated grid onto a pygame surface.
    Call render() each frame — or pre-bake into a Surface for performance.
    """

    TILE_SIZE = TILE_SIZE

    def __init__(self, grid: list, room_type: str = "normal"):
        self.grid       = grid
        self.room_type  = room_type
        self.width      = ROOM_COLS * TILE_SIZE
        self.height     = ROOM_ROWS * TILE_SIZE

        self.floor_color  = ROOM_TYPE_FLOOR_COLOR.get(room_type, TILE_COLORS[0])
        self.wall_color   = ROOM_TYPE_WALL_COLOR.get(room_type,  TILE_COLORS[1])
        self.accent_color = ROOM_TYPE_ACCENT_COLOR.get(room_type, (80, 40, 80))

        # Pre-bake the static room surface
        self._surface = self._bake()

    def _bake(self) -> pygame.Surface:
        surf = pygame.Surface((self.width, self.height))
        surf.fill(self.wall_color)

        for r, row in enumerate(self.grid):
            for c, tile in enumerate(row):
                rect = pygame.Rect(c * TILE_SIZE, r * TILE_SIZE,
                                   TILE_SIZE, TILE_SIZE)
                if tile == 0:
                    # Floor — subtle checkerboard for depth
                    shade = 6 if (r + c) % 2 == 0 else 0
                    col = tuple(min(255, v + shade) for v in self.floor_color)
                    pygame.draw.rect(surf, col, rect)
                elif tile == 1:
                    # Wall — draw with slight bevel
                    pygame.draw.rect(surf, self.wall_color, rect)
                    lighter = tuple(min(255, v + 20) for v in self.wall_color)
                    darker  = tuple(max(0,   v - 10) for v in self.wall_color)
                    pygame.draw.line(surf, lighter, rect.topleft,     rect.topright)
                    pygame.draw.line(surf, lighter, rect.topleft,     rect.bottomleft)
                    pygame.draw.line(surf, darker,  rect.bottomleft,  rect.bottomright)
                    pygame.draw.line(surf, darker,  rect.topright,    rect.bottomright)
                elif tile == 2:
                    # Pillar — floor base + accent top
                    pygame.draw.rect(surf, self.floor_color, rect)
                    inner = rect.inflate(-6, -6)
                    pygame.draw.rect(surf, self.accent_color, inner)
                    pygame.draw.rect(surf, tuple(min(255, v + 40) for v in self.accent_color),
                                     inner, 2)
                elif tile == 3:
                    # Obstacle — floor + darker crate-like block
                    pygame.draw.rect(surf, self.floor_color, rect)
                    obs_col = tuple(max(0, v - 15) for v in self.floor_color)
                    inner   = rect.inflate(-4, -4)
                    pygame.draw.rect(surf, obs_col, inner)
                    pygame.draw.rect(surf, self.accent_color, inner, 1)

        # Draw a subtle border glow inside the walls
        glow_col = tuple(min(255, v + 30) for v in self.accent_color)
        pygame.draw.rect(surf, glow_col, surf.get_rect(), 2)

        return surf

    def render(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        screen.blit(self._surface,
                    (-camera_offset.x, -camera_offset.y))

    def render_at_offset(self, screen: pygame.Surface,
                         camera_offset: pygame.math.Vector2,
                         world_offset_x: float, world_offset_y: float):
        screen.blit(self._surface,
                    (-camera_offset.x + world_offset_x,
                     -camera_offset.y + world_offset_y))
