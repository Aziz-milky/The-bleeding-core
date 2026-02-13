# player.py
import pygame
from health import Health

class Player:
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.size = 15
        self.speed = 200
        self.color = (50, 150, 255)
        self.health = Health(100)
    
    def update(self, dt, tilemap):
        if not self.health.is_alive():
            return
        
        keys = pygame.key.get_pressed()
        move = pygame.math.Vector2(0, 0)
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1
        
        if move.length() > 0:
            move = move.normalize()
        
        new_pos = self.pos + move * self.speed * dt
        
        if not tilemap.is_collision(new_pos.x, self.pos.y):
            self.pos.x = new_pos.x
        if not tilemap.is_collision(self.pos.x, new_pos.y):
            self.pos.y = new_pos.y
        
        self.pos.x = max(self.size, min(tilemap.width - self.size, self.pos.x))
        self.pos.y = max(self.size, min(tilemap.height - self.size, self.pos.y))
    
    def draw(self, screen, camera):
        if not self.health.is_alive():
            cam_pos = camera.apply(self.pos)
            pygame.draw.circle(screen, (100, 100, 100), (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        
        cam_pos = camera.apply(self.pos)
        pygame.draw.circle(screen, self.color, (int(cam_pos.x), int(cam_pos.y)), self.size)
    
    def get_rect(self):
        return pygame.Rect(self.pos.x - self.size, self.pos.y - self.size, 
                          self.size * 2, self.size * 2)