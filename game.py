# game.py - Updated with keyboard controls
import pygame
import sys
from player import Player
from enemy import Enemy
from camera import Camera
from gui import GUI

# Initialize Pygame
pygame.init()

info = pygame.display.Info()
# Constants
SCREEN_WIDTH = info.current_w
SCREEN_HEIGHT = info.current_h
FPS = 60

# Map dimensions (larger than screen for camera scrolling)
MAP_WIDTH = SCREEN_WIDTH 
MAP_HEIGHT = SCREEN_HEIGHT

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)

class Game:
    def __init__(self):
        self.screen =  pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.display.set_caption("Roguelike Game")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Create camera
        self.camera = Camera(MAP_WIDTH, MAP_HEIGHT)
        
        # Create player in the center of the map
        self.player = Player(MAP_WIDTH // 2, MAP_HEIGHT // 2)
        
        # Create some enemies
        self.enemies = [
            Enemy(600, 300),
            Enemy(800, 600),
            Enemy(1200, 400),
        ]
        
        # Create GUI
        self.gui = GUI()
        
        # Feedback message system
        self.feedback_message = ""
        self.feedback_timer = 0
        self.feedback_duration = 2.0  # Show messages for 2 seconds
        
    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # Delta time in seconds
            
            self.handle_events()
            self.update(dt)
            self.draw()
            
        pygame.quit()
        sys.exit()
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                
                # Test controls - H, J, K
                if event.key == pygame.K_h:
                    self.player_take_damage()
                
                if event.key == pygame.K_j:
                    self.player_heal()
                
                if event.key == pygame.K_k:
                    self.damage_nearest_enemy()
    
    def player_take_damage(self):
        """Player takes damage - bound to H key"""
        died = self.player.health.take_damage(20)
        if died:
            self.show_feedback("Player died!")
        else:
            self.show_feedback(f"Player took 20 damage! ({self.player.health.current_health} HP left)")
    
    def player_heal(self):
        """Player heals - bound to J key"""
        healed = self.player.health.heal(15)
        if healed > 0:
            self.show_feedback(f"Player healed {healed} HP! ({self.player.health.current_health} HP)")
        else:
            self.show_feedback("Already at full health!")
    
    def damage_nearest_enemy(self):
        """Damage the nearest alive enemy - bound to K key"""
        # Find nearest alive enemy
        nearest_enemy = None
        min_distance = float('inf')
        
        for enemy in self.enemies:
            if enemy.health.is_alive():
                distance = self.player.pos.distance_to(enemy.pos)
                if distance < min_distance:
                    min_distance = distance
                    nearest_enemy = enemy
        
        if nearest_enemy:
            died = nearest_enemy.health.take_damage(30)
            if died:
                self.show_feedback(f"Enemy killed! (was {min_distance:.0f} units away)")
            else:
                self.show_feedback(f"Enemy took 30 damage! ({nearest_enemy.health.current_health} HP left)")
        else:
            self.show_feedback("No enemies to damage!")
    
    def show_feedback(self, message):
        """Display a feedback message"""
        self.feedback_message = message
        self.feedback_timer = self.feedback_duration
    
    def update(self, dt):
        # Update player
        self.player.update(dt, MAP_WIDTH, MAP_HEIGHT)
        
        # Update camera to follow player
        self.camera.update(self.player)
        
        # Update enemies
        for enemy in self.enemies:
            enemy.update(dt, self.player, MAP_WIDTH, MAP_HEIGHT)
        
        # Update feedback message timer
        if self.feedback_timer > 0:
            self.feedback_timer -= dt
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw map boundaries (this represents your game world)
        map_rect = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)
        cam_rect = self.camera.apply_rect(map_rect)
        pygame.draw.rect(self.screen, GRAY, cam_rect, 3)
        
        # Draw enemies
        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera)
        
        # Draw player
        self.player.draw(self.screen, self.camera)
        
        # Draw GUI (on top of everything)
        self.gui.draw(self.screen, self.player, self.enemies)
        
        # Draw feedback message
        if self.feedback_timer > 0:
            self.draw_feedback()
        
        # Draw debug info
        self.draw_debug_info()
        
        pygame.display.flip()
    
    def draw_feedback(self):
        """Draw feedback message in the center of screen"""
        font = pygame.font.Font(None, 36)
        text = font.render(self.feedback_message, True, (255, 255, 0))
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
        
        # Draw background
        bg_rect = text_rect.inflate(20, 10)
        pygame.draw.rect(self.screen, (0, 0, 0), bg_rect)
        pygame.draw.rect(self.screen, (255, 255, 0), bg_rect, 2)
        
        self.screen.blit(text, text_rect)
    
    def draw_debug_info(self):
        font = pygame.font.Font(None, 24)
        fps_text = font.render(f"FPS: {int(self.clock.get_fps())}", True, WHITE)
        self.screen.blit(fps_text, (SCREEN_WIDTH - 100, 10))

if __name__ == "__main__":
    game = Game()
    game.run()