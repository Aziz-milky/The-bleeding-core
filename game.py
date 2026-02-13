# game.py
import pygame
import sys
from player import Player
from enemy import Enemy
from camera import Camera
from gui import GUI
from tilemap import TileMap

pygame.init()
FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.display.set_caption("Bleeding Core")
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
        self.player.update(dt, self.tilemap)
        self.camera.update(self.player)
        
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
        
        screen_width = self.screen.get_width()
        font = pygame.font.Font(None, 24)
        fps_text = font.render(f"FPS: {int(self.clock.get_fps())}", True, WHITE)
        self.screen.blit(fps_text, (screen_width - 100, 10))
        
        pygame.display.flip()

if __name__ == "__main__":
    game = Game()
    game.run()