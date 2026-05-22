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

        # Tick slow debuff
        slow_t = getattr(self, 'slow_timer', 0.0)
        if slow_t > 0:
            self.slow_timer = max(0.0, slow_t - dt)
            if self.slow_timer <= 0:
                self.slow_factor = 1.0
        elif not hasattr(self, 'slow_factor'):
            self.slow_factor = 1.0

        dist = self.pos.distance_to(player.pos)
        self.state = self.ATTACK if dist < self.detection_range else self.PATROL

        if self.state == self.PATROL:
            self._patrol(dt, tilemap)
        else:
            self._attack(dt, player, tilemap)

        # Contact damage with cooldown — respects player armor
        self.attack_timer = max(0.0, self.attack_timer - dt)
        if (dist < self.size + player.size
                and self.attack_timer == 0.0
                and player.health.is_alive()):
            if hasattr(player, 'take_hit'):
                player.take_hit(self.CONTACT_DMG)
            else:
                player.take_hit(self.CONTACT_DMG)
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
        # Apply slow debuff if present
        slow = getattr(self, 'slow_factor', 1.0)
        spd  = spd * slow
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


# ─────────────────────────────────────────────────────────────────────────────
# 7. Boss Enemy  — floor boss (floors 1-4)
# ─────────────────────────────────────────────────────────────────────────────

class BossEnemy(Enemy):
    """
    Floor boss that guards the ladder on every non-final floor.
    Phase 1 (HP > 50 %): chases the player, fires 3-way spread.
    Phase 2 (HP ≤ 50 %): enrages — speed + 50, 5-way spread, faster shots.
    Visual: large magenta circle with 6 rotating spike tendrils.
    """

    ENEMY_TYPE  = "boss"
    BASE_HP     = 500       # scaled per-floor in __init__
    BASE_SPEED  = 100
    BASE_SIZE   = 32
    BASE_COLOR  = (170, 0, 170)
    CONTACT_DMG = 35
    ATTACK_CD   = 0.8
    DETECTION   = 99999     # always in ATTACK state

    BULLET_DAMAGE = 18
    BULLET_SPEED  = 290
    SHOOT_CD      = 1.3

    is_boss = True

    def __init__(self, x, y, floor_number=1):
        super().__init__(x, y)
        self.health = Health(400 + floor_number * 80)
        self._shoot_timer  = random.uniform(0.5, 1.0)
        self._enraged      = False
        self._orbit_angle  = 0.0
        self._pulse_timer  = 0.0
        self.bullets: list = []

    def update(self, dt, player, tilemap):
        for b in self.bullets[:]:
            b.update(dt, tilemap)
            if b.alive and player.health.is_alive():
                if b.check_hit(player.pos, player.size):
                    player.health.take_damage(b.damage)
                    b.alive = False
            if not b.alive:
                self.bullets.remove(b)

        if not self._enraged and self.health.get_health_percentage() < 0.5:
            self._enraged  = True
            self.speed    += 50

        self._orbit_angle += dt * (2.5 if self._enraged else 1.5)
        self._pulse_timer += dt
        super().update(dt, player, tilemap)

    def _attack(self, dt, player, tilemap):
        self._move_toward(player.pos, dt, tilemap)
        self._shoot_timer -= dt
        if self._shoot_timer <= 0:
            self._fire_spread(player)
            self._shoot_timer = self.SHOOT_CD * (0.65 if self._enraged else 1.0)

    def _fire_spread(self, player):
        to_player = player.pos - self.pos
        if to_player.length() == 0:
            return
        base_dir = to_player.normalize()
        angles = [-20, -10, 0, 10, 20] if self._enraged else [-18, 0, 18]
        for deg in angles:
            rad = math.radians(deg)
            c, s_val = math.cos(rad), math.sin(rad)
            d = pygame.math.Vector2(
                base_dir.x * c - base_dir.y * s_val,
                base_dir.x * s_val + base_dir.y * c
            )
            spawn = self.pos + d * (self.size + 6)
            self.bullets.append(
                Bullet(spawn.x, spawn.y, d, self.BULLET_SPEED, self.BULLET_DAMAGE, self)
            )

    def draw(self, screen, camera):
        for b in self.bullets:
            cam = camera.apply(b.pos)
            pygame.draw.circle(screen, (230, 100, 255),
                               (int(cam.x), int(cam.y)), b.size + 2)
        super().draw(screen, camera)

    def draw_offset(self, screen, camera, offset_x, offset_y):
        for b in self.bullets:
            cam = camera.apply(b.pos)
            pygame.draw.circle(screen, (230, 100, 255),
                               (int(cam.x) + offset_x, int(cam.y) + offset_y), b.size + 2)
        super().draw_offset(screen, camera, offset_x, offset_y)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (50, 50, 55), center, self.size)
            return
        cx, cy = center
        col = (230, 20, 230) if self._enraged else self.color
        if self._enraged:
            pulse_r = self.size + 10 + int(math.sin(self._pulse_timer * 8) * 5)
            pygame.draw.circle(screen, (200, 0, 200), center, pulse_r, 2)
        pygame.draw.circle(screen, col, center, self.size)
        for i in range(6):
            ang   = self._orbit_angle + i * (math.pi / 3)
            inner = self.size + 2
            outer = self.size + 14
            ix = cx + math.cos(ang) * inner
            iy = cy + math.sin(ang) * inner
            ox = cx + math.cos(ang) * outer
            oy = cy + math.sin(ang) * outer
            pygame.draw.line(screen, (255, 80, 255),
                             (int(ix), int(iy)), (int(ox), int(oy)), 3)
            pygame.draw.circle(screen, (255, 160, 255), (int(ox), int(oy)), 4)
        border_col = (255, 100, 255) if self._enraged else (210, 60, 210)
        pygame.draw.circle(screen, border_col, center, self.size, 3)

    def _draw_health_bar(self, screen, cx, cy, **_):
        super()._draw_health_bar(screen, cx, cy,
                                  bar_width=90, bar_height=10,
                                  fill_color=(200, 0, 200))


# ─────────────────────────────────────────────────────────────────────────────
# 8. Final Boss  — The Bleeding Core (floor 5 only)
# ─────────────────────────────────────────────────────────────────────────────

class FinalBoss(Enemy):
    """
    Three-phase nightmare boss on floor 5.
      Phase 1 (HP > 66 %): 3-way spread + pursuit.
      Phase 2 (HP 33-66 %): 5-way spread + circular burst every 4 s.
      Phase 3 (HP < 33 %): 7-way spread + burst + summons 2 FastEnemy minions.
    Visual: massive pulsing circle with concentric energy rings and scaling spikes.
    """

    ENEMY_TYPE  = "final_boss"
    BASE_HP     = 900
    BASE_SPEED  = 80
    BASE_SIZE   = 42
    BASE_COLOR  = (100, 0, 30)
    CONTACT_DMG = 45
    ATTACK_CD   = 0.6
    DETECTION   = 99999

    BULLET_DAMAGE = 22
    BULLET_SPEED  = 310
    SHOOT_CD      = 1.0
    BURST_CD      = 4.0
    BURST_COUNT   = 16

    is_boss = True

    def __init__(self, x, y):
        super().__init__(x, y)
        self._shoot_timer     = 1.0
        self._burst_timer     = self.BURST_CD
        self._orbit_angle     = 0.0
        self._pulse_timer     = 0.0
        self._phase           = 1
        self._minions_spawned = False
        self.pending_minions: list = []
        self.bullets: list   = []

    def _get_phase(self):
        hp = self.health.get_health_percentage()
        if hp > 0.66:
            return 1
        elif hp > 0.33:
            return 2
        return 3

    def update(self, dt, player, tilemap):
        for b in self.bullets[:]:
            b.update(dt, tilemap)
            if b.alive and player.health.is_alive():
                if b.check_hit(player.pos, player.size):
                    player.health.take_damage(b.damage)
                    b.alive = False
            if not b.alive:
                self.bullets.remove(b)

        self._phase        = self._get_phase()
        self._orbit_angle += dt * (1.0 + (3 - self._phase) * 0.5)
        self._pulse_timer += dt

        if self._phase == 3 and not self._minions_spawned:
            self._minions_spawned = True
            for ox in (-90, 90):
                self.pending_minions.append(
                    FastEnemy(self.pos.x + ox, self.pos.y)
                )

        super().update(dt, player, tilemap)

    def _attack(self, dt, player, tilemap):
        speed_mult = 1.0 + (3 - self._phase) * 0.2
        self._move_toward(player.pos, dt, tilemap,
                          speed=self.speed * speed_mult)
        self._shoot_timer -= dt
        if self._shoot_timer <= 0:
            num_shots = (3, 5, 7)[self._phase - 1]
            self._fire_spread(player, num_shots)
            cd_mult   = (1.0, 0.8, 0.65)[self._phase - 1]
            self._shoot_timer = self.SHOOT_CD * cd_mult

        if self._phase >= 2:
            self._burst_timer -= dt
            if self._burst_timer <= 0:
                self._fire_circular_burst()
                self._burst_timer = self.BURST_CD

    def _fire_spread(self, player, count):
        to_player = player.pos - self.pos
        if to_player.length() == 0:
            return
        base_dir = to_player.normalize()
        spread   = 15 * (count // 2)
        step     = (spread * 2 / max(count - 1, 1)) if count > 1 else 0
        for i in range(count):
            deg = -spread + step * i
            rad = math.radians(deg)
            c, s_val = math.cos(rad), math.sin(rad)
            d = pygame.math.Vector2(
                base_dir.x * c - base_dir.y * s_val,
                base_dir.x * s_val + base_dir.y * c
            )
            spawn = self.pos + d * (self.size + 6)
            self.bullets.append(
                Bullet(spawn.x, spawn.y, d, self.BULLET_SPEED, self.BULLET_DAMAGE, self)
            )

    def _fire_circular_burst(self):
        for i in range(self.BURST_COUNT):
            ang   = 2 * math.pi * i / self.BURST_COUNT
            d     = pygame.math.Vector2(math.cos(ang), math.sin(ang))
            spawn = self.pos + d * (self.size + 6)
            self.bullets.append(
                Bullet(spawn.x, spawn.y, d,
                       self.BULLET_SPEED * 0.7, self.BULLET_DAMAGE, self)
            )

    def draw(self, screen, camera):
        phase_bullet_cols = [(255, 50, 80), (255, 110, 50), (255, 50, 255)]
        col = phase_bullet_cols[self._phase - 1]
        for b in self.bullets:
            cam = camera.apply(b.pos)
            pygame.draw.circle(screen, col, (int(cam.x), int(cam.y)), b.size + 2)
        super().draw(screen, camera)

    def draw_offset(self, screen, camera, offset_x, offset_y):
        phase_bullet_cols = [(255, 50, 80), (255, 110, 50), (255, 50, 255)]
        col = phase_bullet_cols[self._phase - 1]
        for b in self.bullets:
            cam = camera.apply(b.pos)
            pygame.draw.circle(screen, col,
                               (int(cam.x) + offset_x, int(cam.y) + offset_y), b.size + 2)
        super().draw_offset(screen, camera, offset_x, offset_y)

    def _draw_at(self, screen, center):
        if not self.health.is_alive():
            pygame.draw.circle(screen, (30, 10, 15), center, self.size)
            return

        cx, cy    = center
        phase_fg  = [(140, 0, 40), (160, 40, 0), (180, 0, 180)]
        spike_col = [(220, 50, 80), (240, 100, 30), (230, 50, 230)]
        core_col  = [(255, 80, 100), (255, 130, 50), (255, 80, 255)]
        border_col= [(220, 60, 90), (220, 100, 40), (220, 60, 220)]

        col   = phase_fg[self._phase - 1]
        pulse = math.sin(self._pulse_timer * 4) * 0.5 + 0.5

        # Outer glow rings
        for r in range(self._phase + 1):
            ring_r = self.size + 10 + r * 10 + int(pulse * 6)
            pygame.draw.circle(screen, col, center, ring_r, 2)

        # Main body
        pygame.draw.circle(screen, col, center, self.size)

        # Rotating spikes
        num_spikes = (6, 8, 10)[self._phase - 1]
        for i in range(num_spikes):
            ang   = self._orbit_angle + i * (2 * math.pi / num_spikes)
            inner = self.size + 2
            outer = self.size + 18 + int(pulse * 4)
            ix = cx + math.cos(ang) * inner
            iy = cy + math.sin(ang) * inner
            ox = cx + math.cos(ang) * outer
            oy = cy + math.sin(ang) * outer
            pygame.draw.line(screen, spike_col[self._phase - 1],
                             (int(ix), int(iy)), (int(ox), int(oy)), 4)
            pygame.draw.circle(screen, (255, 200, 200), (int(ox), int(oy)), 5)

        # Glowing inner core
        core_r = int(self.size * 0.4 + pulse * 4)
        pygame.draw.circle(screen, core_col[self._phase - 1], center, core_r)

        # Border ring
        pygame.draw.circle(screen, border_col[self._phase - 1], center, self.size, 4)

        # Phase label above health bar
        pf = pygame.font.Font(None, 20)
        ps = pf.render(f"PHASE {self._phase}", True, (255, 200, 200))
        screen.blit(ps, ps.get_rect(center=(cx, cy - self.size - 24)))

    def _draw_health_bar(self, screen, cx, cy, **_):
        super()._draw_health_bar(screen, cx, cy,
                                  bar_width=110, bar_height=12,
                                  fill_color=(200, 20, 50))
