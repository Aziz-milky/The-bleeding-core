# floor.py - Procedural dungeon graph with room types, BSP layout, per-room grids
import pygame
import random
from room import Room
from procgen import generate_room_grid

FINAL_FLOOR = 5

# ── Room type distribution per floor ─────────────────────────────────────────
# Format: list of (room_type, weight) — boss and start are forced, rest are random
_TYPE_POOL = {
    1: [("normal", 70), ("safe", 15), ("treasure", 10), ("shop", 5)],
    2: [("normal", 60), ("safe", 12), ("treasure", 15), ("shop", 13)],
    3: [("normal", 55), ("safe", 10), ("treasure", 18), ("shop", 17)],
    4: [("normal", 50), ("safe",  8), ("treasure", 22), ("shop", 20)],
    5: [("normal", 45), ("safe",  5), ("treasure", 25), ("shop", 25)],
}


def _pick_room_type(floor_number: int) -> str:
    pool = _TYPE_POOL.get(floor_number, _TYPE_POOL[5])
    types, weights = zip(*pool)
    return random.choices(types, weights=weights)[0]


# ── Dungeon Graph ─────────────────────────────────────────────────────────────

def _build_dungeon_graph(grid_w: int, grid_h: int, floor_number: int,
                          start: tuple, boss_pos: tuple) -> dict:
    """
    Returns a dict: (row,col) -> set of neighbour (row,col)
    Uses a randomised spanning tree (Wilson's algorithm variant) so every
    room is reachable, then adds a few extra edges for loops.
    """
    all_cells = [(r, c) for r in range(grid_h) for c in range(grid_w)]
    adj = {cell: set() for cell in all_cells}

    def neighbours(cell):
        r, c = cell
        result = []
        if r > 0:          result.append((r-1, c))
        if r < grid_h - 1: result.append((r+1, c))
        if c > 0:          result.append((r, c-1))
        if c < grid_w - 1: result.append((r, c+1))
        return result

    # Random walk spanning tree (loop-erased)
    in_tree = {start}
    not_in  = [c for c in all_cells if c != start]
    random.shuffle(not_in)

    for cell in not_in:
        path  = [cell]
        cur   = cell
        visited_path = {cell}
        while cur not in in_tree:
            nbs = neighbours(cur)
            nxt = random.choice(nbs)
            if nxt in visited_path:
                # erase loop
                idx = path.index(nxt)
                for erased in path[idx+1:]:
                    visited_path.discard(erased)
                path = path[:idx+1]
            else:
                path.append(nxt)
                visited_path.add(nxt)
            cur = nxt
        # commit path
        for i in range(len(path) - 1):
            a, b = path[i], path[i+1]
            adj[a].add(b)
            adj[b].add(a)
            in_tree.add(a)
        in_tree.add(cur)

    # Add ~30% extra random edges for loops (makes navigation more interesting)
    extra = max(1, int(len(all_cells) * 0.3))
    for _ in range(extra):
        cell = random.choice(all_cells)
        nbs  = neighbours(cell)
        if nbs:
            nb = random.choice(nbs)
            adj[cell].add(nb)
            adj[nb].add(cell)

    return adj


def _direction(a, b):
    r1, c1 = a
    r2, c2 = b
    if r2 < r1: return "north"
    if r2 > r1: return "south"
    if c2 < c1: return "west"
    if c2 > c1: return "east"
    return None


# ── Floor class ───────────────────────────────────────────────────────────────

class Floor:
    def __init__(self, tilemap, floor_number: int):
        self.tilemap        = tilemap
        self.floor_number   = floor_number

        # Grid size grows with floor depth
        base = 3
        extra = min(floor_number - 1, 2)          # up to 5×5 by floor 3
        self.grid_width  = base + extra
        self.grid_height = base + extra

        self.rooms: dict        = {}
        self.adj_graph: dict    = {}
        self.player_room_pos    = (self.grid_height // 2, self.grid_width // 2)
        self.boss_room_pos      = None

        self._generate()

    # ── Generation ────────────────────────────────────────────────────────────

    def _generate(self):
        start     = self.player_room_pos
        gw, gh    = self.grid_width, self.grid_height

        # Pick boss room — far from start, not same cell
        candidates = [(r, c) for r in range(gh) for c in range(gw)
                      if (r, c) != start]
        # Prefer corners/edges
        edges = [p for p in candidates
                 if p[0] in (0, gh-1) or p[1] in (0, gw-1)]
        boss_pos = random.choice(edges if edges else candidates)
        self.boss_room_pos = boss_pos

        # Build connection graph
        self.adj_graph = _build_dungeon_graph(gw, gh, self.floor_number,
                                              start, boss_pos)

        # Assign room types
        type_map = {}
        for pos in [(r, c) for r in range(gh) for c in range(gw)]:
            if pos == boss_pos:
                type_map[pos] = "boss"
            elif pos == start:
                type_map[pos] = "normal"
            else:
                type_map[pos] = _pick_room_type(self.floor_number)

        # Limit to exactly one shop per floor
        shop_seen = False
        non_shop_pool = [(t, w) for t, w in _TYPE_POOL.get(self.floor_number, _TYPE_POOL[5])
                         if t != "shop"]
        for pos in [(r, c) for r in range(gh) for c in range(gw)]:
            if pos in (boss_pos, start):
                continue
            if type_map[pos] == "shop":
                if shop_seen:
                    ts, ws = zip(*non_shop_pool)
                    type_map[pos] = random.choices(ts, weights=ws)[0]
                else:
                    shop_seen = True

        # Create rooms
        for pos in [(r, c) for r in range(gh) for c in range(gw)]:
            room_type = type_map[pos]
            doors_set = set()
            for nb in self.adj_graph[pos]:
                d = _direction(pos, nb)
                if d:
                    doors_set.add(d)

            grid, layout_name = generate_room_grid(
                room_type=room_type,
                doors=doors_set,
                seed=None,
            )

            room = Room(self.tilemap, pos[0], pos[1],
                        room_type=room_type,
                        doors_set=doors_set,
                        grid=grid)
            room.layout_name = layout_name
            room.num_enemies_to_spawn = random.randint(
                max(1, self.floor_number), 3 + self.floor_number)
            room.floor_number = self.floor_number
            self.rooms[pos]   = room

        # Spawn enemies only in start room immediately
        start_room = self.get_current_room()
        start_room.activate(self.tilemap)

        print(f"Floor {self.floor_number}: {gw}x{gh} grid, "
              f"boss at {boss_pos}, start at {start}")

    # ── Accessors ─────────────────────────────────────────────────────────────

    def get_current_room(self):
        return self.rooms.get(self.player_room_pos)

    def get_adjacent_rooms(self) -> dict:
        """Returns {direction: Room} for connected neighbours."""
        adj = {}
        for nb in self.adj_graph.get(self.player_room_pos, set()):
            d = _direction(self.player_room_pos, nb)
            if d:
                adj[d] = self.rooms[nb]
        return adj

    # ── Transitions ───────────────────────────────────────────────────────────

    def transition_to_room(self, direction: str, player) -> bool:
        deltas = {"north": (-1, 0), "south": (1, 0),
                  "west":  (0, -1), "east":  (0, 1)}
        if direction not in deltas:
            return False
        dr, dc  = deltas[direction]
        row, col = self.player_room_pos
        new_pos = (row + dr, col + dc)
        if new_pos not in self.rooms:
            return False

        self.player_room_pos = new_pos
        new_room = self.get_current_room()
        new_room.activate(self.tilemap)
        player.pos = new_room.get_spawn_position(direction)
        return True

    def check_ladder_interaction(self, player) -> bool:
        room = self.get_current_room()
        return (getattr(room, 'has_ladder', False) and
                room.ladder_rect.colliderect(player.get_rect()))

    # ── Update / Draw ─────────────────────────────────────────────────────────

    def update(self, dt, player):
        self.get_current_room().update(dt, player)

    def draw(self, screen, camera):
        cur = self.get_current_room()
        # Draw adjacent rooms first (behind)
        map_w = self.tilemap.width
        map_h = self.tilemap.height
        adj   = self.get_adjacent_rooms()
        offsets = {
            "north": (0,    -map_h),
            "south": (0,     map_h),
            "west":  (-map_w, 0),
            "east":  (map_w,  0),
        }
        for d, room in adj.items():
            if room:
                ox, oy = offsets[d]
                camera.draw_offset_room(room, screen, self.tilemap, ox, oy)

        # Draw current room on top
        cur.draw(screen, camera)

    def get_all_enemies(self):
        return self.get_current_room().enemies


# ── FloorManager ──────────────────────────────────────────────────────────────

class FloorManager:
    def __init__(self, tilemap):
        self.tilemap              = tilemap
        self.current_floor_number = 1
        self.current_floor        = None
        self.generate_new_floor()

    def generate_new_floor(self):
        self.current_floor = Floor(self.tilemap, self.current_floor_number)
        # Apply start room grid to shared tilemap
        start_room = self.current_floor.get_current_room()
        self.tilemap.set_grid(start_room.grid, start_room.room_type,
                              getattr(start_room, "layout_name", ""))

    def descend_floor(self, player):
        self.current_floor_number += 1
        self.generate_new_floor()
        start = self.current_floor.get_current_room()
        player.pos = start.get_center_position()

    def check_ladder_access(self, player) -> bool:
        return self.current_floor.check_ladder_interaction(player)

    def transition_room(self, direction: str, player) -> bool:
        result = self.current_floor.transition_to_room(direction, player)
        if result:
            cur = self.current_floor.get_current_room()
            self.tilemap.set_grid(cur.grid, cur.room_type,
                                  getattr(cur, "layout_name", ""))
        return result

    def check_boss_defeat(self):
        floor     = self.current_floor
        boss_room = floor.rooms.get(floor.boss_room_pos)
        if not boss_room or not boss_room.enemies_spawned:
            return None
        if boss_room.has_ladder:
            return None
        bosses = [e for e in boss_room.enemies if getattr(e, 'is_boss', False)]
        if not bosses:
            return None
        if all(not b.health.is_alive() for b in bosses):
            if self.current_floor_number >= FINAL_FLOOR:
                return "victory"
            boss_room.has_ladder = True
            print(f"Boss defeated — ladder revealed on floor {self.current_floor_number}")
            return "ladder_revealed"
        return None

    def update(self, dt, player):
        self.current_floor.update(dt, player)

    def draw(self, screen, camera):
        self.current_floor.draw(screen, camera)

    def get_current_room(self):
        return self.current_floor.get_current_room()

    def get_all_enemies(self):
        return self.current_floor.get_all_enemies()
