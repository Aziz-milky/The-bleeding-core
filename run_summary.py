# run_summary.py
# Displays the end-of-run summary screen.
#
# HOW TO TRIGGER:
#   summary = RunSummary(stats, end_reason="died")   # or "boss_defeated", "escaped", …
#   action  = summary.run(screen, clock)
#   if action == "restart":
#       game.__init__()
#   elif action == "quit":
#       sys.exit()
#
# Adding a new end_reason is a one-liner in END_REASON_STYLES below.

import pygame

# ── per-reason visual style ───────────────────────────────────────────────────
# Keys are the end_reason strings passed in from game.py.
# Add new entries freely — unknown reasons fall back to the DEFAULT entry.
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
    # ── add more here as needed ───────────────────────────────────────────────
    # "time_limit": { ... },
    # "corruption_overload": { ... },
}

DEFAULT_STYLE = {
    "title":       "RUN OVER",
    "title_color": (200, 200, 200),
    "accent":      (150, 150, 150),
    "subtitle":    "Run complete",
}

# ── colours shared across all styles ─────────────────────────────────────────
BG_COLOR        = (10,  8,   12)
PANEL_COLOR     = (22,  16,  26)
PANEL_BORDER    = (60,  30,  60)
TEXT_COLOR      = (220, 210, 230)
LABEL_COLOR     = (130, 110, 140)
DIVIDER_COLOR   = (50,  35,  55)
HIGHLIGHT_COLOR = (255, 220, 100)
DIM_WHITE       = (180, 170, 190)

# ── layout constants ──────────────────────────────────────────────────────────
PANEL_W         = 520
PANEL_H         = 520
TITLE_FONT_SIZE = 64
STAT_FONT_SIZE  = 26
LABEL_FONT_SIZE = 22
HINT_FONT_SIZE  = 20


class RunSummary:
    """
    Self-contained run summary screen.

    Parameters
    ----------
    stats      : RunStats   — the stats object accumulated during the run
    end_reason : str        — one of the keys in END_REASON_STYLES, or any
                              custom string (falls back to DEFAULT_STYLE)
    """

    def __init__(self, stats, end_reason: str = "died"):
        self.stats      = stats
        self.end_reason = end_reason
        self.style      = END_REASON_STYLES.get(end_reason, DEFAULT_STYLE)

        # ── build the ordered stat rows to display ────────────────────────────
        # Each entry: (label, value_string)
        # Extend this list to surface new RunStats fields automatically.
        self._stat_rows = self._build_stat_rows()

    # ── public interface ──────────────────────────────────────────────────────

    def run(self, screen: pygame.Surface, clock: pygame.time.Clock) -> str:
        """
        Blocking loop — runs until the player presses R or ESC.

        Returns
        -------
        "restart" | "quit"
        """
        title_font  = pygame.font.Font(None, TITLE_FONT_SIZE)
        stat_font   = pygame.font.Font(None, STAT_FONT_SIZE)
        label_font  = pygame.font.Font(None, LABEL_FONT_SIZE)
        hint_font   = pygame.font.Font(None, HINT_FONT_SIZE)
        sub_font    = pygame.font.Font(None, LABEL_FONT_SIZE + 2)

        fade_alpha  = 0          # fade-in from black
        fade_speed  = 180        # alpha units per second

        while True:
            dt = clock.tick(60) / 1000.0

            # ── events ────────────────────────────────────────────────────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "quit"
                    if event.key == pygame.K_r:
                        return "restart"

            # ── fade in ───────────────────────────────────────────────────────
            fade_alpha = min(255, fade_alpha + fade_speed * dt)

            # ── draw ──────────────────────────────────────────────────────────
            sw, sh = screen.get_width(), screen.get_height()

            # Background
            bg = pygame.Surface((sw, sh))
            bg.fill(BG_COLOR)
            bg.set_alpha(int(fade_alpha))
            screen.blit(bg, (0, 0))

            # Panel
            px = sw // 2 - PANEL_W // 2
            py = sh // 2 - PANEL_H // 2
            panel_surf = pygame.Surface((PANEL_W, PANEL_H), pygame.SRCALPHA)
            panel_surf.fill((*PANEL_COLOR, int(fade_alpha)))
            screen.blit(panel_surf, (px, py))
            pygame.draw.rect(screen, PANEL_BORDER,
                             pygame.Rect(px, py, PANEL_W, PANEL_H), 2, border_radius=6)

            alpha_mod = int(fade_alpha)  # reuse for text surfaces

            # Title
            title_surf = title_font.render(
                self.style["title"], True, self.style["title_color"])
            title_surf.set_alpha(alpha_mod)
            screen.blit(title_surf,
                        title_surf.get_rect(center=(sw // 2, py + 60)))

            # Subtitle
            sub_surf = sub_font.render(
                self.style["subtitle"], True, LABEL_COLOR)
            sub_surf.set_alpha(alpha_mod)
            screen.blit(sub_surf,
                        sub_surf.get_rect(center=(sw // 2, py + 105)))

            # Divider
            div_y = py + 125
            pygame.draw.line(screen, DIVIDER_COLOR,
                             (px + 30, div_y), (px + PANEL_W - 30, div_y), 1)

            # Stat rows
            row_start_y = div_y + 28
            row_h       = 42
            for i, (label, value) in enumerate(self._stat_rows):
                ry = row_start_y + i * row_h

                # Label (left-aligned)
                lbl = label_font.render(label, True, LABEL_COLOR)
                lbl.set_alpha(alpha_mod)
                screen.blit(lbl, (px + 40, ry))

                # Value (right-aligned, highlighted)
                val = stat_font.render(value, True, HIGHLIGHT_COLOR)
                val.set_alpha(alpha_mod)
                screen.blit(val, val.get_rect(right=px + PANEL_W - 40, top=ry - 1))

                # Subtle row divider
                if i < len(self._stat_rows) - 1:
                    pygame.draw.line(
                        screen, DIVIDER_COLOR,
                        (px + 40, ry + row_h - 6),
                        (px + PANEL_W - 40, ry + row_h - 6), 1)

            # Bottom divider
            bot_div_y = row_start_y + len(self._stat_rows) * row_h + 4
            pygame.draw.line(screen, DIVIDER_COLOR,
                             (px + 30, bot_div_y),
                             (px + PANEL_W - 30, bot_div_y), 1)

            # Key hints
            hint_y = bot_div_y + 22
            r_hint = hint_font.render("[R]  Restart", True, DIM_WHITE)
            e_hint = hint_font.render("[ESC]  Quit", True, DIM_WHITE)
            r_hint.set_alpha(alpha_mod)
            e_hint.set_alpha(alpha_mod)
            screen.blit(r_hint, r_hint.get_rect(
                center=(sw // 2 - 90, hint_y)))
            screen.blit(e_hint, e_hint.get_rect(
                center=(sw // 2 + 90, hint_y)))

            pygame.display.flip()

    # ── private helpers ───────────────────────────────────────────────────────

    def _build_stat_rows(self):
        """
        Returns a list of (label, formatted_value) pairs for display.
        Add / remove rows here as RunStats grows.
        """
        s = self.stats
        rows = [
            ("Time Survived",   s.formatted_time()),
            ("Enemies Killed",  str(s.enemies_killed)),
            ("Damage Dealt",    str(s.damage_dealt)),
            ("Damage Taken",    str(s.damage_taken)),
        ]
        # Rooms cleared — only show if the system is active
        if s.rooms_cleared > 0:
            rows.append(("Rooms Cleared", str(s.rooms_cleared)))
        # ── add new rows here as features are implemented ──────────────────
        # if s.bosses_defeated > 0:
        #     rows.append(("Bosses Defeated", str(s.bosses_defeated)))
        return rows
