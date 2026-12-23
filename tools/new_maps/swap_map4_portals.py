# Change 253: Map 4 (the tutorial map) gets the round portal from Maddox's picture ("Portal picture from Maddox.png"
# in assets/Originals) instead of its own portals. (Change 252 used the portals cut from Map 3's picture;
# this replaces that.)
# Change 254: the grass round the new portals did not match the rest of the map (the old portals were painted
# over with a circle of copied grass, which also cut off the end of the path). Now nothing is painted over:
# the new portal is made big enough to cover the old one completely, so the map's own grass and path stay
# exactly as they were, and the path runs right up to (and under) the portal's rim. The blue-grey background
# of Maddox's picture is also cut away properly (before, a little of it was left at the edges).
# Usage (from the project folder): python tools/new_maps/swap_map4_portals.py
import math
import pygame

RIM_CENTRE = (45.5, 48)         # the middle of the portal's rim in Maddox's picture
RIM_HALF = (35, 39.5)           # its half width and half height (a little more than the rim, so nothing is cut off)
CORE_HALF = (28, 32)            # inside this oval everything is kept (so the dark hole is never cut away)
FEATHER = 1.5                   # the oval's edge fades out over this many pixels

# The map picture is 1536 x 1024 but the game shows it at 1280 x 720, so it is squashed more up-and-down
# than side-to-side. The portal is stretched by these amounts so it looks the same shape as Maddox's picture.
SCALE_X = 1.45
SCALE_Y = SCALE_X * (1024 / 720) / (1536 / 1280)

# where the old portals are on Map 4 (picture pixels) - the new ones go in the same places
TARGETS = [(842, 217), (46, 760)]


def is_background(colour):
    """True for the blue-grey ground in Maddox's picture (the rim is brown, the inside is green and black)."""
    red = colour[0]
    green = colour[1]
    blue = colour[2]
    return blue > red + 8 and green > red + 5


def in_oval(x, y, half):
    """How far (x, y) is from the rim's middle: under 1 means inside the oval."""
    dx = (x - RIM_CENTRE[0]) / half[0]
    dy = (y - RIM_CENTRE[1]) / half[1]
    return math.sqrt(dx * dx + dy * dy)


def find_background(source):
    """Every background pixel joined to the edge of the picture (a flood fill, using a queue)."""
    width = source.get_width()
    height = source.get_height()
    background = set()
    queue = []
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))
    position = 0
    while position < len(queue):
        x, y = queue[position]
        position = position + 1
        if (x, y) in background:
            continue
        if x < 0 or y < 0 or x >= width or y >= height:
            continue
        if in_oval(x, y, CORE_HALF) < 1:
            continue
        if not is_background(source.get_at((x, y))):
            continue
        background.add((x, y))
        queue.append((x + 1, y))
        queue.append((x - 1, y))
        queue.append((x, y + 1))
        queue.append((x, y - 1))
    return background


def cut_portal(source):
    """The portal alone (no background), made the right size for Map 4's picture."""
    background = find_background(source)
    left = int(RIM_CENTRE[0] - RIM_HALF[0] - 2)
    top = int(RIM_CENTRE[1] - RIM_HALF[1] - 2)
    piece = pygame.Surface((int(RIM_HALF[0] * 2 + 4), int(RIM_HALF[1] * 2 + 4)), pygame.SRCALPHA)
    for x in range(piece.get_width()):
        for y in range(piece.get_height()):
            source_x = left + x
            source_y = top + y
            if source_x < 0 or source_y < 0 or source_x >= source.get_width() or source_y >= source.get_height():
                continue
            if (source_x, source_y) in background:
                continue
            distance = in_oval(source_x, source_y, RIM_HALF)
            if distance >= 1:
                continue
            colour = source.get_at((source_x, source_y))
            alpha = 255
            edge = 1 - FEATHER / RIM_HALF[0]
            if distance > edge:
                alpha = int(255 * (1 - distance) / (1 - edge))
            piece.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    new_size = (round(piece.get_width() * SCALE_X), round(piece.get_height() * SCALE_Y))
    return pygame.transform.smoothscale(piece, new_size)


source = pygame.image.load("assets/Originals/Portal picture from Maddox.png")
map4 = pygame.image.load("assets/Originals/Map 4 (before the change 252).png")     # the picture with Map 4's own portals
portal = cut_portal(source)
for centre in TARGETS:
    map4.blit(portal, portal.get_rect(center=centre))
pygame.image.save(map4, "assets/Maps/Map 4.png")
print("saved assets/Maps/Map 4.png, portal size", portal.get_size())
