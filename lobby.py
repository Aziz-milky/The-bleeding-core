# lobby.py  –  The Bleeding Core  |  Meta-progression lobby
#
# Layout:
#   Left panel   – Leaderboard (top runs, scrollable)
#   Right panel  – Placeholder stalls: Shop & Crafting Table (locked)
#   Bottom bar   – [ENTER RUN]  [QUIT]  buttons
#
# Aesthetic: deep dark background, blood-red & purple accents,
#            glitch scanlines, pulsing title.

import pygame
import math
import random
from leaderboard import load_leaderboard, format_time
import save_data as sd

# ── Palette ───────────────────────────────────────────────────────────────────
BG_COLOR        = (8,   5,  12)
PANEL_BG        = (16,  10,  22)
PANEL_BORDER    = (80,  20,  40)
ACCENT_RED      = (200, 30,  40)
ACCENT_PURPLE   = (120, 40, 180)
ACCENT_GOLD     = (255, 200,  60)
ACCENT_CYAN     = ( 40, 200, 220)
TEXT_COLOR      = (220, 210, 230)
LABEL_COLOR     = (130, 110, 150)
DIVIDER_COLOR   = ( 50,  30,  55)
LOCKED_BG       = ( 20,  12,  28)
LOCKED_BORDER   = ( 55,  25,  65)
LOCKED_TEXT     = ( 80,  55,  90)
SCANLINE_ALPHA  = 18
BTN_NORMAL      = ( 28,  16,  36)
BTN_HOVER       = ( 55,  20,  50)
BTN_BORDER      = (160,  30,  60)

RANK_COLORS = [
    (255, 200,  60),   # 1st  – gold
    (200, 200, 210),   # 2nd  – silver
    (200, 120,  50),   # 3rd  – bronze
]
END_LABELS = {
    "victory": ("[VICTORY]", ( 60, 220, 110)),
    "died":    ("[DIED]",    (200,  40,  50)),
    "escaped": ("[JACK OUT]",(  80, 160, 255)),
}
END_DEFAULT = ("[ENDED]",  (160, 150, 170))

MARGIN       = 28
PANEL_GAP    = 18
BOARD_ROWS   = 8     # visible rows without scrolling
ROW_H        = 46


# ── Button helper ─────────────────────────────────────────────────────────────
class _Button:
    def __init__(self, rect, label, accent=BTN_BORDER):
        self.rect   = pygame.Rect(rect)
        self.label  = label
        self.accent = accent
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, screen, font):
        bg  = BTN_HOVER if self.hovered else BTN_NORMAL
        pygame.draw.rect(screen, bg,         self.rect, border_radius=6)
        pygame.draw.rect(screen, self.accent, self.rect, 2, border_radius=6)
        surf = font.render(self.label, True,
                           TEXT_COLOR if self.hovered else LABEL_COLOR)
        screen.blit(surf, surf.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos))


# ── Main lobby class ──────────────────────────────────────────────────────────
class Lobby:
    def __init__(self, screen_w: int, screen_h: int):
        self.sw = screen_w
        self.sh = screen_h

        # ── Fonts
        self.f_title   = pygame.font.Font(None, 64)
        self.f_sub     = pygame.font.Font(None, 26)
        self.f_head    = pygame.font.Font(None, 30)
        self.f_stat    = pygame.font.Font(None, 24)
        self.f_small   = pygame.font.Font(None, 20)
        self.f_btn     = pygame.font.Font(None, 32)
        self.f_rank    = pygame.font.Font(None, 28)
        self.f_lock    = pygame.font.Font(None, 48)

        # ── Scanline surface (pre-baked)
        self._scanlines = self._make_scanlines(screen_w, screen_h)

        # ── Particle field (background glitch dots)
        random.seed(42)
        self._particles = [
            [random.randint(0, screen_w), random.randint(0, screen_h),
             random.uniform(0.05, 0.4), random.choice([ACCENT_RED, ACCENT_PURPLE,
                                                        (60, 40, 80)])]
            for _ in range(60)
        ]

        # ── Layout geometry
        self._layout()

        # ── Buttons
        bw, bh = 220, 50
        bot_y  = self.sh - MARGIN - bh
        cx     = self.sw // 2
        self._btn_run  = _Button((cx - bw - 12, bot_y, bw, bh),
                                  "▶  ENTER RUN", ACCENT_RED)
        self._btn_quit = _Button((cx + 12,       bot_y, bw, bh),
                                  "✕  QUIT",      PANEL_BORDER)
        # shop button rect is computed dynamically inside _draw_stalls
        self._shop_btn_rect = None
        self._board     = []
        self._scroll    = 0      # first visible row index
        self._last_score= None   # score of just-finished run (highlight it)

        self.refresh()

    # ── geometry ──────────────────────────────────────────────────────────────
    def _layout(self):
        top     = 120          # below title
        bot     = self.sh - 90 # above button bar
        h       = bot - top

        # left 60 % → leaderboard,  right 40 % → stalls
        board_w  = int((self.sw - MARGIN*2 - PANEL_GAP) * 0.60)
        stall_w  = self.sw - MARGIN*2 - PANEL_GAP - board_w

        self._board_rect = pygame.Rect(MARGIN, top, board_w, h)
        self._stall_rect = pygame.Rect(MARGIN + board_w + PANEL_GAP, top,
                                        stall_w, h)

    # ── scanlines ─────────────────────────────────────────────────────────────
    @staticmethod
    def _make_scanlines(w, h):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 2):
            pygame.draw.line(surf, (0, 0, 0, SCANLINE_ALPHA), (0, y), (w, y))
        return surf

    # ── public API ────────────────────────────────────────────────────────────
    def refresh(self, last_score: int = None):
        self._board      = load_leaderboard()
        self._last_score = last_score
        self._scroll     = 0

    def run(self, screen: pygame.Surface, clock: pygame.time.Clock) -> str:
        """
        Blocking loop.  Returns  "play" | "shop" | "quit".
        """
        while True:
            dt        = clock.tick(60) / 1000.0
            mouse_pos = pygame.mouse.get_pos()
            t         = pygame.time.get_ticks() / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "quit"
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        return "play"
                    # scroll board with arrow keys
                    if event.key == pygame.K_DOWN:
                        self._scroll = min(self._scroll + 1,
                                          max(0, len(self._board) - BOARD_ROWS))
                    if event.key == pygame.K_UP:
                        self._scroll = max(0, self._scroll - 1)

                if event.type == pygame.MOUSEWHEEL:
                    if self._board_rect.collidepoint(mouse_pos):
                        self._scroll -= event.y
                        self._scroll = max(
                            0, min(self._scroll,
                                   max(0, len(self._board) - BOARD_ROWS)))

                if self._btn_run.clicked(event):
                    return "play"
                if self._btn_quit.clicked(event):
                    return "quit"

                # Shop stall click
                if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                        and self._shop_btn_rect is not None
                        and self._shop_btn_rect.collidepoint(event.pos)):
                    return "shop"

            self._btn_run.update(mouse_pos)
            self._btn_quit.update(mouse_pos)

            self._draw(screen, t)
            pygame.display.flip()

    # ── drawing ───────────────────────────────────────────────────────────────
    def _draw(self, screen: pygame.Surface, t: float):
        screen.fill(BG_COLOR)
        self._draw_particles(screen, t)
        self._draw_title(screen, t)
        self._draw_board(screen, t)
        self._draw_stalls(screen, t)
        self._draw_buttons(screen)
        screen.blit(self._scanlines, (0, 0))

    # ── particles ─────────────────────────────────────────────────────────────
    def _draw_particles(self, screen, t):
        for p in self._particles:
            p[0] += p[2]
            if p[0] > self.sw:
                p[0] = 0
            a = int(60 + 40 * math.sin(t * 1.5 + p[1] * 0.01))
            r  = 1
            s  = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p[3], a), (r, r), r)
            screen.blit(s, (int(p[0]), int(p[1])))

    # ── title ─────────────────────────────────────────────────────────────────
    def _draw_title(self, screen, t):
        # Pulsing glow
        glow_a = int(140 + 80 * math.sin(t * 1.8))
        gs = self.f_title.render("THE BLEEDING CORE", True, (*ACCENT_RED, glow_a))
        gs_surf = pygame.Surface(gs.get_size(), pygame.SRCALPHA)
        gs_surf.blit(gs, (0, 0))

        title_surf = self.f_title.render("THE BLEEDING CORE", True, TEXT_COLOR)
        cx = self.sw // 2
        screen.blit(title_surf, title_surf.get_rect(center=(cx, 55)))

        sub = self.f_sub.render("M E T A - P R O G R E S S I O N   L O B B Y",
                                 True, LABEL_COLOR)
        screen.blit(sub, sub.get_rect(center=(cx, 90)))

        # Coins balance (top-right)
        coins     = sd.get_coins()
        coin_surf = self.f_head.render(f"Coins: {coins}", True, ACCENT_GOLD)
        screen.blit(coin_surf, (self.sw - coin_surf.get_width() - MARGIN, 18))

        # Thin horizontal rule under title
        pygame.draw.line(screen, PANEL_BORDER,
                         (MARGIN, 108), (self.sw - MARGIN, 108), 1)

    # ── leaderboard panel ─────────────────────────────────────────────────────
    def _draw_board(self, screen, t):
        r   = self._board_rect
        # Panel background
        pygame.draw.rect(screen, PANEL_BG, r, border_radius=6)
        pygame.draw.rect(screen, PANEL_BORDER, r, 1, border_radius=6)

        # Section header
        head = self.f_head.render("⬛  BEST RUNS  —  LEADERBOARD", True, ACCENT_RED)
        screen.blit(head, (r.x + 16, r.y + 14))

        col_y = r.y + 46
        pygame.draw.line(screen, DIVIDER_COLOR,
                         (r.x + 12, col_y), (r.right - 12, col_y), 1)

        # Column headers
        self._draw_row_header(screen, r, col_y + 6)
        col_y += 26
        pygame.draw.line(screen, DIVIDER_COLOR,
                         (r.x + 12, col_y), (r.right - 12, col_y), 1)

        if not self._board:
            msg = self.f_sub.render("No runs recorded yet.  Go play!", True, LOCKED_TEXT)
            screen.blit(msg, msg.get_rect(center=(r.centerx, r.centery)))
            return

        # Rows
        row_area_top = col_y + 4
        visible      = self._board[self._scroll: self._scroll + BOARD_ROWS]

        for i, entry in enumerate(visible):
            rank  = self._scroll + i + 1
            ry    = row_area_top + i * ROW_H
            is_highlight = (self._last_score is not None
                            and entry["score"] == self._last_score)
            self._draw_board_row(screen, r, rank, entry, ry, is_highlight, t)

        # Scroll hint
        total = len(self._board)
        if total > BOARD_ROWS:
            hint = self.f_small.render(
                f"↑↓ scroll  |  {self._scroll+1}–"
                f"{min(self._scroll+BOARD_ROWS, total)} of {total}",
                True, LOCKED_TEXT)
            screen.blit(hint, hint.get_rect(
                bottomright=(r.right - 10, r.bottom - 6)))

    def _draw_row_header(self, screen, r, y):
        cols = self._col_x(r)
        labels = [("#", False), ("SCORE", False), ("TIME", False),
                  ("KILLS", False), ("DMG OUT", False), ("RESULT", False)]
        for (txt, _), x in zip(labels, cols):
            s = self.f_small.render(txt, True, LABEL_COLOR)
            screen.blit(s, (x, y))

    def _col_x(self, r):
        """Return x positions for the 6 columns inside panel r."""
        x0 = r.x + 10
        w  = r.width - 20
        # proportional widths: rank 6%, score 18%, time 16%, kills 14%, dmg 20%, result 26%
        props = [0.06, 0.18, 0.16, 0.14, 0.20, 0.26]
        xs = []
        cx = x0
        for p in props:
            xs.append(cx)
            cx += int(w * p)
        return xs

    def _draw_board_row(self, screen, r, rank, entry, ry, highlight, t):
        cols = self._col_x(r)

        # Row highlight (just-finished run)
        if highlight:
            a  = int(30 + 20 * math.sin(t * 3))
            hs = pygame.Surface((r.width - 4, ROW_H - 4), pygame.SRCALPHA)
            hs.fill((200, 200, 50, a))
            screen.blit(hs, (r.x + 2, ry))

        # Rank number (colored for top 3)
        rank_col = RANK_COLORS[rank - 1] if rank <= 3 else LABEL_COLOR
        rs = self.f_rank.render(str(rank), True, rank_col)
        screen.blit(rs, (cols[0], ry + 8))

        # Score
        score_s = self.f_stat.render(f"{entry['score']:,}", True, ACCENT_GOLD)
        screen.blit(score_s, (cols[1], ry + 10))

        # Time
        time_s = self.f_stat.render(format_time(entry["time_survived"]),
                                     True, TEXT_COLOR)
        screen.blit(time_s, (cols[2], ry + 10))

        # Kills
        kill_s = self.f_stat.render(str(entry["enemies_killed"]),
                                     True, TEXT_COLOR)
        screen.blit(kill_s, (cols[3], ry + 10))

        # Damage dealt
        dmg_s = self.f_stat.render(str(entry["damage_dealt"]),
                                    True, TEXT_COLOR)
        screen.blit(dmg_s, (cols[4], ry + 10))

        # End result
        label, col = END_LABELS.get(entry["end_reason"], END_DEFAULT)
        end_s = self.f_small.render(label, True, col)
        screen.blit(end_s, (cols[5], ry + 13))

        # Row divider
        pygame.draw.line(screen, DIVIDER_COLOR,
                         (r.x + 10, ry + ROW_H - 2),
                         (r.right - 10, ry + ROW_H - 2), 1)

    # ── stalls panel ──────────────────────────────────────────────────────────
    def _draw_stalls(self, screen, t):
        r   = self._stall_rect
        pygame.draw.rect(screen, PANEL_BG, r, border_radius=6)
        pygame.draw.rect(screen, PANEL_BORDER, r, 1, border_radius=6)

        head = self.f_head.render("⬛  LOBBY STALLS", True, ACCENT_PURPLE)
        screen.blit(head, (r.x + 16, r.y + 14))

        pygame.draw.line(screen, DIVIDER_COLOR,
                         (r.x + 12, r.y + 46), (r.right - 12, r.y + 46), 1)

        stall_h = (r.height - 60) // 2
        sw_inner = r.width - 24

        # ── SHOP stall (UNLOCKED & clickable) ─────────────────────────────────
        shop_y  = r.y + 58
        shop_r  = pygame.Rect(r.x + 12, shop_y, sw_inner, stall_h - 12)
        hovered = shop_r.collidepoint(pygame.mouse.get_pos())
        bg_col  = (28, 14, 34) if hovered else (18, 8, 24)
        brd_col = ACCENT_GOLD  if hovered else ACCENT_RED
        pygame.draw.rect(screen, bg_col,  shop_r, border_radius=6)
        pygame.draw.rect(screen, brd_col, shop_r, 2, border_radius=6)

        shop_head = self.f_sub.render("🛒  SHOP", True, ACCENT_RED)
        screen.blit(shop_head, (shop_r.x + 14, shop_r.y + 10))

        coins     = sd.get_coins()
        coin_line = self.f_small.render(f"Coins available: {coins}", True, ACCENT_GOLD)
        screen.blit(coin_line, (shop_r.x + 14, shop_r.y + 34))

        desc_lines = ["Buy permanent upgrades", "between runs."]
        for i, line in enumerate(desc_lines):
            ls = self.f_small.render(line, True, LABEL_COLOR)
            screen.blit(ls, (shop_r.x + 14, shop_r.y + 56 + i * 18))

        # Enter prompt (bottom of stall)
        enter_col = TEXT_COLOR if hovered else LABEL_COLOR
        enter_s   = self.f_small.render("[ CLICK TO OPEN ]", True, enter_col)
        screen.blit(enter_s, enter_s.get_rect(
            midbottom=(shop_r.centerx, shop_r.bottom - 8)))

        self._shop_btn_rect = shop_r   # register for click detection in run()

        # ── CRAFTING TABLE stall (still locked) ───────────────────────────────
        craft_y = r.y + 58 + stall_h + 12
        craft_r = pygame.Rect(r.x + 12, craft_y, sw_inner, stall_h - 12)
        self._draw_locked_stall(screen, craft_r,
                                "⚙  CRAFTING TABLE",
                                "Combine parts\nto forge new\nweapons & relics.",
                                ACCENT_CYAN, t)

    def _draw_locked_stall(self, screen, sr, label, desc, accent, t):
        # Background
        pygame.draw.rect(screen, LOCKED_BG, sr, border_radius=6)

        # Animated dashed border
        dash_offset = int(t * 20) % 16
        self._draw_dashed_rect(screen, sr, LOCKED_BORDER, dash_offset)

        # "COMING SOON" label at top
        head = self.f_sub.render(label, True, accent)
        screen.blit(head, (sr.x + 14, sr.y + 10))

        # Lock icon (pulsing)
        lock_a = int(160 + 80 * math.sin(t * 2.0))
        lock_s = self.f_lock.render("🔒", True,
                                    (*LOCKED_TEXT[:3], lock_a)
                                    if len(LOCKED_TEXT) == 4 else LOCKED_TEXT)
        screen.blit(lock_s, lock_s.get_rect(center=(sr.centerx, sr.centery - 10)))

        # Description (multi-line)
        lines = desc.split("\n")
        for i, line in enumerate(lines):
            ls = self.f_small.render(line, True, LOCKED_TEXT)
            screen.blit(ls, ls.get_rect(
                center=(sr.centerx, sr.centery + 28 + i * 18)))

        # "UNLOCKED IN FUTURE UPDATE" footer
        ft = self.f_small.render("— unlocked in a future update —", True,
                                  (60, 40, 70))
        screen.blit(ft, ft.get_rect(midbottom=(sr.centerx, sr.bottom - 8)))

    @staticmethod
    def _draw_dashed_rect(screen, rect, color, offset):
        dash, gap = 8, 8
        period    = dash + gap
        points    = []
        # top
        for x in range(rect.left, rect.right, period):
            points.append((x + offset % period, rect.top,
                           min(x + offset % period + dash, rect.right), rect.top))
        # bottom
        for x in range(rect.left, rect.right, period):
            points.append((x + offset % period, rect.bottom,
                           min(x + offset % period + dash, rect.right), rect.bottom))
        # left
        for y in range(rect.top, rect.bottom, period):
            points.append((rect.left, y + offset % period,
                           rect.left, min(y + offset % period + dash, rect.bottom)))
        # right
        for y in range(rect.top, rect.bottom, period):
            points.append((rect.right, y + offset % period,
                           rect.right, min(y + offset % period + dash, rect.bottom)))
        for x1, y1, x2, y2 in points:
            pygame.draw.line(screen, color, (x1, y1), (x2, y2), 1)

    # ── buttons ───────────────────────────────────────────────────────────────
    def _draw_buttons(self, screen):
        self._btn_run.draw(screen, self.f_btn)
        self._btn_quit.draw(screen, self.f_btn)

        hint = self.f_small.render(
            "ENTER / SPACE  →  start run     ESC  →  quit", True, LOCKED_TEXT)
        screen.blit(hint, hint.get_rect(
            center=(self.sw // 2, self._btn_run.rect.top - 14)))
