#!/usr/bin/env python
"""Test if all modules import correctly"""

try:
    print("Testing imports...")
    import game
    print("✓ game.py imports successfully")
except Exception as e:
    print(f"✗ game.py import failed: {e}")

try:
    import floor
    print("✓ floor.py imports successfully")
except Exception as e:
    print(f"✗ floor.py import failed: {e}")

try:
    import room
    print("✓ room.py imports successfully")
except Exception as e:
    print(f"✗ room.py import failed: {e}")

try:
    import camera
    print("✓ camera.py imports successfully")
except Exception as e:
    print(f"✗ camera.py import failed: {e}")

try:
    import tilemap
    print("✓ tilemap.py imports successfully")
except Exception as e:
    print(f"✗ tilemap.py import failed: {e}")

try:
    import enemy
    print("✓ enemy.py imports successfully")
except Exception as e:
    print(f"✗ enemy.py import failed: {e}")

print("\nAll imports complete!")
