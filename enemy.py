# enemy.py - Updated with health system
import pygame
import random
from health import Health

class Enemy:
    # Enemy states
    IDLE = "idle"
    PATROL = "patrol"
    ATTACK = "attack"
    
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.size = 25
        self.speed = 120  # pixels per second (slower than player)
        self.color = (200, 50, 50)
        
        # Add health system
        self.health = Health(50)  # 50 max health
        
        # AI state
        self.state = self.PATROL
        self.detection_range = 250  # How far enemy can "see" player
        self.target_pos = None
        self.patrol_timer = 0
        self.patrol_delay = 2.0  # Seconds before picking new target
        
    def update(self, dt, player, map_width, map_height):
        """Main AI update - checks state and acts accordingly"""
        # Don't update if dead
        if not self.health.is_alive():
            return
        
        # Calculate distance to player
        distance_to_player = self.pos.distance_to(player.pos)
        
        # State transitions: check if we should switch states
        if distance_to_player < self.detection_range:
            self.state = self.ATTACK
        else:
            self.state = self.PATROL
        
        # Execute behavior based on current state
        if self.state == self.PATROL:
            self.patrol_behavior(dt, map_width, map_height)
        elif self.state == self.ATTACK:
            self.attack_behavior(dt, player)
        
        # Keep enemy within map boundaries
        self.pos.x = max(self.size, min(map_width - self.size, self.pos.x))
        self.pos.y = max(self.size, min(map_height - self.size, self.pos.y))
    
    def patrol_behavior(self, dt, map_width, map_height):
        """
        Patrol mode: Pick random points and move toward them
        When we reach a point, wait a bit, then pick a new one
        """
        # If we don't have a target, or we've reached it, wait a bit
        if self.target_pos is None or self.pos.distance_to(self.target_pos) < 10:
            self.patrol_timer += dt
            
            # After waiting, pick a new random target
            if self.patrol_timer >= self.patrol_delay:
                self.target_pos = pygame.math.Vector2(
                    random.randint(50, map_width - 50),
                    random.randint(50, map_height - 50)
                )
                self.patrol_timer = 0
        else:
            # Move toward target
            self.move_toward(self.target_pos, dt)
    
    def attack_behavior(self, dt, player):
        """
        Attack mode: Simply move toward the player
        In the future, you can add attack logic here
        """
        self.move_toward(player.pos, dt)
    
    def move_toward(self, target_pos, dt):
        """
        Generic movement function: moves toward a target position
        This is used by both patrol and attack modes
        """
        # Calculate direction to target
        direction = target_pos - self.pos
        
        # Only move if we're not already at the target
        if direction.length() > 0:
            direction = direction.normalize()  # Make it length 1
            self.pos += direction * self.speed * dt
    
    def draw(self, screen, camera):
        """Draw the enemy with camera offset"""
        cam_pos = camera.apply(self.pos)
        
        # Draw dead enemies as gray
        if not self.health.is_alive():
            pygame.draw.circle(screen, (80, 80, 80), (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        
        # Change color based on state for debugging
        color = self.color if self.state == self.PATROL else (255, 100, 100)
        
        pygame.draw.circle(screen, color, (int(cam_pos.x), int(cam_pos.y)), self.size)
        
        # Draw health bar above enemy
        self.draw_health_bar(screen, cam_pos)
        
        # Draw detection range (for debugging - remove later)
        if self.state == self.PATROL:
            pygame.draw.circle(screen, (100, 100, 100), (int(cam_pos.x), int(cam_pos.y)), 
                             self.detection_range, 1)
    
    def draw_health_bar(self, screen, cam_pos):
        """Draw a small health bar above the enemy"""
        bar_width = 50
        bar_height = 6
        bar_x = cam_pos.x - bar_width // 2
        bar_y = cam_pos.y - self.size - 15  # Above the enemy
        
        # Background
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(screen, (100, 0, 0), bg_rect)
        
        # Health fill
        fill_width = int(bar_width * self.health.get_health_percentage())
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
            pygame.draw.rect(screen, (0, 255, 0), fill_rect)
        
        # Border
        pygame.draw.rect(screen, (255, 255, 255), bg_rect, 1)