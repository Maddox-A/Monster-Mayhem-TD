# Change 252: Map 4 (the tutorial map) gets the round portals from Map 3 instead of its own.
# Each Map 3 portal is cut out (an oval with soft edges) and put on top of Map 4's portal.
# Usage (from the project folder): python tools/new_maps/swap_map4_portals.py
import math
import pygame

SCALE_X = 1536 / 1280           # game pixels -> picture pixels
SCALE_Y = 1024 / 720

# [where the portal is on Map 3 (picture pixels), where it goes on Map 4 (picture pixels), half width, half height]
PORTALS = [
    [(323, 183), (846, 213), 57, 65],       # the top (entrance) portal
    [(52, 516), (52, 779), 57, 65],         # the bottom left (exit) portal - it is cut by the edge of the picture, as on Map 3
]
FEATHER = 4                     # the oval's edge fades out over this many pixels


def cut_oval(source, centre, half_width, half_height):
    """A picture of the oval round centre, see-through outside it (soft edge)."""
    width = half_width * 2 + 2
    height = half_height * 2 + 2
    piece = pygame.Surface((width, height), pygame.SRCALPHA)
    for x in range(width):
        for y in range(height):
            source_x = centre[0] - half_width - 1 + x
            source_y = centre[1] - half_height - 1 + y
            if source_x < 0 or source_y < 0 or source_x >= source.get_width() or source_y >= source.get_height():
                continue
            dx = (x - width / 2) / half_width
            dy = (y - height / 2) / half_height
            distance = math.sqrt(dx * dx + dy * dy)            # 1 = on the edge of the oval
            edge = 1 - FEATHER / half_width
            if distance >= 1:
                continue
            colour = source.get_at((source_x, source_y))
            alpha = 255
            if distance > edge:
                alpha = int(255 * (1 - distance) / (1 - edge))
            piece.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    return piece


map3 = pygame.image.load("assets/Maps/Map 3.png")
map4 = pygame.image.load("assets/Originals/Map 4 (before the change 252).png")
for source_centre, target_centre, half_width, half_height in PORTALS:
    piece = cut_oval(map3, source_centre, half_width, half_height)
    map4.blit(piece, piece.get_rect(center=target_centre))
pygame.image.save(map4, "assets/Maps/Map 4.png")
print("saved assets/Maps/Map 4.png")
