# tilemap.py - Tiled map loader
import pygame
import pytmx

class TileMap:
    def __init__(self, filename):
        self.width = 1408
        self.height = 768
        self.tile_width = 32
        self.tile_height = 32
        self.collision_tiles = set()
        self.player_spawn = (704, 384)
        self.enemy_spawns = []
        self.loaded = False
        
        try:
            self.tmx_data = pytmx.load_pygame(filename)
            self.width = self.tmx_data.width * self.tmx_data.tilewidth
            self.height = self.tmx_data.height * self.tmx_data.tileheight
            self.tile_width = self.tmx_data.tilewidth
            self.tile_height = self.tmx_data.tileheight
            self.loaded = True
            
            self.load_collision_layer()
            self.load_spawn_points()
            
        except Exception as e:
            print(f"Could not load tilemap: {filename} - {e}")
    
    def load_collision_layer(self):
        for layer in self.tmx_data.layers:
            if hasattr(layer, 'name') and layer.name == "collision":
                if isinstance(layer, pytmx.TiledTileLayer):
                    for x, y, gid in layer:
                        if gid != 0:
                            self.collision_tiles.add((x, y))
    
    def load_spawn_points(self):
        if hasattr(self.tmx_data, 'objects'):
            for obj in self.tmx_data.objects:
                if obj.name == "player_spawn":
                    self.player_spawn = (obj.x, obj.y)
                elif obj.name == "enemy_spawn":
                    self.enemy_spawns.append((obj.x, obj.y))
    
    def is_collision(self, x, y):
        tile_x = int(x // self.tile_width)
        tile_y = int(y // self.tile_height)
        return (tile_x, tile_y) in self.collision_tiles
    
    def render(self, surface, camera):
        if not self.loaded:
            return
        
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    if gid != 0:
                        tile = self.tmx_data.get_tile_image_by_gid(gid)
                        if tile:
                            world_x = x * self.tile_width
                            world_y = y * self.tile_height
                            pos = camera.apply(pygame.math.Vector2(world_x, world_y))
                            surface.blit(tile, (int(pos.x), int(pos.y)))
    
    def render_offset(self, surface, camera, offset_x, offset_y):
        """Render tilemap at an offset position (for adjacent rooms)"""
        if not self.loaded:
            return
        
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    if gid != 0:
                        tile = self.tmx_data.get_tile_image_by_gid(gid)
                        if tile:
                            world_x = x * self.tile_width
                            world_y = y * self.tile_height
                            pos = camera.apply(pygame.math.Vector2(world_x, world_y))
                            surface.blit(tile, (int(pos.x) + offset_x, int(pos.y) + offset_y))