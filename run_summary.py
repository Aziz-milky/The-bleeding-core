# run_summary.py - End-of-run summary screen
import pygame

END_REASON_STYLES = {
    "died": {
        "title":       "YOU DIED",
        "title_color": (200, 30,  30),
        "accent":      (180, 20,  20),
        "subtitle":    "Run terminated — neural link severed",
    },
    "boss_defeated": {
        "title":       "SYSTEM PURGED",
        "title_color": (30,  200, 80),
        "accent":      (20,  160, 60),
        "subtitle":    "The corrupted core has been destroyed",
    },
    "escaped": {
        "title":       "JACK OUT",
        "title_color": (80,  160, 255),
        "accent":      (50,  120, 220),
        "subtitle":    "Debugger successfully extracted from the network",
    },
    # ── Final-boss victory ────────────────────────────────────────────────────
    "victory": {
        "title":       "THE CORE IS DEAD",
        "title_color": (80,  230, 140),
        "accent":      (50,  180, 100),
        "subtitle":    "The Bleeding Core has been silenced. The network is free.",
    },
}

DEFAULT_STYLE = {
    "title":       "RUN OVER",
    "title_color": (200, 200, 200),
    "accent":      (150, 150, 150),
    "subtitle":    "Run complete",
}

BG_COLOR        = (10,  8,   12)
PANEL_COLOR     = (22,  16,  26)
PANEL_BORDER    = (60,  30,  60)
TEXT_COLOR      = (220, 210, 230)
LABEL_COLOR     = (130, 110, 140)
DIVIDER_COLOR   = (50,  35,  55)
HIGHLIGHT_COLOR = (255, 220, 100)
DIM_WHITE       = (180, 170, 190)

PANEL_W         = 520
PANEL_H         = 540
TITLE_FONT_SIZE = 56
STAT_FONT_SIZE  = 26
LABEL_FONT_SIZE = 22
HINT_FONT_SIZE  = 20


class RunSummary:
    def __init__(self, stats, end_reason: str = "died"):
        self.stats      = stats
        self.end_reason = end_reason
        self.style      = END_REASON_STYLES.get(end_reason, DEFAULT_STYLE)
        self._stat_rows = self._build_stat_rows()

    def run(self, screen: pygame.Surface, clock: pygame.time.Clock) -> str:
        title_font  = pygame.font.Font(None, TITLE_FONT_SIZE)
        stat_font   = pygame.font.Font(None, STAT_FONT_SIZE)
        label_font  = pygame.font.Font(None, LABEL_FONT_SIZE)
        hint_font   = pygame.font.Font(None, HINT_FONT_SIZE)
        sub_font    = pygame.font.Font(None, LABEL_FONT_SIZE + 2)

        fade_alpha  = 0
        fade_speed  = 180

        # Victory gets a gold banner flourish
        is_victory  = (self.end_reason == "victory")

        while True:
            dt = clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "quit"
                    if event.key == pygame.K_r:
                        return "restart"

            fade_alpha = min(255, fade_alpha + fade_speed * dt)
            sw, sh     = screen.get_width(), screen.get_height()

            # Background
            bg = pygame.Surface((sw, sh))
            bg.fill(BG_COLOR)
            bg.set_alpha(int(fade_alpha))
            screen.blit(bg, (0, 0))

            # Victory: twinkling particles
            if is_victory:
                self._draw_victory_particles(screen, sw, sh, fade_alpha)

            px = sw // 2 - PANEL_W // 2
            py = sh // 2 - PANEL_H // 2

            panel_surf = pygame.Surface((PANEL_W, PANEL_H), pygame.SRCALPHA)
            panel_surf.fill((*PANEL_COLOR, int(fade_alpha)))
            screen.blit(panel_surf, (px, py))

            # Victory: gold border; death: normal
            if is_victory:
                border_col = (180, 150, 30)
            else:
                border_col = PANEL_BORDER
            pygame.draw.rect(screen, border_col,
                             pygame.Rect(px, py, PANEL_W, PANEL_H), 2, border_radius=6)

            alpha_mod = int(fade_alpha)

            # Title
            title_surf = title_font.render(self.style["title"], True, self.style["title_color"])
            title_surf.set_alpha(alpha_mod)
            screen.blit(title_surf, title_surf.get_rect(center=(sw // 2, py + 55)))

            # Subtitle
            sub_surf = sub_font.render(self.style["subtitle"], True, LABEL_COLOR)
            sub_surf.set_alpha(alpha_mod)
            screen.blit(sub_surf, sub_surf.get_rect(center=(sw // 2, py + 98)))

            # Divider
            div_y = py + 118
            pygame.draw.line(screen, DIVIDER_COLOR,
                             (px + 30, div_y), (px + PANEL_W - 30, div_y), 1)

            # Stat rows
            row_start_y = div_y + 28
            row_h       = 42
            for i, (label, value) in enumerate(self._stat_rows):
                ry = row_start_y + i * row_h
                lbl = label_font.render(label, True, LABEL_COLOR)
                lbl.set_alpha(alpha_mod)
                screen.blit(lbl, (px + 40, ry))
                val = stat_font.render(value, True, HIGHLIGHT_COLOR)
                val.set_alpha(alpha_mod)
                screen.blit(val, val.get_rect(right=px + PANEL_W - 40, top=ry - 1))
                if i < len(self._stat_rows) - 1:
                    pygame.draw.line(screen, DIVIDER_COLOR,
                                     (px + 40, ry + row_h - 6),
                                     (px + PANEL_W - 40, ry + row_h - 6), 1)

            bot_div_y = row_start_y + len(self._stat_rows) * row_h + 4
            pygame.draw.line(screen, DIVIDER_COLOR,
                             (px + 30, bot_div_y), (px + PANEL_W - 30, bot_div_y), 1)

            hint_y = bot_div_y + 22
            r_hint = hint_font.render("[R]  Restart", True, DIM_WHITE)
            e_hint = hint_font.render("[ESC]  Quit",  True, DIM_WHITE)
            r_hint.set_alpha(alpha_mod)
            e_hint.set_alpha(alpha_mod)
            screen.blit(r_hint, r_hint.get_rect(center=(sw // 2 - 90, hint_y)))
            screen.blit(e_hint, e_hint.get_rect(center=(sw // 2 + 90, hint_y)))

            pygame.display.flip()

    def _draw_victory_particles(self, screen, sw, sh, alpha):
        """Cheap gold particle shimmer for the victory screen."""
        import math, random as rnd
        t = pygame.time.get_ticks() / 1000.0
        for i in range(30):
            x = (i * 137 + int(t * 40)) % sw
            y = (i * 97  + int(t * 25)) % sh
            r = 2 + int(math.sin(t * 3 + i) * 1.5)
            a = int(alpha * (0.4 + 0.3 * math.sin(t * 2 + i * 0.7)))
            surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (255, 220, 80, a), (r, r), r)
            screen.blit(surf, (x - r, y - r))

    def _build_stat_rows(self):
        s    = self.stats
        rows = [
            ("Time Survived",  s.formatted_time()),
            ("Enemies Killed", str(s.enemies_killed)),
            ("Damage Dealt",   str(s.damage_dealt)),
            ("Damage Taken",   str(s.damage_taken)),
        ]
        if s.rooms_cleared > 0:
            rows.append(("Rooms Cleared", str(s.rooms_cleared)))
        return rows
