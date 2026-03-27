# weapon.py - Weapon systems
import pygame
import math

class Weapon:
    MELEE = "melee"
    RANGED = "ranged"
    
    def __init__(self, weapon_type, damage, cooldown):
        self.type = weapon_type
        self.damage = damage
        self.cooldown = cooldown
        self.cooldown_timer = 0
    
    def update(self, dt):
        if self.cooldown_timer > 0:
            self.cooldown_timer -= dt
    
    def can_attack(self):
        return self.cooldown_timer <= 0
    
    def attack(self):
        if self.can_attack():
            self.cooldown_timer = self.cooldown
            return True
        return False


class MeleeWeapon(Weapon):
    def __init__(self, damage=30, cooldown=0.5, range=60, arc_angle=90):
        super().__init__(Weapon.MELEE, damage, cooldown)
        self.range = range
        self.arc_angle = arc_angle
        self.sprite = None
    
    def get_attack_area(self, pos, direction):
        angle = math.atan2(direction.y, direction.x)
        return {
            'pos': pos,
            'direction': direction,
            'angle': angle,
            'range': self.range,
            'arc': self.arc_angle
        }
    
    def check_hit(self, attacker_pos, direction, enemy_pos):
        to_enemy = enemy_pos - attacker_pos
        distance = to_enemy.length()
        
        if distance > self.range or distance == 0:
            return False
        
        angle_to_enemy = math.atan2(to_enemy.y, to_enemy.x)
        direction_angle = math.atan2(direction.y, direction.x)
        
        angle_diff = abs(angle_to_enemy - direction_angle)
        if angle_diff > math.pi:
            angle_diff = 2 * math.pi - angle_diff
        
        return angle_diff <= math.radians(self.arc_angle / 2)


class RangedWeapon(Weapon):
    def __init__(self, damage=15, cooldown=0.3, bullet_speed=500):
        super().__init__(Weapon.RANGED, damage, cooldown)
        self.bullet_speed = bullet_speed
        self.sprite = None


class Bullet:
    def __init__(self, x, y, direction, speed, damage, owner):
        self.pos = pygame.math.Vector2(x, y)
        self.direction = direction.normalize()
        self.speed = speed
        self.damage = damage
        self.owner = owner
        self.alive = True
        self.size = 4
    
    def update(self, dt, tilemap):
        self.pos += self.direction * self.speed * dt
        
        if tilemap.is_collision(self.pos.x, self.pos.y):
            self.alive = False
        
        if (self.pos.x < 0 or self.pos.x > tilemap.width or 
            self.pos.y < 0 or self.pos.y > tilemap.height):
            self.alive = False
    
    def check_hit(self, target_pos, target_size):
        distance = self.pos.distance_to(target_pos)
        return distance < target_size + self.size
    
    def draw(self, screen, camera):
        if self.alive:
            cam_pos = camera.apply(self.pos)
            pygame.draw.circle(screen, (255, 255, 100), 
                             (int(cam_pos.x), int(cam_pos.y)), self.size)


class MeleeAttackEffect:
    def __init__(self, pos, direction, range, arc_angle):
        self.pos = pos.copy()
        self.direction = direction.copy()
        self.range = range
        self.arc_angle = arc_angle
        self.lifetime = 0.15
        self.timer = self.lifetime
        self.angle = math.atan2(direction.y, direction.x)
        self.max_range = range
    
    def update(self, dt):
        self.timer -= dt
    
    def is_alive(self):
        return self.timer > 0
    
    def draw(self, screen, camera):
        if not self.is_alive():
            return
        
        progress = 1 - (self.timer / self.lifetime)
        alpha = int(255 * (self.timer / self.lifetime))
        current_range = self.max_range * (0.5 + 0.5 * progress)
        
        cam_pos = camera.apply(self.pos)
        
        start_angle = self.angle - math.radians(self.arc_angle / 2)
        end_angle = self.angle + math.radians(self.arc_angle / 2)
        
        num_points = 30
        for i in range(num_points):
            t = i / num_points
            angle = start_angle + (end_angle - start_angle) * t
            
            inner_radius = current_range * 0.3
            outer_radius = current_range
            
            x1 = cam_pos.x + math.cos(angle) * inner_radius
            y1 = cam_pos.y + math.sin(angle) * inner_radius
            x2 = cam_pos.x + math.cos(angle) * outer_radius
            y2 = cam_pos.y + math.sin(angle) * outer_radius
            
            thickness = max(1, int(3 * (self.timer / self.lifetime)))
            pygame.draw.line(screen, (255, 255, 255), 
                           (int(x1), int(y1)), (int(x2), int(y2)), thickness)