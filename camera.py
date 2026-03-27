# camera.py - Static camera that snaps to room center
import pygame

class Camera:
    def __init__(self, map_width, map_height):
        self.map_width = map_width
        self.map_height = map_height
        self.offset = pygame.math.Vector2(0, 0)
        
        display_info = pygame.display.Info()
        self.screen_width = display_info.current_w
        self.screen_height = display_info.current_h
        
        self.center_on_room()
    
    def center_on_room(self):
        self.offset.x = (self.map_width - self.screen_width) / 2
        self.offset.y = (self.map_height - self.screen_height) / 2
    
    def update(self, target=None):
        pass
    
    def snap_to_room(self):
        self.center_on_room()
    
    def apply(self, pos):
        return pygame.math.Vector2(pos.x - self.offset.x, pos.y - self.offset.y)
    
    def apply_rect(self, rect):
        return pygame.Rect(rect.x - self.offset.x, rect.y - self.offset.y, 
                          rect.width, rect.height)
    
    def apply_with_offset(self, pos, world_offset):
        """Apply camera transform with an additional world offset (for adjacent rooms)"""
        offsetted_pos = pygame.math.Vector2(pos.x + world_offset[0], pos.y + world_offset[1])
        return self.apply(offsetted_pos)
    
    def draw_offset_room(self, room, screen, tilemap, offset_x, offset_y):
        """Draw a room at an offset position (for adjacent rooms)"""
        # Draw tilemap tiles for this room
        tilemap.render_offset(screen, self, offset_x, offset_y)
        
        # Draw enemies
        for enemy in room.enemies:
            enemy.draw_offset(screen, self, offset_x, offset_y)
        
        # Draw ladder if present
        if room.has_ladder:
            self.draw_offset_ladder(screen, room, offset_x, offset_y)
    
    def draw_offset_ladder(self, screen, room, offset_x, offset_y):
        """Draw ladder at offset position"""
        cam_rect = self.apply_rect(room.ladder_rect)
        cam_rect.x += offset_x
        cam_rect.y += offset_y
        
        pygame.draw.rect(screen, (150, 100, 50), cam_rect)
        pygame.draw.rect(screen, (200, 150, 100), cam_rect, 3)
        
        font = pygame.font.Font(None, 24)
        text = font.render("LADDER", True, (255, 255, 255))
        text_rect = text.get_rect(center=cam_rect.center)
        screen.blit(text, text_rect)