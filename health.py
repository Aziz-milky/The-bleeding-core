# health.py - Health component that can be used by player and enemies
class Health:
    def __init__(self, max_health):
        self.max_health = max_health
        self.current_health = max_health
    
    def take_damage(self, amount):
        """
        Reduce health by damage amount
        Returns True if entity died (health <= 0)
        """
        self.current_health -= amount
        self.current_health = max(0, self.current_health)  # Don't go below 0
        return self.current_health <= 0
    
    def heal(self, amount):
        """
        Restore health, but don't exceed max_health
        Returns actual amount healed
        """
        old_health = self.current_health
        self.current_health += amount
        self.current_health = min(self.max_health, self.current_health)
        return self.current_health - old_health
    
    def is_alive(self):
        """Check if entity is still alive"""
        return self.current_health > 0
    
    def get_health_percentage(self):
        """Get health as a percentage (0.0 to 1.0)"""
        return self.current_health / self.max_health