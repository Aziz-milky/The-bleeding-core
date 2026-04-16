# player.py - Player character with weapons
import pygame
import math
from health import Health
from weapon import MeleeWeapon, RangedWeapon, Bullet, MeleeAttackEffect

class Player:
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.size = 15
        self.speed = 250
        self.color = (50, 150, 255)
        self.health = Health(100)
        self.coins = 0
        self.kills = 0
        self.run_time = 0

        self.melee_weapon = MeleeWeapon(damage=30, cooldown=0.4, range=70, arc_angle=100)
        self.ranged_weapon = RangedWeapon(damage=15, cooldown=0.25, bullet_speed=600)

        # ── Powerup-driven stats (defaults; overwritten by apply_powerups) ──
        self.damage_bonus = 0   # added to melee & bullet damage
        self.armor        = 0   # flat damage reduction per hit
        self.vampire_heal = 0   # HP healed per kill
        
        self.aim_direction = pygame.math.Vector2(1, 0)
        self.move_direction = pygame.math.Vector2(0, 0)

        self.bullets = []
        self.melee_effects = []
        self.weapon_offset = 20

        # Active abilities (AbilityInstance list, populated by apply_abilities)
        self.abilities: list = []
        # Invincibility window (set by dash/shield abilities)
        self.invincible_timer: float = 0.0
        # Shield flash visual timer
        self.shield_flash: float = 0.0
    
    def update(self, dt, tilemap, mouse_world_pos):
        self.run_time += dt

        if not self.health.is_alive():
            return
        
        to_mouse = mouse_world_pos - self.pos
        if to_mouse.length() > 0:
            self.aim_direction = to_mouse.normalize()
        
        keys = pygame.key.get_pressed()
        move = pygame.math.Vector2(0, 0)
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1
        
        if move.length() > 0:
            move = move.normalize()
            self.move_direction = move
        
        new_pos = self.pos + move * self.speed * dt
        
        if not tilemap.is_collision(new_pos.x, self.pos.y):
            self.pos.x = new_pos.x
        if not tilemap.is_collision(self.pos.x, new_pos.y):
            self.pos.y = new_pos.y
        
        self.pos.x = max(self.size, min(tilemap.width - self.size, self.pos.x))
        self.pos.y = max(self.size, min(tilemap.height - self.size, self.pos.y))
        
        self.melee_weapon.update(dt)
        self.ranged_weapon.update(dt)
        self.invincible_timer = max(0.0, self.invincible_timer - dt)
        for ab in self.abilities:
            ab.update(dt)
        
        for bullet in self.bullets[:]:
            bullet.update(dt, tilemap)
            if not bullet.alive:
                self.bullets.remove(bullet)
        
        for effect in self.melee_effects[:]:
            effect.update(dt)
            if not effect.is_alive():
                self.melee_effects.remove(effect)
    
    def melee_attack(self):
        if self.melee_weapon.attack():
            effect = MeleeAttackEffect(
                self.pos.copy(),
                self.aim_direction.copy(),
                self.melee_weapon.range,
                self.melee_weapon.arc_angle
            )
            self.melee_effects.append(effect)
            return True
        return False
    
    def ranged_attack(self):
        if self.ranged_weapon.attack():
            spawn_offset = self.aim_direction * self.weapon_offset
            bullet = Bullet(
                self.pos.x + spawn_offset.x,
                self.pos.y + spawn_offset.y,
                self.aim_direction.copy(),
                self.ranged_weapon.bullet_speed,
                self.ranged_weapon.damage,
                self
            )
            self.bullets.append(bullet)
            return True
        return False
    
    def get_melee_targets(self, enemies):
        hit_enemies = []
        for enemy in enemies:
            if enemy.health.is_alive():
                if self.melee_weapon.check_hit(self.pos, self.aim_direction, enemy.pos):
                    hit_enemies.append(enemy)
        return hit_enemies
    
    def check_bullet_collisions(self, enemies, room):
        for bullet in self.bullets[:]:
            if not bullet.alive:
                continue
            
            for enemy in enemies:
                if enemy.health.is_alive():
                    if bullet.check_hit(enemy.pos, enemy.size):
                        damage = bullet.damage
                        enemy.health.take_damage(damage)
                        room.spawn_damage_number(enemy.pos.x, enemy.pos.y, damage)
                        bullet.alive = False
                        break
    
    def draw(self, screen, camera):
        if not self.health.is_alive():
            cam_pos = camera.apply(self.pos)
            pygame.draw.circle(screen, (100, 100, 100), (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        
        cam_pos = camera.apply(self.pos)
        
        weapon_pos = cam_pos + self.aim_direction * self.weapon_offset
        weapon_angle = math.atan2(self.aim_direction.y, self.aim_direction.x)
        
        self.draw_weapon_placeholder(screen, weapon_pos, weapon_angle)
        
        # Invincibility ring
        if self.invincible_timer > 0:
            pygame.draw.circle(screen, (80, 200, 255),
                               (int(cam_pos.x), int(cam_pos.y)), self.size + 5, 2)
        pygame.draw.circle(screen, self.color, (int(cam_pos.x), int(cam_pos.y)), self.size)
        pygame.draw.circle(screen, (255, 255, 255), (int(cam_pos.x), int(cam_pos.y)), self.size, 2)
        
        for bullet in self.bullets:
            bullet.draw(screen, camera)
        
        for effect in self.melee_effects:
            effect.draw(screen, camera)
    
    def draw_weapon_placeholder(self, screen, weapon_pos, angle):
        weapon_length = 25
        weapon_width = 8
        
        perpendicular = pygame.math.Vector2(-math.sin(angle), math.cos(angle))
        forward = pygame.math.Vector2(math.cos(angle), math.sin(angle))
        
        base = weapon_pos - forward * (weapon_length * 0.2)
        tip = weapon_pos + forward * (weapon_length * 0.8)
        
        p1 = base + perpendicular * (weapon_width / 2)
        p2 = base - perpendicular * (weapon_width / 2)
        p3 = tip - perpendicular * (weapon_width / 4)
        p4 = tip + perpendicular * (weapon_width / 4)
        
        points = [(int(p1.x), int(p1.y)), (int(p2.x), int(p2.y)),
                  (int(p3.x), int(p3.y)), (int(p4.x), int(p4.y))]
        
        pygame.draw.polygon(screen, (150, 150, 150), points)
        pygame.draw.polygon(screen, (200, 200, 200), points, 2)
        
        handle_center = base - forward * 5
        pygame.draw.circle(screen, (100, 70, 40), (int(handle_center.x), int(handle_center.y)), 4)
    
    def get_rect(self):
        return pygame.Rect(self.pos.x - self.size, self.pos.y - self.size, 
                          self.size * 2, self.size * 2)
    
    def add_kill(self):
        self.kills += 1
        if self.vampire_heal > 0:
            self.health.heal(self.vampire_heal)

    def take_hit(self, raw_damage: int):
        """Called by enemies — applies armor reduction + invincibility check."""
        if self.invincible_timer > 0:
            return 0
        actual = max(1, raw_damage - self.armor)
        return self.health.take_damage(actual)

    def get_run_time_string(self):
        minutes = int(self.run_time // 60)
        seconds = int(self.run_time % 60)
        return f"{minutes:02d}:{seconds:02d}"