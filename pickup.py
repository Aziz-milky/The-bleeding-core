# pickup.py - Health and coin pickup system
import pygame
import random
import math
import sound

class Pickup:
    HEALTH = "health"
    COIN = "coin"
    
    def __init__(self, x, y, pickup_type):
        self.pos = pygame.math.Vector2(x, y)
        self.type = pickup_type
        self.size = 10
        self.alive = True
        self.bob_offset = 0
        self.bob_speed = 3
        
        if pickup_type == Pickup.HEALTH:
            self.color = (0, 255, 0)
            self.value = 25
            self.outline_color = (0, 150, 0)
        elif pickup_type == Pickup.COIN:
            self.color = (255, 215, 0)
            self.value = 1
            self.outline_color = (200, 170, 0)
    
    def update(self, dt, player):
        self.bob_offset += self.bob_speed * dt
        
        # Check if player is close enough to collect
        if self.alive and player.pos.distance_to(self.pos) < 30:
            self.collect(player)
    
    def collect(self, player):
        if self.type == Pickup.HEALTH:
            player.health.heal(self.value)
            sound.play("health_pickup")
        elif self.type == Pickup.COIN:
            if hasattr(player, 'coins'):
                player.coins += self.value
            else:
                player.coins = self.value
            sound.play("coin_pickup")
        self.alive = False
    
    def draw(self, screen, camera):
        if not self.alive:
            return
        
        cam_pos = camera.apply(self.pos)
        y_offset = math.sin(self.bob_offset) * 5
        
        draw_pos = (int(cam_pos.x), int(cam_pos.y + y_offset))
        
        # Draw pickup
        pygame.draw.circle(screen, self.color, draw_pos, self.size)
        pygame.draw.circle(screen, self.outline_color, draw_pos, self.size, 2)
        
        # Draw a small cross for health or $ for coin
        if self.type == Pickup.HEALTH:
            # Draw cross
            pygame.draw.line(screen, (255, 255, 255), 
                           (draw_pos[0] - 4, draw_pos[1]), 
                           (draw_pos[0] + 4, draw_pos[1]), 2)
            pygame.draw.line(screen, (255, 255, 255), 
                           (draw_pos[0], draw_pos[1] - 4), 
                           (draw_pos[0], draw_pos[1] + 4), 2)
        elif self.type == Pickup.COIN:
            # Draw $ symbol
            font = pygame.font.Font(None, 16)
            text = font.render("$", True, (255, 255, 255))
            text_rect = text.get_rect(center=draw_pos)
            screen.blit(text, text_rect)


class DamageNumber:
    def __init__(self, x, y, damage):
        self.pos = pygame.math.Vector2(x, y)
        self.damage = damage
        self.lifetime = 1.0
        self.timer = self.lifetime
        self.velocity = pygame.math.Vector2(
            random.uniform(-20, 20),
            random.uniform(-50, -30)
        )
    
    def update(self, dt):
        self.timer -= dt
        self.pos += self.velocity * dt
        self.velocity.y += 100 * dt
    
    def is_alive(self):
        return self.timer > 0
    
    def draw(self, screen, camera):
        if not self.is_alive():
            return
        
        alpha = int(255 * (self.timer / self.lifetime))
        font = pygame.font.Font(None, 32)
        
        text = font.render(str(int(self.damage)), True, (255, 100, 100))
        cam_pos = camera.apply(self.pos)
        text_rect = text.get_rect(center=(int(cam_pos.x), int(cam_pos.y)))
        
        screen.blit(text, text_rect)