# gui.py - In-game UI
import pygame

class HealthBar:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.border_color = (255, 255, 255)
        self.fill_color = (255, 0, 0)
        self.bg_color = (100, 0, 0)
        self.border_width = 2
    
    def draw(self, screen, x, y, health_percentage):
        bg_rect = pygame.Rect(x, y, self.width, self.height)
        pygame.draw.rect(screen, self.bg_color, bg_rect)
        
        fill_width = int(self.width * health_percentage)
        if fill_width > 0:
            fill_rect = pygame.Rect(x, y, fill_width, self.height)
            pygame.draw.rect(screen, self.fill_color, fill_rect)
        
        pygame.draw.rect(screen, self.border_color, bg_rect, self.border_width)


class GUI:
    def __init__(self):
        self.player_health_bar = HealthBar(200, 30)
        self.health_bar_x = 20
        self.health_bar_y = 50
        self.font = pygame.font.Font(None, 24)
    
    def draw(self, screen, player, enemies):
        health_text = f"Health: {player.health.current_health}/{player.health.max_health}"
        health_surface = self.font.render(health_text, True, (255, 255, 255))
        screen.blit(health_surface, (self.health_bar_x, self.health_bar_y - 25))
        
        self.player_health_bar.draw(screen, self.health_bar_x, self.health_bar_y, 
                                     player.health.get_health_percentage())