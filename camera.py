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