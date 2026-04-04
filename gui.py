# gui.py - In-game UI + MiniMap with boss room support
import pygame
import math


class HealthBar:
    def __init__(self, width, height):
        self.width        = width
        self.height       = height
        self.border_color = (255, 255, 255)
        self.fill_color   = (255, 0,   0)
        self.bg_color     = (100, 0,   0)
        self.border_width = 2

    def draw(self, screen, x, y, health_percentage):
        bg_rect = pygame.Rect(x, y, self.width, self.height)
        pygame.draw.rect(screen, self.bg_color, bg_rect)
        fill_width = int(self.width * health_percentage)
        if fill_width > 0:
            fill_rect = pygame.Rect(x, y, fill_width, self.height)
            pygame.draw.rect(screen, self.fill_color, fill_rect)
        pygame.draw.rect(screen, self.border_color, bg_rect, self.border_width)


# ─────────────────────────────────────────────────────────────────────────────
# Low Health Warning
# ─────────────────────────────────────────────────────────────────────────────

class LowHealthWarning:
    """
    Full-screen pulsing red overlay + thick vignette border drawn when
    the player's current health drops below LOW_HEALTH_THRESHOLD.
    """

    LOW_HEALTH_THRESHOLD = 10      # absolute HP value (not percentage)
    PULSE_SPEED          = 3.5     # oscillations per second — higher = faster
    OVERLAY_ALPHA_MIN    = 20      # darkest the pulse gets (0-255)
    OVERLAY_ALPHA_MAX    = 80      # brightest the pulse gets (0-255)
    BORDER_THICKNESS     = 32      # px — width of the vignette border strips
    BORDER_ALPHA_MIN     = 90
    BORDER_ALPHA_MAX     = 200

    def __init__(self):
        self._timer = 0.0          # internal time accumulator for the sine wave

    def update(self, dt: float):
        self._timer += dt

    def draw(self, screen: pygame.Surface, current_health: int):
        if current_health >= self.LOW_HEALTH_THRESHOLD:
            return                 # healthy — nothing to draw

        sw, sh = screen.get_width(), screen.get_height()

        # ── sine pulse (0 → 1 → 0) ──────────────────────────────────────────
        pulse = (math.sin(self._timer * self.PULSE_SPEED * math.pi * 2) + 1) / 2

        # ── full-screen semi-transparent red overlay ─────────────────────────
        overlay_alpha = int(
            self.OVERLAY_ALPHA_MIN
            + (self.OVERLAY_ALPHA_MAX - self.OVERLAY_ALPHA_MIN) * pulse
        )
        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill((180, 0, 0, overlay_alpha))
        screen.blit(overlay, (0, 0))

        # ── thick red vignette on all four edges ─────────────────────────────
        border_alpha = int(
            self.BORDER_ALPHA_MIN
            + (self.BORDER_ALPHA_MAX - self.BORDER_ALPHA_MIN) * pulse
        )
        t = self.BORDER_THICKNESS
        color = (220, 0, 0, border_alpha)

        for rect in [
            (0,      0,      sw, t),
            (0,      sh - t, sw, t),
            (0,      0,      t,  sh),
            (sw - t, 0,      t,  sh),
        ]:
            strip = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
            strip.fill(color)
            screen.blit(strip, (rect[0], rect[1]))

        # ── heartbeat-style double-border outline ─────────────────────────────
        outline_alpha = min(255, border_alpha + 55)
        pygame.draw.rect(
            screen,
            (255, 0, 0, outline_alpha),
            pygame.Rect(0, 0, sw, sh),
            4,
        )
        pygame.draw.rect(
            screen,
            (200, 0, 0, border_alpha // 2),
            pygame.Rect(t // 2, t // 2, sw - t, sh - t),
            2,
        )


# ─────────────────────────────────────────────────────────────────────────────
# MiniMap
# ─────────────────────────────────────────────────────────────────────────────

class MiniMap:
    CELL    = 22
    GAP     = 4
    PADDING = 12
    MARGIN  = 16

    # Normal room states
    C_UNVISITED    = (30,  25,  35)
    C_ACTIVE       = (180, 50,  50)
    C_CLEARED      = (35,  90,  45)
    C_LADDER       = (180, 145, 30)
    C_CURRENT      = (60,  160, 240)

    # Boss room states
    C_BOSS_UNKNOWN = (80,  0,   20)    # unvisited boss room (always shown)
    C_BOSS_ACTIVE  = (200, 0,   60)    # boss alive — vivid crimson
    C_BOSS_CLEARED = (90,  30,  100)   # boss dead, ladder not yet taken

    # Final boss tints (same structure, deeper colours)
    C_FBOSS_UNKNOWN = (70,  0,   50)
    C_FBOSS_ACTIVE  = (200, 0,   180)
    C_FBOSS_CLEARED = (80,  0,   100)

    C_BORDER       = (200, 180, 220)
    C_CELL_BORDER  = (80,  70,  90)
    C_PANEL_BG     = (12,  8,   18, 200)
    C_LABEL        = (180, 160, 200)
    C_LADDER_ICON  = (255, 230, 80)
    C_SKULL        = (255, 80,  80)
    C_CURRENT_RING = (120, 210, 255)
    C_BOSS_RING    = (255, 60,  60)
    C_FBOSS_RING   = (255, 60,  230)

    # Room type fill colours (unvisited state)
    C_TYPE_TREASURE = (80, 75, 10)
    C_TYPE_SHOP     = (10, 35, 80)
    C_TYPE_SAFE     = (10, 60, 35)

    def __init__(self, grid_width=3, grid_height=3):
        self.grid_w    = grid_width
        self.grid_h    = grid_height
        self.font_tiny = pygame.font.Font(None, 14)
        self._rebuild_panel()

    def _rebuild_panel(self):
        inner_w      = self.grid_w * self.CELL + (self.grid_w - 1) * self.GAP
        inner_h      = self.grid_h * self.CELL + (self.grid_h - 1) * self.GAP
        self.panel_w = inner_w + self.PADDING * 2
        self.panel_h = inner_h + self.PADDING * 2 + 18

    def draw(self, screen, floor_manager):
        # Sync grid size to current floor (may change per floor)
        floor = floor_manager.current_floor
        if (self.grid_w != floor.grid_width or
                self.grid_h != floor.grid_height):
            self.grid_w = floor.grid_width
            self.grid_h = floor.grid_height
            self._rebuild_panel()
        sw, sh   = screen.get_width(), screen.get_height()
        px       = self.MARGIN
        py       = sh - self.panel_h - self.MARGIN

        panel = pygame.Surface((self.panel_w, self.panel_h), pygame.SRCALPHA)
        panel.fill(self.C_PANEL_BG)
        screen.blit(panel, (px, py))
        pygame.draw.rect(screen, self.C_BORDER,
                         pygame.Rect(px, py, self.panel_w, self.panel_h), 1,
                         border_radius=4)

        floor_num  = floor_manager.current_floor_number
        is_final   = (floor_num >= 5)
        title_txt  = f"FLOOR  {floor_num}" + (" — FINAL" if is_final else "")
        title_surf = self.font_tiny.render(title_txt, True, self.C_LABEL)
        screen.blit(title_surf, (px + self.PADDING, py + 5))

        floor      = floor_manager.current_floor
        player_pos = floor.player_room_pos
        boss_pos   = floor.boss_room_pos
        grid_ox    = px + self.PADDING
        grid_oy    = py + self.PADDING + 16

        # Draw connection corridors between rooms first (underneath cells)
        adj_graph = getattr(floor, "adj_graph", {})
        drawn_edges = set()
        for (r1, c1), neighbours in adj_graph.items():
            for (r2, c2) in neighbours:
                edge = tuple(sorted([(r1,c1),(r2,c2)]))
                if edge in drawn_edges:
                    continue
                drawn_edges.add(edge)
                x1 = grid_ox + c1*(self.CELL+self.GAP) + self.CELL//2
                y1 = grid_oy + r1*(self.CELL+self.GAP) + self.CELL//2
                x2 = grid_ox + c2*(self.CELL+self.GAP) + self.CELL//2
                y2 = grid_oy + r2*(self.CELL+self.GAP) + self.CELL//2
                pygame.draw.line(screen, (60,55,70), (x1,y1), (x2,y2), 3)

        for (row, col), room in floor.rooms.items():
            cell_x    = grid_ox + col * (self.CELL + self.GAP)
            cell_y    = grid_oy + row * (self.CELL + self.GAP)
            cell_rect = pygame.Rect(cell_x, cell_y, self.CELL, self.CELL)

            state, is_boss_room, rtype = self._room_state(
                room, (row, col), player_pos, boss_pos, is_final
            )
            fill, icon = self._state_visuals(state, is_boss_room, is_final, rtype)

            pygame.draw.rect(screen, fill, cell_rect, border_radius=3)
            pygame.draw.rect(screen, self.C_CELL_BORDER, cell_rect, 1,
                             border_radius=3)

            # Highlight rings
            if state == "current":
                ring_col = (self.C_FBOSS_RING if is_final and is_boss_room
                            else self.C_BOSS_RING if is_boss_room
                            else self.C_CURRENT_RING)
                pygame.draw.rect(screen, ring_col, cell_rect.inflate(4, 4), 2,
                                 border_radius=5)
            elif is_boss_room and state not in ("boss_cleared", "ladder"):
                ring_col = self.C_FBOSS_RING if is_final else self.C_BOSS_RING
                pygame.draw.rect(screen, ring_col, cell_rect.inflate(2, 2), 1,
                                 border_radius=4)

            self._draw_icon(screen, cell_rect, icon, state, room, is_final)

        self._draw_legend(screen, px, py + self.panel_h + 4)

    # ── state helpers ─────────────────────────────────────────────────────────

    def _room_state(self, room, pos, player_pos, boss_pos, is_final):
        is_boss = (pos == boss_pos)
        rtype   = getattr(room, 'room_type', 'normal')
        if pos == player_pos:
            return "current", is_boss, rtype
        if is_boss:
            if not room.enemies_spawned:
                return "boss_unknown", True, rtype
            if room.has_ladder:
                return "ladder", True, rtype
            if room.all_enemies_defeated():
                return "boss_cleared", True, rtype
            return "boss_active", True, rtype
        if not room.enemies_spawned:
            return "unvisited", False, rtype
        if room.has_ladder:
            return "ladder", False, rtype
        if room.all_enemies_defeated():
            return "cleared", False, rtype
        return "active", False, rtype

    def _state_visuals(self, state, is_boss, is_final, room_type="normal"):
        if state == "current":
            return self.C_CURRENT, "player"
        if state == "boss_unknown":
            return (self.C_FBOSS_UNKNOWN if is_final else self.C_BOSS_UNKNOWN), "boss_q"
        if state == "boss_active":
            return (self.C_FBOSS_ACTIVE if is_final else self.C_BOSS_ACTIVE), "boss_skull"
        if state == "boss_cleared":
            return (self.C_FBOSS_CLEARED if is_final else self.C_BOSS_CLEARED), "check"
        if state == "ladder":
            return self.C_LADDER, "ladder"
        if state == "cleared":
            return self.C_CLEARED, "check"
        if state == "active":
            return self.C_ACTIVE, "skull"
        type_colors = {
            "treasure": self.C_TYPE_TREASURE,
            "shop":     self.C_TYPE_SHOP,
            "safe":     self.C_TYPE_SAFE,
        }
        return type_colors.get(room_type, self.C_UNVISITED), "type_icon"

    def _draw_icon(self, screen, rect, icon, state, room, is_final):
        cx, cy = rect.centerx, rect.centery
        half   = self.CELL // 2 - 3

        if icon == "player":
            pts = [(cx, cy - half), (cx + half, cy),
                   (cx, cy + half), (cx - half, cy)]
            pygame.draw.polygon(screen, (255, 255, 255), pts)

        elif icon == "ladder":
            rail_x1, rail_x2 = cx - 4, cx + 4
            top_y, bot_y     = cy - half + 1, cy + half - 1
            pygame.draw.line(screen, self.C_LADDER_ICON,
                             (rail_x1, top_y), (rail_x1, bot_y), 2)
            pygame.draw.line(screen, self.C_LADDER_ICON,
                             (rail_x2, top_y), (rail_x2, bot_y), 2)
            for ry in range(top_y + 3, bot_y, 4):
                pygame.draw.line(screen, self.C_LADDER_ICON,
                                 (rail_x1, ry), (rail_x2, ry), 1)

        elif icon == "check":
            pygame.draw.line(screen, (100, 220, 120),
                             (cx - 4, cy + 1), (cx - 1, cy + 4), 2)
            pygame.draw.line(screen, (100, 220, 120),
                             (cx - 1, cy + 4), (cx + 5, cy - 3), 2)

        elif icon == "skull":
            pygame.draw.circle(screen, self.C_SKULL, (cx, cy - 1), half - 1, 1)
            pygame.draw.circle(screen, self.C_SKULL, (cx - 2, cy - 2), 1)
            pygame.draw.circle(screen, self.C_SKULL, (cx + 2, cy - 2), 1)

        elif icon == "boss_q":
            # "B" or "?" mark — always visible boss room
            col  = (255, 80, 230) if is_final else (255, 80, 80)
            font = pygame.font.Font(None, 14)
            surf = font.render("B", True, col)
            screen.blit(surf, surf.get_rect(center=(cx, cy)))

        elif icon == "boss_skull":
            col = (255, 80, 230) if is_final else (255, 80, 80)
            pygame.draw.circle(screen, col, (cx, cy - 1), half - 1, 1)
            pygame.draw.circle(screen, col, (cx - 2, cy - 2), 1)
            pygame.draw.circle(screen, col, (cx + 2, cy - 2), 1)

        elif icon == "type_icon":
            # Small letter showing room type on minimap
            type_letters = {"treasure": "T", "shop": "S", "safe": "H"}
            letter = type_letters.get(getattr(room, "room_type", ""), "")
            if letter:
                type_cols = {"T": (200,180,40), "S": (80,160,255), "H": (60,220,120)}
                col  = type_cols.get(letter, (180,180,180))
                font = pygame.font.Font(None, 14)
                surf = font.render(letter, True, col)
                screen.blit(surf, surf.get_rect(center=(cx, cy)))

        # Enemy count for active rooms
        if state == "active" and room.enemies_spawned:
            alive = sum(1 for e in room.enemies if e.health.is_alive())
            if alive > 0:
                cnt = self.font_tiny.render(str(alive), True, (255, 200, 200))
                screen.blit(cnt, cnt.get_rect(bottomright=(rect.right - 1,
                                                            rect.bottom - 1)))
        # HP % for active boss room
        if state == "boss_active" and room.enemies_spawned:
            boss = next((e for e in room.enemies if getattr(e, 'is_boss', False)
                         and e.health.is_alive()), None)
            if boss:
                pct = int(boss.health.get_health_percentage() * 100)
                col = (255, 80, 230) if is_final else (255, 130, 130)
                cnt = self.font_tiny.render(f"{pct}%", True, col)
                screen.blit(cnt, cnt.get_rect(bottomright=(rect.right - 1,
                                                            rect.bottom - 1)))

    def _draw_legend(self, screen, x, y):
        entries = [
            (self.C_CURRENT,      "You"),
            (self.C_BOSS_ACTIVE,  "Boss"),
            (self.C_CLEARED,      "Clear"),
            (self.C_TYPE_TREASURE,"Loot"),
            (self.C_TYPE_SHOP,    "Shop"),
            (self.C_TYPE_SAFE,    "Safe"),
            (self.C_LADDER,       "Exit"),
        ]
        dot_size = 6
        gap      = 2
        spacing  = 46
        for i, (color, label) in enumerate(entries):
            lx = x + i * spacing
            pygame.draw.rect(screen, color,
                             pygame.Rect(lx, y + 2, dot_size, dot_size),
                             border_radius=1)
            ls = self.font_tiny.render(label, True, (130, 115, 145))
            screen.blit(ls, (lx + dot_size + gap, y))


# ─────────────────────────────────────────────────────────────────────────────
# Main GUI
# ─────────────────────────────────────────────────────────────────────────────

class GUI:
    def __init__(self):
        self.player_health_bar  = HealthBar(200, 30)
        self.health_bar_x       = 20
        self.health_bar_y       = 50
        self.font               = pygame.font.Font(None, 24)
        self.minimap            = MiniMap(grid_width=3, grid_height=3)  # auto-syncs each frame
        self.low_health_warning = LowHealthWarning()

    def draw(self, screen, player, enemies, floor_manager=None):
        # Per-frame dt for the warning pulse animation
        now  = pygame.time.get_ticks() / 1000.0
        dt   = now - getattr(self, '_last_ticks', now)
        self._last_ticks = now
        self.low_health_warning.update(dt)
        self.low_health_warning.draw(screen, player.health.current_health)
        # Health
        health_text = (f"Health: {player.health.current_health}"
                       f"/{player.health.max_health}")
        screen.blit(self.font.render(health_text, True, (255, 255, 255)),
                    (self.health_bar_x, self.health_bar_y - 25))
        self.player_health_bar.draw(
            screen, self.health_bar_x, self.health_bar_y,
            player.health.get_health_percentage()
        )

        # Stats
        screen.blit(self.font.render(f"Coins: {player.coins}", True, (255, 215, 0)),
                    (self.health_bar_x, self.health_bar_y + 40))
        screen.blit(self.font.render(f"Kills: {player.kills}", True, (255, 100, 100)),
                    (self.health_bar_x, self.health_bar_y + 65))
        screen.blit(self.font.render(f"Time: {player.get_run_time_string()}", True, (100, 200, 255)),
                    (self.health_bar_x, self.health_bar_y + 90))

        # Boss HP bar (shown when player is in or near boss room)
        if floor_manager is not None:
            self._draw_boss_hp(screen, floor_manager)
            self.minimap.draw(screen, floor_manager)

    def _draw_boss_hp(self, screen, floor_manager):
        """Large boss HP bar at the bottom-centre when in the boss room."""
        floor     = floor_manager.current_floor
        cur_room  = floor.get_current_room()
        if not cur_room or cur_room.room_type != "boss":
            return

        boss = next((e for e in cur_room.enemies
                     if getattr(e, 'is_boss', False) and e.health.is_alive()), None)
        if not boss:
            return

        sw, sh   = screen.get_width(), screen.get_height()
        bar_w    = 400
        bar_h    = 18
        bar_x    = sw // 2 - bar_w // 2
        bar_y    = sh - 60

        is_final = (floor_manager.current_floor_number >= 5)
        name     = "THE BLEEDING CORE" if is_final else f"BOSS  FLOOR {floor_manager.current_floor_number}"
        fill_col = (200, 0, 180) if is_final else (200, 0, 200)

        # Background
        pygame.draw.rect(screen, (50, 0, 0), pygame.Rect(bar_x - 2, bar_y - 2,
                                                           bar_w + 4, bar_h + 4))
        # Fill
        fill_w = int(bar_w * boss.health.get_health_percentage())
        if fill_w > 0:
            pygame.draw.rect(screen, fill_col,
                             pygame.Rect(bar_x, bar_y, fill_w, bar_h))
        # Border
        pygame.draw.rect(screen, (255, 100, 255),
                         pygame.Rect(bar_x, bar_y, bar_w, bar_h), 2)

        # Name label
        font   = pygame.font.Font(None, 22)
        label  = font.render(name, True, (255, 200, 255) if is_final else (255, 180, 255))
        screen.blit(label, label.get_rect(center=(sw // 2, bar_y - 14)))
