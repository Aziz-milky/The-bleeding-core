# camera.py - Static camera snaps to room centre
import pygame

class Camera:
    def __init__(self, map_width, map_height):
        self.map_width  = map_width
        self.map_height = map_height
        self.offset     = pygame.math.Vector2(0, 0)

        display_info      = pygame.display.Info()
        self.screen_width  = display_info.current_w
        self.screen_height = display_info.current_h
        self.center_on_room()

    def center_on_room(self):
        self.offset.x = (self.map_width  - self.screen_width)  / 2
        self.offset.y = (self.map_height - self.screen_height) / 2

    def update(self, target=None):
        pass

    def snap_to_room(self):
        self.center_on_room()

    def apply(self, pos):
        return pygame.math.Vector2(pos.x - self.offset.x,
                                   pos.y - self.offset.y)

    def apply_rect(self, rect):
        return pygame.Rect(rect.x - self.offset.x, rect.y - self.offset.y,
                           rect.width, rect.height)

    def draw_offset_room(self, room, screen, tilemap, offset_x, offset_y):
        """Draw an adjacent room at a world offset — uses its own renderer."""
        # Render that room's tile grid if it has one
        if room.grid is not None:
            from procgen import ProceduralTileRenderer
            # Rooms cache their renderer; build on first access
            if not hasattr(room, '_renderer') or room._renderer is None:
                room._renderer = ProceduralTileRenderer(room.grid, room.room_type)
            room._renderer.render_at_offset(screen, self.offset, offset_x, offset_y)
        else:
            tilemap.render_offset(screen, self, offset_x, offset_y)

        # Draw enemies
        for enemy in room.enemies:
            if hasattr(enemy, 'draw_offset'):
                enemy.draw_offset(screen, self, offset_x, offset_y)

        # Draw ladder
        if room.has_ladder:
            self._draw_offset_ladder(screen, room, offset_x, offset_y)

    def _draw_offset_ladder(self, screen, room, offset_x, offset_y):
        cam_rect   = self.apply_rect(room.ladder_rect)
        cam_rect.x += int(offset_x)
        cam_rect.y += int(offset_y)
        pygame.draw.rect(screen, (150, 100, 50), cam_rect)
        pygame.draw.rect(screen, (220, 170,  80), cam_rect, 3)
        font = pygame.font.Font(None, 22)
        text = font.render("▼ DESCEND", True, (255, 255, 200))
        screen.blit(text, text.get_rect(center=cam_rect.center))
