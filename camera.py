# camera.py - Camera system for following player
import pygame

class Camera:
    """
    Camera that follows the player and keeps them centered
    Aligns with map boundaries so you don't see outside the world
    """
    def __init__(self, map_width, map_height):
        self.map_width = map_width
        self.map_height = map_height
        self.offset = pygame.math.Vector2(0, 0)
        
        # Get screen dimensions
        self.screen_width = pygame.display.get_surface().get_width()
        self.screen_height = pygame.display.get_surface().get_height()
    
    def update(self, target):
        """
        Update camera to follow target (usually the player)
        The camera centers on the target but stops at map edges
        """
        # Center camera on target
        self.offset.x = target.pos.x - self.screen_width / 2
        self.offset.y = target.pos.y - self.screen_height / 2
        
        # Clamp camera to map boundaries
        # Don't let camera go past left/top edges (0, 0)
        self.offset.x = max(0, self.offset.x)
        self.offset.y = max(0, self.offset.y)
        
        # Don't let camera go past right/bottom edges
        self.offset.x = min(self.map_width - self.screen_width, self.offset.x)
        self.offset.y = min(self.map_height - self.screen_height, self.offset.y)
    
    def apply(self, pos):
        """
        Convert world position to screen position
        This subtracts the camera offset from an entity's position
        """
        return pygame.math.Vector2(pos.x - self.offset.x, pos.y - self.offset.y)
    
    def apply_rect(self, rect):
        """Apply camera offset to a rectangle (useful for drawing map bounds)"""
        return pygame.Rect(rect.x - self.offset.x, rect.y - self.offset.y, 
                          rect.width, rect.height)