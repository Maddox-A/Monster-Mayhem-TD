# Change 253: Map 4 (the tutorial map) gets the round portal from Maddox's picture ("Portal picture from Maddox.png"
# in assets/Originals) instead of its own portals. (Change 252 used the portals cut from Map 3's picture;
# this replaces that.) The picture's background is cut away (it is an oval round the rim), the sprite is made
# the right size, and it goes on top of Map 4's two portals. Before that, the old portals are painted over with
# plain ground.
# Usage (from the project folder): python tools/new_maps/swap_map4_portals.py
import math
import random
import pygame

SCALE_X = 1536 / 1280           # game pixels -> picture pixels
SCALE_Y = 1024 / 720
RIM_CENTRE = (46, 49)           # the middle of the portal's rim in Maddox's picture
RIM_HALF = (35.5, 40.5)         # its half width and half height
OLD_RADIUS = 62                 # how far round an old portal gets painted over
FEATHER = 1.5                   # the oval's edge fades out over this many pixels

# where the portals go on Map 4 (picture pixels), where the old portal was, and a clear bit of ground to copy over it
TARGETS = [
    [(846, 213), (846, 217), (534, 134)],
    [(44, 762), (44, 762), (70, 630)],
]


def cut_portal(source):
    """The portal alone (an oval with a soft edge), made the right size for Map 4's picture."""
    piece = pygame.Surface((int(RIM_HALF[0] * 2 + 4), int(RIM_HALF[1] * 2 + 4)), pygame.SRCALPHA)
    for x in range(piece.get_width()):
        for y in range(piece.get_height()):
            source_x = int(RIM_CENTRE[0] - RIM_HALF[0] - 2 + x)
            source_y = int(RIM_CENTRE[1] - RIM_HALF[1] - 2 + y)
            if source_x < 0 or source_y < 0 or source_x >= source.get_width() or source_y >= source.get_height():
                continue
            dx = (source_x - RIM_CENTRE[0]) / RIM_HALF[0]
            dy = (source_y - RIM_CENTRE[1]) / RIM_HALF[1]
            distance = math.sqrt(dx * dx + dy * dy)            # 1 = on the edge of the oval
            if distance >= 1:
                continue
            colour = source.get_at((source_x, source_y))
            alpha = 255
            edge = 1 - FEATHER / RIM_HALF[0]
            if distance > edge:
                alpha = int(255 * (1 - distance) / (1 - edge))
            piece.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    # In Maddox's picture the portal is 70 x 81 pixels on the screen, which is 84 x 115 in the map's picture
    width = round(RIM_HALF[0] * 2 * SCALE_X)
    height = round(RIM_HALF[1] * 2 * SCALE_Y)
    return pygame.transform.smoothscale(piece, (round(piece.get_width() * SCALE_X), round(piece.get_height() * SCALE_Y)))


def paint_over(picture, centre, ground_centre):
    """Covers an old portal with a copy of a clear piece of ground (a circle with a soft edge)."""
    patch = pygame.Surface((OLD_RADIUS * 2 + 1, OLD_RADIUS * 2 + 1), pygame.SRCALPHA)
    for x in range(patch.get_width()):
        for y in range(patch.get_height()):
            distance = math.sqrt((x - OLD_RADIUS) ** 2 + (y - OLD_RADIUS) ** 2)
            if distance > OLD_RADIUS:
                continue
            source_x = ground_centre[0] - OLD_RADIUS + x
            source_y = ground_centre[1] - OLD_RADIUS + y
            colour = picture.get_at((source_x, source_y))
            alpha = 255
            if distance > OLD_RADIUS - 6:
                alpha = int(255 * (OLD_RADIUS - distance) / 6)
            patch.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    picture.blit(patch, (centre[0] - OLD_RADIUS, centre[1] - OLD_RADIUS))


source = pygame.image.load("assets/Originals/Portal picture from Maddox.png")
map4 = pygame.image.load("assets/Originals/Map 4 (before the change 252).png")     # the picture with Map 4's own portals
portal = cut_portal(source)
for centre, old_centre, ground_centre in TARGETS:
    clean = map4.copy()                  # (the ground is copied from the picture as it was, not from a part already painted)
    paint_over(map4, old_centre, ground_centre)
    if old_centre != centre:
        paint_over(map4, centre, ground_centre)
    map4.blit(portal, portal.get_rect(center=centre))
pygame.image.save(map4, "assets/Maps/Map 4.png")
print("saved assets/Maps/Map 4.png")
