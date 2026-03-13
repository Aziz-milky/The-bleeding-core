# room.py - Enhanced door detection with debugging
import pygame
import random
from enemy import Enemy

class Door:
    def __init__(self, name, x, y, width, height):
        self.name = name
        self.rect = pygame.Rect(x, y, width, height)
        self.center = pygame.math.Vector2(x + width/2, y + height/2)
        
        name_lower = name.lower()
        
        # More comprehensive door direction detection
        # Check for west/ouest first before east/est to avoid "west" matching "est"
        if "north" in name_lower or "nord" in name_lower or "top" in name_lower:
            self.direction = "north"
        elif "south" in name_lower or "sud" in name_lower or "bottom" in name_lower:
            self.direction = "south"
        elif "west" in name_lower or "ouest" in name_lower or "left" in name_lower:
            self.direction = "west"
        elif "east" in name_lower or "est" in name_lower or "right" in name_lower:
            self.direction = "east"
        else:
            self.direction = None
            print(f"⚠️ WARNING: Could not determine direction for door: {name}")
        
        if self.direction:
            print(f"✓ Loaded door: '{name}' → {self.direction} at ({x}, {y}) size ({width}x{height})")
    
    def check_collision(self, player_pos, player_size):
        player_rect = pygame.Rect(
            player_pos.x - player_size,
            player_pos.y - player_size,
            player_size * 2,
            player_size * 2
        )
        return self.rect.colliderect(player_rect)
    
    def get_opposite_direction(self):
        opposites = {
            "north": "south",
            "south": "north",
            "east": "west",
            "west": "east"
        }
        return opposites.get(self.direction)
    
    def get_spawn_offset(self):
        offsets = {
            "north": pygame.math.Vector2(0, 80),
            "south": pygame.math.Vector2(0, -80),
            "east": pygame.math.Vector2(-80, 0),
            "west": pygame.math.Vector2(80, 0)
        }
        return offsets.get(self.direction, pygame.math.Vector2(0, 0))


class Room:
    def __init__(self, tilemap):
        self.tilemap = tilemap
        self.doors = {}
        self.enemies = []
        self.has_ladder = False
        self.ladder_rect = None
        
        self.load_doors()
        self.create_ladder_placeholder()
        
        print(f"Room initialized with {len(self.doors)} doors: {list(self.doors.keys())}")
    
    def load_doors(self):
        if not hasattr(self.tilemap.tmx_data, 'objects'):
            print("⚠️ No objects found in tilemap")
            return
        
        door_count = 0
        for obj in self.tilemap.tmx_data.objects:
            if obj.type == "door" or "door" in obj.name.lower() or "porte" in obj.name.lower():
                door = Door(obj.name, obj.x, obj.y, obj.width, obj.height)
                if door.direction:
                    self.doors[door.direction] = door
                    door_count += 1
        
        print(f"Total doors loaded: {door_count}")
    
    def create_ladder_placeholder(self):
        center_x = self.tilemap.width // 2
        center_y = self.tilemap.height // 2
        self.ladder_rect = pygame.Rect(center_x - 20, center_y - 20, 40, 40)
    
    def get_center_position(self):
        return pygame.math.Vector2(self.tilemap.width / 2, self.tilemap.height / 2)
    
    def get_spawn_position(self, from_direction):
        opposite = Door("", 0, 0, 0, 0)
        opposite.direction = from_direction
        opposite_dir = opposite.get_opposite_direction()
        
        print(f"Looking for spawn: came from '{from_direction}' → need '{opposite_dir}' door")
        
        if opposite_dir in self.doors:
            door = self.doors[opposite_dir]
            offset = door.get_spawn_offset()
            spawn_pos = door.center + offset
            
            max_attempts = 10
            attempts = 0
            while self.tilemap.is_collision(spawn_pos.x, spawn_pos.y) and attempts < max_attempts:
                if opposite_dir == "north":
                    spawn_pos.y += 10
                elif opposite_dir == "south":
                    spawn_pos.y -= 10
                elif opposite_dir == "east":
                    spawn_pos.x -= 10
                elif opposite_dir == "west":
                    spawn_pos.x += 10
                attempts += 1
            
            print(f"Spawning at: ({spawn_pos.x}, {spawn_pos.y})")
            return spawn_pos
        
        print(f"⚠️ WARNING: Could not find '{opposite_dir}' door, spawning at center")
        return self.get_center_position()
    
    def spawn_enemies(self, num_enemies=3):
        self.enemies.clear()
        
        max_attempts = 100
        spawned = 0
        
        while spawned < num_enemies and max_attempts > 0:
            x = random.randint(100, self.tilemap.width - 100)
            y = random.randint(100, self.tilemap.height - 100)
            
            if not self.tilemap.is_collision(x, y):
                nearby_collision = False
                for check_offset in [(0, 0), (15, 0), (-15, 0), (0, 15), (0, -15)]:
                    if self.tilemap.is_collision(x + check_offset[0], y + check_offset[1]):
                        nearby_collision = True
                        break
                
                if not nearby_collision:
                    enemy = Enemy(x, y)
                    self.enemies.append(enemy)
                    spawned += 1
            
            max_attempts -= 1
    
    def check_door_collision(self, player_pos, player_size):
        for direction, door in self.doors.items():
            if door.check_collision(player_pos, player_size):
                print(f"Player entered {direction} door")
                return direction
        return None
    
    def update(self, dt, player):
        for enemy in self.enemies:
            enemy.update(dt, player, self.tilemap)
            
            if not enemy.health.is_alive() and not hasattr(enemy, 'respawn_timer'):
                enemy.respawn_timer = 5.0
            
            if hasattr(enemy, 'respawn_timer'):
                enemy.respawn_timer -= dt
                if enemy.respawn_timer <= 0:
                    enemy.health.current_health = enemy.health.max_health
                    delattr(enemy, 'respawn_timer')
    
    def draw(self, screen, camera):
        for enemy in self.enemies:
            enemy.draw(screen, camera)
        
        if self.has_ladder:
            self.draw_ladder(screen, camera)
    
    def draw_ladder(self, screen, camera):
        cam_rect = camera.apply_rect(self.ladder_rect)
        pygame.draw.rect(screen, (150, 100, 50), cam_rect)
        pygame.draw.rect(screen, (200, 150, 100), cam_rect, 3)
        
        font = pygame.font.Font(None, 24)
        text = font.render("LADDER", True, (255, 255, 255))
        text_rect = text.get_rect(center=cam_rect.center)
        screen.blit(text, text_rect)


class RoomTransition:
    def __init__(self):
        self.active = False
        self.progress = 0
        self.duration = 0.3
        self.fade_out = True
    
    def start(self):
        self.active = True
        self.progress = 0
        self.fade_out = True
    
    def update(self, dt):
        if not self.active:
            return False
        
        self.progress += dt / self.duration
        
        if self.progress >= 1.0:
            if self.fade_out:
                self.fade_out = False
                self.progress = 0
                return "switch"
            else:
                self.active = False
                return "complete"
        
        return "transitioning"
    
    def draw(self, screen):
        if not self.active:
            return
        
        alpha = int(255 * self.progress) if self.fade_out else int(255 * (1 - self.progress))
        
        overlay = pygame.Surface(screen.get_size())
        overlay.fill((0, 0, 0))
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))