# tilemap.py - Hybrid: loads TMX for door objects, renders via ProceduralTileRenderer
import pygame
import pytmx
from procgen import (ROOM_COLS, ROOM_ROWS, TILE_SIZE,
                     generate_room_grid, is_walkable,
                     get_walkable_positions, get_reachable_positions,
                     ProceduralTileRenderer)


class TileMap:
    """
    Compatibility shim used by Room and Game.
    - width / height:   pixel dimensions of a room (constant)
    - tile_width/height: tile size
    - player_spawn:     world-pixel centre spawn
    - tmx_data:         raw pytmx object (only used for door object iteration)
    - is_collision(px,py): based on the current procedural grid
    - render / render_offset: delegates to ProceduralTileRenderer
    """

    width        = ROOM_COLS * TILE_SIZE   # 1408
    height       = ROOM_ROWS * TILE_SIZE   # 768
    tile_width   = TILE_SIZE
    tile_height  = TILE_SIZE
    player_spawn = (width // 2, height // 2)
    enemy_spawns = []

    def __init__(self, tmx_filename: str):
        self.loaded   = False
        self.tmx_data = None
        self._grid    = None
        self._renderer = None

        try:
            self.tmx_data = pytmx.load_pygame(tmx_filename)
            self.loaded   = True
            print(f"TMX loaded for door data: {tmx_filename}")
        except Exception as e:
            print(f"TMX not loaded ({e}) — door data will be empty.")

    def set_grid(self, grid, room_type="normal", layout_name=""):
        self._grid     = grid
        self._renderer = ProceduralTileRenderer(grid, room_type, layout_name)

    def is_collision(self, px, py):
        if self._grid is None:
            return not (32 < px < self.width - 32 and 32 < py < self.height - 32)
        return not is_walkable(self._grid, px, py)

    def get_walkable_positions(self, margin=2):
        if self._grid is None:
            return [(self.width // 2, self.height // 2)]
        return get_walkable_positions(self._grid, margin)

    def render(self, surface, camera):
        if self._renderer:
            self._renderer.render(surface, camera.offset)
        else:
            surface.fill((30, 20, 30))

    def render_offset(self, surface, camera, offset_x, offset_y):
        if self._renderer:
            self._renderer.render_at_offset(surface, camera.offset, offset_x, offset_y)
