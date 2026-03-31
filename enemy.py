# enemy.py - Enemy hierarchy with 6 distinct types
import pygame
import random
import math
from health import Health
from weapon import Bullet


# ─────────────────────────────────────────────────────────────────────────────
# Base Enemy
# ─────────────────────────────────────────────────────────────────────────────

class Enemy:
    """
    Base class shared by all enemy types.

    Subclasses customise behaviour by:
      • Overriding class-level constants (ENEMY_TYPE, BASE_HP, …)
      • Overriding _attack() for unique AI
      • Overriding _draw_at() for a distinct visual shape
    """

    PATROL = "patrol"
    ATTACK = "attack"

    # ── override in every subclass ────────────────────────────────────────────
    ENEMY_TYPE  = "base"
    BASE_HP     = 50
    BASE_SPEED  = 120
    BASE_SIZE   = 15
    BASE_COLOR  = (200, 50, 50)
    CONTACT_DMG = 10      # HP dealt to player on touch
    ATTACK_CD   = 1.0     # seconds between contact-damage ticks
    DETECTION   = 250     # radius at which enemy switches to ATTACK state

    def __init__(self, x, y):
        self.pos             = pygame.math.Vector2(x, y)
        self.size            = self.BASE_SIZE
        self.speed           = self.BASE_SPEED
        self.color           = self.BASE_COLOR
        self.health          = Health(self.BASE_HP)
        self.state           = self.PATROL
        self.detection_range = self.DETECTION

        self.target_pos   = None
        self.patrol_timer = 0.0
        self.patrol_delay = random.uniform(1.5, 3.0)

        self.attack_timer = 0.0   # contact-damage cooldown

    # ── main update ───────────────────────────────────────────────────────────

    def update(self, dt, player, tilemap):
        if not self.health.is_alive():
            return

        dist = self.pos.distance_to(player.pos)
        self.state = self.ATTACK if dist < self.detection_range else self.PATROL

        if self.state == self.PATROL:
            self._patrol(dt, tilemap)
        else:
            self._attack(dt, player, tilemap)

        # Contact damage with cooldown
        self.attack_timer = max(0.0, self.attack_timer - dt)
        if (dist < self.size + player.size
                and self.attack_timer == 0.0
                and player.health.is_alive()):
            player.health.take_damage(self.CONTACT_DMG)
            self.attack_timer = self.ATTACK_CD

        # Clamp inside map bounds
        self.pos.x = max(self.size, min(tilemap.width  - self.size, self.pos.x))
        self.pos.y = max(self.size, min(tilemap.height - self.size, self.pos.y))

    # ── behaviours (override _attack in subclasses) ───────────────────────────

    def _patrol(self, dt, tilemap):
        """Wander to random positions."""
        if self.target_pos is None or self.pos.distance_to(self.target_pos) < 10:
            self.patrol_timer += dt
            if self.patrol_timer >= self.patrol_delay:
                self.target_pos = pygame.math.Vector2(
                    random.randint(50, tilemap.width  - 50),
                    random.randint(50, tilemap.height - 50),
                )
                self.patrol_timer = 0.0
        else:
            self._move_toward(self.target_pos, dt, tilemap)

    def _attack(self, dt, player, tilemap):
        """Default: charge straight at the player."""
        self._move_toward(player.pos, dt, tilemap)

    # ── movement helpers ──────────────────────────────────────────────────────

    def _move_toward(self, target, dt, tilemap, speed=None):
        d = target - self.pos
        if d.length() == 0:
            return
        self._move_in_direction(d.normalize(), dt, tilemap, speed)

    def _move_in_direction(self, direction, dt, tilemap, speed=None):
        if direction.length() == 0:
            return
        direction = direction.normalize()
        spd = speed if speed is not None else self.speed
        new = self.pos + direction * spd * dt
        if not tilemap.is_collision(new.x, self.pos.y):
            self.pos.x = new.x
        if not tilemap.is_collision(self.pos.x, new.y):
            self.pos.y = new.y

    # ── drawing ───────────────────────────────────────────────────────────────

    def draw(self, screen, camera):
        cam = camera.apply(self.pos)
        cx, cy = int(cam.x), int(cam.y)
        self._draw_at(screen, (cx, cy))
        if self.health.is_alive():
            self._draw_health_bar(screen, cx, cy)

    def draw_offset(self, screen, camera, offset_x, offset_y):
        cam = camera.apply(self.pos)
        cx = int(cam.x) + offset_x
        cy = int(cam.y) + offset_y
        self._draw_at(screen, (cx, cy))
        if self.health.is_alive():
            self._draw_health_bar(screen, cx, cy)

    def _draw_at(self, screen, center):
        """Override in subclasses for custom visuals."""
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return
        col = self.color if self.state == self.PATROL else self._brighten(self.color)
        pygame.draw.circle(screen, col, center, self.size)
        pygame.draw.circle(screen, (255, 255, 255), center, self.size, 2)

    def _draw_health_bar(self, screen, cx, cy, bar_width=40, bar_height=5,
                         fill_color=(255, 0, 0)):
        bx = cx - bar_width // 2
        by = cy - self.size - 10
        bg = pygame.Rect(bx, by, bar_width, bar_height)
        pygame.draw.rect(screen, (100, 0, 0), bg)
        fill = int(bar_width * self.health.get_health_percentage())
        if fill > 0:
            pygame.draw.rect(screen, fill_color, pygame.Rect(bx, by, fill, bar_height))
        pygame.draw.rect(screen, (255, 255, 255), bg, 1)

    # ── colour utilities ──────────────────────────────────────────────────────

    @staticmethod
    def _brighten(color, amount=55):
        return tuple(min(255, c + amount) for c in color)

    @staticmethod
    def _darken(color, amount=40):
        return tuple(max(0, c - amount) for c in color)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Low Level Enemy  — easy tier
# ─────────────────────────────────────────────────────────────────────────────

class LowLevelEnemy(Enemy):
    """
    Easy tier.  Slow, low HP, long patrol delay — telegraphs every move.
    Visual: small coral-red circle with a soft rounded border.
    """

    ENEMY_TYPE  = "low"
    BASE_HP     = 40
    BASE_SPEED  = 95
    BASE_SIZE   = 12
    BASE_COLOR  = (215, 75, 75)
    CONTACT_DMG = 8
    ATTACK_CD   = 1.2
    DETECTION   = 190

    def __init__(self, x, y):
        super().__init__(x, y)
        self.patrol_delay = random.uniform(2.0, 3.5)   # longer idle time

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return
        col = self.color if self.state == self.PATROL else (255, 110, 110)
        pygame.draw.circle(screen, col, center, self.size)
        # Soft coral border
        pygame.draw.circle(screen, (240, 140, 140), center, self.size, 2)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Medium Level Enemy  — mid tier
# ─────────────────────────────────────────────────────────────────────────────

class MediumLevelEnemy(Enemy):
    """
    Mid tier.  Balanced stats, wider detection than Low.
    Visual: orange circle with a rotating diamond outline.
    """

    ENEMY_TYPE  = "medium"
    BASE_HP     = 80
    BASE_SPEED  = 140
    BASE_SIZE   = 15
    BASE_COLOR  = (215, 130, 40)
    CONTACT_DMG = 15
    ATTACK_CD   = 0.9
    DETECTION   = 260

    def __init__(self, x, y):
        super().__init__(x, y)
        self._diamond_angle = random.uniform(0, math.pi)   # slow spin

    def update(self, dt, player, tilemap):
        self._diamond_angle += dt * 0.8   # spin speed
        super().update(dt, player, tilemap)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return
        col = self.color if self.state == self.PATROL else (255, 170, 60)
        pygame.draw.circle(screen, col, center, self.size)

        # Spinning diamond outline
        s = self.size - 2
        a = self._diamond_angle
        pts = [
            (center[0] + math.cos(a)           * s, center[1] + math.sin(a)           * s),
            (center[0] + math.cos(a + math.pi/2) * s, center[1] + math.sin(a + math.pi/2) * s),
            (center[0] + math.cos(a + math.pi)  * s, center[1] + math.sin(a + math.pi)  * s),
            (center[0] + math.cos(a + 3*math.pi/2) * s, center[1] + math.sin(a + 3*math.pi/2) * s),
        ]
        pygame.draw.polygon(screen, (255, 190, 80), [(int(x), int(y)) for x, y in pts], 2)


# ─────────────────────────────────────────────────────────────────────────────
# 3. High Level Enemy  — hard tier
# ─────────────────────────────────────────────────────────────────────────────

class HighLevelEnemy(Enemy):
    """
    Hard tier.  High HP and damage.  Periodically performs a fast charge lunge
    at the player, dealing doubled damage on impact.
    Visual: dark-red circle with jagged spikes; flashes bright on charge.
    """

    ENEMY_TYPE  = "high"
    BASE_HP     = 140
    BASE_SPEED  = 150
    BASE_SIZE   = 18
    BASE_COLOR  = (160, 20, 20)
    CONTACT_DMG = 25
    ATTACK_CD   = 0.7
    DETECTION   = 320

    CHARGE_SPEED        = 460
    CHARGE_DURATION     = 0.30       # seconds the lunge lasts
    CHARGE_DMG_MULT     = 2.0        # damage multiplier while charging
    CHARGE_CD_MIN       = 2.5
    CHARGE_CD_MAX       = 4.5

    def __init__(self, x, y):
        super().__init__(x, y)
        self._charge_cd      = random.uniform(self.CHARGE_CD_MIN, self.CHARGE_CD_MAX)
        self._charge_timer   = 0.0
        self._is_charging    = False
        self._charge_elapsed = 0.0
        self._charge_dir     = pygame.math.Vector2(1, 0)
        self._spike_angle    = 0.0

    def update(self, dt, player, tilemap):
        self._spike_angle += dt * 1.2
        super().update(dt, player, tilemap)

    def _attack(self, dt, player, tilemap):
        if self._is_charging:
            self._charge_elapsed += dt
            # Doubled contact damage during charge
            self.CONTACT_DMG = int(25 * self.CHARGE_DMG_MULT)
            self._move_in_direction(self._charge_dir, dt, tilemap, self.CHARGE_SPEED)
            if self._charge_elapsed >= self.CHARGE_DURATION:
                self._is_charging    = False
                self._charge_elapsed = 0.0
                self.CONTACT_DMG     = 25          # reset to normal
                self._charge_cd      = random.uniform(self.CHARGE_CD_MIN, self.CHARGE_CD_MAX)
        else:
            self._charge_timer += dt
            if self._charge_timer >= self._charge_cd:
                d = player.pos - self.pos
                if d.length() > 0:
                    self._charge_dir = d.normalize()
                self._is_charging  = True
                self._charge_timer = 0.0
            else:
                self._move_toward(player.pos, dt, tilemap)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return

        col = (235, 60, 60) if self._is_charging else self.color
        pygame.draw.circle(screen, col, center, self.size)

        # Jagged spikes rotating slowly
        num_spikes = 6
        for i in range(num_spikes):
            angle = self._spike_angle + (2 * math.pi / num_spikes) * i
            tip_x = center[0] + math.cos(angle) * (self.size + 8)
            tip_y = center[1] + math.sin(angle) * (self.size + 8)
            b1a   = angle + 0.35
            b2a   = angle - 0.35
            b1x   = center[0] + math.cos(b1a) * self.size
            b1y   = center[1] + math.sin(b1a) * self.size
            b2x   = center[0] + math.cos(b2a) * self.size
            b2y   = center[1] + math.sin(b2a) * self.size
            spike_col = (235, 70, 70) if self._is_charging else (200, 50, 50)
            pygame.draw.polygon(screen, spike_col,
                [(int(tip_x), int(tip_y)), (int(b1x), int(b1y)), (int(b2x), int(b2y))])

        border_col = (255, 90, 90) if self._is_charging else (210, 60, 60)
        pygame.draw.circle(screen, border_col, center, self.size, 2)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Fast Enemy  — low HP, high speed, melee fighter
# ─────────────────────────────────────────────────────────────────────────────

class FastEnemy(Enemy):
    """
    Fragile but blindingly fast.  Large detection range — spots the player
    early and dashes straight in.  Leaves a fading motion trail.
    Visual: small bright-yellow circle with a trailing ghost effect.
    """

    ENEMY_TYPE  = "fast"
    BASE_HP     = 28
    BASE_SPEED  = 300
    BASE_SIZE   = 9
    BASE_COLOR  = (230, 235, 45)
    CONTACT_DMG = 12
    ATTACK_CD   = 0.45
    DETECTION   = 330

    TRAIL_LENGTH = 10

    def __init__(self, x, y):
        super().__init__(x, y)
        self._trail: list[pygame.math.Vector2] = []

    def update(self, dt, player, tilemap):
        if self.health.is_alive():
            self._trail.append(pygame.math.Vector2(self.pos))
            if len(self._trail) > self.TRAIL_LENGTH:
                self._trail.pop(0)
        super().update(dt, player, tilemap)

    def _draw_trail(self, screen, camera, offset_x=0, offset_y=0):
        n = len(self._trail)
        for i, tp in enumerate(self._trail):
            frac   = (i + 1) / max(n, 1)
            radius = max(2, int(self.size * frac * 0.65))
            col    = (int(210 * frac), int(220 * frac), 0)
            cam    = camera.apply(tp)
            pygame.draw.circle(screen, col,
                               (int(cam.x) + offset_x, int(cam.y) + offset_y), radius)

    def draw(self, screen, camera):
        self._draw_trail(screen, camera)
        super().draw(screen, camera)

    def draw_offset(self, screen, camera, offset_x, offset_y):
        self._draw_trail(screen, camera, offset_x, offset_y)
        super().draw_offset(screen, camera, offset_x, offset_y)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return
        col = self.color if self.state == self.PATROL else (255, 255, 90)
        pygame.draw.circle(screen, col, center, self.size)
        pygame.draw.circle(screen, (255, 255, 170), center, self.size, 1)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Tank Enemy  — high HP, slow, hits very hard
# ─────────────────────────────────────────────────────────────────────────────

class TankEnemy(Enemy):
    """
    Lumbering bruiser.  Huge HP pool and devastating contact damage, but
    barely moves.  Once it gets close it can one-shot a low-HP player.
    Visual: large dark-brown circle with a thick border and an X marking.
    """

    ENEMY_TYPE  = "tank"
    BASE_HP     = 260
    BASE_SPEED  = 55
    BASE_SIZE   = 26
    BASE_COLOR  = (90, 35, 35)
    CONTACT_DMG = 50
    ATTACK_CD   = 1.8
    DETECTION   = 220

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (60, 55, 55), center, self.size)
            return

        col = self.color if self.state == self.PATROL else (120, 45, 45)
        pygame.draw.circle(screen, col, center, self.size)

        # Heavy armour border (thick)
        pygame.draw.circle(screen, (160, 75, 75), center, self.size, 5)

        # X marking
        s  = self.size - 8
        cx, cy = center
        pygame.draw.line(screen, (190, 90, 90), (cx - s, cy - s), (cx + s, cy + s), 3)
        pygame.draw.line(screen, (190, 90, 90), (cx + s, cy - s), (cx - s, cy + s), 3)

    def _draw_health_bar(self, screen, cx, cy, **_):
        # Wider bar to reflect large HP pool
        super()._draw_health_bar(screen, cx, cy,
                                  bar_width=55, bar_height=7,
                                  fill_color=(200, 30, 30))


# ─────────────────────────────────────────────────────────────────────────────
# 6. Ranged Enemy  — shoots projectiles, keeps its distance
# ─────────────────────────────────────────────────────────────────────────────

class RangedEnemy(Enemy):
    """
    Kites the player from range, firing slow purple projectiles.
    In its sweet-spot it strafes sideways to dodge incoming fire.
    If the player closes in it backs away; if too far it repositions.
    Visual: purple circle with a gun-barrel line pointing at the player.
    """

    ENEMY_TYPE  = "ranged"
    BASE_HP     = 60
    BASE_SPEED  = 90
    BASE_SIZE   = 14
    BASE_COLOR  = (130, 60, 200)
    CONTACT_DMG = 5      # very weak melee — it wants to keep distance
    ATTACK_CD   = 1.5
    DETECTION   = 360

    PREFERRED_DIST  = 220    # target distance from player
    PREFERRED_SLACK = 35     # how far off preferred before repositioning
    BULLET_DAMAGE   = 12
    BULLET_SPEED    = 310
    SHOOT_CD        = 1.8    # seconds between shots

    def __init__(self, x, y):
        super().__init__(x, y)
        self._aim_dir      = pygame.math.Vector2(1, 0)
        self._shoot_timer  = random.uniform(0.5, self.SHOOT_CD)   # stagger start
        self._strafe_sign  = random.choice((-1, 1))
        self._strafe_timer = 0.0
        self._strafe_cd    = random.uniform(1.5, 3.0)
        self.bullets: list[Bullet] = []

    # ── update ────────────────────────────────────────────────────────────────

    def update(self, dt, player, tilemap):
        # Advance own bullets and check player collision
        for b in self.bullets[:]:
            b.update(dt, tilemap)
            if b.alive and player.health.is_alive():
                if b.check_hit(player.pos, player.size):
                    player.health.take_damage(b.damage)
                    b.alive = False
            if not b.alive:
                self.bullets.remove(b)

        super().update(dt, player, tilemap)

    def _attack(self, dt, player, tilemap):
        d = player.pos - self.pos
        dist = d.length()
        if dist > 0:
            self._aim_dir = d.normalize()

        # ── reposition ────────────────────────────────────────────────────────
        inner = self.PREFERRED_DIST - self.PREFERRED_SLACK
        outer = self.PREFERRED_DIST + self.PREFERRED_SLACK

        if dist < inner:
            # Too close — retreat directly away
            self._move_in_direction(-self._aim_dir, dt, tilemap)
        elif dist > outer:
            # Too far — close in
            self._move_toward(player.pos, dt, tilemap)
        else:
            # Sweet spot — strafe perpendicular, periodically flip direction
            self._strafe_timer += dt
            if self._strafe_timer >= self._strafe_cd:
                self._strafe_sign  *= -1
                self._strafe_timer  = 0.0
                self._strafe_cd     = random.uniform(1.5, 3.0)
            perp = pygame.math.Vector2(-self._aim_dir.y, self._aim_dir.x) * self._strafe_sign
            self._move_in_direction(perp, dt, tilemap)

        # ── shoot ─────────────────────────────────────────────────────────────
        self._shoot_timer -= dt
        if self._shoot_timer <= 0 and dist < self.detection_range:
            self._fire(tilemap)
            self._shoot_timer = self.SHOOT_CD

    def _fire(self, tilemap):
        spawn = self.pos + self._aim_dir * (self.size + 6)
        self.bullets.append(Bullet(
            spawn.x, spawn.y,
            pygame.math.Vector2(self._aim_dir),
            self.BULLET_SPEED,
            self.BULLET_DAMAGE,
            self,   # owner tag
        ))

    # ── drawing ───────────────────────────────────────────────────────────────

    def _draw_bullets(self, screen, camera, offset_x=0, offset_y=0):
        for b in self.bullets:
            cam = camera.apply(b.pos)
            pygame.draw.circle(screen, (200, 120, 255),
                               (int(cam.x) + offset_x, int(cam.y) + offset_y), b.size + 1)
            pygame.draw.circle(screen, (230, 170, 255),
                               (int(cam.x) + offset_x, int(cam.y) + offset_y), b.size - 1)

    def draw(self, screen, camera):
        self._draw_bullets(screen, camera)
        super().draw(screen, camera)

    def draw_offset(self, screen, camera, offset_x, offset_y):
        self._draw_bullets(screen, camera, offset_x, offset_y)
        super().draw_offset(screen, camera, offset_x, offset_y)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (70, 70, 70), center, self.size)
            return

        col = self.color if self.state == self.PATROL else (160, 80, 240)
        pygame.draw.circle(screen, col, center, self.size)
        pygame.draw.circle(screen, (200, 140, 255), center, self.size, 2)

        # Gun barrel toward player when in attack state
        if self.state == self.ATTACK:
            barrel_len = self.size + 13
            tip = (
                int(center[0] + self._aim_dir.x * barrel_len),
                int(center[1] + self._aim_dir.y * barrel_len),
            )
            pygame.draw.line(screen, (200, 140, 255), center, tip, 4)
            pygame.draw.circle(screen, (230, 170, 255), tip, 3)
