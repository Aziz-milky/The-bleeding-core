# The Bleeding Core — Merged

Merged from two branches:
- `main`: Original TMX tilemap + **leaderboard & lobby system** (leaderboard.py, lobby.py)
- `milkyV2`: **Procedural dungeon generation** (procgen.py, upgraded floor/room/tilemap/gui)

## What's included from each branch

### From milkyV2 (procgen system)
- `procgen.py` — Procedural tile renderer, BSP dungeon graph, walkable position queries
- `floor.py` — Room type distribution per floor (normal/safe/treasure/shop/boss), dungeon graph
- `room.py` — Multiple room types with colour-coded doors, room labels, activation system, procgen-aware enemy spawning
- `tilemap.py` — Hybrid TMX/procedural: TMX used only for door object data, rendering via ProceduralTileRenderer
- `gui.py` — Minimap shows corridors between rooms, colour-coded by room type, dynamic grid resize per floor

### From main (lobby/leaderboard system)
- `leaderboard.py` — JSON-persisted run history, score formula (kills/damage/rooms/time)
- `lobby.py` — Full leaderboard screen with highlighted latest run, play again option

### Hand-merged (conflicting files)
- `game.py` — milkyV2 procgen base + main's lobby/leaderboard integration restored
- `menu.py` — milkyV2 base + LOBBY button re-added between SETTINGS and QUIT

### Unchanged (identical in both branches)
- `camera.py` (main's cleaner whitespace kept), `enemy.py`, `health.py`, `menu.py`,
  `pickup.py`, `player.py`, `run_stats.py`, `run_summary.py`, `weapon.py`

## Running
```
python game.py
```
Requires: pygame, pytmx
