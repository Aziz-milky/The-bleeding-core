# game.py - Merged: procgen floors + run stats/summary + pause menu + boss logic + lobby/leaderboard
import pygame
import sys
from player import Player
from camera import Camera
from gui import GUI
from tilemap import TileMap
from floor import FloorManager
from room import RoomTransition
from menu import Menu, SettingsMenu, PauseMenu
from run_stats import RunStats
from run_summary import RunSummary
from lobby import Lobby
from leaderboard import save_run
from powerups import apply_powerups, get_run_ability_pool
from shop import Shop
import save_data as sd

pygame.init()

display_info  = pygame.display.Info()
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

        # ── states: "menu" | "settings" | "playing" | "paused" | "lobby" ────
        self.state = "menu"

        self.menu          = Menu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.settings_menu = SettingsMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.pause_menu    = PauseMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.lobby         = Lobby(SCREEN_WIDTH, SCREEN_HEIGHT)

        # Playing-state objects — initialised in init_game()
        self.tilemap            = None
        self.floor_manager      = None
        self.camera             = None
        self.player             = None
        self.gui                = None
        self.transition         = None
        self.pending_transition = None
        self.pending_ladder     = False

        self.stats          = None
        self._prev_enemy_hp = {}
        self.end_reason     = None

    # ─────────────────────────────────────────────────────────────────────────
    # Initialisation
    # ─────────────────────────────────────────────────────────────────────────

    def init_game(self):
        self.tilemap       = TileMap("map.tmx")
        self.floor_manager = FloorManager(self.tilemap)
        self.camera        = Camera(self.tilemap.width, self.tilemap.height)
        self.player        = Player(
            self.tilemap.player_spawn[0], self.tilemap.player_spawn[1]
        )
        # Apply saved powerups + abilities before the run starts
        save = sd.load()
        apply_powerups(self.player, save.get("powerups", {}))
        self.player.coins = 0   # reset per-run coin counter
        self.player.abilities = []  # abilities start empty; buy them in-run
        self.vfx: list = []     # active visual effects

        # Generate this run's unique ability pool (3 random abilities)
        import time
        self._run_ability_pool = get_run_ability_pool(
            seed=int(time.time()), count=3)
        self.gui        = GUI()
        self.transition = RoomTransition()

        self.pending_transition = None
        self.pending_ladder     = False
        self.end_reason         = None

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

            if self.state == "playing" and self.end_reason is not None:
                self._show_summary(self.end_reason)
                return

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

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "playing":
                        self.state = "paused"
                    elif self.state == "paused":
                        self.state = "playing"
                    elif self.state == "settings":
                        self.state = "menu"
                    else:
                        self.running = False

                if self.state == "playing":
                    if event.key == pygame.K_h:
                        self.player.health.take_damage(20)
                    if event.key == pygame.K_j:
                        self.player.health.heal(15)
                    if event.key == pygame.K_k:
                        self.damage_nearest_enemy()
                    # Ladder descent (SPACE or E)
                    if event.key in (pygame.K_SPACE, pygame.K_e):
                        if self.floor_manager.check_ladder_access(self.player):
                            self.pending_ladder = True
                            self.transition.start()
                    # Active abilities
                    self._handle_ability_keys(event.key)
                    # In-run shop (press F in a shop room)
                    if event.key == pygame.K_f:
                        if not self.floor_manager.check_ladder_access(self.player):
                            cur = self.floor_manager.get_current_room()
                            if cur and cur.room_type == "shop":
                                self._open_inrun_shop()

            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == "menu":
                    action = self.menu.handle_click(
                        mouse_pos, pygame.mouse.get_pressed()
                    )
                    if action == "play":
                        self.init_game()
                    elif action == "settings":
                        self.state = "settings"
                    elif action == "lobby":
                        self._goto_lobby()
                    elif action == "quit":
                        self.running = False

                elif self.state == "settings":
                    action = self.settings_menu.handle_click(
                        mouse_pos, pygame.mouse.get_pressed()
                    )
                    if action == "back":
                        self.state = "menu"

                elif self.state == "paused":
                    action = self.pause_menu.handle_click(
                        mouse_pos, pygame.mouse.get_pressed()
                    )
                    if action == "resume":
                        self.state = "playing"
                    elif action == "restart":
                        self.init_game()
                    elif action == "menu":
                        self.state = "menu"

                elif self.state == "playing":
                    if not self.transition.active:
                        if event.button == 1:
                            if self.player.melee_attack():
                                current_room = self.floor_manager.get_current_room()
                                enemies      = self.floor_manager.get_all_enemies()
                                hit_enemies  = self.player.get_melee_targets(enemies)
                                for enemy in hit_enemies:
                                    damage = self.player.melee_weapon.damage
                                    enemy.health.take_damage(damage)
                                    current_room.spawn_damage_number(
                                        enemy.pos.x, enemy.pos.y, damage
                                    )
                        if event.button == 3:
                            self.player.ranged_attack()

    # ─────────────────────────────────────────────────────────────────────────
    # Update
    # ─────────────────────────────────────────────────────────────────────────

    def check_door_transitions(self):
        if self.transition.active:
            return
        current_room   = self.floor_manager.get_current_room()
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

        if self.state == "paused":
            self.pause_menu.update(dt, pygame.mouse.get_pos())
            return   # game logic frozen while paused

        # ── Playing ───────────────────────────────────────────────────────────

        if self.player.health.is_alive():
            self.stats.tick(dt)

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

            self._prev_enemy_hp = {
                id(e): e.health.current_health
                for e in self.floor_manager.get_all_enemies()
            }

        if not self.transition.active:
            mouse_world_pos = self.get_mouse_world_pos()
            self.player.update(dt, self.tilemap, mouse_world_pos)
            current_room = self.floor_manager.get_current_room()
            enemies      = self.floor_manager.get_all_enemies()
            self.player.check_bullet_collisions(enemies, current_room)
            self.check_door_transitions()

        hp_before_enemies = self.player.health.current_health

        for enemy in self.floor_manager.get_all_enemies():
            hp_before = self._prev_enemy_hp.get(id(enemy),
                                                  enemy.health.current_health)
            hp_after  = enemy.health.current_health
            dealt     = hp_before - hp_after
            if dealt > 0:
                self.stats.record_damage_dealt(dealt)
            if hp_before > 0 and not enemy.health.is_alive():
                self.stats.record_kill()
            self._prev_enemy_hp[id(enemy)] = enemy.health.current_health

        self.floor_manager.update(dt, self.player)
        self.camera.update(self.player)

        # Tick and prune VFX
        for vfx in self.vfx[:]:
            vfx.update(dt)
            if not vfx.is_alive():
                self.vfx.remove(vfx)

        damage_taken = hp_before_enemies - self.player.health.current_health
        if damage_taken > 0:
            self.stats.record_damage_taken(damage_taken)

        # ── Boss defeat / victory check ───────────────────────────────────────
        boss_result = self.floor_manager.check_boss_defeat()
        if boss_result == "victory":
            self.end_reason = "victory"
        # "ladder_revealed" just updates the room state — minimap/room handle visuals

        # ── Player death ──────────────────────────────────────────────────────
        if not self.player.health.is_alive() and self.end_reason is None:
            self.end_reason = "died"

    # ─────────────────────────────────────────────────────────────────────────
    # Draw
    # ─────────────────────────────────────────────────────────────────────────

    def _draw_hud(self):
        """Right-hand HUD: FPS, floor, room, enemies, ladder prompt."""
        font = pygame.font.Font(None, 24)

        fps_text = font.render(f"FPS: {int(self.clock.get_fps())}", True, WHITE)
        self.screen.blit(fps_text, (SCREEN_WIDTH - 100, 10))

        floor_text = font.render(
            f"Floor: {self.floor_manager.current_floor_number}", True, WHITE)
        self.screen.blit(floor_text, (SCREEN_WIDTH - 150, 40))

        room_text = font.render(
            f"Room: {self.floor_manager.current_floor.player_room_pos}",
            True, WHITE)
        self.screen.blit(room_text, (SCREEN_WIDTH - 150, 70))

        enemies    = self.floor_manager.get_all_enemies()
        alive      = len([e for e in enemies if e.health.is_alive()])
        enemy_text = font.render(f"Enemies: {alive}", True, WHITE)
        self.screen.blit(enemy_text, (SCREEN_WIDTH - 150, 100))

        # Boss-room indicator
        floor    = self.floor_manager.current_floor
        cur_room = floor.get_current_room()
        if cur_room and cur_room.room_type == "boss":
            is_final = (self.floor_manager.current_floor_number >= 5)
            label    = "FINAL BOSS" if is_final else "BOSS ROOM"
            col      = (255, 80, 255) if is_final else (255, 80, 80)
            bf       = pygame.font.Font(None, 36)
            bs       = bf.render(label, True, col)
            self.screen.blit(bs, bs.get_rect(center=(SCREEN_WIDTH // 2, 50)))

        # Ladder prompt
        if self.floor_manager.check_ladder_access(self.player):
            prompt = font.render("Press E to descend", True, (255, 255, 0))
            self.screen.blit(prompt,
                             prompt.get_rect(center=(SCREEN_WIDTH // 2,
                                                     SCREEN_HEIGHT - 100)))

        # ESC hint
        esc_text = font.render("ESC - Pause", True, (150, 150, 150))
        self.screen.blit(esc_text, (10, 10))


    def draw(self):
        self.screen.fill(BLACK)

        if self.state == "menu":
            self.menu.draw(self.screen)

        elif self.state == "settings":
            self.settings_menu.draw(self.screen)

        elif self.state in ("playing", "paused"):
            # ── Game world ────────────────────────────────────────────────────
            self.tilemap.render(self.screen, self.camera)
            self.floor_manager.draw(self.screen, self.camera)
            self.player.draw(self.screen, self.camera)

            enemies = self.floor_manager.get_all_enemies()
            for vfx in self.vfx:
                vfx.draw(self.screen, self.camera)
            self.gui.draw(self.screen, self.player, enemies,
                          self.floor_manager)

            self.transition.draw(self.screen)

            if not self.transition.active and self.state == "playing":
                mx, my = pygame.mouse.get_pos()
                pygame.draw.circle(self.screen, WHITE, (mx, my), 3, 1)
                pygame.draw.circle(self.screen, WHITE, (mx, my), 8, 1)

            # ── Pause overlay ─────────────────────────────────────────────────
            if self.state == "paused":
                self.pause_menu.draw(self.screen)

        pygame.display.flip()

    # ─────────────────────────────────────────────────────────────────────────
    # Run summary
    # ─────────────────────────────────────────────────────────────────────────

    def _show_summary(self, reason: str):
        # 1. Save coins earned this run to disk
        sd.add_coins(self.player.coins)

        # 2. Save this run's stats to the leaderboard file
        score = save_run(self.stats, reason)

        # 3. Show the end-of-run summary screen
        summary = RunSummary(self.stats, end_reason=reason)
        action  = summary.run(self.screen, self.clock)

        if action == "restart":
            self.init_game()
            self.run()
        else:
            # 4. Go to lobby (refresh board so new run appears highlighted)
            self._goto_lobby(last_score=score)

    def _handle_ability_keys(self, key):
        """Fire an ability if the key matches and it is ready."""
        from abilities import execute_ability, ABILITY_DEFS
        for ab in getattr(self.player, "abilities", []):
            if key == ab.defn["key_const"] and ab.trigger():
                cur     = self.floor_manager.get_current_room()
                enemies = self.floor_manager.get_all_enemies()
                new_vfx = execute_ability(
                    ab.id, self.player, enemies, cur, self.tilemap)
                self.vfx.extend(new_vfx)
                break

    def _open_inrun_shop(self):
        """Open in-run shop; pauses game logic."""
        from shop import Shop
        pool = getattr(self, "_run_ability_pool", [])
        shop = Shop(SCREEN_WIDTH, SCREEN_HEIGHT,
                    mode="in_run", run_ability_pool=pool)
        shop.run(self.screen, self.clock, player=self.player)

    def _goto_lobby(self, last_score=None):
        """Open lobby; handle play / shop / quit in a loop."""
        self.lobby.refresh(last_score=last_score)
        while True:
            lobby_action = self.lobby.run(self.screen, self.clock)
            if lobby_action == "play":
                self.init_game()
                self.run()
                return
            elif lobby_action == "shop":
                shop = Shop(SCREEN_WIDTH, SCREEN_HEIGHT, mode="lobby")
                shop.run(self.screen, self.clock)
                self.lobby.refresh()   # refresh coins display after shopping
                # loop back to lobby
            else:
                pygame.quit()
                sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
