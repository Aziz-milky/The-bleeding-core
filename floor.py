# floor.py - Floor generation and management with 2D grid rooms
import pygame
import random
from room import Room


class Floor:
    def __init__(self, tilemap, floor_number):
        self.tilemap        = tilemap
        self.floor_number   = floor_number

        self.grid_width     = 3
        self.grid_height    = 3
        self.rooms: dict[tuple, Room] = {}
        self.player_room_pos = (1, 1)
        self.ladder_room_pos = None

        self.generate_floor()

    def generate_floor(self):
        """Generate a 2D grid of rooms, stamping floor_number on each."""
        for row in range(self.grid_height):
            for col in range(self.grid_width):
                room = Room(self.tilemap, row, col)
                # Scale enemy count with floor depth
                room.num_enemies_to_spawn = random.randint(
                    2, 3 + self.floor_number
                )
                # ← tells the room which enemy weight table to use
                room.floor_number = self.floor_number
                self.rooms[(row, col)] = room

        # Place ladder in any room except the starting room
        while True:
            self.ladder_room_pos = (
                random.randint(0, self.grid_height - 1),
                random.randint(0, self.grid_width  - 1),
            )
            if self.ladder_room_pos != self.player_room_pos:
                break

        self.rooms[self.ladder_room_pos].has_ladder = True

        # Only spawn enemies for the starting room immediately
        start = self.get_current_room()
        start.spawn_enemies(start.num_enemies_to_spawn)

        print(f"Floor {self.floor_number} generated: "
              f"{self.grid_width}x{self.grid_height} grid")
        print(f"Starting at room {self.player_room_pos}")
        print(f"Ladder is in room {self.ladder_room_pos}")

    # ── accessors ─────────────────────────────────────────────────────────────

    def get_current_room(self) -> Room:
        return self.rooms.get(self.player_room_pos)

    def get_adjacent_rooms(self) -> dict:
        adjacent = {}
        row, col = self.player_room_pos
        if row > 0:
            adjacent['north'] = self.rooms.get((row - 1, col))
        if row < self.grid_height - 1:
            adjacent['south'] = self.rooms.get((row + 1, col))
        if col > 0:
            adjacent['west']  = self.rooms.get((row, col - 1))
        if col < self.grid_width - 1:
            adjacent['east']  = self.rooms.get((row, col + 1))
        return adjacent

    # ── room transitions ──────────────────────────────────────────────────────

    def transition_to_room(self, direction, player) -> bool:
        row, col = self.player_room_pos
        deltas = {'north': (-1, 0), 'south': (1, 0),
                  'west':  (0, -1), 'east':  (0, 1)}
        if direction not in deltas:
            return False

        dr, dc  = deltas[direction]
        new_pos = (row + dr, col + dc)

        if new_pos not in self.rooms:
            return False

        self.player_room_pos = new_pos
        new_room = self.get_current_room()

        # Lazily spawn enemies when first entering the room
        new_room.spawn_enemies(new_room.num_enemies_to_spawn)

        player.pos = new_room.get_spawn_position(direction)
        print(f"Moved to room {self.player_room_pos}")
        return True

    # ── ladder ────────────────────────────────────────────────────────────────

    def check_ladder_interaction(self, player) -> bool:
        room = self.get_current_room()
        if getattr(room, 'has_ladder', False):
            if room.ladder_rect.colliderect(player.get_rect()):
                return True
        return False

    def all_enemies_defeated(self) -> bool:
        return all(
            not e.health.is_alive()
            for room in self.rooms.values()
            for e in room.enemies
        )

    # ── update & draw ─────────────────────────────────────────────────────────

    def update(self, dt, player):
        self.get_current_room().update(dt, player)
        for adj in self.get_adjacent_rooms().values():
            if adj:
                adj.update(dt, player)

    def draw(self, screen, camera):
        self.get_current_room().draw(screen, camera)

        map_w = self.tilemap.width
        map_h = self.tilemap.height
        adj   = self.get_adjacent_rooms()

        if 'north' in adj and adj['north']:
            camera.draw_offset_room(adj['north'], screen, self.tilemap,  0,      -map_h)
        if 'south' in adj and adj['south']:
            camera.draw_offset_room(adj['south'], screen, self.tilemap,  0,       map_h)
        if 'west'  in adj and adj['west']:
            camera.draw_offset_room(adj['west'],  screen, self.tilemap, -map_w,   0)
        if 'east'  in adj and adj['east']:
            camera.draw_offset_room(adj['east'],  screen, self.tilemap,  map_w,   0)

    def get_all_enemies(self):
        return self.get_current_room().enemies


# ─────────────────────────────────────────────────────────────────────────────
# Floor manager
# ─────────────────────────────────────────────────────────────────────────────

class FloorManager:
    def __init__(self, tilemap):
        self.tilemap              = tilemap
        self.current_floor_number = 1
        self.current_floor: Floor = None
        self.generate_new_floor()

    def generate_new_floor(self):
        self.current_floor = Floor(self.tilemap, self.current_floor_number)

    def descend_floor(self, player):
        self.current_floor_number += 1
        self.generate_new_floor()
        player.pos = self.current_floor.get_current_room().get_center_position()

    def check_ladder_access(self, player) -> bool:
        return self.current_floor.check_ladder_interaction(player)

    def transition_room(self, direction, player) -> bool:
        return self.current_floor.transition_to_room(direction, player)

    def update(self, dt, player):
        self.current_floor.update(dt, player)

    def draw(self, screen, camera):
        self.current_floor.draw(screen, camera)

    def get_current_room(self) -> Room:
        return self.current_floor.get_current_room()

    def get_all_enemies(self):
        return self.current_floor.get_all_enemies()
