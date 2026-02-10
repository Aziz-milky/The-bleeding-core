# player.py - Updated with health system
import pygame
from health import Health

class Player:
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.size = 30
        self.speed = 200  # pixels per second
        self.color = (50, 150, 255)
        
        # Add health system
        self.health = Health(100)  # 100 max health
    
    def update(self, dt, map_width, map_height):
        """Handle player movement with WASD or arrow keys"""
        # Only allow movement if alive
        if not self.health.is_alive():
            return
        
        keys = pygame.key.get_pressed()
        
        # Create movement vector
        move = pygame.math.Vector2(0, 0)
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1
        
        # Normalize diagonal movement so it's not faster
        if move.length() > 0:
            move = move.normalize()
        
        # Apply movement
        self.pos += move * self.speed * dt
        
        # Keep player within map boundaries
        self.pos.x = max(self.size, min(map_width - self.size, self.pos.x))
        self.pos.y = max(self.size, min(map_height - self.size, self.pos.y))
    
    def draw(self, screen, camera):
        """Draw the player with camera offset"""
        if not self.health.is_alive():
            # Draw dead player as gray
            cam_pos = camera.apply(self.pos)
            pygame.draw.circle(screen, (100, 100, 100), (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        
        cam_pos = camera.apply(self.pos)
        pygame.draw.circle(screen, self.color, (int(cam_pos.x), int(cam_pos.y)), self.size)
    
    def get_rect(self):
        """Get collision rectangle for the player"""
        return pygame.Rect(self.pos.x - self.size, self.pos.y - self.size, 
                          self.size * 2, self.size * 2)