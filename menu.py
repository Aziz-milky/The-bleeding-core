# menu.py - Menu system with animated stars
import pygame
import random
import math

class Star:
    def __init__(self, screen_width, screen_height):
        self.x = random.randint(0, screen_width)
        self.y = random.randint(0, screen_height)
        self.speed = random.uniform(20, 100)
        self.size = random.randint(1, 3)
        self.brightness = random.randint(150, 255)
        self.screen_width = screen_width
        self.screen_height = screen_height
    
    def update(self, dt):
        self.y += self.speed * dt
        
        if self.y > self.screen_height:
            self.y = 0
            self.x = random.randint(0, self.screen_width)
            self.speed = random.uniform(20, 100)
            self.size = random.randint(1, 3)
            self.brightness = random.randint(150, 255)
    
    def draw(self, screen):
        color = (self.brightness, self.brightness, self.brightness)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)


class Button:
    def __init__(self, x, y, width, height, text, font_size=48):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = pygame.font.Font(None, font_size)
        self.is_hovered = False
        self.hover_scale = 1.0
        self.target_scale = 1.0
    
    def update(self, mouse_pos, dt):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        self.target_scale = 1.1 if self.is_hovered else 1.0
        
        self.hover_scale += (self.target_scale - self.hover_scale) * 10 * dt
    
    def draw(self, screen):
        current_rect = self.rect.copy()
        
        if self.hover_scale > 1.0:
            scale_diff = (self.hover_scale - 1.0) * self.rect.width
            current_rect.inflate_ip(scale_diff, scale_diff * 0.5)
        
        color = (80, 80, 80) if not self.is_hovered else (120, 120, 120)
        border_color = (150, 150, 150) if not self.is_hovered else (200, 200, 200)
        
        pygame.draw.rect(screen, color, current_rect, border_radius=10)
        pygame.draw.rect(screen, border_color, current_rect, 3, border_radius=10)
        
        text_color = (200, 200, 200) if not self.is_hovered else (255, 255, 255)
        text_surface = self.font.render(self.text, True, text_color)
        text_rect = text_surface.get_rect(center=current_rect.center)
        screen.blit(text_surface, text_rect)
    
    def is_clicked(self, mouse_pos, mouse_pressed):
        return self.rect.collidepoint(mouse_pos) and mouse_pressed[0]


class Menu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        self.stars = [Star(screen_width, screen_height) for _ in range(150)]
        
        self.title_font = pygame.font.Font(None, 120)
        self.subtitle_font = pygame.font.Font(None, 36)
        
        button_width = 300
        button_height = 70
        button_x = screen_width // 2 - button_width // 2
        start_y = screen_height // 2 + 50
        
        self.play_button = Button(button_x, start_y, button_width, button_height, "PLAY")
        self.settings_button = Button(button_x, start_y + 100, button_width, button_height, "SETTINGS")
        self.quit_button = Button(button_x, start_y + 200, button_width, button_height, "QUIT")
        
        self.buttons = [self.play_button, self.settings_button, self.quit_button]
        
        self.title_pulse = 0
    
    def update(self, dt, mouse_pos):
        for star in self.stars:
            star.update(dt)
        
        for button in self.buttons:
            button.update(mouse_pos, dt)
        
        self.title_pulse += dt * 2
    
    def draw(self, screen):
        screen.fill((0, 0, 0))
        
        for star in self.stars:
            star.draw(screen)
        
        pulse = math.sin(self.title_pulse) * 10 + 10
        title_color = (200 + int(pulse), 200 + int(pulse), 200 + int(pulse))
        title_text = self.title_font.render("THE BLEEDING CORE", True, title_color)
        title_rect = title_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 150))
        screen.blit(title_text, title_rect)
        
        subtitle_text = self.subtitle_font.render("A Roguelike Adventure", True, (150, 150, 150))
        subtitle_rect = subtitle_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 - 80))
        screen.blit(subtitle_text, subtitle_rect)
        
        for button in self.buttons:
            button.draw(screen)
    
    def handle_click(self, mouse_pos, mouse_pressed):
        if self.play_button.is_clicked(mouse_pos, mouse_pressed):
            return "play"
        elif self.settings_button.is_clicked(mouse_pos, mouse_pressed):
            return "settings"
        elif self.quit_button.is_clicked(mouse_pos, mouse_pressed):
            return "quit"
        return None


class SettingsMenu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        self.stars = [Star(screen_width, screen_height) for _ in range(150)]
        
        self.title_font = pygame.font.Font(None, 80)
        self.label_font = pygame.font.Font(None, 40)
        
        button_width = 300
        button_height = 70
        button_x = screen_width // 2 - button_width // 2
        
        self.back_button = Button(button_x, screen_height - 150, button_width, button_height, "BACK")
        
        self.volume_label_pos = (screen_width // 2, screen_height // 2 - 50)
        self.controls_label_pos = (screen_width // 2, screen_height // 2 + 50)
    
    def update(self, dt, mouse_pos):
        for star in self.stars:
            star.update(dt)
        
        self.back_button.update(mouse_pos, dt)
    
    def draw(self, screen):
        screen.fill((0, 0, 0))
        
        for star in self.stars:
            star.draw(screen)
        
        title_text = self.title_font.render("SETTINGS", True, (200, 200, 200))
        title_rect = title_text.get_rect(center=(self.screen_width // 2, 150))
        screen.blit(title_text, title_rect)
        
        volume_text = self.label_font.render("Volume: 100%", True, (150, 150, 150))
        volume_rect = volume_text.get_rect(center=self.volume_label_pos)
        screen.blit(volume_text, volume_rect)
        
        controls_text = self.label_font.render("Controls: Mouse + WASD", True, (150, 150, 150))
        controls_rect = controls_text.get_rect(center=self.controls_label_pos)
        screen.blit(controls_text, controls_rect)
        
        self.back_button.draw(screen)
    
    def handle_click(self, mouse_pos, mouse_pressed):
        if self.back_button.is_clicked(mouse_pos, mouse_pressed):
            return "back"
        return None