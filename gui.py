# gui.py — Unified HUD + MiniMap  (redesigned: Liberation Mono, single panel, no duplicates)
import pygame
import math

# ── Font loader ───────────────────────────────────────────────────────────────
_FONT_CACHE: dict = {}

def _font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _FONT_CACHE:
        name = "liberationmono" if not bold else "liberationmono"
        try:
            _FONT_CACHE[key] = pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            _FONT_CACHE[key] = pygame.font.Font(None, size)
    return _FONT_CACHE[key]


# ── Palette ───────────────────────────────────────────────────────────────────
C_BG        = (10,  6, 14, 210)   # panel background (SRCALPHA)
C_BORDER    = (90, 30, 70)
C_TEXT      = (220, 210, 230)
C_DIM       = (110, 95, 125)
C_HP_BG     = (55,  8,  8)
C_HP_FULL   = (220, 35, 35)
C_HP_LOW    = (255, 80, 30)
C_COIN      = (255, 200, 50)
C_KILLS     = (255, 90,  90)
C_TIME      = (100, 200, 255)
C_BOSS_BG   = (40,  0,  10)
C_BOSS_BAR  = (200, 0,  160)
C_BOSS_RING = (255, 60, 230)
C_SHIELD    = (80, 180, 255, 160)
C_ABILITY_READY  = (220, 210, 230)
C_ABILITY_CD     = (70,  55,  80)
C_ABILITY_RING   = (120, 60, 160)


# ── Low-health vignette ───────────────────────────────────────────────────────
class LowHealthWarning:
    THRESHOLD  = 25
    PULSE_SPD  = 3.5
    A_MIN, A_MAX = 18, 75
    BORDER     = 30

    def __init__(self):
        self._t = 0.0

    def update(self, dt):
        self._t += dt

    def draw(self, screen, hp):
        if hp >= self.THRESHOLD:
            return
        sw, sh = screen.get_size()
        pulse  = (math.sin(self._t * self.PULSE_SPD * math.pi * 2) + 1) / 2
        alpha  = int(self.A_MIN + (self.A_MAX - self.A_MIN) * pulse)
        ov     = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((180, 0, 0, alpha))
        screen.blit(ov, (0, 0))
        t = self.BORDER
        ba = int(80 + 120 * pulse)
        for rx, ry, rw, rh in [(0,0,sw,t),(0,sh-t,sw,t),(0,0,t,sh),(sw-t,0,t,sh)]:
            s = pygame.Surface((rw, rh), pygame.SRCALPHA)
            s.fill((220, 0, 0, ba))
            screen.blit(s, (rx, ry))
        pygame.draw.rect(screen, (255, 0, 0), pygame.Rect(0,0,sw,sh), 3)


# ── Icon drawing helpers ──────────────────────────────────────────────────────
def _draw_heart(surf, cx, cy, size, color):
    """Draw a heart icon at (cx,cy) with given pixel size."""
    s = size // 2
    pygame.draw.circle(surf, color, (cx - s//2, cy - s//4), s//2)
    pygame.draw.circle(surf, color, (cx + s//2, cy - s//4), s//2)
    pts = [(cx - s, cy), (cx, cy + s), (cx + s, cy), (cx, cy - s//4)]
    pygame.draw.polygon(surf, color, [
        (cx - s, cy), (cx, cy + s), (cx + s, cy),
        (cx + s//2 + s//2, cy - s//4),
        (cx + s//2, cy - s//4 - s//2),
        (cx, cy - s//4),
        (cx - s//2, cy - s//4 - s//2),
        (cx - s//2 - s//2, cy - s//4),
    ])


def _draw_coin(surf, cx, cy, size, color):
    pygame.draw.circle(surf, color, (cx, cy), size // 2)
    pygame.draw.circle(surf, tuple(min(255, c+40) for c in color),
                       (cx, cy), size // 2, 2)


def _draw_skull(surf, cx, cy, size, color):
    r = size // 2
    pygame.draw.circle(surf, color, (cx, cy - r//4), r, 1)
    pygame.draw.circle(surf, color, (cx - r//3, cy + r//4), 1)
    pygame.draw.circle(surf, color, (cx + r//3, cy + r//4), 1)


# ── HUD Panel ─────────────────────────────────────────────────────────────────
class HUDPanel:
    """
    Single unified bottom-left panel:
      [HP bar + value]  [coins]  [kills]  [time]
    One source of truth — game.py's _draw_hud is removed.
    """
    W      = 320
    H      = 110
    MARGIN = 14
    PAD    = 10

    def __init__(self):
        self._surf = None   # cached panel background

    def _bg(self):
        if self._surf is None:
            s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            s.fill(C_BG)
            pygame.draw.rect(s, C_BORDER, s.get_rect(), 1, border_radius=6)
            self._surf = s
        return self._surf

    def draw(self, screen, player):
        x, y = self.MARGIN, screen.get_height() - self.H - self.MARGIN

        screen.blit(self._bg(), (x, y))

        hp     = player.health.current_health
        hp_max = player.health.max_health
        frac   = hp / hp_max if hp_max > 0 else 0

        # ── HP bar ────────────────────────────────────────────────────────────
        bar_x  = x + self.PAD
        bar_y  = y + self.PAD
        bar_w  = self.W - self.PAD * 2
        bar_h  = 18

        # Heart icon
        _draw_heart(screen, bar_x + 8, bar_y + bar_h//2, 14,
                    C_HP_LOW if hp < 25 else C_HP_FULL)

        bx = bar_x + 20
        bw = bar_w - 20
        pygame.draw.rect(screen, C_HP_BG,  (bx, bar_y, bw, bar_h), border_radius=3)
        if frac > 0:
            fill_col = C_HP_LOW if hp < 25 else C_HP_FULL
            pygame.draw.rect(screen, fill_col,
                             (bx, bar_y, int(bw * frac), bar_h), border_radius=3)
        pygame.draw.rect(screen, C_BORDER, (bx, bar_y, bw, bar_h), 1, border_radius=3)

        # HP text right-aligned in bar
        hp_txt = _font(16, bold=True).render(f"{hp}/{hp_max}", True, C_TEXT)
        screen.blit(hp_txt, hp_txt.get_rect(midright=(bx + bw - 4, bar_y + bar_h//2)))

        # ── Row 2: coins / kills / time ───────────────────────────────────────
        row_y  = bar_y + bar_h + 10
        col_w  = (self.W - self.PAD * 2) // 3
        f      = _font(15)

        items = [
            (C_COIN,  f"¢ {player.coins}",        "coin"),
            (C_KILLS, f"✕ {player.kills}",         "kill"),
            (C_TIME,  player.get_run_time_string(), "time"),
        ]
        for i, (col, txt, kind) in enumerate(items):
            ix = x + self.PAD + i * col_w
            s  = f.render(txt, True, col)
            screen.blit(s, (ix + 2, row_y))

        # ── Row 3: floor / room type label ────────────────────────────────────
        # (shown only if floor_manager injected separately — see GUI.draw)


# ── Ability Bar ───────────────────────────────────────────────────────────────
SLOT_SIZE  = 54
SLOT_GAP   = 8
SLOT_Y_OFF = 80   # above bottom edge

class AbilityBar:
    """Draws ability slots at bottom-centre."""

    def draw(self, screen, abilities: list):
        if not abilities:
            return
        sw, sh = screen.get_size()
        total  = len(abilities) * (SLOT_SIZE + SLOT_GAP) - SLOT_GAP
        start_x = sw // 2 - total // 2
        y       = sh - SLOT_SIZE - SLOT_Y_OFF

        for i, ab in enumerate(abilities):
            sx = start_x + i * (SLOT_SIZE + SLOT_GAP)
            self._draw_slot(screen, sx, y, ab)

    def _draw_slot(self, screen, x, y, ab):
        rect  = pygame.Rect(x, y, SLOT_SIZE, SLOT_SIZE)
        ready = ab.ready
        frac  = ab.cooldown_frac   # 0=cooling, 1=ready

        # Background
        bg = (18, 12, 24) if not ready else (28, 16, 36)
        pygame.draw.rect(screen, bg, rect, border_radius=6)

        # Cooldown sweep (pie fill)
        if not ready:
            self._draw_cd_sweep(screen, rect, frac)

        # Border — glows when ready
        border_col = ab.defn["icon_color"] if ready else C_ABILITY_CD
        pygame.draw.rect(screen, border_col, rect, 2, border_radius=6)

        # Icon letter
        icon_col = ab.defn["icon_color"] if ready else C_ABILITY_CD
        f        = _font(22, bold=True)
        ic       = f.render(ab.defn["key"], True, icon_col)
        screen.blit(ic, ic.get_rect(center=(rect.centerx, rect.top + 16)))

        # Ability name (tiny, below key)
        name_f = _font(11)
        nm     = name_f.render(ab.defn["name"][:8], True,
                               C_TEXT if ready else C_DIM)
        screen.blit(nm, nm.get_rect(center=(rect.centerx, rect.bottom - 16)))

        # Cooldown seconds
        if not ready:
            cd_f = _font(14, bold=True)
            cd_s = cd_f.render(f"{ab.cooldown_remaining:.1f}", True, C_TEXT)
            screen.blit(cd_s, cd_s.get_rect(center=rect.center))

    @staticmethod
    def _draw_cd_sweep(screen, rect, frac):
        """Dark overlay as cooldown indicator."""
        size = rect.width
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        # Full dark overlay then cut out the ready fraction
        surf.fill((0, 0, 0, 140))
        # Cut a pie slice equal to ready fraction (transparent)
        if frac > 0:
            import math
            cx, cy = size // 2, size // 2
            r      = size // 2
            start_a = -math.pi / 2
            end_a   = start_a + frac * 2 * math.pi
            pts     = [(cx, cy)]
            steps   = max(4, int(frac * 32))
            for s in range(steps + 1):
                a = start_a + (end_a - start_a) * s / steps
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            if len(pts) >= 3:
                pygame.draw.polygon(surf, (0, 0, 0, 0), pts)
        screen.blit(surf, rect.topleft)


# ── MiniMap ───────────────────────────────────────────────────────────────────
class MiniMap:
    CELL    = 20
    GAP     = 3
    PADDING = 10
    MARGIN  = 14

    C_UNVISITED     = (28, 22, 33)
    C_ACTIVE        = (170, 45, 45)
    C_CLEARED       = (32,  85, 42)
    C_LADDER        = (170, 135, 25)
    C_CURRENT       = (55, 150, 230)
    C_BOSS_UNKNOWN  = (75,  0,  18)
    C_BOSS_ACTIVE   = (190, 0,  55)
    C_BOSS_CLEARED  = (85,  25, 95)
    C_FBOSS_UNKNOWN = (65,  0,  45)
    C_FBOSS_ACTIVE  = (190, 0, 170)
    C_FBOSS_CLEARED = (75,  0,  95)
    C_BORDER        = (90, 30, 70)
    C_CELL_BORDER   = (55, 42, 65)
    C_PANEL_BG      = (10,  6, 14, 200)
    C_LABEL         = (150, 130, 170)
    C_CONNECTOR     = (55,  48, 65)
    C_LADDER_ICON   = (240, 215, 70)
    C_SKULL         = (240, 70,  70)
    C_CURRENT_RING  = (110, 200, 245)
    C_BOSS_RING     = (245, 55,  55)
    C_FBOSS_RING    = (245, 55, 220)
    C_TYPE_TREASURE = (75,  70,  8)
    C_TYPE_SHOP     = (8,   30, 75)

    def __init__(self):
        self.grid_w = 3
        self.grid_h = 3
        self.f_tiny = None   # lazy init after pygame.font is ready
        self._panel_w = 0
        self._panel_h = 0
        self._rebuild()

    def _rebuild(self):
        iw = self.grid_w * self.CELL + (self.grid_w - 1) * self.GAP
        ih = self.grid_h * self.CELL + (self.grid_h - 1) * self.GAP
        self._panel_w = iw + self.PADDING * 2
        self._panel_h = ih + self.PADDING * 2 + 16

    def draw(self, screen, floor_manager):
        if self.f_tiny is None:
            self.f_tiny = _font(12)

        floor = floor_manager.current_floor
        if self.grid_w != floor.grid_width or self.grid_h != floor.grid_height:
            self.grid_w = floor.grid_width
            self.grid_h = floor.grid_height
            self._rebuild()

        sw, sh   = screen.get_size()
        px       = sw - self._panel_w - self.MARGIN
        py       = sh - self._panel_h - self.MARGIN

        # Panel bg
        bg = pygame.Surface((self._panel_w, self._panel_h), pygame.SRCALPHA)
        bg.fill(self.C_PANEL_BG)
        screen.blit(bg, (px, py))
        pygame.draw.rect(screen, self.C_BORDER,
                         (px, py, self._panel_w, self._panel_h), 1, border_radius=5)

        # Floor label
        fn      = floor_manager.current_floor_number
        is_fin  = fn >= 5
        label   = f"FL {fn}" + (" ★" if is_fin else "")
        ls      = self.f_tiny.render(label, True, self.C_LABEL)
        screen.blit(ls, (px + self.PADDING, py + 4))

        gox = px + self.PADDING
        goy = py + self.PADDING + 14

        player_pos = floor.player_room_pos
        boss_pos   = floor.boss_room_pos

        # Connectors
        adj_graph   = getattr(floor, "adj_graph", {})
        drawn_edges = set()
        for (r1, c1), nbs in adj_graph.items():
            for (r2, c2) in nbs:
                edge = tuple(sorted([(r1,c1),(r2,c2)]))
                if edge in drawn_edges:
                    continue
                drawn_edges.add(edge)
                x1 = gox + c1*(self.CELL+self.GAP) + self.CELL//2
                y1 = goy + r1*(self.CELL+self.GAP) + self.CELL//2
                x2 = gox + c2*(self.CELL+self.GAP) + self.CELL//2
                y2 = goy + r2*(self.CELL+self.GAP) + self.CELL//2
                pygame.draw.line(screen, self.C_CONNECTOR, (x1,y1), (x2,y2), 2)

        # Cells
        for (row, col), room in floor.rooms.items():
            cx = gox + col*(self.CELL+self.GAP)
            cy = goy + row*(self.CELL+self.GAP)
            cr = pygame.Rect(cx, cy, self.CELL, self.CELL)

            state, is_boss, rtype = self._state(room, (row,col), player_pos, boss_pos, is_fin)
            fill, icon            = self._visuals(state, is_boss, is_fin, rtype)

            pygame.draw.rect(screen, fill, cr, border_radius=3)
            pygame.draw.rect(screen, self.C_CELL_BORDER, cr, 1, border_radius=3)

            if state == "current":
                ring = self.C_FBOSS_RING if (is_fin and is_boss) else \
                       self.C_BOSS_RING  if is_boss else self.C_CURRENT_RING
                pygame.draw.rect(screen, ring, cr.inflate(4,4), 2, border_radius=5)
            elif is_boss and state not in ("boss_cleared","ladder"):
                pygame.draw.rect(screen,
                    self.C_FBOSS_RING if is_fin else self.C_BOSS_RING,
                    cr.inflate(2,2), 1, border_radius=4)

            self._icon(screen, cr, icon, state, room, is_fin)

    def _state(self, room, pos, player_pos, boss_pos, is_fin):
        is_boss = (pos == boss_pos)
        rtype   = getattr(room, "room_type", "normal")
        if pos == player_pos:
            return "current", is_boss, rtype
        if is_boss:
            if not room.enemies_spawned:   return "boss_unknown", True, rtype
            if room.has_ladder:            return "ladder",       True, rtype
            if room.all_enemies_defeated():return "boss_cleared", True, rtype
            return "boss_active", True, rtype
        if not room.enemies_spawned:       return "unvisited",    False, rtype
        if room.has_ladder:                return "ladder",       False, rtype
        if room.all_enemies_defeated():    return "cleared",      False, rtype
        return "active", False, rtype

    def _visuals(self, state, is_boss, is_fin, rtype):
        if state == "current":       return self.C_CURRENT, "player"
        if state == "boss_unknown":  return (self.C_FBOSS_UNKNOWN if is_fin else self.C_BOSS_UNKNOWN), "boss_q"
        if state == "boss_active":   return (self.C_FBOSS_ACTIVE  if is_fin else self.C_BOSS_ACTIVE),  "boss_skull"
        if state == "boss_cleared":  return (self.C_FBOSS_CLEARED if is_fin else self.C_BOSS_CLEARED), "check"
        if state == "ladder":        return self.C_LADDER, "ladder"
        if state == "cleared":       return self.C_CLEARED, "check"
        if state == "active":        return self.C_ACTIVE, "skull"
        return {
            "treasure": self.C_TYPE_TREASURE,
            "shop":     self.C_TYPE_SHOP,
        }.get(rtype, self.C_UNVISITED), "type_icon"

    def _icon(self, screen, rect, icon, state, room, is_fin):
        cx, cy = rect.centerx, rect.centery
        half   = self.CELL // 2 - 2

        if icon == "player":
            pts = [(cx, cy-half),(cx+half,cy),(cx,cy+half),(cx-half,cy)]
            pygame.draw.polygon(screen, (255,255,255), pts)

        elif icon == "ladder":
            rx1, rx2 = cx-3, cx+3
            ty, by   = cy-half+1, cy+half-1
            pygame.draw.line(screen, self.C_LADDER_ICON, (rx1,ty),(rx1,by), 1)
            pygame.draw.line(screen, self.C_LADDER_ICON, (rx2,ty),(rx2,by), 1)
            for ry in range(ty+3, by, 4):
                pygame.draw.line(screen, self.C_LADDER_ICON, (rx1,ry),(rx2,ry))

        elif icon == "check":
            pygame.draw.line(screen,(80,210,100),(cx-3,cy+1),(cx-1,cy+3),2)
            pygame.draw.line(screen,(80,210,100),(cx-1,cy+3),(cx+4,cy-2),2)

        elif icon == "skull":
            pygame.draw.circle(screen, self.C_SKULL, (cx,cy-1), half-1, 1)
            pygame.draw.circle(screen, self.C_SKULL, (cx-2,cy-1), 1)
            pygame.draw.circle(screen, self.C_SKULL, (cx+2,cy-1), 1)

        elif icon == "boss_q":
            col = (245,70,220) if is_fin else (245,70,70)
            s   = _font(12, bold=True).render("B", True, col)
            screen.blit(s, s.get_rect(center=(cx,cy)))

        elif icon == "boss_skull":
            col = (245,70,220) if is_fin else (245,70,70)
            pygame.draw.circle(screen, col, (cx,cy-1), half-1, 1)
            pygame.draw.circle(screen, col, (cx-2,cy-1), 1)
            pygame.draw.circle(screen, col, (cx+2,cy-1), 1)

        elif icon == "type_icon":
            letters = {"treasure":"T","shop":"S"}
            cols    = {"T":(200,175,35),"S":(65,150,245)}
            letter  = letters.get(getattr(room,"room_type",""), "")
            if letter:
                s = _font(12).render(letter, True, cols.get(letter,(160,160,160)))
                screen.blit(s, s.get_rect(center=(cx,cy)))

        # Live enemy count badge
        if state == "active" and room.enemies_spawned:
            alive = sum(1 for e in room.enemies if e.health.is_alive())
            if alive > 0:
                cs = _font(10).render(str(alive), True, (255,180,180))
                screen.blit(cs, cs.get_rect(bottomright=(rect.right-1, rect.bottom-1)))

        # Boss HP badge
        if state == "boss_active" and room.enemies_spawned:
            boss = next((e for e in room.enemies
                         if getattr(e,"is_boss",False) and e.health.is_alive()), None)
            if boss:
                pct = int(boss.health.get_health_percentage() * 100)
                col = (245,70,220) if is_fin else (245,120,120)
                cs  = _font(10).render(f"{pct}%", True, col)
                screen.blit(cs, cs.get_rect(bottomright=(rect.right-1, rect.bottom-1)))


# ── Boss HP Bar ───────────────────────────────────────────────────────────────
class BossBar:
    W = 380
    H = 16

    def draw(self, screen, floor_manager):
        cur_room = floor_manager.get_current_room()
        if not cur_room or cur_room.room_type != "boss":
            return
        boss = next((e for e in cur_room.enemies
                     if getattr(e,"is_boss",False) and e.health.is_alive()), None)
        if not boss:
            return

        sw, sh   = screen.get_size()
        bx       = sw//2 - self.W//2
        by       = sh - 52
        is_fin   = floor_manager.current_floor_number >= 5
        name     = "THE BLEEDING CORE" if is_fin else f"BOSS · FLOOR {floor_manager.current_floor_number}"
        fill_col = (190, 0, 160) if is_fin else (190, 0, 50)
        ring_col = C_BOSS_RING if not is_fin else C_BOSS_RING

        # Back plate
        pygame.draw.rect(screen, C_BOSS_BG, (bx-2, by-2, self.W+4, self.H+4), border_radius=4)

        # Fill
        fw = int(self.W * boss.health.get_health_percentage())
        if fw > 0:
            pygame.draw.rect(screen, fill_col, (bx, by, fw, self.H), border_radius=3)

        # Segmented tick marks every 25%
        for pct in (0.25, 0.5, 0.75):
            tx = bx + int(self.W * pct)
            pygame.draw.line(screen, C_BOSS_BG, (tx, by), (tx, by+self.H), 2)

        pygame.draw.rect(screen, ring_col, (bx, by, self.W, self.H), 1, border_radius=3)

        # Name
        ns = _font(14, bold=True).render(name, True,
                   (245,180,245) if is_fin else (245,160,200))
        screen.blit(ns, ns.get_rect(center=(sw//2, by-12)))


# ── Floor / room info chip (top-right) ───────────────────────────────────────
class FloorChip:
    def draw(self, screen, floor_manager):
        sw = screen.get_width()
        fn = floor_manager.current_floor_number
        rp  = floor_manager.current_floor.player_room_pos
        cur = floor_manager.get_current_room()
        rtype = getattr(cur, "room_type", "normal") if cur else "normal"

        type_labels = {
            "boss":     "⚠ BOSS",
            "treasure": "✦ LOOT",
            "shop":     "$ SHOP",
        }
        type_badge  = type_labels.get(rtype, "")
        type_colors = {
            "boss":     (255, 70, 70),
            "treasure": (255, 210, 40),
            "shop":     (80, 160, 255),
        }
        badge_col = type_colors.get(rtype, C_DIM)

        # Floor label
        fl_s = _font(16, bold=True).render(f"FL {fn}", True, C_TEXT)
        screen.blit(fl_s, (sw - fl_s.get_width() - 14, 10))

        # Room badge
        if type_badge:
            tb_s = _font(14, bold=True).render(type_badge, True, badge_col)
            screen.blit(tb_s, (sw - tb_s.get_width() - 14, 30))


# ── Shield flash overlay ──────────────────────────────────────────────────────
def draw_shield_flash(screen, player):
    t = getattr(player, "shield_flash", 0)
    if t <= 0:
        return
    alpha = int(min(100, t * 80))
    sw, sh = screen.get_size()
    s = pygame.Surface((sw, sh), pygame.SRCALPHA)
    s.fill((80, 180, 255, alpha))
    screen.blit(s, (0, 0))
    pygame.draw.rect(screen, (80, 200, 255, alpha), (0,0,sw,sh), 4)


# ── Main GUI facade ───────────────────────────────────────────────────────────
class GUI:
    def __init__(self):
        self.hud        = HUDPanel()
        self.minimap    = MiniMap()
        self.boss_bar   = BossBar()
        self.floor_chip = FloorChip()
        self.ability_bar = AbilityBar()
        self.low_hp     = LowHealthWarning()
        self._last_t    = 0.0

    def draw(self, screen, player, enemies, floor_manager=None):
        now = pygame.time.get_ticks() / 1000.0
        dt  = now - self._last_t
        self._last_t = now

        self.low_hp.update(dt)
        self.low_hp.draw(screen, player.health.current_health)

        draw_shield_flash(screen, player)

        # Decay shield_flash timer
        sf = getattr(player, "shield_flash", 0)
        if sf > 0:
            player.shield_flash = max(0.0, sf - dt)

        self.hud.draw(screen, player)

        abilities = getattr(player, "abilities", [])
        self.ability_bar.draw(screen, abilities)

        if floor_manager is not None:
            self.minimap.draw(screen, floor_manager)
            self.boss_bar.draw(screen, floor_manager)
            self.floor_chip.draw(screen, floor_manager)
