# game.py
import pygame
import sys
from player import Player
from enemy import Enemy
from camera import Camera
from gui import GUI
from tilemap import TileMap

pygame.init()

display_info = pygame.display.Info()
SCREEN_WIDTH = display_info.current_w
SCREEN_HEIGHT = display_info.current_h

FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
        pygame.display.set_caption("Roguelike Game")
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.tilemap = TileMap("map.tmx")
        
        self.camera = Camera(self.tilemap.width, self.tilemap.height)
        self.player = Player(self.tilemap.player_spawn[0], self.tilemap.player_spawn[1])
        
        self.enemies = []
        if len(self.tilemap.enemy_spawns) > 0:
            for spawn in self.tilemap.enemy_spawns:
                self.enemies.append(Enemy(spawn[0], spawn[1]))
        else:
            self.enemies = [
                Enemy(700, 300),
                Enemy(800, 400),
            ]
        
        self.gui = GUI()
        
    def get_mouse_world_pos(self):
        mouse_screen_pos = pygame.mouse.get_pos()
        world_x = mouse_screen_pos[0] + self.camera.offset.x
        world_y = mouse_screen_pos[1] + self.camera.offset.y
        return pygame.math.Vector2(world_x, world_y)
    
    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            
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
                if event.key == pygame.K_h:
                    self.player.health.take_damage(20)
                if event.key == pygame.K_j:
                    self.player.health.heal(15)
                if event.key == pygame.K_k:
                    self.damage_nearest_enemy()
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if self.player.melee_attack():
                        hit_enemies = self.player.get_melee_targets(self.enemies)
                        for enemy in hit_enemies:
                            enemy.health.take_damage(self.player.melee_weapon.damage)
                
                if event.button == 3:
                    self.player.ranged_attack()
    
    def damage_nearest_enemy(self):
        nearest_enemy = None
        min_distance = float('inf')
        
        for enemy in self.enemies:
            if enemy.health.is_alive():
                distance = self.player.pos.distance_to(enemy.pos)
                if distance < min_distance:
                    min_distance = distance
                    nearest_enemy = enemy
        
        if nearest_enemy:
            nearest_enemy.health.take_damage(30)
    
    def update(self, dt):
        mouse_world_pos = self.get_mouse_world_pos()
        self.player.update(dt, self.tilemap, mouse_world_pos)
        self.camera.update(self.player)
        
        self.player.check_bullet_collisions(self.enemies)
        
        for enemy in self.enemies:
            enemy.update(dt, self.player, self.tilemap)
            
            if not enemy.health.is_alive() and not hasattr(enemy, 'respawn_timer'):
                enemy.respawn_timer = 5.0
            
            if hasattr(enemy, 'respawn_timer'):
                enemy.respawn_timer -= dt
                if enemy.respawn_timer <= 0:
                    enemy.health.current_health = enemy.health.max_health
                    delattr(enemy, 'respawn_timer')
    
    def draw(self):
        self.screen.fill(BLACK)
        
        self.tilemap.render(self.screen, self.camera)
        
        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera)
        
        self.player.draw(self.screen, self.camera)
        self.gui.draw(self.screen, self.player, self.enemies)
        
        mouse_screen_pos = pygame.mouse.get_pos()
        pygame.draw.circle(self.screen, (255, 255, 255), mouse_screen_pos, 3, 1)
        pygame.draw.circle(self.screen, (255, 255, 255), mouse_screen_pos, 8, 1)
        
        font = pygame.font.Font(None, 24)
        fps_text = font.render(f"FPS: {int(self.clock.get_fps())}", True, WHITE)
        self.screen.blit(fps_text, (SCREEN_WIDTH - 100, 10))
        
        controls_text = [
            "WASD - Move",
            "Mouse - Aim",
            "Left Click - Melee",
            "Right Click - Shoot"
        ]
        for i, text in enumerate(controls_text):
            surface = font.render(text, True, WHITE)
            self.screen.blit(surface, (10, SCREEN_HEIGHT - 120 + i * 30))
        
        pygame.display.flip()

if __name__ == "__main__":
    game = Game()
    game.run()