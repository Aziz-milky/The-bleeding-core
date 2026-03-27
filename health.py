# health.py - Health system
class Health:
    def __init__(self, max_health):
        self.max_health = max_health
        self.current_health = max_health
    
    def take_damage(self, amount):
        self.current_health -= amount
        self.current_health = max(0, self.current_health)
        return self.current_health <= 0
    
    def heal(self, amount):
        old_health = self.current_health
        self.current_health += amount
        self.current_health = min(self.max_health, self.current_health)
        return self.current_health - old_health
    
    def is_alive(self):
        return self.current_health > 0
    
    def get_health_percentage(self):
        return self.current_health / self.max_health