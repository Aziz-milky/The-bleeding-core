# player.py - Player character with weapons + Tech Dungeon sprite animations
import pygame
import math
from health import Health
from weapon import MeleeWeapon, RangedWeapon, Bullet, MeleeAttackEffect
import sound


class Player:
    # Each source frame is 64x64. We render at 16px so collision radius = 8,
    # which makes the hitbox match the displayed sprite exactly.
    SPRITE_SIZE = 32

    def __init__(self, x, y):
        self.pos   = pygame.math.Vector2(x, y)
        self.size  = self.SPRITE_SIZE // 2  # 8 px radius — matches sprite
        self.speed = 250
        self.color = (50, 150, 255)
        self.health = Health(100)
        self.coins = 0
        self.kills = 0
        self.run_time = 0

        self.melee_weapon  = MeleeWeapon(damage=30, cooldown=0.4, range=70, arc_angle=100)
        self.ranged_weapon = RangedWeapon(damage=15, cooldown=0.25, bullet_speed=600)

        # Powerup-driven stats (overwritten by apply_powerups)
        self.damage_bonus = 0
        self.armor        = 0
        self.vampire_heal = 0

        self.aim_direction  = pygame.math.Vector2(1, 0)
        self.move_direction = pygame.math.Vector2(0, 0)

        self.bullets       = []
        self.melee_effects = []
        self.weapon_offset = 20

        self.abilities: list         = []
        self.invincible_timer: float = 0.0
        self.shield_flash: float     = 0.0

        # Sprite / animation state
        try:
            import textures as _tx
            self._tx = _tx if _tx.assets_available() else None
        except ImportError:
            self._tx = None

        self._anim       = "idle"
        self._frame      = 0
        self._frame_t    = 0.0
        self._flip       = False
        self._shoot_hold = 0.0

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, dt, tilemap, mouse_world_pos):
        self.run_time += dt

        if not self.health.is_alive():
            self._tick_anim(dt, "death")
            return

        to_mouse = mouse_world_pos - self.pos
        if to_mouse.length() > 0:
            self.aim_direction = to_mouse.normalize()

        keys = pygame.key.get_pressed()
        move = pygame.math.Vector2(0, 0)

        if keys[pygame.K_w] or keys[pygame.K_UP]:    move.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  move.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: move.x += 1

        if move.length() > 0:
            move = move.normalize()
            self.move_direction = move

        new_pos = self.pos + move * self.speed * dt

        if not tilemap.is_collision(new_pos.x, self.pos.y):
            self.pos.x = new_pos.x
        if not tilemap.is_collision(self.pos.x, new_pos.y):
            self.pos.y = new_pos.y

        self.pos.x = max(self.size, min(tilemap.width  - self.size, self.pos.x))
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

        # Choose animation
        if self._shoot_hold > 0:
            self._shoot_hold -= dt
            target_anim = "shoot"
        elif move.length() > 0:
            target_anim = "run"
        else:
            target_anim = "idle"

        # Flip based on aim
        if self.aim_direction.x < -0.05:
            self._flip = True
        elif self.aim_direction.x > 0.05:
            self._flip = False

        self._tick_anim(dt, target_anim)

    def _tick_anim(self, dt, anim):
        if self._tx is None:
            return
        import textures as tx

        if anim != self._anim:
            self._anim    = anim
            self._frame   = 0
            self._frame_t = 0.0

        self._frame_t -= dt
        if self._frame_t <= 0:
            speed         = tx.ANIM_SPEED.get(self._anim, 0.12)
            self._frame_t = speed
            n             = tx.player_frame_count(self._anim)
            if self._anim == "death":
                self._frame = min(self._frame + 1, n - 1)
            else:
                self._frame = (self._frame + 1) % n

    # ── Attacks ───────────────────────────────────────────────────────────────

    def melee_attack(self):
        if self.melee_weapon.attack():
            self.melee_effects.append(MeleeAttackEffect(
                self.pos.copy(), self.aim_direction.copy(),
                self.melee_weapon.range, self.melee_weapon.arc_angle))
            sound.play("melee_swing")
            return True
        return False

    def ranged_attack(self):
        if self.ranged_weapon.attack():
            offset = self.aim_direction * self.weapon_offset
            self.bullets.append(Bullet(
                self.pos.x + offset.x,
                self.pos.y + offset.y,
                self.aim_direction.copy(),
                self.ranged_weapon.bullet_speed,
                self.ranged_weapon.damage,
                self))
            self._shoot_hold = 0.18
            sound.play("shoot")
            return True
        return False

    # ── Collision ─────────────────────────────────────────────────────────────

    def get_melee_targets(self, enemies):
        return [e for e in enemies
                if e.health.is_alive()
                and self.melee_weapon.check_hit(self.pos, self.aim_direction, e.pos)]

    def check_bullet_collisions(self, enemies, room):
        for bullet in self.bullets[:]:
            if not bullet.alive:
                continue
            for enemy in enemies:
                if enemy.health.is_alive() and bullet.check_hit(enemy.pos, enemy.size):
                    dmg = bullet.damage
                    enemy.health.take_damage(dmg)
                    room.spawn_damage_number(enemy.pos.x, enemy.pos.y, dmg)
                    bullet.alive = False
                    sound.play("enemy_hit")
                    break

    # ── Draw ─────────────────────────────────────────────────────────────────

    def draw(self, screen, camera):
        cam_pos = camera.apply(self.pos)
        if self._tx:
            self._draw_sprite(screen, cam_pos)
        else:
            self._draw_fallback(screen, cam_pos)
        for bullet in self.bullets:
            bullet.draw(screen, camera)
        for effect in self.melee_effects:
            effect.draw(screen, camera)

    def _draw_sprite(self, screen, cam_pos):
        import textures as tx

        if self.invincible_timer > 0:
            pygame.draw.circle(screen, (80, 200, 255),
                               (int(cam_pos.x), int(cam_pos.y)),
                               self.SPRITE_SIZE // 2 + 3, 2)

        if self.health.is_alive():
            self._draw_aim_indicator(screen, cam_pos)

        frame_surf = tx.get_player_frame(self._anim, self._frame, flip_h=self._flip)
        scaled = pygame.transform.scale(frame_surf, (self.SPRITE_SIZE, self.SPRITE_SIZE))
        rect   = scaled.get_rect(center=(int(cam_pos.x), int(cam_pos.y)))
        screen.blit(scaled, rect)

    def _draw_fallback(self, screen, cam_pos):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (100, 100, 100),
                               (int(cam_pos.x), int(cam_pos.y)), self.size)
            return
        if self.invincible_timer > 0:
            pygame.draw.circle(screen, (80, 200, 255),
                               (int(cam_pos.x), int(cam_pos.y)), self.size + 5, 2)
        pygame.draw.circle(screen, self.color,
                           (int(cam_pos.x), int(cam_pos.y)), self.size)
        pygame.draw.circle(screen, (255, 255, 255),
                           (int(cam_pos.x), int(cam_pos.y)), self.size, 2)
        self._draw_aim_indicator(screen, cam_pos)

    def _draw_aim_indicator(self, screen, cam_pos):
        """Thin white orbit circle with a filled triangle pointing at the cursor."""
        ORBIT_R  = 24
        TRI_TIP  = ORBIT_R + 5   # tip extends past the circle
        TRI_BASE = ORBIT_R - 4   # base just inside the circle
        TRI_HALF = 4             # half-width of the triangle base

        cx, cy = int(cam_pos.x), int(cam_pos.y)
        pygame.draw.circle(screen, (255, 255, 255), (cx, cy), ORBIT_R, 1)

        aim  = self.aim_direction
        perp = pygame.math.Vector2(-aim.y, aim.x)

        tip   = cam_pos + aim * TRI_TIP
        left  = cam_pos + aim * TRI_BASE - perp * TRI_HALF
        right = cam_pos + aim * TRI_BASE + perp * TRI_HALF

        pts = [(int(p.x), int(p.y)) for p in (tip, left, right)]
        pygame.draw.polygon(screen, (255, 255, 255), pts)

    # ── Misc ──────────────────────────────────────────────────────────────────

    def get_rect(self):
        return pygame.Rect(self.pos.x - self.size, self.pos.y - self.size,
                           self.size * 2, self.size * 2)

    def add_kill(self):
        self.kills += 1
        if self.vampire_heal > 0:
            self.health.heal(self.vampire_heal)

    def take_hit(self, raw_damage):
        if self.invincible_timer > 0:
            return 0
        actual = max(1, raw_damage - self.armor)
        result = self.health.take_damage(actual)
        if result > 0:
            if self.health.is_alive():
                sound.play("player_hurt")
            else:
                sound.play("player_die")
        return result

    def get_run_time_string(self):
        minutes = int(self.run_time // 60)
        seconds = int(self.run_time % 60)
        return f"{minutes:02d}:{seconds:02d}"