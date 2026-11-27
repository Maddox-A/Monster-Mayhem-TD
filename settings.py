# settings.py
# Stores constant values used across the whole game, so they can be changed in one place.

import os

# Window (R: 1280x720 window)
WIDTH = 1280
HEIGHT = 720
FPS = 60
TITLE = "Monster Mayhem TD"

# Colours (R, G, B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (60, 180, 75)
DARK_GREEN = (30, 120, 45)
RED = (200, 50, 50)
GREY = (120, 120, 120)
DARK_GREY = (40, 40, 40)
YELLOW = (240, 200, 40)
BLUE = (60, 120, 220)

# File paths, worked out from where this file is, so the game works from any folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
MAPS_DIR = os.path.join(ASSETS_DIR, "Maps")
MONSTERS_DIR = os.path.join(ASSETS_DIR, "Monsters")
TURRETS_DIR = os.path.join(ASSETS_DIR, "Turrets")
CRYSTAL_IMAGE = os.path.join(ASSETS_DIR, "Crystal Image.png")

# Gameplay values
START_HEALTH = 100
DIFFICULTIES = {
    "Easy":   {"multiplier": 1, "crystals": 300},
    "Medium": {"multiplier": 2, "crystals": 250},
    "Hard":   {"multiplier": 3, "crystals": 200},
}