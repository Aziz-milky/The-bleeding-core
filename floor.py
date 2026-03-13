# floor.py - Floor generation and management
import pygame
import random
from room import Room

class Floor:
    def __init__(self, tilemap, floor_number):
        self.tilemap = tilemap
        self.floor_number = floor_number
        self.num_rooms = self.calculate_num_rooms()
        
        self.rooms = []
        self.current_room_index = 0
        self.ladder_room_index = None
        
        self.generate_floor()
    
    def calculate_num_rooms(self):
        base_rooms = 5
        increment_per_floor = 2
        return base_rooms + (self.floor_number - 1) * increment_per_floor
    
    def generate_floor(self):
        for i in range(self.num_rooms):
            room = Room(self.tilemap)
            
            num_enemies = random.randint(3, 5 + self.floor_number)
            room.spawn_enemies(num_enemies)
            
            self.rooms.append(room)
        
        self.ladder_room_index = random.randint(0, self.num_rooms - 1)
        self.rooms[self.ladder_room_index].has_ladder = True
        
        print(f"Floor {self.floor_number} generated with {self.num_rooms} rooms")
        print(f"Ladder is in room {self.ladder_room_index + 1}")
    
    def get_current_room(self):
        return self.rooms[self.current_room_index]
    
    def transition_to_room(self, direction, player):
        current_room = self.get_current_room()
        
        if direction not in current_room.doors:
            return False
        
        self.current_room_index = (self.current_room_index + 1) % self.num_rooms
        
        new_room = self.get_current_room()
        spawn_pos = new_room.get_spawn_position(direction)
        player.pos = spawn_pos
        
        return True
    
    def check_ladder_interaction(self, player):
        current_room = self.get_current_room()
        if hasattr(current_room, 'has_ladder') and current_room.has_ladder:
            if current_room.ladder_rect.colliderect(player.get_rect()):
                return True
        return False
    
    def all_enemies_defeated(self):
        for room in self.rooms:
            for enemy in room.enemies:
                if enemy.health.is_alive():
                    return False
        return True
    
    def update(self, dt, player):
        self.get_current_room().update(dt, player)
    
    def draw(self, screen, camera):
        self.get_current_room().draw(screen, camera)
    
    def get_all_enemies(self):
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