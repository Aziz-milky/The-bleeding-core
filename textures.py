# textures.py
# Drop this file next to your other .py files.
# Put the assets/ folder next to it too.
#
# assets/
#   tiles/
#     tile_wall_h.png      32x32  horizontal wall  (top & bottom border rows)
#     tile_wall_vl.png     32x32  vertical wall left  (left border col)
#     tile_wall_vr.png     32x32  vertical wall right (right border col)
#     tile_wall_tl.png     32x32  top-left corner
#     tile_wall_tr.png     32x32  top-right corner
#     tile_wall_bl.png     32x32  bottom-left corner
#     tile_wall_br.png     32x32  bottom-right corner
#     tile_pillar.png      32x32  concentric-square pillar
#     tile_obs_tl.png      32x32  obstacle top-left
#     tile_obs_tr.png      32x32  obstacle top-right
#     tile_obs_bl.png      32x32  obstacle bottom-left
#     tile_obs_br.png      32x32  obstacle bottom-right
#   player/
#     player_idle.png      64x64  single idle frame
#     player_run.png       64px-per-frame strip, 4 frames
#     player_shoot.png     64px-per-frame strip, 4 frames
#     player_death.png     64px-per-frame strip, 7 frames

import os
import pygame

_HERE = os.path.dirname(os.path.abspath(__file__))

def _p(*parts):
    return os.path.join(_HERE, "assets", *parts)


# ── Animation constants ───────────────────────────────────────────────────────

class Anim:
    IDLE   = "idle"
    WALK   = "walk"
    RUN    = "run"
    RELOAD = "reload"
    SHOOT  = "shoot"
    DEATH  = "death"

# Seconds per frame for each animation
ANIM_SPEED = {
    Anim.IDLE:   0.20,
    Anim.WALK:   0.12,
    Anim.RUN:    0.09,
    Anim.RELOAD: 0.12,
    Anim.SHOOT:  0.08,
    Anim.DEATH:  0.14,
}

PLAYER_CELL = 64   # each frame in the player strips is 64x64 px


# ── Internal caches ───────────────────────────────────────────────────────────
_tiles:         dict = {}
_tilesets:      dict = {}
_player_strips: dict = {}
_player_frames: dict = {}
_tinted:        dict = {}


def _load_tile(name: str) -> pygame.Surface:
    if name not in _tiles:
        path = _p("tiles", f"{name}.png")
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Missing tile: {path}")
        raw = pygame.image.load(path).convert_alpha()
        # Ensure every tile is exactly 32x32 px
        if raw.get_size() != (32, 32):
            raw = pygame.transform.scale(raw, (32, 32))
        _tiles[name] = raw
    return _tiles[name]


def _load_strip(anim: str) -> pygame.Surface:
    """Load a player animation strip. Falls back gracefully when the
    requested strip does not exist on disk."""
    if anim not in _player_strips:
        path = _p("player", f"player_{anim}.png")
        if not os.path.isfile(path):
            # Fall back: idle for walk/reload, run for anything else
            fallback_map = {
                Anim.WALK:   Anim.IDLE,
                Anim.RELOAD: Anim.IDLE,
            }
            fallback = fallback_map.get(anim, Anim.RUN)
            fb_path = _p("player", f"player_{fallback}.png")
            if os.path.isfile(fb_path):
                _player_strips[anim] = pygame.image.load(fb_path).convert_alpha()
            else:
                # Last resort: 1-frame magenta placeholder
                surf = pygame.Surface((PLAYER_CELL, PLAYER_CELL), pygame.SRCALPHA)
                surf.fill((255, 0, 255, 200))
                _player_strips[anim] = surf
        else:
            _player_strips[anim] = pygame.image.load(path).convert_alpha()
    return _player_strips[anim]


# ── Public tile API ───────────────────────────────────────────────────────────

def get_wall(row: int, col: int,
             max_row: int, max_col: int) -> pygame.Surface:
    """
    Return the correct wall tile for this grid position.

    Corners get their own tile; border rows/cols get directional tiles.
    Any interior wall (shouldn't normally happen) falls back to horizontal.

    row, col      : grid position of this wall tile
    max_row       : ROOM_ROWS - 1  (last row index)
    max_col       : ROOM_COLS - 1  (last col index)
    """
    is_top    = (row == 0)
    is_bottom = (row == max_row)
    is_left   = (col == 0)
    is_right  = (col == max_col)

    # Corners first
    if is_top    and is_left:  return _load_tile("tile_wall_tl")
    if is_top    and is_right: return _load_tile("tile_wall_tr")
    if is_bottom and is_left:  return _load_tile("tile_wall_bl")
    if is_bottom and is_right: return _load_tile("tile_wall_br")

    # Edges — direction-specific vertical tiles (vl = left side, vr = right side)
    if is_top or is_bottom:    return _load_tile("tile_wall_h")
    if is_left:                return _load_tile("tile_wall_vl")
    if is_right:               return _load_tile("tile_wall_vr")

    # Interior wall tile (fallback — use horizontal)
    return _load_tile("tile_wall_h")


def get_pillar() -> pygame.Surface:
    return _load_tile("tile_pillar")


def get_obstacle(row: int, col: int) -> pygame.Surface:
    """Return the correct sub-tile of the 2x2 obstacle pattern."""
    mapping = {
        (0, 0): "tile_obs_tl",
        (0, 1): "tile_obs_tr",
        (1, 0): "tile_obs_bl",
        (1, 1): "tile_obs_br",
    }
    return _load_tile(mapping[(row % 2, col % 2)])


def get_tileset_tile(n: int, tx: int = 0, ty: int = 0) -> pygame.Surface:
    """Extract a 32x32 tile at grid position (tx, ty) from tileset_N.png."""
    key = (n, tx, ty)
    if key not in _tilesets:
        path = _p("tiles", f"tileset_{n}.png")
        if not os.path.isfile(path):
            surf = pygame.Surface((32, 32))
            surf.fill((40, 40, 50))
            _tilesets[key] = surf
        else:
            sheet = pygame.image.load(path).convert_alpha()
            cell  = 32
            surf  = pygame.Surface((cell, cell), pygame.SRCALPHA)
            surf.blit(sheet, (0, 0), (tx * cell, ty * cell, cell, cell))
            if surf.get_size() != (cell, cell):
                surf = pygame.transform.scale(surf, (cell, cell))
            _tilesets[key] = surf
    return _tilesets[key]


def get_tinted(tile: pygame.Surface, tint: tuple) -> pygame.Surface:
    """Return a tinted copy of a surface, cached by (surface id, tint)."""
    key = (id(tile), tint)
    if key not in _tinted:
        copy = tile.copy()
        overlay = pygame.Surface(copy.get_size(), pygame.SRCALPHA)
        overlay.fill((*tint, 55))
        copy.blit(overlay, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        _tinted[key] = copy
    return _tinted[key]


# ── Public player API ─────────────────────────────────────────────────────────

def get_player_frame(anim: str, frame_idx: int,
                     flip_h: bool = False) -> pygame.Surface:
    """Return a single 64x64 frame from a player animation strip."""
    key = (anim, frame_idx, flip_h)
    if key not in _player_frames:
        strip  = _load_strip(anim)
        sw, sh = strip.get_size()
        # Cell width = strip height (strips are square-celled, height = cell size)
        cell   = sh
        n      = max(1, sw // cell)
        idx    = min(frame_idx, n - 1)
        # Crop one frame from the strip
        frame_surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
        frame_surf.blit(strip, (0, 0), (idx * cell, 0, cell, cell))
        # Scale to PLAYER_CELL x PLAYER_CELL if needed
        if cell != PLAYER_CELL:
            frame_surf = pygame.transform.scale(frame_surf, (PLAYER_CELL, PLAYER_CELL))
        if flip_h:
            frame_surf = pygame.transform.flip(frame_surf, True, False)
        _player_frames[key] = frame_surf
    return _player_frames[key]


def player_frame_count(anim: str) -> int:
    """Return the number of frames in an animation strip."""
    strip = _load_strip(anim)
    sw, sh = strip.get_size()
    cell   = sh
    return max(1, sw // cell)


# ── Availability check ────────────────────────────────────────────────────────

def assets_available() -> bool:
    """True only if every required tile and player file exists on disk."""
    required = [
        _p("tiles", "tile_wall_h.png"),
        _p("tiles", "tile_wall_vl.png"),
        _p("tiles", "tile_wall_tl.png"),
        _p("tiles", "tile_wall_tr.png"),
        _p("tiles", "tile_wall_bl.png"),
        _p("tiles", "tile_wall_br.png"),
        _p("player", "player_idle.png"),
        _p("player", "player_run.png"),
    ]
    return all(os.path.isfile(p) for p in required)
