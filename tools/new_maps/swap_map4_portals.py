# Change 253: Map 4 (the tutorial map) gets the round portal from Maddox's picture ("Portal picture from Maddox.png"
# in assets/Originals) instead of its own portals. (Change 252 used the portals cut from Map 3's picture;
# this replaces that.)
# Change 254: the grass round the new portals did not match the rest of the map (the old portals were painted
# over with a circle of copied grass, which also cut off the end of the path). Now nothing is painted over:
# the new portal is made big enough to cover the old one completely, so the map's own grass and path stay
# exactly as they were, and the path runs right up to (and under) the portal's rim. The blue-grey background
# of Maddox's picture is also cut away properly (before, a little of it was left at the edges).
# Change 256: the bottom-left portal moved up again so its bottom sits on the middle of the path, and the
# path now carries on under it (before, the path stopped where the old portal was). The old portal is
# covered with a copy of the path from three stones further along - the path is straight there, so the
# copy lines up with the real path and the grass beside it.
# Change 257: the path stopped going on past the portal - it now ends under the bottom of the portal's rim
# (grass is put back beyond that). The end is at the edge of a paving stone, so it looks like the real end of the path.
# Change 258: one more paving stone at the end of the path (part of it is under the portal), the end of the
# path gets a dark edge like its sides, and the patch is bigger with a softer edge so no dark ring shows round it.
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

# where the new portals go on Map 4 (picture pixels)
# (change 255: the bottom-left one moved up from y 760 to 736; change 256: up again to 699, so the bottom
# of its rim (699 + 71 = 770) is on the middle of the path)
TARGETS = [(842, 217), (46, 699)]

# The old bottom-left portal is covered with a copy of the map from further up the path
OLD_CENTRE = (46, 761)          # the old portal's middle
OLD_RADIUS = 68                 # it is about this big with its shadow (change 258: was 58, which left a dark ring)
PATH_STEP = (126, -87)          # three paving stones further along the path (measured: this lines up best)
SOFT_EDGE = 12                  # the patch fades in over this many pixels (change 258: was 6)

# Where the path ends (change 257): a line across the path through this point, at the edge of the paving
# stone that touches the bottom of the portal (tried 46, 58, 64, 69, 71, 73 and 75 - this one looked best)
# (change 258: one paving stone further, (71, 753) -> (30, 780), just past the gap between two stones)
PATH_END = (30, 780)
PATH_DIRECTION = (0.817, -0.576)    # one step along the path, towards the top right (the path's slope)
GRASS_STEP = -130               # the grass past the end is copied from this many pixels higher up
PATH_HALF_WIDTH = 36            # from the middle of the path to the outside of its black edge
END_EDGE = 2.5                  # how thick the dark edge at the end of the path is
END_COLOUR = (18, 14, 13)       # the same near-black as the path's sides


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


def cover_old_portal(picture):
    """Covers the old bottom-left portal with the path and grass from three stones further along."""
    clean = picture.copy()
    left = OLD_CENTRE[0] - OLD_RADIUS
    top = OLD_CENTRE[1] - OLD_RADIUS
    patch = pygame.Surface((OLD_RADIUS * 2 + 1, OLD_RADIUS * 2 + 1), pygame.SRCALPHA)
    for x in range(patch.get_width()):
        for y in range(patch.get_height()):
            map_x = left + x
            map_y = top + y
            if map_x < 0:
                continue
            distance = math.sqrt((map_x - OLD_CENTRE[0]) ** 2 + (map_y - OLD_CENTRE[1]) ** 2)
            if distance > OLD_RADIUS:
                continue
            # fade in at the round edge, so there is no hard line
            alpha = 255
            if OLD_RADIUS - distance < SOFT_EDGE:
                alpha = int(255 * (OLD_RADIUS - distance) / SOFT_EDGE)
            # how far along the path this pixel is from the path's end (below 0 = past the end)
            along = (map_x - PATH_END[0]) * PATH_DIRECTION[0] + (map_y - PATH_END[1]) * PATH_DIRECTION[1]
            # how far this pixel is from the middle of the path (sideways)
            across = (map_x - PATH_END[0]) * -PATH_DIRECTION[1] + (map_y - PATH_END[1]) * PATH_DIRECTION[0]
            if along < 0:
                colour = clean.get_at((map_x, map_y + GRASS_STEP))       # grass
            elif along < END_EDGE and abs(across) <= PATH_HALF_WIDTH:
                colour = END_COLOUR                                      # the dark edge at the end of the path
            else:
                colour = clean.get_at((map_x + PATH_STEP[0], map_y + PATH_STEP[1]))   # path
            patch.set_at((x, y), (colour[0], colour[1], colour[2], alpha))
    picture.blit(patch, (left, top))


source = pygame.image.load("assets/Originals/Portal picture from Maddox.png")
map4 = pygame.image.load("assets/Originals/Map 4 (before the change 252).png")     # the picture with Map 4's own portals
portal = cut_portal(source)
cover_old_portal(map4)
for centre in TARGETS:
    map4.blit(portal, portal.get_rect(center=centre))
pygame.image.save(map4, "assets/Maps/Map 4.png")
print("saved assets/Maps/Map 4.png, portal size", portal.get_size())
