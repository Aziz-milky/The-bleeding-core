# gui.py - Updated without buttons
import pygame

class HealthBar:
    """
    Visual health bar that shows current/max health
    Can be drawn in world space (above enemies) or screen space (player HUD)
    """
    def __init__(self, width, height, border_color=(255, 255, 255), 
                 fill_color=(0, 255, 0), bg_color=(100, 0, 0)):
        self.width = width
        self.height = height
        self.border_color = border_color
        self.fill_color = fill_color
        self.bg_color = bg_color
        self.border_width = 2
    
    def draw(self, screen, x, y, health_percentage):
        """
        Draw health bar at position (x, y)
        health_percentage should be between 0.0 and 1.0
        """
        # Background (empty health)
        bg_rect = pygame.Rect(x, y, self.width, self.height)
        pygame.draw.rect(screen, self.bg_color, bg_rect)
        
        # Fill (current health)
        fill_width = int(self.width * health_percentage)
        if fill_width > 0:
            fill_rect = pygame.Rect(x, y, fill_width, self.height)
            pygame.draw.rect(screen, self.fill_color, fill_rect)
        
        # Border
        pygame.draw.rect(screen, self.border_color, bg_rect, self.border_width)


class GUI:
    """
    Main GUI manager for the game
    Handles player health display and controls info
    """
    def __init__(self):
        # Player health bar (in top-left corner)
        self.player_health_bar = HealthBar(200, 30)
        self.health_bar_x = 20
        self.health_bar_y = 50
        
        # Font for labels
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)
    
    def draw(self, screen, player, enemies):
        """Draw all GUI elements"""
        # Player health label
        health_text = f"Health: {player.health.current_health}/{player.health.max_health}"
        health_surface = self.font.render(health_text, True, (255, 255, 255))
        screen.blit(health_surface, (self.health_bar_x, self.health_bar_y - 25))
        
        # Player health bar
        self.player_health_bar.draw(screen, self.health_bar_x, self.health_bar_y, 
                                     player.health.get_health_percentage())
        
        # Draw controls info
        self.draw_controls_info(screen)
    
    def draw_controls_info(self, screen):
        """Draw keyboard controls information"""
        controls_y = 100
        line_spacing = 25
        
        controls = [
            "Controls:",
            "WASD / Arrows - Move",
            "H - Take 20 Damage",
            "J - Heal 15 HP",
            "K - Damage Nearest Enemy"
        ]
        
        for i, text in enumerate(controls):
            color = (255, 255, 100) if i == 0 else (200, 200, 200)
            surface = self.small_font.render(text, True, color)
            screen.blit(surface, (20, controls_y + i * line_spacing))