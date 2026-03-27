# enemy.py - Enemy AI
import pygame
import random
from health import Health

class Enemy:
    PATROL = "patrol"
    ATTACK = "attack"
    
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.size = 15
        self.speed = 120
        self.color = (200, 50, 50)
        self.health = Health(50)
        self.state = self.PATROL
        self.detection_range = 250
        self.target_pos = None
        self.patrol_timer = 0
        self.patrol_delay = 2.0
        
    def update(self, dt, player, tilemap):
        if not self.health.is_alive():
            return
        
        distance_to_player = self.pos.distance_to(player.pos)
        
        if distance_to_player < self.detection_range:
            self.state = self.ATTACK
        else:
            self.state = self.PATROL
        
        if self.state == self.PATROL:
            self.patrol_behavior(dt, tilemap)
        elif self.state == self.ATTACK:
            self.attack_behavior(dt, player, tilemap)
        
        self.pos.x = max(self.size, min(tilemap.width - self.size, self.pos.x))
        self.pos.y = max(self.size, min(tilemap.height - self.size, self.pos.y))
    
    def patrol_behavior(self, dt, tilemap):
        if self.target_pos is None or self.pos.distance_to(self.target_pos) < 10:
            self.patrol_timer += dt
            
            if self.patrol_timer >= self.patrol_delay:
                self.target_pos = pygame.math.Vector2(
                    random.randint(50, tilemap.width - 50),
                    random.randint(50, tilemap.height - 50)
                )
                self.patrol_timer = 0
        else:
            self.move_toward(self.target_pos, dt, tilemap)
    
    def attack_behavior(self, dt, player, tilemap):
        self.move_toward(player.pos, dt, tilemap)
    
    def move_toward(self, target_pos, dt, tilemap):
        direction = target_pos - self.pos
        if direction.length() > 0:
            direction = direction.normalize()
            new_pos = self.pos + direction * self.speed * dt
            
            if not tilemap.is_collision(new_pos.x, self.pos.y):
                self.pos.x = new_pos.x
            if not tilemap.is_collision(self.pos.x, new_pos.y):
                self.pos.y = new_pos.y
    
    def draw(self, screen, camera):
        cam_pos = camera.apply(self.pos)
        
        if not self.health.is_alive():
            pygame.draw.circle(screen, (80, 80, 80), (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        
        color = self.color if self.state == self.PATROL else (255, 100, 100)
        pygame.draw.circle(screen, color, (int(cam_pos.x), int(cam_pos.y)), self.size)
        self.draw_health_bar(screen, cam_pos)
    
    def draw_offset(self, screen, camera, offset_x, offset_y):
        """Draw enemy at offset position (for adjacent rooms)"""
        cam_pos = camera.apply(self.pos)
        cam_pos = (int(cam_pos.x) + offset_x, int(cam_pos.y) + offset_y)
        
        if not self.health.is_alive():
            pygame.draw.circle(screen, (80, 80, 80), cam_pos, self.size)
            return
        
        color = self.color if self.state == self.PATROL else (255, 100, 100)
        pygame.draw.circle(screen, color, cam_pos, self.size)
        self.draw_health_bar_offset(screen, cam_pos)
    
    def draw_health_bar(self, screen, cam_pos):
        bar_width = 40
        bar_height = 5
        bar_x = cam_pos.x - bar_width // 2
        bar_y = cam_pos.y - self.size - 10
        
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(screen, (100, 0, 0), bg_rect)
        
        fill_width = int(bar_width * self.health.get_health_percentage())
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
            pygame.draw.rect(screen, (255, 0, 0), fill_rect)
        
        pygame.draw.rect(screen, (255, 255, 255), bg_rect, 1)
    
    def draw_health_bar_offset(self, screen, cam_pos):
        """Draw health bar at offset position"""
        bar_width = 40
        bar_height = 5
        bar_x = cam_pos[0] - bar_width // 2
        bar_y = cam_pos[1] - self.size - 10
        
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(screen, (100, 0, 0), bg_rect)
        
        fill_width = int(bar_width * self.health.get_health_percentage())
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
            pygame.draw.rect(screen, (255, 0, 0), fill_rect)
        
        pygame.draw.rect(screen, (255, 255, 255), bg_rect, 1)