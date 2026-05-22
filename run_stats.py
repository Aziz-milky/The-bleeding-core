# run_stats.py
# Tracks all statistics during a single run.
# Add new fields here as the game grows (boss kills, rooms cleared, items used, etc.)

class RunStats:
    def __init__(self):
        self.time_survived     = 0.0   # seconds the player was alive
        self.enemies_killed    = 0
        self.damage_dealt      = 0
        self.damage_taken      = 0
        self.rooms_cleared     = 0     # hook this up once room system exists
        # ── extend here freely ────────────────────────────────────────────────
        # self.bosses_defeated = 0
        # self.items_collected = 0
        # self.highest_combo   = 0

    # ── update every game tick (only while player is alive) ──────────────────
    def tick(self, dt):
        self.time_survived += dt

    # ── discrete events ───────────────────────────────────────────────────────
    def record_kill(self):
        self.enemies_killed += 1

    def record_damage_dealt(self, amount):
        self.damage_dealt += int(amount)

    def record_damage_taken(self, amount):
        self.damage_taken += int(amount)

    def record_room_cleared(self):
        self.rooms_cleared += 1

    # ── helpers ───────────────────────────────────────────────────────────────
    def formatted_time(self):
        """Return time as MM:SS string."""
        total = int(self.time_survived)
        minutes, seconds = divmod(total, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def to_dict(self):
        """Flat dict — handy for future save / leaderboard systems."""
        return {
            "time_survived":  self.time_survived,
            "enemies_killed": self.enemies_killed,
            "damage_dealt":   self.damage_dealt,
            "damage_taken":   self.damage_taken,
            "rooms_cleared":  self.rooms_cleared,
        }
