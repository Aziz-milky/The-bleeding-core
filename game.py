# game.py - Merged: floor system + run stats/summary
import pygame
import sys
from player import Player
from camera import Camera
from gui import GUI
from tilemap import TileMap
from floor import FloorManager
from room import RoomTransition
from menu import Menu, SettingsMenu
from run_stats import RunStats
from run_summary import RunSummary

pygame.init()

display_info = pygame.display.Info()
SCREEN_WIDTH  = display_info.current_w
SCREEN_HEIGHT = display_info.current_h

FPS   = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN
        )
        pygame.display.set_caption("The Bleeding Core")
        self.clock   = pygame.time.Clock()
        self.running = True

        self.state = "menu"

        self.menu          = Menu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.settings_menu = SettingsMenu(SCREEN_WIDTH, SCREEN_HEIGHT)

        # Playing-state objects — initialised in init_game()
        self.tilemap          = None
        self.floor_manager    = None
        self.camera           = None
        self.player           = None
        self.gui              = None
        self.transition       = None
        self.pending_transition = None
        self.pending_ladder   = False

        # Run tracking — initialised in init_game()
        self.stats            = None
        self._prev_enemy_hp   = {}

        # Run-end state.  Set to a non-None string to trigger the summary
        # screen on the next frame.
        # Recognised values:
        #   "died"           — player HP reached zero
        #   "boss_defeated"  — (future hook)
        #   "escaped"        — (future hook)
        self.end_reason: str | None = None

    # ─────────────────────────────────────────────────────────────────────────
    # Initialisation
    # ─────────────────────────────────────────────────────────────────────────

    def init_game(self):
        """Set up (or reset) all playing-state objects and start a fresh run."""
        self.tilemap       = TileMap("map.tmx")
        self.floor_manager = FloorManager(self.tilemap)
        self.camera        = Camera(self.tilemap.width, self.tilemap.height)
        self.player        = Player(
            self.tilemap.player_spawn[0], self.tilemap.player_spawn[1]
        )
        self.gui        = GUI()
        self.transition = RoomTransition()

        self.pending_transition = None
        self.pending_ladder     = False
        self.end_reason         = None

        # Run tracking
        self.stats          = RunStats()
        self._prev_enemy_hp = {
            id(e): e.health.current_health
            for e in self.floor_manager.get_all_enemies()
        }

        self.state = "playing"

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────

    def get_mouse_world_pos(self):
        mx, my = pygame.mouse.get_pos()
        return pygame.math.Vector2(
            mx + self.camera.offset.x,
            my + self.camera.offset.y,
        )

    def damage_nearest_enemy(self):
        nearest, min_dist = None, float("inf")
        for enemy in self.floor_manager.get_all_enemies():
            if enemy.health.is_alive():
                d = self.player.pos.distance_to(enemy.pos)
                if d < min_dist:
                    min_dist, nearest = d, enemy
        if nearest:
            nearest.health.take_damage(30)

    # ─────────────────────────────────────────────────────────────────────────
    # Main loop
    # ─────────────────────────────────────────────────────────────────────────

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0

            self.handle_events()
            self.update(dt)
            self.draw()

            # Trigger summary when a run-ending condition is set
            if self.state == "playing" and self.end_reason is not None:
                self._show_summary(self.end_reason)
                return          # caller (or _show_summary) restarts via run()

        pygame.quit()
        sys.exit()

    # ─────────────────────────────────────────────────────────────────────────
    # Events
    # ─────────────────────────────────────────────────────────────────────────

    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            # ── Keyboard ──────────────────────────────────────────────────────
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "playing":
                        self.state = "menu"
                    elif self.state == "settings":
                        self.state = "menu"
                    else:
                        self.running = False

                if self.state == "playing":
                    # Debug / test keys
                    if event.key == pygame.K_h:
                        self.player.health.take_damage(20)
                    if event.key == pygame.K_j:
                        self.player.health.heal(15)
                    if event.key == pygame.K_k:
                        self.damage_nearest_enemy()

                    # Floor descent
                    if event.key == pygame.K_e:
                        if self.floor_manager.check_ladder_access(self.player):
                            self.pending_ladder = True
                            self.transition.start()

            # ── Mouse ─────────────────────────────────────────────────────────
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == "menu":
                    action = self.menu.handle_click(
                        mouse_pos, pygame.mouse.get_pressed()
                    )
                    if action == "play":
                        self.init_game()
                    elif action == "settings":
                        self.state = "settings"
                    elif action == "quit":
                        self.running = False

                elif self.state == "settings":
                    action = self.settings_menu.handle_click(
                        mouse_pos, pygame.mouse.get_pressed()
                    )
                    if action == "back":
                        self.state = "menu"

                elif self.state == "playing":
                    if not self.transition.active:
                        if event.button == 1:   # Left-click → melee
                            if self.player.melee_attack():
                                enemies     = self.floor_manager.get_all_enemies()
                                hit_enemies = self.player.get_melee_targets(enemies)
                                for enemy in hit_enemies:
                                    enemy.health.take_damage(
                                        self.player.melee_weapon.damage
                                    )
                        if event.button == 3:   # Right-click → ranged
                            self.player.ranged_attack()

    # ─────────────────────────────────────────────────────────────────────────
    # Update
    # ─────────────────────────────────────────────────────────────────────────

    def check_door_transitions(self):
        if self.transition.active:
            return
        current_room  = self.floor_manager.get_current_room()
        door_direction = current_room.check_door_collision(
            self.player.pos, self.player.size
        )
        if door_direction:
            self.pending_transition = door_direction
            self.transition.start()

    def update(self, dt):
        if self.state == "menu":
            self.menu.update(dt, pygame.mouse.get_pos())
            return

        if self.state == "settings":
            self.settings_menu.update(dt, pygame.mouse.get_pos())
            return

        # ── Playing ───────────────────────────────────────────────────────────

        # Only tick the run clock while the player is alive
        if self.player.health.is_alive():
            self.stats.tick(dt)

        # Room / floor transitions
        transition_state = self.transition.update(dt)
        if transition_state == "switch":
            if self.pending_ladder:
                self.floor_manager.descend_floor(self.player)
                self.pending_ladder = False
                self.camera.snap_to_room()
            elif self.pending_transition:
                self.floor_manager.transition_room(
                    self.pending_transition, self.player
                )
                self.pending_transition = None
                self.camera.snap_to_room()

            # Refresh enemy snapshot after room/floor change
            self._prev_enemy_hp = {
                id(e): e.health.current_health
                for e in self.floor_manager.get_all_enemies()
            }

        if not self.transition.active:
            mouse_world_pos = self.get_mouse_world_pos()
            self.player.update(dt, self.tilemap, mouse_world_pos)
            enemies = self.floor_manager.get_all_enemies()
            self.player.check_bullet_collisions(enemies)
            self.check_door_transitions()

        # Snapshot player HP before enemies act
        hp_before_enemies = self.player.health.current_health

        # ── Enemy updates + stat tracking ─────────────────────────────────────
        for enemy in self.floor_manager.get_all_enemies():
            hp_before = self._prev_enemy_hp.get(id(enemy),
                                                  enemy.health.current_health)

            # enemy.update is driven by floor_manager below; read HP now
            hp_after = enemy.health.current_health
            dealt    = hp_before - hp_after
            if dealt > 0:
                self.stats.record_damage_dealt(dealt)

            # Kill detection (first frame HP hits 0)
            if hp_before > 0 and not enemy.health.is_alive():
                self.stats.record_kill()

            self._prev_enemy_hp[id(enemy)] = enemy.health.current_health

        self.floor_manager.update(dt, self.player)
        self.camera.update(self.player)

        # ── Damage taken ──────────────────────────────────────────────────────
        damage_taken = hp_before_enemies - self.player.health.current_health
        if damage_taken > 0:
            self.stats.record_damage_taken(damage_taken)

        # ── Run-end detection ─────────────────────────────────────────────────
        if not self.player.health.is_alive() and self.end_reason is None:
            self.end_reason = "died"

        # Future hooks:
        # if self.floor_manager.boss_dead():
        #     self.end_reason = "boss_defeated"
        # if self.floor_manager.escaped():
        #     self.end_reason = "escaped"

    # ─────────────────────────────────────────────────────────────────────────
    # Draw
    # ─────────────────────────────────────────────────────────────────────────

    def draw(self):
        self.screen.fill(BLACK)

        if self.state == "menu":
            self.menu.draw(self.screen)

        elif self.state == "settings":
            self.settings_menu.draw(self.screen)

        elif self.state == "playing":
            self.tilemap.render(self.screen, self.camera)
            self.floor_manager.draw(self.screen, self.camera)
            self.player.draw(self.screen, self.camera)

            enemies = self.floor_manager.get_all_enemies()
            self.gui.draw(self.screen, self.player, enemies)

            self.transition.draw(self.screen)

            font = pygame.font.Font(None, 24)

            # Crosshair (hide during transitions)
            if not self.transition.active:
                mx, my = pygame.mouse.get_pos()
                pygame.draw.circle(self.screen, WHITE, (mx, my), 3, 1)
                pygame.draw.circle(self.screen, WHITE, (mx, my), 8, 1)

            # HUD — top-right
            fps_text = font.render(
                f"FPS: {int(self.clock.get_fps())}", True, WHITE
            )
            self.screen.blit(fps_text, (SCREEN_WIDTH - 100, 10))

            floor_text = font.render(
                f"Floor: {self.floor_manager.current_floor_number}", True, WHITE
            )
            self.screen.blit(floor_text, (SCREEN_WIDTH - 150, 40))

            room_text = font.render(
                f"Room: {self.floor_manager.current_floor.player_room_pos}",
                True, WHITE,
            )
            self.screen.blit(room_text, (SCREEN_WIDTH - 150, 70))

            alive_count = len([e for e in enemies if e.health.is_alive()])
            enemy_text  = font.render(f"Enemies: {alive_count}", True, WHITE)
            self.screen.blit(enemy_text, (SCREEN_WIDTH - 150, 100))

            # Ladder prompt
            if self.floor_manager.check_ladder_access(self.player):
                prompt      = font.render("Press E to descend", True, (255, 255, 0))
                prompt_rect = prompt.get_rect(
                    center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
                )
                self.screen.blit(prompt, prompt_rect)

            # ESC hint — top-left
            esc_text = font.render("ESC - Menu", True, (150, 150, 150))
            self.screen.blit(esc_text, (10, 10))

        pygame.display.flip()

    # ─────────────────────────────────────────────────────────────────────────
    # Run summary
    # ─────────────────────────────────────────────────────────────────────────

    def _show_summary(self, reason: str):
        """Display the run-summary screen, then restart or quit."""
        summary = RunSummary(self.stats, end_reason=reason)
        action  = summary.run(self.screen, self.clock)

        if action == "restart":
            self.init_game()
            self.run()          # re-enters main loop with a fresh run
        else:
            pygame.quit()
            sys.exit()


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    game = Game()
    game.run()
