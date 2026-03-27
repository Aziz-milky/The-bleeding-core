# game.py - Updated with floor system
import pygame
import sys
from player import Player
from camera import Camera
from gui import GUI
from tilemap import TileMap
from floor import FloorManager
from room import RoomTransition
from menu import Menu, SettingsMenu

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
        pygame.display.set_caption("The Bleeding Core")
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.state = "menu"
        
        self.menu = Menu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.settings_menu = SettingsMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
        
        self.tilemap = None
        self.floor_manager = None
        self.camera = None
        self.player = None
        self.gui = None
        self.transition = None
        self.pending_transition = None
        self.pending_ladder = False
        
    def init_game(self):
        self.tilemap = TileMap("map.tmx")
        self.floor_manager = FloorManager(self.tilemap)
        self.camera = Camera(self.tilemap.width, self.tilemap.height)
        self.player = Player(self.tilemap.player_spawn[0], self.tilemap.player_spawn[1])
        self.gui = GUI()
        self.transition = RoomTransition()
        self.state = "playing"
        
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
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "playing":
                        self.state = "menu"
                    elif self.state == "settings":
                        self.state = "menu"
                    else:
                        self.running = False
                
                if self.state == "playing":
                    if event.key == pygame.K_h:
                        self.player.health.take_damage(20)
                    if event.key == pygame.K_j:
                        self.player.health.heal(15)
                    if event.key == pygame.K_e:
                        if self.floor_manager.check_ladder_access(self.player):
                            self.pending_ladder = True
                            self.transition.start()
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == "menu":
                    action = self.menu.handle_click(mouse_pos, pygame.mouse.get_pressed())
                    if action == "play":
                        self.init_game()
                    elif action == "settings":
                        self.state = "settings"
                    elif action == "quit":
                        self.running = False
                
                elif self.state == "settings":
                    action = self.settings_menu.handle_click(mouse_pos, pygame.mouse.get_pressed())
                    if action == "back":
                        self.state = "menu"
                
                elif self.state == "playing":
                    if not self.transition.active:
                        if event.button == 1:
                            if self.player.melee_attack():
                                enemies = self.floor_manager.get_all_enemies()
                                hit_enemies = self.player.get_melee_targets(enemies)
                                for enemy in hit_enemies:
                                    enemy.health.take_damage(self.player.melee_weapon.damage)
                        
                        if event.button == 3:
                            self.player.ranged_attack()
    
    def check_door_transitions(self):
        if self.transition.active:
            return
        
        current_room = self.floor_manager.get_current_room()
        door_direction = current_room.check_door_collision(self.player.pos, self.player.size)
        
        if door_direction:
            self.pending_transition = door_direction
            self.transition.start()
    
    def update(self, dt):
        if self.state == "menu":
            mouse_pos = pygame.mouse.get_pos()
            self.menu.update(dt, mouse_pos)
        
        elif self.state == "settings":
            mouse_pos = pygame.mouse.get_pos()
            self.settings_menu.update(dt, mouse_pos)
        
        elif self.state == "playing":
            transition_state = self.transition.update(dt)
            
            if transition_state == "switch":
                if self.pending_ladder:
                    self.floor_manager.descend_floor(self.player)
                    self.pending_ladder = False
                    self.camera.snap_to_room()
                elif self.pending_transition:
                    self.floor_manager.transition_room(self.pending_transition, self.player)
                    self.pending_transition = None
                    self.camera.snap_to_room()
            
            if not self.transition.active:
                mouse_world_pos = self.get_mouse_world_pos()
                self.player.update(dt, self.tilemap, mouse_world_pos)
                enemies = self.floor_manager.get_all_enemies()
                self.player.check_bullet_collisions(enemies)
                
                self.check_door_transitions()
            
            self.floor_manager.update(dt, self.player)
    
    def draw(self):
        self.screen.fill(BLACK)
        
        if self.state == "menu":
            self.menu.draw(self.screen)
        
        elif self.state == "settings":
            self.settings_menu.draw(self.screen)
        
        elif self.state == "playing":
            self.tilemap.render(self.screen, self.camera)
            self.floor_manager.draw(self.screen, self.camera)
            self.player.draw(self.screen, self.camera)
            
            enemies = self.floor_manager.get_all_enemies()
            self.gui.draw(self.screen, self.player, enemies)
            
            self.transition.draw(self.screen)
            
            if not self.transition.active:
                mouse_screen_pos = pygame.mouse.get_pos()
                pygame.draw.circle(self.screen, (255, 255, 255), mouse_screen_pos, 3, 1)
                pygame.draw.circle(self.screen, (255, 255, 255), mouse_screen_pos, 8, 1)
            
            font = pygame.font.Font(None, 24)
            fps_text = font.render(f"FPS: {int(self.clock.get_fps())}", True, WHITE)
            self.screen.blit(fps_text, (SCREEN_WIDTH - 100, 10))
            
            floor_text = font.render(f"Floor: {self.floor_manager.current_floor_number}", True, WHITE)
            self.screen.blit(floor_text, (SCREEN_WIDTH - 150, 40))
            
            room_text = font.render(f"Room: {self.floor_manager.current_floor.player_room_pos}", True, WHITE)
            self.screen.blit(room_text, (SCREEN_WIDTH - 150, 70))
            
            enemy_text = font.render(f"Enemies: {len([e for e in enemies if e.health.is_alive()])}", True, WHITE)
            self.screen.blit(enemy_text, (SCREEN_WIDTH - 150, 100))
            
            if self.floor_manager.check_ladder_access(self.player):
                prompt = font.render("Press E to descend", True, (255, 255, 0))
                prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100))
                self.screen.blit(prompt, prompt_rect)  # Fixed: changed 'screen' to 'self.screen'
            
            esc_text = font.render("ESC - Menu", True, (150, 150, 150))
            self.screen.blit(esc_text, (10, 10))
        
        pygame.display.flip()
if __name__ == "__main__":
    game = Game()
    game.run()