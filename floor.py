# floor.py - Floor generation and management with 2D grid rooms
import pygame
import random
from room import Room

class Floor:
    def __init__(self, tilemap, floor_number):
        self.tilemap = tilemap
        self.floor_number = floor_number
        
        # 2D grid of rooms
        self.grid_width = 3  # Keep rooms manageable
        self.grid_height = 3
        self.rooms = {}  # Dictionary: (row, col) -> Room
        self.player_room_pos = (1, 1)  # Starting room position in grid
        self.ladder_room_pos = None
        
        self.generate_floor()
    
    def generate_floor(self):
        """Generate a 2D grid of rooms"""
        for row in range(self.grid_height):
            for col in range(self.grid_width):
                room = Room(self.tilemap, row, col)
                room.num_enemies_to_spawn = random.randint(2, 4 + self.floor_number)
                self.rooms[(row, col)] = room
        
        # Place ladder in a random room (not starting room)
        while True:
            self.ladder_room_pos = (
                random.randint(0, self.grid_height - 1),
                random.randint(0, self.grid_width - 1)
            )
            if self.ladder_room_pos != self.player_room_pos:
                break
        
        self.rooms[self.ladder_room_pos].has_ladder = True

        # Only spawn enemies for the current room initially, to avoid loading all rooms at once
        self.get_current_room().spawn_enemies(self.get_current_room().num_enemies_to_spawn)
        
        print(f"Floor {self.floor_number} generated: {self.grid_width}x{self.grid_height} grid")
        print(f"Starting at room {self.player_room_pos}")
        print(f"Ladder is in room {self.ladder_room_pos}")
    
    def get_current_room(self):
        return self.rooms.get(self.player_room_pos)
    
    def get_adjacent_rooms(self):
        """Get all adjacent rooms to current position"""
        adjacent = {}
        row, col = self.player_room_pos
        
        # North
        if row > 0:
            adjacent['north'] = self.rooms.get((row - 1, col))
        # South
        if row < self.grid_height - 1:
            adjacent['south'] = self.rooms.get((row + 1, col))
        # West
        if col > 0:
            adjacent['west'] = self.rooms.get((row, col - 1))
        # East
        if col < self.grid_width - 1:
            adjacent['east'] = self.rooms.get((row, col + 1))
        
        return adjacent
    
    def transition_to_room(self, direction, player):
        """Move player to adjacent room in specified direction"""
        row, col = self.player_room_pos
        
        # Calculate new room position
        if direction == 'north':
            new_pos = (row - 1, col)
        elif direction == 'south':
            new_pos = (row + 1, col)
        elif direction == 'west':
            new_pos = (row, col - 1)
        elif direction == 'east':
            new_pos = (row, col + 1)
        else:
            return False
        
        # Check if new position is valid
        if new_pos not in self.rooms:
            return False
        
        # Update player position
        self.player_room_pos = new_pos
        new_room = self.get_current_room()

        # Spawn enemies lazily for rooms as they are entered
        new_room.spawn_enemies(new_room.num_enemies_to_spawn)

        spawn_pos = new_room.get_spawn_position(direction)
        player.pos = spawn_pos
        
        print(f"Moved to room {self.player_room_pos}")
        return True
    
    def check_ladder_interaction(self, player):
        current_room = self.get_current_room()
        if hasattr(current_room, 'has_ladder') and current_room.has_ladder:
            if current_room.ladder_rect.colliderect(player.get_rect()):
                return True
        return False
    
    def all_enemies_defeated(self):
        for room in self.rooms.values():
            for enemy in room.enemies:
                if enemy.health.is_alive():
                    return False
        return True
    
    def update(self, dt, player):
        # Update only current and adjacent rooms for performance
        self.get_current_room().update(dt, player)
        
        # Also update adjacent rooms so enemies don't freeze
        for adjacent_room in self.get_adjacent_rooms().values():
            if adjacent_room:
                adjacent_room.update(dt, player)
    
    def draw(self, screen, camera):
        """Draw current room and adjacent rooms"""
        current_room = self.get_current_room()
        
        # Draw current room
        current_room.draw(screen, camera)
        
        # Draw adjacent rooms with offset
        row, col = self.player_room_pos
        map_width = self.tilemap.width
        map_height = self.tilemap.height
        
        adjacent = self.get_adjacent_rooms()
        
        # North room
        if 'north' in adjacent and adjacent['north']:
            camera.draw_offset_room(adjacent['north'], screen, self.tilemap, 0, -map_height)
        
        # South room
        if 'south' in adjacent and adjacent['south']:
            camera.draw_offset_room(adjacent['south'], screen, self.tilemap, 0, map_height)
        
        # West room
        if 'west' in adjacent and adjacent['west']:
            camera.draw_offset_room(adjacent['west'], screen, self.tilemap, -map_width, 0)
        
        # East room
        if 'east' in adjacent and adjacent['east']:
            camera.draw_offset_room(adjacent['east'], screen, self.tilemap, map_width, 0)
    
    def get_all_enemies(self):
        """Get only enemies in current room"""
        return self.get_current_room().enemies


class FloorManager:
    def __init__(self, tilemap):
        self.tilemap = tilemap
        self.current_floor_number = 1
        self.current_floor = None
        self.transitioning = False
        
        self.generate_new_floor()
    
    def generate_new_floor(self):
        self.current_floor = Floor(self.tilemap, self.current_floor_number)
    
    def descend_floor(self, player):
        self.current_floor_number += 1
        self.generate_new_floor()
        
        spawn_pos = self.current_floor.get_current_room().get_center_position()
        player.pos = spawn_pos
    
    def check_ladder_access(self, player):
        return self.current_floor.check_ladder_interaction(player)
    
    def transition_room(self, direction, player):
        return self.current_floor.transition_to_room(direction, player)
    
    def update(self, dt, player):
        self.current_floor.update(dt, player)
    
    def draw(self, screen, camera):
        self.current_floor.draw(screen, camera)
    
    def get_current_room(self):
        return self.current_floor.get_current_room()
    
    def get_all_enemies(self):
        return self.current_floor.get_all_enemies()