# camera.py
import pygame

class Camera:
    def __init__(self, map_width, map_height):
        self.map_width = map_width
        self.map_height = map_height
        self.offset = pygame.math.Vector2(0, 0)
        self.screen_width = pygame.display.get_surface().get_width()
        self.screen_height = pygame.display.get_surface().get_height()
    
    def update(self, target):
        self.screen_width = pygame.display.get_surface().get_width()
        self.screen_height = pygame.display.get_surface().get_height()
        
        self.offset.x = target.pos.x - self.screen_width / 2
        self.offset.y = target.pos.y - self.screen_height / 2
        
        self.offset.x = max(0, self.offset.x)
        self.offset.y = max(0, self.offset.y)
        
        self.offset.x = min(self.map_width - self.screen_width, self.offset.x)
        self.offset.y = min(self.map_height - self.screen_height, self.offset.y)
    
    def apply(self, pos):
        return pygame.math.Vector2(pos.x - self.offset.x, pos.y - self.offset.y)
    
    def apply_rect(self, rect):
        return pygame.Rect(rect.x - self.offset.x, rect.y - self.offset.y, 
                          rect.width, rect.height)