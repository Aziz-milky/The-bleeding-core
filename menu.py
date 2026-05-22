# menu.py - Menu system with animated stars + Pause menu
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
        self.screen_width  = screen_width
        self.screen_height = screen_height

    def update(self, dt):
        self.y += self.speed * dt
        if self.y > self.screen_height:
            self.y          = 0
            self.x          = random.randint(0, self.screen_width)
            self.speed      = random.uniform(20, 100)
            self.size       = random.randint(1, 3)
            self.brightness = random.randint(150, 255)

    def draw(self, screen):
        color = (self.brightness, self.brightness, self.brightness)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)


class Button:
    def __init__(self, x, y, width, height, text, font_size=48):
        self.rect        = pygame.Rect(x, y, width, height)
        self.text        = text
        self.font        = pygame.font.Font(None, font_size)
        self.is_hovered  = False
        self.hover_scale = 1.0
        self.target_scale = 1.0

    def update(self, mouse_pos, dt):
        self.is_hovered   = self.rect.collidepoint(mouse_pos)
        self.target_scale = 1.1 if self.is_hovered else 1.0
        self.hover_scale += (self.target_scale - self.hover_scale) * 10 * dt

    def draw(self, screen):
        current_rect = self.rect.copy()
        if self.hover_scale > 1.0:
            scale_diff = (self.hover_scale - 1.0) * self.rect.width
            current_rect.inflate_ip(scale_diff, scale_diff * 0.5)
        color        = (80,  80,  80)  if not self.is_hovered else (120, 120, 120)
        border_color = (150, 150, 150) if not self.is_hovered else (200, 200, 200)
        pygame.draw.rect(screen, color, current_rect, border_radius=10)
        pygame.draw.rect(screen, border_color, current_rect, 3, border_radius=10)
        text_color   = (200, 200, 200) if not self.is_hovered else (255, 255, 255)
        text_surface = self.font.render(self.text, True, text_color)
        text_rect    = text_surface.get_rect(center=current_rect.center)
        screen.blit(text_surface, text_rect)

    def is_clicked(self, mouse_pos, mouse_pressed):
        return self.rect.collidepoint(mouse_pos) and mouse_pressed[0]


class Menu:
    def __init__(self, screen_width, screen_height):
        self.screen_width  = screen_width
        self.screen_height = screen_height
        self.stars         = [Star(screen_width, screen_height) for _ in range(150)]
        self.title_font    = pygame.font.Font(None, 120)
        self.subtitle_font = pygame.font.Font(None, 36)

        bw = 300
        bh = 70
        bx = screen_width // 2 - bw // 2
        sy = screen_height // 2 + 50

        self.play_button     = Button(bx, sy,       bw, bh, "PLAY")
        self.settings_button = Button(bx, sy + 100, bw, bh, "SETTINGS")
        self.lobby_button    = Button(bx, sy + 200, bw, bh, "LOBBY")
        self.quit_button     = Button(bx, sy + 300, bw, bh, "QUIT")
        self.buttons         = [self.play_button, self.settings_button,
                                 self.lobby_button, self.quit_button]
        self.title_pulse     = 0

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
        pulse       = math.sin(self.title_pulse) * 10 + 10
        title_color = (200 + int(pulse), 200 + int(pulse), 200 + int(pulse))
        title_text  = self.title_font.render("THE BLEEDING CORE", True, title_color)
        title_rect  = title_text.get_rect(
            center=(self.screen_width // 2, self.screen_height // 2 - 150))
        screen.blit(title_text, title_rect)
        sub_text = self.subtitle_font.render("A Roguelike Adventure", True, (150, 150, 150))
        sub_rect = sub_text.get_rect(
            center=(self.screen_width // 2, self.screen_height // 2 - 80))
        screen.blit(sub_text, sub_rect)
        for button in self.buttons:
            button.draw(screen)

    def handle_click(self, mouse_pos, mouse_pressed):
        if self.play_button.is_clicked(mouse_pos, mouse_pressed):
            return "play"
        elif self.settings_button.is_clicked(mouse_pos, mouse_pressed):
            return "settings"
        elif self.lobby_button.is_clicked(mouse_pos, mouse_pressed):
            return "lobby"
        elif self.quit_button.is_clicked(mouse_pos, mouse_pressed):
            return "quit"
        return None


class SettingsMenu:
    def __init__(self, screen_width, screen_height):
        self.screen_width  = screen_width
        self.screen_height = screen_height
        self.stars         = [Star(screen_width, screen_height) for _ in range(150)]
        self.title_font    = pygame.font.Font(None, 80)
        self.label_font    = pygame.font.Font(None, 40)

        bw = 300
        bh = 70
        bx = screen_width // 2 - bw // 2

        self.back_button         = Button(bx, screen_height - 150, bw, bh, "BACK")
        self.volume_label_pos    = (screen_width // 2, screen_height // 2 - 50)
        self.controls_label_pos  = (screen_width // 2, screen_height // 2 + 50)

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
        vol_text   = self.label_font.render("Volume: 100%", True, (150, 150, 150))
        vol_rect   = vol_text.get_rect(center=self.volume_label_pos)
        screen.blit(vol_text, vol_rect)
        ctrl_text  = self.label_font.render("Controls: Mouse + WASD", True, (150, 150, 150))
        ctrl_rect  = ctrl_text.get_rect(center=self.controls_label_pos)
        screen.blit(ctrl_text, ctrl_rect)
        self.back_button.draw(screen)

    def handle_click(self, mouse_pos, mouse_pressed):
        if self.back_button.is_clicked(mouse_pos, mouse_pressed):
            return "back"
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Pause Menu
# ─────────────────────────────────────────────────────────────────────────────

class PauseMenu:
    """
    Semi-transparent overlay shown when the player pauses mid-run.
    Returns one of: "resume", "restart", "menu", or None.
    """

    def __init__(self, screen_width, screen_height):
        self.sw = screen_width
        self.sh = screen_height

        self.title_font = pygame.font.Font(None, 96)
        self.hint_font  = pygame.font.Font(None, 26)

        bw = 300
        bh = 65
        bx = screen_width  // 2 - bw // 2
        cy = screen_height // 2

        self.resume_btn  = Button(bx, cy +  10, bw, bh, "RESUME",       font_size=42)
        self.restart_btn = Button(bx, cy +  90, bw, bh, "RESTART RUN",  font_size=42)
        self.menu_btn    = Button(bx, cy + 170, bw, bh, "EXIT TO MENU", font_size=38)
        self.buttons     = [self.resume_btn, self.restart_btn, self.menu_btn]

    def update(self, dt, mouse_pos):
        for btn in self.buttons:
            btn.update(mouse_pos, dt)

    def draw(self, screen):
        # Dark overlay on top of the frozen game
        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        screen.blit(overlay, (0, 0))

        # Glowing panel behind title
        panel_w, panel_h = 420, 300
        panel_x = self.sw // 2 - panel_w // 2
        panel_y = self.sh // 2 - 200
        panel   = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((20, 10, 30, 200))
        screen.blit(panel, (panel_x, panel_y))
        pygame.draw.rect(screen, (100, 60, 140),
                         pygame.Rect(panel_x, panel_y, panel_w, panel_h), 2,
                         border_radius=6)

        # "PAUSED" title
        title  = self.title_font.render("PAUSED", True, (220, 210, 240))
        screen.blit(title, title.get_rect(center=(self.sw // 2, self.sh // 2 - 120)))

        # Hint
        hint = self.hint_font.render("ESC  to resume", True, (120, 110, 140))
        screen.blit(hint, hint.get_rect(center=(self.sw // 2, self.sh // 2 - 65)))

        for btn in self.buttons:
            btn.draw(screen)

    def handle_click(self, mouse_pos, mouse_pressed):
        if self.resume_btn.is_clicked(mouse_pos, mouse_pressed):
            return "resume"
        if self.restart_btn.is_clicked(mouse_pos, mouse_pressed):
            return "restart"
        if self.menu_btn.is_clicked(mouse_pos, mouse_pressed):
            return "menu"
        return None
