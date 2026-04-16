# shop.py — Scrollable upgrade shop
# mode="lobby"  → stat upgrades only (permanent, saved to disk)
# mode="in_run" → ability purchases only (per-run pool, not saved)
import pygame
import math
from powerups import POWERUPS, ABILITY_COSTS
from abilities import ABILITY_DEFS
import save_data as sd

# ── Palette ───────────────────────────────────────────────────────────────────
BG          = (8,   5,  12)
PANEL_BG    = (16,  10,  22)
PANEL_BOR   = (80,  20,  40)
ACCENT_RED  = (200, 30,  40)
ACCENT_PUR  = (120, 40, 180)
ACCENT_GOLD = (255, 200,  60)
TEXT        = (220, 210, 230)
DIM         = (110,  90, 130)
LOCKED      = (70,   50,  80)
BTN_N       = (28,  16,  36)
BTN_H       = (55,  20,  50)
BTN_BOR     = (160, 30,  60)
SECTION_COL = (90,  35,  70)
SCANLINE_A  = 14

ITEM_H    = 80
PANEL_W   = min_panel = 600   # will be clamped per screen
HEADER_H  = 28

def _f(size, bold=False):
    try:    return pygame.font.SysFont("liberationmono", size, bold=bold)
    except: return pygame.font.Font(None, size)


class Shop:
    """
    Scrollable shop screen.
    mode="lobby"  — permanent stat upgrades
    mode="in_run" — random 3-of-5 abilities for this run; player reference required
    """

    def __init__(self, sw: int, sh: int,
                 mode: str = "lobby",
                 run_ability_pool: list = None):
        self.sw   = sw
        self.sh   = sh
        self.mode = mode
        # In-run ability pool (list of ability IDs offered this run)
        self.ability_pool = run_ability_pool or []

        # Per-run tracking of what's been bought this run (ability id → True)
        self._bought_this_run: dict = {}

        self.f_title = _f(44, bold=True)
        self.f_sec   = _f(16, bold=True)
        self.f_name  = _f(15, bold=True)
        self.f_desc  = _f(12)
        self.f_btn   = _f(14, bold=True)
        self.f_coin  = _f(17, bold=True)
        self.f_tiny  = _f(12)

        self._msg   = ""
        self._msg_t = 0.0

        # Scroll state
        self._scroll_y   = 0
        self._content_h  = 0   # set after first layout pass

        # Back button — always at screen bottom, outside scroll
        bw, bh = 200, 40
        self._btn_back = pygame.Rect(sw//2 - bw//2, sh - 54, bw, bh)

        # Click targets rebuilt each frame: key → screen Rect
        self._buy_rects: dict = {}

        self._scanlines = self._make_scanlines(sw, sh)

    @staticmethod
    def _make_scanlines(w, h):
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 2):
            pygame.draw.line(s, (0, 0, 0, SCANLINE_A), (0, y), (w, y))
        return s

    # ── public entry ──────────────────────────────────────────────────────────
    def run(self, screen, clock, player=None):
        scroll_speed = 28
        while True:
            dt          = clock.tick(60) / 1000.0
            self._msg_t = max(0.0, self._msg_t - dt)
            t           = pygame.time.get_ticks() / 1000.0
            mp          = pygame.mouse.get_pos()

            data  = sd.load()
            coins = data["coins"]

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return "quit"
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        return "back"
                    if ev.key in (pygame.K_DOWN, pygame.K_s):
                        self._scroll(scroll_speed)
                    if ev.key in (pygame.K_UP, pygame.K_w):
                        self._scroll(-scroll_speed)
                if ev.type == pygame.MOUSEWHEEL:
                    self._scroll(-ev.y * scroll_speed)
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if self._btn_back.collidepoint(mp):
                        return "back"
                    for key, rect in self._buy_rects.items():
                        if rect.collidepoint(mp):
                            self._purchase(key, player, data)
                            break

            self._draw(screen, t, coins, data, player)
            pygame.display.flip()

    def _scroll(self, dy):
        viewable  = self.sh - 110 - 60   # below header, above back btn
        max_scroll = max(0, self._content_h - viewable)
        self._scroll_y = max(0, min(max_scroll, self._scroll_y + dy))

    # ── purchase ──────────────────────────────────────────────────────────────
    def _purchase(self, key: str, player, data: dict):
        coins = data["coins"]

        if self.mode == "in_run":
            # Ability purchase — per-run only, costs in-run coins from player
            if self._bought_this_run.get(key):
                self._flash("Already bought this run!")
                return
            cost = ABILITY_COSTS.get(key, 99)
            if player is None or player.coins < cost:
                self._flash(f"Need {cost}¢ run coins")
                return
            player.coins -= cost
            self._bought_this_run[key] = True
            from powerups import apply_purchased_abilities
            apply_purchased_abilities(player, [key])
            self._flash(f"Unlocked {ABILITY_DEFS[key]['name']}!")

        else:
            # Stat upgrade — permanent, uses saved coins
            pu    = POWERUPS[key]
            level = data["powerups"].get(key, 0)
            if level >= pu["max_level"]:
                self._flash("Already maxed!")
                return
            cost = pu["cost"][level]
            if coins < cost:
                self._flash(f"Need {cost}¢ — have {coins}¢")
                return
            data["coins"] -= cost
            data["powerups"][key] = level + 1
            sd.save(data)
            self._flash(f"Upgraded {pu['name']}!")

    def _flash(self, msg):
        self._msg   = msg
        self._msg_t = 2.2

    # ── draw ──────────────────────────────────────────────────────────────────
    def _draw(self, screen, t, coins, data, player):
        screen.fill(BG)
        self._draw_particles(screen, t)

        sw, sh = self.sw, self.sh
        pw = min(PANEL_W, sw - 40)
        px = sw//2 - pw//2

        # ── Fixed header ──────────────────────────────────────────────────────
        pulse     = math.sin(t * 1.8) * 5
        title_col = (int(170 + pulse), 28, 38)
        title_s   = self.f_title.render(
            "SHOP" if self.mode == "in_run" else "UPGRADE SHOP", True, title_col)
        screen.blit(title_s, title_s.get_rect(center=(sw//2, 36)))

        # Coin display
        if self.mode == "in_run":
            run_c  = getattr(player, "coins", 0) if player else 0
            coin_s = self.f_coin.render(f"Run ¢ {run_c}", True, ACCENT_GOLD)
        else:
            coin_s = self.f_coin.render(f"¢ {coins}", True, ACCENT_GOLD)
        screen.blit(coin_s, (sw - coin_s.get_width() - 20, 12))

        pygame.draw.line(screen, PANEL_BOR, (30, 64), (sw - 30, 64), 1)

        # Flash message
        if self._msg_t > 0:
            alpha = min(255, int(self._msg_t * 130))
            ms    = self.f_desc.render(self._msg, True, ACCENT_GOLD)
            ms.set_alpha(alpha)
            screen.blit(ms, ms.get_rect(center=(sw//2, 78)))

        # ── Scrollable content area ───────────────────────────────────────────
        content_top    = 90
        content_bottom = sh - 60
        view_h         = content_bottom - content_top

        # Render content to a tall surface
        content_surf_h = max(view_h, 2000)   # generous; trimmed by clip
        content_surf   = pygame.Surface((sw, content_surf_h), pygame.SRCALPHA)

        self._buy_rects.clear()
        cy = 0

        if self.mode == "lobby":
            cy = self._draw_section_surf(
                content_surf, "PERMANENT UPGRADES", POWERUPS,
                data.get("powerups", {}), coins, px, pw, cy, "stat")
        else:
            cy = self._draw_abilities_surf(
                content_surf, player, px, pw, cy)

        self._content_h = cy
        # Clamp scroll
        max_scroll = max(0, cy - view_h)
        self._scroll_y = min(self._scroll_y, max_scroll)

        # Blit the visible slice
        clip_rect = pygame.Rect(0, content_top, sw, view_h)
        screen.set_clip(clip_rect)
        screen.blit(content_surf, (0, content_top - self._scroll_y))
        screen.set_clip(None)

        # Scroll indicator
        if cy > view_h:
            self._draw_scrollbar(screen, content_top, view_h, cy)

        # ── Fixed back button ─────────────────────────────────────────────────
        self._draw_back_btn(screen, mp=pygame.mouse.get_pos())

        hint = self.f_tiny.render("↑↓ / scroll  ·  ESC back", True, LOCKED)
        screen.blit(hint, hint.get_rect(center=(sw//2, sh - 56)))

        screen.blit(self._scanlines, (0, 0))

    def _draw_section_surf(self, surf, title, catalogue, levels, coins, px, pw, cy, kind):
        """Draw a section (header + items) onto the content surface."""
        # Section header
        pygame.draw.line(surf, SECTION_COL, (px, cy+12), (px+pw, cy+12), 1)
        ts = self.f_sec.render(title, True, SECTION_COL)
        bg = pygame.Surface((ts.get_width()+16, ts.get_height()+4), pygame.SRCALPHA)
        bg.fill((8, 5, 12, 240))
        surf.blit(bg, (px+14, cy))
        surf.blit(ts, (px+22, cy+2))
        cy += HEADER_H

        for key, pu in catalogue.items():
            level = levels.get(key, 0)
            maxed = level >= pu["max_level"]
            box   = pygame.Rect(px, cy, pw, ITEM_H - 4)

            pygame.draw.rect(surf, PANEL_BG,  box, border_radius=6)
            pygame.draw.rect(surf, PANEL_BOR, box, 1, border_radius=6)

            # Icon
            ic_col = pu["icon_color"]
            pygame.draw.circle(surf, ic_col, (px+24, box.centery), 10)
            if level > 0:
                pygame.draw.circle(surf, (255,255,255), (px+24, box.centery), 10, 2)

            # Text
            name_s = self.f_name.render(pu["name"], True, TEXT)
            surf.blit(name_s, (px+42, cy+6))
            desc_s = self.f_desc.render(pu["desc"], True, DIM)
            surf.blit(desc_s, (px+42, cy+24))

            # Level pips
            for j in range(pu["max_level"]):
                col = ic_col if j < level else (35, 28, 42)
                pygame.draw.rect(surf, col, (px+42 + j*18, cy+42, 14, 4), border_radius=2)

            # Buy button
            bw2, bh2 = 100, 28
            btn_r = pygame.Rect(px+pw-bw2-10, box.centery-bh2//2, bw2, bh2)
            if maxed:
                pygame.draw.rect(surf, (18,44,22), btn_r, border_radius=4)
                pygame.draw.rect(surf, (38,120,55), btn_r, 1, border_radius=4)
                ms = self.f_tiny.render("MAXED", True, (55,180,75))
                surf.blit(ms, ms.get_rect(center=btn_r.center))
            else:
                cost    = pu["cost"][level]
                can_buy = coins >= cost
                brd     = ACCENT_GOLD if can_buy else (70,48,82)
                tc      = ACCENT_GOLD if can_buy else LOCKED
                pygame.draw.rect(surf, BTN_N, btn_r, border_radius=4)
                pygame.draw.rect(surf, brd,   btn_r, 1, border_radius=4)
                cs = self.f_tiny.render(f"Buy {cost}¢", True, tc)
                surf.blit(cs, cs.get_rect(center=btn_r.center))
                # Register click rect in screen coords
                # content surf blitted at y=90-scroll_y, btn_r.y is in surf space
                screen_rect = pygame.Rect(
                    btn_r.x, btn_r.y + 90 - self._scroll_y,
                    btn_r.width, btn_r.height)
                self._buy_rects[key] = screen_rect

            cy += ITEM_H
        return cy

    def _draw_abilities_surf(self, surf, player, px, pw, cy):
        """Draw the in-run ability pool."""
        run_coins = getattr(player, "coins", 0) if player else 0

        # Header
        pygame.draw.line(surf, SECTION_COL, (px, cy+12), (px+pw, cy+12), 1)
        ts = self.f_sec.render("ABILITIES  ·  THIS RUN ONLY", True, SECTION_COL)
        bg = pygame.Surface((ts.get_width()+16, ts.get_height()+4), pygame.SRCALPHA)
        bg.fill((8, 5, 12, 240))
        surf.blit(bg, (px+14, cy))
        surf.blit(ts, (px+22, cy+2))
        cy += HEADER_H

        # Subtitle
        sub = self.f_tiny.render(
            "Abilities reset every run. Buy here, use keys in combat.", True, DIM)
        surf.blit(sub, (px+4, cy))
        cy += 18

        if not self.ability_pool:
            ns = self.f_desc.render("No abilities available this run.", True, DIM)
            surf.blit(ns, (px+8, cy+10))
            return cy + 40

        for ab_id in self.ability_pool:
            defn    = ABILITY_DEFS[ab_id]
            bought  = self._bought_this_run.get(ab_id, False)
            cost    = ABILITY_COSTS[ab_id]
            can_buy = (not bought) and run_coins >= cost
            box     = pygame.Rect(px, cy, pw, ITEM_H - 4)

            pygame.draw.rect(surf, PANEL_BG, box, border_radius=6)
            border_col = (30, 90, 50) if bought else PANEL_BOR
            pygame.draw.rect(surf, border_col, box, 1, border_radius=6)

            # Icon
            ic_col = defn["icon_color"]
            pygame.draw.circle(surf, ic_col, (px+24, box.centery), 10)
            if bought:
                pygame.draw.circle(surf, (255,255,255), (px+24, box.centery), 10, 2)

            # Key badge
            key_s = self.f_sec.render(f"[{defn['key']}]", True, ic_col)
            surf.blit(key_s, (px+42, cy+6))
            kw = key_s.get_width() + 8

            name_s = self.f_name.render(defn["name"], True, TEXT)
            surf.blit(name_s, (px+42+kw, cy+6))

            desc_s = self.f_desc.render(defn["desc"], True, DIM)
            surf.blit(desc_s, (px+42, cy+26))

            cd_s = self.f_tiny.render(f"CD: {defn['cooldown']:.0f}s", True, DIM)
            surf.blit(cd_s, (px+42, cy+42))

            # Buy button
            bw2, bh2 = 100, 28
            btn_r = pygame.Rect(px+pw-bw2-10, box.centery-bh2//2, bw2, bh2)
            if bought:
                pygame.draw.rect(surf, (18,44,22), btn_r, border_radius=4)
                pygame.draw.rect(surf, (38,120,55), btn_r, 1, border_radius=4)
                ok_s = self.f_tiny.render("ACTIVE", True, (55,180,75))
                surf.blit(ok_s, ok_s.get_rect(center=btn_r.center))
            else:
                brd = ACCENT_GOLD if can_buy else (70,48,82)
                tc  = ACCENT_GOLD if can_buy else LOCKED
                pygame.draw.rect(surf, BTN_N, btn_r, border_radius=4)
                pygame.draw.rect(surf, brd,   btn_r, 1, border_radius=4)
                cs = self.f_tiny.render(f"Buy {cost}¢", True, tc)
                surf.blit(cs, cs.get_rect(center=btn_r.center))
                # Screen-space rect
                screen_rect = pygame.Rect(
                    btn_r.x, btn_r.y + 90 - self._scroll_y,
                    btn_r.width, btn_r.height)
                self._buy_rects[ab_id] = screen_rect

            cy += ITEM_H
        return cy

    def _draw_scrollbar(self, screen, top, view_h, content_h):
        """Thin scrollbar on right edge."""
        ratio    = view_h / content_h
        bar_h    = max(30, int(view_h * ratio))
        bar_y    = top + int((self._scroll_y / content_h) * view_h)
        bar_rect = pygame.Rect(self.sw - 6, bar_y, 4, bar_h)
        pygame.draw.rect(screen, (80, 40, 70), bar_rect, border_radius=2)

    def _draw_back_btn(self, screen, mp):
        hov = self._btn_back.collidepoint(mp)
        bg  = BTN_H if hov else BTN_N
        pygame.draw.rect(screen, bg,       self._btn_back, border_radius=6)
        pygame.draw.rect(screen, BTN_BOR,  self._btn_back, 2, border_radius=6)
        ls = self.f_btn.render("◀  BACK", True, TEXT if hov else DIM)
        screen.blit(ls, ls.get_rect(center=self._btn_back.center))

    def _draw_particles(self, screen, t):
        import random
        rng = random.Random(42)
        for i in range(35):
            x = (rng.randint(0, self.sw) + int(t * rng.uniform(4,16))) % self.sw
            y = (rng.randint(0, self.sh) + int(t * rng.uniform(2, 9))) % self.sh
            a = int(45 + 30 * math.sin(t * 1.3 + i))
            col = rng.choice([ACCENT_RED, ACCENT_PUR, (50,30,70)])
            s = pygame.Surface((3, 3), pygame.SRCALPHA)
            pygame.draw.circle(s, (*col, a), (1,1), 1)
            screen.blit(s, (x, y))
