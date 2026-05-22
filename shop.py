# shop.py — Upgrade Shop (lobby + in-run shop rooms)
import pygame
import math
from powerups import POWERUPS, ABILITY_SHOP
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
SCANLINE_A  = 16
DIVIDER_COL = (50,  30,  55)
SECTION_COL = (90,  35,  70)

# Liberation Mono via SysFont
def _f(size, bold=False):
    try:    return pygame.font.SysFont("liberationmono", size, bold=bold)
    except: return pygame.font.Font(None, size)


class _Btn:
    def __init__(self, rect, label, accent=BTN_BOR):
        self.rect    = pygame.Rect(rect)
        self.label   = label
        self.accent  = accent
        self.hovered = False

    def update(self, mp): self.hovered = self.rect.collidepoint(mp)

    def draw(self, screen, font):
        bg = BTN_H if self.hovered else BTN_N
        pygame.draw.rect(screen, bg,       self.rect, border_radius=6)
        pygame.draw.rect(screen, self.accent, self.rect, 2, border_radius=6)
        s = font.render(self.label, True, TEXT if self.hovered else DIM)
        screen.blit(s, s.get_rect(center=self.rect.center))

    def clicked(self, ev):
        return (ev.type == pygame.MOUSEBUTTONDOWN
                and ev.button == 1
                and self.rect.collidepoint(ev.pos))


class Shop:
    """
    Unified shop screen.
    mode="lobby"   — shows stats + abilities, Back → lobby
    mode="in_run"  — shows stats + abilities, Back → gameplay; player passed in
    """
    ITEM_H    = 84
    PANEL_W   = 680

    def __init__(self, sw: int, sh: int, mode: str = "lobby",
                 ability_pool: list = None):
        self.sw, self.sh  = sw, sh
        self.mode         = mode
        self.ability_pool = ability_pool or []

        self.f_title = _f(52, bold=True)
        self.f_sec   = _f(18, bold=True)
        self.f_name  = _f(16, bold=True)
        self.f_desc  = _f(13)
        self.f_btn   = _f(15, bold=True)
        self.f_coin  = _f(18, bold=True)
        self.f_key   = _f(13)

        self._msg        = ""
        self._msg_t      = 0.0
        self._player_ref = None
        self._scanlines = self._make_scanlines(sw, sh)

        bw, bh = 220, 44
        self._btn_back = _Btn(
            (sw//2 - bw//2, sh - 62, bw, bh),
            "◀  BACK",
            PANEL_BOR,
        )
        self._buy_rects: dict = {}   # key -> Rect

    @staticmethod
    def _make_scanlines(w, h):
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 2):
            pygame.draw.line(s, (0, 0, 0, SCANLINE_A), (0, y), (w, y))
        return s

    # ── public ────────────────────────────────────────────────────────────────
    def run(self, screen, clock, player=None):
        """Run the shop loop. player is passed only in in-run mode."""
        self._player_ref = player
        while True:
            dt          = clock.tick(60) / 1000.0
            self._msg_t = max(0.0, self._msg_t - dt)
            t           = pygame.time.get_ticks() / 1000.0
            mp          = pygame.mouse.get_pos()

            data    = sd.load()
            coins   = (player.coins
                       if (self.mode == "in_run" and player is not None)
                       else data["coins"])
            st_lvls = data.get("powerups", {})
            ab_lvls = data.get("abilities", {})

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return "quit"
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    return "back"
                if self._btn_back.clicked(ev):
                    return "back"
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    for key, rect in self._buy_rects.items():
                        if rect.collidepoint(ev.pos):
                            self._purchase(key, player)
                            break

            self._btn_back.update(mp)
            self._draw(screen, t, coins, st_lvls, ab_lvls)
            pygame.display.flip()

    # ── purchase ──────────────────────────────────────────────────────────────
    def _purchase(self, key: str, player=None):
        data     = sd.load()
        is_inrun = self.mode == "in_run" and player is not None
        coins    = player.coins if is_inrun else data["coins"]
        is_ab    = key in ABILITY_SHOP
        catalogue = ABILITY_SHOP if is_ab else POWERUPS
        lvl_key   = "abilities" if is_ab else "powerups"
        pu      = catalogue[key]
        level   = data[lvl_key].get(key, 0)

        if level >= pu["max_level"]:
            self._flash("Already maxed!")
            return
        cost = pu["cost"][level]
        if coins < cost:
            self._flash(f"Need {cost}¢ — only have {coins}¢")
            return

        if is_inrun:
            player.coins -= cost
        else:
            data["coins"] -= cost
            if not is_ab:
                data[lvl_key][key] = level + 1
            sd.save(data)

        # Ability: apply immediately to player this run only (not persisted)
        if is_ab and player is not None:
            from abilities import AbilityInstance
            if not hasattr(player, "abilities"):
                player.abilities = []
            if not any(a.id == key for a in player.abilities):
                player.abilities.append(AbilityInstance(key))

        self._flash(f"Purchased {pu['name']}!")

    def _flash(self, msg: str):
        self._msg   = msg
        self._msg_t = 2.5

    # ── draw ──────────────────────────────────────────────────────────────────
    def _draw(self, screen, t, coins, st_lvls, ab_lvls):
        screen.fill(BG)
        self._draw_particles(screen, t)

        # Title
        pulse     = math.sin(t * 1.8) * 6
        title_col = (int(175 + pulse), 28, 38)
        title_s   = self.f_title.render("UPGRADE SHOP", True, title_col)
        screen.blit(title_s, title_s.get_rect(center=(self.sw//2, 46)))

        # Coins
        coin_s = self.f_coin.render(f"¢ {coins}", True, ACCENT_GOLD)
        screen.blit(coin_s, (self.sw - coin_s.get_width() - 24, 14))

        pygame.draw.line(screen, PANEL_BOR, (36, 80), (self.sw - 36, 80), 1)

        # Flash msg
        if self._msg_t > 0:
            alpha = min(255, int(self._msg_t * 130))
            ms    = self.f_desc.render(self._msg, True, ACCENT_GOLD)
            ms.set_alpha(alpha)
            screen.blit(ms, ms.get_rect(center=(self.sw//2, 100)))

        px  = self.sw//2 - self.PANEL_W//2
        self._buy_rects.clear()

        y = 118
        if self.mode == "lobby":
            y = self._draw_section(screen, "STAT UPGRADES", POWERUPS, st_lvls, coins, px, y, "powerups")
        else:
            pool_catalogue = {k: v for k, v in ABILITY_SHOP.items()
                              if k in self.ability_pool}
            owned = {a.id for a in getattr(self._player_ref, "abilities", [])}
            pseudo_lvls = {k: (1 if k in owned else 0) for k in pool_catalogue}
            y = self._draw_section(screen, "ABILITIES  (3 this run)", pool_catalogue,
                                   pseudo_lvls, coins, px, y, "abilities")

        self._btn_back.draw(screen, self.f_btn)
        hint = self.f_key.render("ESC → back", True, LOCKED)
        screen.blit(hint, hint.get_rect(center=(self.sw//2, self._btn_back.rect.top - 12)))
        screen.blit(self._scanlines, (0, 0))

    def _draw_section(self, screen, title: str, catalogue: dict,
                       levels: dict, coins: int, px: int, y: int, lvl_key: str) -> int:
        # Section header
        pygame.draw.line(screen, SECTION_COL, (px, y+10), (px + self.PANEL_W, y+10), 1)
        ts = self.f_sec.render(title, True, SECTION_COL)
        bg = pygame.Surface((ts.get_width()+16, ts.get_height()+4), pygame.SRCALPHA)
        bg.fill((8, 5, 12, 255))
        screen.blit(bg, (px + 16, y))
        screen.blit(ts, (px + 24, y + 2))
        y += 24

        for key, pu in catalogue.items():
            level = levels.get(key, 0)
            maxed = level >= pu["max_level"]
            box   = pygame.Rect(px, y, self.PANEL_W, self.ITEM_H - 6)

            pygame.draw.rect(screen, PANEL_BG,  box, border_radius=6)
            pygame.draw.rect(screen, PANEL_BOR, box, 1, border_radius=6)

            # Icon dot
            ic_col = pu["icon_color"]
            pygame.draw.circle(screen, ic_col, (px+28, box.centery), 12)
            if level > 0:
                pygame.draw.circle(screen, (255,255,255), (px+28, box.centery), 12, 2)

            # Key hint for abilities
            key_hint = pu.get("key_hint", "")
            if key_hint:
                kh_s = self.f_key.render(key_hint, True, ic_col)
                screen.blit(kh_s, (px+48, y+4))
                name_s = self.f_name.render(pu["name"], True, TEXT)
                screen.blit(name_s, (px+48 + kh_s.get_width() + 6, y+4))
            else:
                name_s = self.f_name.render(pu["name"], True, TEXT)
                screen.blit(name_s, (px+48, y+4))

            desc_s = self.f_desc.render(pu["desc"], True, DIM)
            screen.blit(desc_s, (px+48, y+24))

            # Level pips
            pip_x = px + 48
            pip_y = y + 44
            for j in range(pu["max_level"]):
                col = ic_col if j < level else (35, 28, 42)
                pygame.draw.rect(screen, col, (pip_x + j*20, pip_y, 16, 5), border_radius=2)

            # Buy button
            bw2, bh2 = 110, 30
            btn_r = pygame.Rect(px + self.PANEL_W - bw2 - 12, box.centery - bh2//2, bw2, bh2)

            if maxed:
                pygame.draw.rect(screen, (18,44,22), btn_r, border_radius=4)
                pygame.draw.rect(screen, (38,130,55), btn_r, 1, border_radius=4)
                ms = self.f_key.render("MAXED", True, (55,190,80))
                screen.blit(ms, ms.get_rect(center=btn_r.center))
            else:
                cost    = pu["cost"][level]
                can_buy = coins >= cost
                bg_col  = BTN_H if btn_r.collidepoint(pygame.mouse.get_pos()) else BTN_N
                brd_col = ACCENT_GOLD if can_buy else (70,48,82)
                txt_col = ACCENT_GOLD if can_buy else LOCKED
                pygame.draw.rect(screen, bg_col,  btn_r, border_radius=4)
                pygame.draw.rect(screen, brd_col, btn_r, 1, border_radius=4)
                cs = self.f_key.render(f"Buy {cost}¢", True, txt_col)
                screen.blit(cs, cs.get_rect(center=btn_r.center))
                self._buy_rects[key] = btn_r

            y += self.ITEM_H

        return y

    def _draw_particles(self, screen, t):
        import random
        rng = random.Random(42)
        for i in range(40):
            x = (rng.randint(0, self.sw) + int(t * rng.uniform(4, 18))) % self.sw
            y = (rng.randint(0, self.sh) + int(t * rng.uniform(2, 10))) % self.sh
            a = int(50 + 35 * math.sin(t * 1.4 + i))
            col = rng.choice([ACCENT_RED, ACCENT_PUR, (55, 35, 75)])
            s = pygame.Surface((3, 3), pygame.SRCALPHA)
            pygame.draw.circle(s, (*col, a), (1, 1), 1)
            screen.blit(s, (x, y))
