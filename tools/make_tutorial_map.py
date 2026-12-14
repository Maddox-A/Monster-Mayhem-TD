"""
make_tutorial_map.py - draws the TUTORIAL MAP (map number 3, the file "Map 4.png") - change 188.

The layout comes from Maddox's own picture of the tutorial map (map_previews/tutorial_map_original_from_maddox.png):
the whole picture is used and FLIPPED left-to-right (like Map 3 was), so the path starts at the top and the exit
is at the bottom left. The map is then drawn again as pixel art in the same style as the other maps, but more
"zombie apocalypse": dead grass, dusk colours, gravestones, bones, broken fences and dead trees.
  - the river becomes the flowing green acid river of Frozen Falls (Map 3), with wooden bridges where the path
    crosses it (no lily pads, flowers or stepping stones)
  - the two stone circles have plain ground in the middle (no rocks), so towers can go there

Everything is worked out from ONE list of shapes (in screen pixels, 1280 x 720 - the same numbers as MAP_PATHS
in settings.py), so the stones are drawn exactly where the monsters walk.

Run it from the project folder:   python tools/make_tutorial_map.py
It makes:
  assets/Maps/Map 4.png                  the map picture (1536 x 1024, like the other maps)
  assets/Maps/Effects/Map 4 river.png    where the acid is (for the flowing ripples, and so towers can't go in it)
  assets/Maps/Effects/Map 4 blocked.png  where the trees, gravestones and fences are (towers can't go on them)
  map_previews/tutorial_map_*.png        previews (with the defences bar, and before / after)
and prints the numbers for settings.py (MAP_PATHS, PORTALS, POND_SPOTS, GROUND_COLOURS).
Change the numbers in the "LAYOUT" part below and run it again to change the map.
"""

import math
import os
import random
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(PROJECT, "map_previews", "tutorial_map_original_from_maddox.png")
MAP_FILE = os.path.join(PROJECT, "assets", "Maps", "Map 4.png")
RIVER_FILE = os.path.join(PROJECT, "assets", "Maps", "Effects", "Map 4 river.png")
BLOCKED_FILE = os.path.join(PROJECT, "assets", "Maps", "Effects", "Map 4 blocked.png")
PREVIEW_DIR = os.path.join(PROJECT, "map_previews")

SCREEN_W = 1280         # the game screen (all the layout numbers below are screen pixels)
SCREEN_H = 720
MAP_W = 1536            # the size of the map pictures
MAP_H = 1024
ART = 4                 # each "art pixel" is 4 x 4 map pixels (so it looks like pixel art)
LOW_W = MAP_W // ART    # the map is drawn small (384 x 256) and then made 4 times bigger
LOW_H = MAP_H // ART
SCALE_X = LOW_W / SCREEN_W
SCALE_Y = LOW_H / SCREEN_H

# ---------------------------------------------------------------------------------------------------------------
# LAYOUT (screen pixels). Traced from Maddox's picture after flipping it left-to-right.
# ---------------------------------------------------------------------------------------------------------------
START_PORTAL = (705, 212)       # at the top (just below the tutorial's message box, so it can be seen)
EXIT_PORTAL = (26, 548)         # bottom left, at the edge of the screen
PATH_STONES = 56                # how wide the stones are (the monsters walk in the middle 44 pixels)

# The two stone circles: centre x, centre y, radius across, radius up/down
RING_RIGHT = (936, 572, 122, 92)
RING_LEFT = (306, 258, 126, 90)
RING_RIGHT_JOIN = 224           # where the path joins each circle (degrees: 0 = right, 90 = bottom)
RING_LEFT_JOIN = 76

# The path is three pieces joined by the two circles (the points are smoothed into curves):
# 1. start portal -> over the river (bridge 1) -> down to the right circle
PIECE_1 = [START_PORTAL, (748, 236), (800, 262), (840, 290), (860, 325), (861, 380), (858, 440)]
# 2. from the right circle -> left over the river (bridge 2) -> the left circle
PIECE_2 = [(800, 478), (725, 458), (655, 443), (600, 428), (540, 406), (470, 378), (405, 354)]
# 3. from the left circle -> down to the exit portal
PIECE_3 = [(292, 378), (240, 415), (172, 458), (100, 500), (50, 533), EXIT_PORTAL]

# The acid river: its middle line from the right edge to the bottom-left corner, and how wide it is
RIVER = [(1320, 298), (1200, 304), (1090, 310), (990, 316), (905, 320), (840, 326), (780, 341), (720, 364),
         (664, 392), (620, 421), (580, 456), (540, 494), (494, 527), (432, 558), (352, 590), (262, 620),
         (172, 646), (82, 668), (-40, 694)]
RIVER_WIDTH = 58
BRIDGE_WIDTH = 64               # across the path (a bit wider than the stones, like Map 3's bridges)


# ---------------------------------------------------------------------------------------------------------------
# Helpers for the shapes
# ---------------------------------------------------------------------------------------------------------------
def catmull_rom(points, steps):
    """A smooth curve that goes through every point (each gap between points is split into 'steps' parts)."""
    padded = [points[0]] + points + [points[-1]]
    curve = []
    for i in range(1, len(padded) - 2):
        p0 = padded[i - 1]
        p1 = padded[i]
        p2 = padded[i + 1]
        p3 = padded[i + 2]
        for step in range(steps):
            t = step / steps
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            curve.append((x, y))
    curve.append(points[-1])
    return curve


def resample(points, spacing):
    """The same line, but with a point every 'spacing' pixels along it."""
    result = [points[0]]
    left_over = 0.0
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        length = math.hypot(x2 - x1, y2 - y1)
        if length == 0:
            continue
        along = spacing - left_over
        while along <= length:
            t = along / length
            result.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
            along = along + spacing
        left_over = length - (along - spacing)
    if math.hypot(result[-1][0] - points[-1][0], result[-1][1] - points[-1][1]) > spacing * 0.3:
        result.append(points[-1])
    else:
        result[-1] = points[-1]
    return result


def ring_point(ring, degrees):
    cx, cy, rx, ry = ring
    angle = math.radians(degrees)
    return (cx + rx * math.cos(angle), cy + ry * math.sin(angle))


def ring_arc(ring, start, end, step):
    """Points round a circle from 'start' to 'end' degrees (end can be less than start: then it goes backwards)."""
    points = []
    count = int(abs(end - start) / step)
    for i in range(count + 1):
        points.append(ring_point(ring, start + (end - start) * i / count))
    return points


def to_low(point):
    """Screen pixels -> the small drawing (384 x 256)."""
    return (point[0] * SCALE_X, point[1] * SCALE_Y)


def to_screen(lx, ly):
    """The middle of a pixel of the small drawing -> screen pixels."""
    return ((lx + 0.5) / SCALE_X, (ly + 0.5) / SCALE_Y)


def direction_at(line, index):
    """The direction (unit vector) of a line at one of its points."""
    a = line[max(0, index - 2)]
    b = line[min(len(line) - 1, index + 2)]
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length == 0:
        return (1.0, 0.0)
    return ((b[0] - a[0]) / length, (b[1] - a[1]) / length)


# ---------------------------------------------------------------------------------------------------------------
# 1. The shapes: the monsters' route, the path pieces (for drawing) and the river
# ---------------------------------------------------------------------------------------------------------------
right_join = ring_point(RING_RIGHT, RING_RIGHT_JOIN)
left_join = ring_point(RING_LEFT, RING_LEFT_JOIN)
piece_1 = resample(catmull_rom(PIECE_1 + [right_join], 20), 2)
piece_2 = resample(catmull_rom([right_join] + PIECE_2 + [left_join], 20), 2)
piece_3 = resample(catmull_rom([left_join] + PIECE_3, 20), 2)
# Right circle: anticlockwise all the way round (down its left side first). Left circle: clockwise (along the bottom)
loop_right = ring_arc(RING_RIGHT, RING_RIGHT_JOIN, RING_RIGHT_JOIN - 360, 1)
loop_left = ring_arc(RING_LEFT, RING_LEFT_JOIN, RING_LEFT_JOIN + 360, 1)
route = piece_1 + loop_right[1:] + piece_2[1:] + loop_left[1:] + piece_3[1:]
route = resample(route, 2)

waypoints = []
for (x, y) in resample(route, 25):
    waypoints.append((int(round(x)), int(round(y))))

river_line = resample(catmull_rom(RIVER, 16), 2)


# ---------------------------------------------------------------------------------------------------------------
# 2. Drawing (on a small 384 x 256 picture that is made 4 times bigger at the end)
# ---------------------------------------------------------------------------------------------------------------
pygame.init()
pygame.display.set_mode((1, 1))
random.seed(181)
low = pygame.Surface((LOW_W, LOW_H))

# Colours. Dead, dried-out grass at dusk (dark olive and straw), like Night Meadow but gloomier
GROUND = [(48, 52, 32), (58, 62, 37), (68, 71, 42), (79, 80, 47), (91, 88, 53)]
DRY_GRASS = (104, 96, 58)
DIRT = [(66, 54, 40), (78, 64, 46), (90, 74, 52)]
SOIL = (52, 40, 30)                 # the dark earth along the edge of the path
SOIL_DARK = (38, 29, 22)
STONE = [(126, 120, 108), (134, 127, 113), (120, 114, 103), (140, 133, 118)]
STONE_LIGHT = (158, 151, 134)
STONE_SHADE = (104, 98, 88)
STONE_LINE = (76, 70, 62)
STONE_EDGE = (48, 42, 36)
MOSS = (74, 84, 50)
ACID = [(40, 92, 20), (52, 118, 24), (64, 142, 28), (74, 166, 34), (86, 186, 40)]
ACID_LIGHT = (140, 228, 80)
ACID_FOAM = (190, 255, 130)
BANK = (58, 46, 32)
BANK_DARK = (34, 27, 20)
WOOD = [(78, 66, 46), (70, 60, 42), (86, 72, 50)]
WOOD_DARK = (46, 38, 28)
WOOD_LINE = (32, 26, 20)
WOOD_LIGHT = (104, 88, 62)
SLIME = (88, 180, 36)
SLIME_LIGHT = (150, 236, 90)
OUTLINE = (22, 17, 20)


def smooth_noise(cells_x, cells_y, seed):
    """Soft random blotches the size of the small picture (random squares blurred together). Values 0-255."""
    random.seed(seed)
    small = pygame.Surface((cells_x, cells_y))
    for x in range(cells_x):
        for y in range(cells_y):
            value = random.randint(0, 255)
            small.set_at((x, y), (value, value, value))
    return pygame.transform.smoothscale(small, (LOW_W, LOW_H))


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]   # for pixel-art "dithering" of blends

# --- 2a. The ground: dead grass with dry patches and some bare dirt ---
big_blotches = smooth_noise(9, 6, 1)
small_blotches = smooth_noise(36, 24, 2)
dirt_blotches = smooth_noise(18, 12, 3)
ground_kind = []                    # for each pixel: "grass" or "dirt" (used for grass tufts)
for x in range(LOW_W):
    column = []
    for y in range(LOW_H):
        # mostly the middle colour, a little lighter or darker in big soft patches (like Night Meadow's grass)
        value = big_blotches.get_at((x, y))[0] * 0.7 + small_blotches.get_at((x, y))[0] * 0.3
        value = value + (BAYER[y % 4][x % 4] - 7.5) * 2.4
        shade = 2 + int(round((value - 128) / 34))
        if random.random() < 0.22:
            shade = shade + random.choice([-1, 1])             # speckles, so it looks like grass, not paint
        shade = max(1, min(len(GROUND) - 1, shade))
        colour = GROUND[shade]
        kind = "grass"
        dirt = dirt_blotches.get_at((x, y))[0] + (BAYER[y % 4][x % 4] - 7.5) * 2.5
        if dirt > 200:
            colour = DIRT[1]
            kind = "dirt"
            if random.random() < 0.2:
                colour = DIRT[random.randint(0, 2)]
        elif dirt > 193 and random.random() < 0.5:
            colour = DIRT[2]
            kind = "dirt"
        low.set_at((x, y), colour)
        column.append(kind)
    ground_kind.append(column)

# grass tufts: little two-pixel blades, lighter on top (like the edges of Map 1's grass)
for count in range(2600):
    x = random.randint(0, LOW_W - 1)
    y = random.randint(1, LOW_H - 1)
    if ground_kind[x][y] == "grass":
        if random.random() < 0.5:
            low.set_at((x, y), GROUND[1])
            low.set_at((x, y - 1), GROUND[3])
        else:
            low.set_at((x, y), GROUND[2])
            low.set_at((x, y - 1), DRY_GRASS)
# clumps of dead grass: little "v" shapes of dry, straw-coloured blades with a dark root
for count in range(420):
    x = random.randint(1, LOW_W - 2)
    y = random.randint(2, LOW_H - 1)
    if ground_kind[x][y] == "grass":
        low.set_at((x, y), GROUND[0])
        low.set_at((x - 1, y - 1), DRY_GRASS)
        low.set_at((x + 1, y - 1), GROUND[4])
        low.set_at((x, y - 2), DRY_GRASS)

# --- 2b. Masks (which pixels are path, river...) worked out from the shapes ---
def line_mask(line, width):
    """A mask (small picture size) of a line 'width' screen pixels wide."""
    drawing = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
    radius_x = width / 2 * SCALE_X
    radius_y = width / 2 * SCALE_Y
    for point in line:
        lx, ly = to_low(point)
        pygame.draw.ellipse(drawing, (255, 255, 255), (lx - radius_x, ly - radius_y, radius_x * 2, radius_y * 2))
    return pygame.mask.from_surface(drawing)


path_line = piece_1 + piece_2 + piece_3 + loop_right + loop_left
path_mask = line_mask(path_line, PATH_STONES)
soil_mask = line_mask(path_line, PATH_STONES + 14)

# The river is a bit wider in some places than others (so it looks natural)
river_drawing = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
bank_drawing = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
for i in range(len(river_line)):
    lx, ly = to_low(river_line[i])
    width = RIVER_WIDTH + 7 * math.sin(i / 37.0) + 4 * math.sin(i / 11.0)
    for (surface, extra) in [(river_drawing, 0), (bank_drawing, 12)]:
        radius_x = (width + extra) / 2 * SCALE_X
        radius_y = (width + extra) / 2 * SCALE_Y
        pygame.draw.ellipse(surface, (255, 255, 255), (lx - radius_x, ly - radius_y, radius_x * 2, radius_y * 2))
river_mask = pygame.mask.from_surface(river_drawing)
bank_mask = pygame.mask.from_surface(bank_drawing)

# Where the path crosses the river: the middle of each crossing (a bridge goes there)
bridges = []
inside = False
start_index = 0
for i in range(len(route)):
    lx, ly = to_low(route[i])
    wet = bank_mask.get_at((min(LOW_W - 1, int(lx)), min(LOW_H - 1, int(ly)))) == 1
    if wet and not inside:
        start_index = i
        inside = True
    elif not wet and inside:
        inside = False
        middle = (start_index + i) // 2
        length = math.hypot(route[i][0] - route[start_index][0], route[i][1] - route[start_index][1])
        bridges.append((route[middle], direction_at(route, middle), length + 30))
print("bridges:", len(bridges))
for (centre, direction, length) in bridges:
    print("   centre", (int(centre[0]), int(centre[1])), "length", int(length))


def on_bridge(sx, sy, margin=0):
    """Is this screen point on one of the bridges?"""
    for (centre, (ux, uy), length) in bridges:
        dx = sx - centre[0]
        dy = sy - centre[1]
        along = dx * ux + dy * uy
        across = -dx * uy + dy * ux
        if abs(along) <= length / 2 + margin and abs(across) <= BRIDGE_WIDTH / 2 + margin:
            return True
    return False


# Distance (in small-picture pixels) from the edge of the river, for the shading of the acid
river_depth = {}
queue = []
for x in range(LOW_W):
    for y in range(LOW_H):
        if river_mask.get_at((x, y)) == 1:
            edge = False
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx = x + dx
                ny = y + dy
                if 0 <= nx < LOW_W and 0 <= ny < LOW_H and river_mask.get_at((nx, ny)) == 0:
                    edge = True
            if edge:
                river_depth[(x, y)] = 0
                queue.append((x, y))
position = 0
while position < len(queue):
    x, y = queue[position]
    position = position + 1
    for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nx = x + dx
        ny = y + dy
        if 0 <= nx < LOW_W and 0 <= ny < LOW_H and river_mask.get_at((nx, ny)) == 1 and (nx, ny) not in river_depth:
            river_depth[(nx, ny)] = river_depth[(x, y)] + 1
            queue.append((nx, ny))

# --- 2c. The river bank (dark mud) and the acid ---
for x in range(LOW_W):
    for y in range(LOW_H):
        if bank_mask.get_at((x, y)) == 1 and river_mask.get_at((x, y)) == 0:
            if random.random() < 0.12:
                continue                                        # a few grass pixels left, so the edge is ragged
            low.set_at((x, y), BANK)
acid_ripple = smooth_noise(30, 20, 4)
for (x, y) in river_depth:
    depth = river_depth[(x, y)]
    if depth == 0:
        colour = BANK_DARK                                       # wet, dark edge
    elif depth == 1:
        colour = ACID[0]
    elif depth == 2:
        colour = ACID[1]
    else:
        value = acid_ripple.get_at((x, y))[0] + (BAYER[y % 4][x % 4] - 7.5) * 4
        if value > 150:
            colour = ACID[4]
        elif value > 105:
            colour = ACID[3]
        else:
            colour = ACID[2]
    low.set_at((x, y), colour)
# light streaks that point the way the acid flows (they slide along in the game, too)
for count in range(420):
    i = random.randint(0, len(river_line) - 6)
    sx, sy = river_line[i]
    fx, fy = direction_at(river_line, i)
    side = random.uniform(-RIVER_WIDTH * 0.32, RIVER_WIDTH * 0.32)
    sx = sx - fy * side
    sy = sy + fx * side
    lx, ly = to_low((sx, sy))
    length = random.randint(2, 4)
    colour = ACID_LIGHT
    if random.random() < 0.15:
        colour = ACID_FOAM
    for step in range(length):
        px = int(lx + fx * step * 1.1)
        py = int(ly + fy * step * 1.1)
        if (px, py) in river_depth and river_depth[(px, py)] >= 2:
            low.set_at((px, py), colour)

# --- 2d. The path: dark earth along its edges, then the stones ---
for x in range(LOW_W):
    for y in range(LOW_H):
        if soil_mask.get_at((x, y)) == 1 and bank_mask.get_at((x, y)) == 0:
            if path_mask.get_at((x, y)) == 0 and random.random() < 0.18:
                continue                                        # ragged edge with grass poking through
            low.set_at((x, y), SOIL)


def draw_stones(line, slab_length, ids, first_id, split_chance):
    """Cuts a path piece into stone slabs (as long as 'slab_length' screen pixels) and draws each slab in its own
    colour on 'ids', so every slab can be shaded and outlined on its own afterwards. Returns the next free id."""
    total = 0.0
    lengths = [0.0]
    for i in range(1, len(line)):
        total = total + math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1])
        lengths.append(total)
    count = max(1, int(round(total / slab_length)))
    number = first_id
    half = PATH_STONES / 2
    for slab in range(count):
        start = total * slab / count
        end = total * (slab + 1) / count
        indexes = []
        for i in range(len(line)):
            if start <= lengths[i] <= end:
                indexes.append(i)
        if len(indexes) < 2:
            continue
        split = random.random() < split_chance
        sides = [(1, -1)]
        if split:
            sides = [(1, 0), (0, -1)]                           # two half slabs side by side
        for (outer, inner) in sides:
            edge_a = []
            edge_b = []
            for i in indexes:
                ux, uy = direction_at(line, i)
                nx = -uy
                ny = ux
                edge_a.append(to_low((line[i][0] + nx * half * outer, line[i][1] + ny * half * outer)))
                edge_b.append(to_low((line[i][0] + nx * half * inner, line[i][1] + ny * half * inner)))
            edge_b.reverse()
            colour = (number % 256, number // 256, 77)
            pygame.draw.polygon(ids, colour, edge_a + edge_b)
            number = number + 1
    return number


ids = pygame.Surface((LOW_W, LOW_H))
ids.fill((0, 0, 0))
next_id = 1
for piece in [piece_1, piece_2, piece_3]:
    next_id = draw_stones(piece, 40, ids, next_id, 0.0)
for loop in [ring_arc(RING_RIGHT, 0, 360, 1), ring_arc(RING_LEFT, 0, 360, 1)]:
    next_id = draw_stones(loop, 40, ids, next_id, 0.3)        # the circles are drawn last, so they look joined


def slab_at(x, y):
    if x < 0 or y < 0 or x >= LOW_W or y >= LOW_H:
        return 0
    colour = ids.get_at((x, y))
    if colour[2] != 77:
        return 0
    if bank_mask.get_at((x, y)) == 1:
        return 0                                                # no stones in the river (the bridges go there)
    return colour[0] + colour[1] * 256


slab_colours = {}
for x in range(LOW_W):
    for y in range(LOW_H):
        number = slab_at(x, y)
        if number == 0:
            continue
        if number not in slab_colours:
            slab_colours[number] = STONE[random.randint(0, len(STONE) - 1)]
        left = slab_at(x - 1, y)
        right = slab_at(x + 1, y)
        up = slab_at(x, y - 1)
        down = slab_at(x, y + 1)
        if left == 0 or right == 0 or up == 0 or down == 0:
            colour = STONE_EDGE                                 # dark line round the outside of the path
        elif right != number or down != number:
            colour = STONE_LINE                                 # the gap between two slabs
        elif (up != number and left != number) or (slab_at(x + 1, y - 1) != number and up != number and
                                                   slab_at(x + 2, y) != number):
            colour = STONE_LINE                                 # (rounded corners, like Night Meadow's stones)
        elif up != number or left != number:
            colour = STONE_LIGHT                                # light catches the top-left edge of each slab
        elif slab_at(x + 1, y + 1) != number or slab_at(x, y + 2) != number:
            colour = STONE_SHADE                                # and the bottom-right edge is in shade
        else:
            colour = slab_colours[number]
            if random.random() < 0.05:
                colour = STONE_SHADE                            # little marks in the stone
            elif random.random() < 0.012:
                colour = MOSS                                   # (old, mossy stones)
        low.set_at((x, y), colour)

# --- 2e. Wooden bridges (rotten planks with green slime, like Map 3's) ---
for (centre, (ux, uy), length) in bridges:
    corners = []
    for (a, b) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        sx = centre[0] + ux * length / 2 * a - uy * (BRIDGE_WIDTH / 2 + 10) * b
        sy = centre[1] + uy * length / 2 * a + ux * (BRIDGE_WIDTH / 2 + 10) * b
        corners.append(to_low((sx, sy)))
    min_x = LOW_W
    max_x = 0
    min_y = LOW_H
    max_y = 0
    for (cx, cy) in corners:
        min_x = min(min_x, int(cx) - 2)
        max_x = max(max_x, int(cx) + 2)
        min_y = min(min_y, int(cy) - 2)
        max_y = max(max_y, int(cy) + 2)
    plank_of = {}
    for x in range(min_x, max_x + 1):
        for y in range(min_y, max_y + 1):
            sx, sy = to_screen(x, y)
            dx = sx - centre[0]
            dy = sy - centre[1]
            along = dx * ux + dy * uy
            across = -dx * uy + dy * ux
            if abs(along) <= length / 2 and abs(across) <= BRIDGE_WIDTH / 2:
                if abs(across) > BRIDGE_WIDTH / 2 - 7:
                    plank_of[(x, y)] = -1                       # the beams along each side
                else:
                    plank_of[(x, y)] = int((along + length / 2) // 10)
    for (x, y) in plank_of:
        plank = plank_of[(x, y)]
        neighbours = []
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            neighbours.append(plank_of.get((x + dx, y + dy), None))
        if None in neighbours:
            colour = WOOD_LINE
        elif plank == -1:
            colour = WOOD_DARK
        elif plank_of.get((x + 1, y)) != plank or plank_of.get((x, y + 1)) != plank:
            colour = WOOD_LINE
        elif plank_of.get((x - 1, y)) != plank or plank_of.get((x, y - 1)) != plank:
            colour = WOOD_LIGHT
        else:
            colour = WOOD[plank % len(WOOD)]
            if random.random() < 0.04:
                colour = SLIME                                  # slime splashed up from the acid
        low.set_at((x, y), colour)
    # dark shadow of the bridge on the acid, just below it
    for (x, y) in plank_of:
        if (x, y + 1) not in plank_of and (x, y + 1) in river_depth:
            low.set_at((x, y + 1), ACID[0])
    # green slime dripping from the edges of the deck
    for (x, y) in plank_of:
        if plank_of[(x, y)] == -1 and random.random() < 0.08:
            low.set_at((x, y), SLIME)
            if (x, y + 1) in plank_of and random.random() < 0.5:
                low.set_at((x, y + 1), SLIME_LIGHT)
    # posts at the four corners
    for a in [-1, 1]:
        for b in [-1, 1]:
            sx = centre[0] + ux * (length / 2 - 5) * a - uy * (BRIDGE_WIDTH / 2) * b
            sy = centre[1] + uy * (length / 2 - 5) * a + ux * (BRIDGE_WIDTH / 2) * b
            lx, ly = to_low((sx, sy))
            lx = int(lx)
            ly = int(ly)
            pygame.draw.rect(low, WOOD_LINE, (lx - 2, ly - 3, 5, 6))
            pygame.draw.rect(low, WOOD_DARK, (lx - 1, ly - 2, 3, 4))
            low.set_at((lx - 1, ly - 2), WOOD_LIGHT)
            low.set_at((lx, ly - 2), WOOD_LIGHT)
            low.set_at((lx + 1, ly + 1), SLIME)


# --- 2f. The portals (the glow and sparks are added by the game itself) ---
def portal(centre, radius_x, radius_y):
    """A hole in the ground with a raised earth rim and a glowing green edge."""
    lx, ly = to_low(centre)
    lx = int(lx)
    ly = int(ly)
    rx = int(radius_x * SCALE_X)
    ry = int(radius_y * SCALE_Y)
    pygame.draw.ellipse(low, OUTLINE, (lx - rx - 3, ly - ry - 3, rx * 2 + 6, ry * 2 + 7))
    pygame.draw.ellipse(low, (70, 48, 34), (lx - rx - 2, ly - ry - 1, rx * 2 + 4, ry * 2 + 4))
    pygame.draw.ellipse(low, (94, 66, 46), (lx - rx - 2, ly - ry - 2, rx * 2 + 4, ry * 2 + 3))
    pygame.draw.ellipse(low, (118, 86, 60), (lx - rx, ly - ry - 2, rx * 2, ry))
    pygame.draw.ellipse(low, (60, 150, 44), (lx - rx, ly - ry, rx * 2, ry * 2))
    pygame.draw.ellipse(low, (150, 245, 95), (lx - rx + 1, ly - ry + 1, rx * 2 - 2, ry * 2 - 2))
    pygame.draw.ellipse(low, (40, 104, 34), (lx - rx + 2, ly - ry + 2, rx * 2 - 4, ry * 2 - 4))
    pygame.draw.ellipse(low, (6, 14, 8), (lx - rx + 3, ly - ry + 3, rx * 2 - 6, ry * 2 - 5))
    low.set_at((lx - 1, ly), (60, 170, 50))
    low.set_at((lx + 1, ly + 1), (140, 255, 100))


portal(START_PORTAL, 30, 30)
portal(EXIT_PORTAL, 24, 33)


# --- 2g. Zombie apocalypse things (small pixel-art pictures with a dark outline) ---
def outlined(picture):
    """Adds a 1 pixel dark outline round everything on a see-through picture."""
    w, h = picture.get_size()
    result = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    for x in range(w + 2):
        for y in range(h + 2):
            if 1 <= x <= w and 1 <= y <= h and picture.get_at((x - 1, y - 1)).a > 0:
                result.set_at((x, y), picture.get_at((x - 1, y - 1)))
                continue
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                px = x - 1 + dx
                py = y - 1 + dy
                if 0 <= px < w and 0 <= py < h and picture.get_at((px, py)).a > 0:
                    result.set_at((x, y), OUTLINE)
                    break
    return result


def from_rows(rows, colours):
    picture = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y in range(len(rows)):
        for x in range(len(rows[y])):
            letter = rows[y][x]
            if letter != ".":
                picture.set_at((x, y), colours[letter])
    return picture


GRAVE_COLOURS = {"L": (168, 164, 176), "l": (136, 132, 146), "k": (98, 94, 108), "m": (80, 96, 58)}
HEADSTONE = ["..lllll..",
             ".lLLlllk.",
             "lLllllllk",
             "lLkkkkllk",
             "lllllllkk",
             "lLlkkklkk",
             "llllllllk",
             "mlllllmkk",
             "mmllllmmk"]
CROSS = ["..lk..",
         "..Lk..",
         "lLLllk",
         "kkllkk",
         "..lk..",
         "..lk..",
         "..lk..",
         ".mlkm."]
BROKEN = ["..l.....",
          ".lLl....",
          "lLlll...",
          "lLkkll..",
          "lllllkk.",
          "lLlkkllk",
          "mlllllkk"]
BONE_COLOURS = {"w": (214, 208, 190), "s": (160, 154, 138)}
BONE = ["w...w",
        "swwws",
        "w...w"]
BONE_2 = ["w..",
          "sw.",
          ".sw",
          "..s"]
SKULL = [".www.",
         "wwwww",
         "wswsw",
         ".www."]


def dead_tree(size, seed):
    """A bare, twisted dead tree: a trunk that splits into branches, and those split again (purple-grey bark,
    so its colour is never mistaken for ground - towers can't be built on it, see GROUND_COLOURS)."""
    random.seed(seed)
    w = 26 + size * 8
    h = 30 + size * 9
    picture = pygame.Surface((w, h), pygame.SRCALPHA)
    bark = (92, 82, 98)
    bark_dark = (62, 54, 70)
    bark_light = (124, 112, 126)

    def branch(x, y, angle, length, thickness, depth):
        end_x = x + math.cos(math.radians(angle)) * length
        end_y = y - math.sin(math.radians(angle)) * length
        pygame.draw.line(picture, bark, (x, y), (end_x, end_y), thickness)
        if thickness > 1:
            pygame.draw.line(picture, bark_light, (x - 1, y), (end_x - 1, end_y), 1)
        if depth > 0:
            spread = random.randint(22, 38)
            branch(end_x, end_y, angle + spread, length * random.uniform(0.55, 0.75), max(1, thickness - 1), depth - 1)
            branch(end_x, end_y, angle - spread, length * random.uniform(0.55, 0.75), max(1, thickness - 1), depth - 1)
            if random.random() < 0.4:
                branch(end_x, end_y, angle + random.randint(-8, 8), length * 0.5, 1, 0)

    middle = w // 2
    trunk_top = h - h * 0.42
    thick = 2 + size
    pygame.draw.polygon(picture, bark, [(middle - thick - 1, h - 1), (middle - 1, trunk_top), (middle + 1, trunk_top),
                                        (middle + thick + 1, h - 1)])
    pygame.draw.line(picture, bark_dark, (middle + 1, trunk_top + 2), (middle + thick, h - 2))
    pygame.draw.line(picture, bark_light, (middle - 1, trunk_top + 2), (middle - thick, h - 3))
    depth = 2
    if size > 1:
        depth = 3
    branch(middle, trunk_top + 1, 90 + random.randint(-18, 18), h * 0.3, max(1, thick - 1), depth)
    if random.random() < 0.7:
        branch(middle, trunk_top + random.randint(3, 7), 150 + random.randint(-15, 10), h * random.uniform(0.15, 0.25), 1, 1)
    if random.random() < 0.7:
        branch(middle, trunk_top + random.randint(3, 7), 30 + random.randint(-10, 15), h * random.uniform(0.15, 0.25), 1, 1)
    pygame.draw.line(picture, bark_dark, (middle - thick - 1, h - 1), (middle - thick - 4, h - 1))     # roots
    pygame.draw.line(picture, bark_dark, (middle + thick + 1, h - 1), (middle + thick + 4, h - 1))
    pygame.draw.rect(picture, (34, 28, 40), (middle - 1, h - 9, 2, 3))        # a hole in the trunk
    return picture


def broken_fence():
    """An old picket fence with pickets missing and one fallen over."""
    picture = pygame.Surface((31, 11), pygame.SRCALPHA)
    picket = (126, 112, 100)
    picket_dark = (92, 80, 72)
    rail = (104, 88, 74)
    pygame.draw.line(picture, rail, (0, 4), (30, 4))
    pygame.draw.line(picture, rail, (0, 8), (19, 8))
    pygame.draw.line(picture, rail, (20, 8), (29, 10))                          # a rail that has dropped
    for x in [1, 5, 9, 17, 25, 29]:                                             # (some pickets are missing)
        pygame.draw.line(picture, picket, (x, 2), (x, 10))
        pygame.draw.line(picture, picket_dark, (x + 1, 3), (x + 1, 10))
        picture.set_at((x, 1), picket)
    pygame.draw.line(picture, picket, (12, 10), (15, 6))                        # one leaning over
    return picture


def zombie_hand():
    """A cartoon zombie hand poking out of a grave mound (family friendly - it is just waving)."""
    picture = pygame.Surface((14, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(picture, (82, 60, 46), (0, 6, 14, 6))
    pygame.draw.ellipse(picture, (104, 78, 58), (2, 6, 9, 3))
    skin = (122, 156, 92)
    skin_dark = (86, 112, 64)
    pygame.draw.rect(picture, skin, (6, 3, 3, 5))                               # wrist
    pygame.draw.rect(picture, skin_dark, (8, 4, 1, 4))
    for (x, top) in [(5, 0), (6, 0), (7, 1), (8, 1)]:                            # fingers
        pygame.draw.line(picture, skin, (x, top), (x, 3))
    picture.set_at((4, 2), skin)                                                # thumb
    pygame.draw.rect(picture, (70, 90, 120), (5, 6, 5, 1))                      # a torn sleeve
    return picture


def dead_bush():
    picture = pygame.Surface((11, 7), pygame.SRCALPHA)
    twig = (96, 78, 70)
    for (a, b) in [((5, 6), (1, 1)), ((5, 6), (5, 0)), ((5, 6), (9, 2)), ((5, 6), (2, 4)), ((5, 6), (10, 5))]:
        pygame.draw.line(picture, twig, a, b)
    return picture


def grave_mound():
    picture = pygame.Surface((14, 7), pygame.SRCALPHA)
    pygame.draw.ellipse(picture, (82, 60, 46), (0, 0, 14, 7))
    pygame.draw.ellipse(picture, (104, 78, 58), (2, 0, 9, 3))
    picture.set_at((5, 4), (62, 46, 36))
    picture.set_at((9, 3), (62, 46, 36))
    return picture


def shadow(lx, ly, width):
    """A soft dark patch on the ground under a thing."""
    patch = pygame.Surface((width, max(2, width // 3)), pygame.SRCALPHA)
    pygame.draw.ellipse(patch, (10, 8, 12, 80), patch.get_rect())
    low.blit(patch, (lx - width // 2, ly - patch.get_height() // 2))


# Where the things that stand up are (trees, gravestones, fences): towers can't be built on them. Thin things like
# dead trees hardly change the colour of the ground, so GROUND_COLOURS alone can't find them - the game also reads
# this picture ("Map 4 blocked.png", see make_masks in main.py)
blocked = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)


def put(picture, screen_x, screen_y, with_shadow=True, blocks=True):
    """Draws a picture with its bottom middle at a screen position (and marks it as blocked for towers)."""
    picture = outlined(picture)
    lx, ly = to_low((screen_x, screen_y))
    lx = int(lx)
    ly = int(ly)
    if with_shadow:
        shadow(lx, ly, min(picture.get_width() + 2, 16))
    left = lx - picture.get_width() // 2
    top = ly - picture.get_height() + 1
    low.blit(picture, (left, top))
    if blocks:
        shape = pygame.mask.from_surface(picture)
        blocked.blit(shape.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (left, top))
    # a warning if it is on the path or in the river (move it in the list below)
    shape = pygame.mask.from_surface(picture)
    if soil_mask.overlap(shape, (left, top)) is not None or bank_mask.overlap(shape, (left, top)) is not None:
        print("WARNING: the thing at", (screen_x, screen_y), "touches the path or the river")


headstone = from_rows(HEADSTONE, GRAVE_COLOURS)
cross = from_rows(CROSS, GRAVE_COLOURS)
broken = from_rows(BROKEN, GRAVE_COLOURS)
bone = from_rows(BONE, BONE_COLOURS)
bone_2 = from_rows(BONE_2, BONE_COLOURS)
skull = from_rows(SKULL, BONE_COLOURS)

# Kept away from the path, the river and the middle of the circles, so there is still plenty of room for towers.
# Most of them are round the edges of the map (and under the defences bar on the right, which is covered anyway).
# The graveyard round the start portal: the monsters climb out of it
put(broken_fence(), 560, 128, with_shadow=False)
put(broken_fence(), 660, 120, with_shadow=False)
put(broken_fence(), 820, 118, with_shadow=False)
put(headstone, 600, 186)
put(cross, 645, 160)
put(broken, 770, 172)
put(zombie_hand(), 812, 204, with_shadow=False)
put(headstone, 858, 176)
put(grave_mound(), 900, 214, with_shadow=False)
put(dead_tree(2, 1), 520, 200)
# top right (where Maddox's bushes were): a dead wood
put(dead_tree(3, 2), 1000, 200)
put(dead_tree(1, 3), 1095, 140)
put(dead_tree(2, 4), 1180, 230)
put(dead_tree(1, 5), 940, 130)
put(cross, 1065, 262)
put(dead_bush(), 960, 255)
put(broken_fence(), 1225, 120, with_shadow=False)
# top left corner (Maddox's other bushes)
put(dead_tree(3, 6), 70, 178)
put(dead_tree(1, 7), 150, 118)
put(dead_tree(2, 8), 40, 330)
put(dead_bush(), 98, 252)
put(headstone, 165, 405)
# between the exit path and the river
put(broken, 120, 590)
put(cross, 235, 552)
put(zombie_hand(), 335, 528, with_shadow=False)
put(dead_bush(), 430, 478)
# bottom left, below the river
put(dead_bush(), 180, 708)
put(headstone, 300, 694)
put(broken_fence(), 425, 680, with_shadow=False)
# bottom middle and right
put(headstone, 556, 646)
put(cross, 610, 696)
put(dead_bush(), 712, 704)
put(dead_tree(1, 10), 1150, 722)
put(dead_tree(3, 11), 1205, 700)
put(headstone, 1150, 560)
put(broken, 1225, 470)
put(dead_bush(), 1150, 400)
# little bones scattered about (too small to stop a tower being built)
for (bx, by, kind) in [(492, 300, bone), (985, 425, bone_2), (720, 566, bone), (370, 450, bone_2),
                       (252, 684, skull), (800, 660, bone_2), (690, 300, bone), (1040, 372, bone),
                       (110, 425, bone), (476, 616, bone_2), (430, 150, bone_2), (1110, 470, skull)]:
    put(kind, bx, by, with_shadow=False, blocks=False)


# ---------------------------------------------------------------------------------------------------------------
# 3. Make it big, add the dusk light, and save
# ---------------------------------------------------------------------------------------------------------------
picture = pygame.transform.scale(low, (MAP_W, MAP_H))
# soft, see-through green fog in a few places (like Night Meadow)
random.seed(7)
fog = pygame.Surface((MAP_W // 16, MAP_H // 16), pygame.SRCALPHA)
for count in range(10):
    fx = random.randint(0, MAP_W // 16)
    fy = random.randint(0, MAP_H // 16)
    rx = random.randint(5, 11)
    ry = random.randint(2, 4)
    for y in range(fy - ry, fy + ry + 1):
        for x in range(fx - rx, fx + rx + 1):
            if 0 <= x < MAP_W // 16 and 0 <= y < MAP_H // 16:
                d = math.hypot((x - fx) / rx, (y - fy) / ry)
                if d < 1:
                    alpha = min(26, fog.get_at((x, y)).a + int(24 * (1 - d)))
                    fog.set_at((x, y), (150, 200, 120, alpha))
picture.blit(pygame.transform.scale(fog, (MAP_W, MAP_H)), (0, 0))
# darker round the edges (dusk), with a little purple in the shadows
edge = pygame.Surface((48, 32), pygame.SRCALPHA)
for y in range(32):
    for x in range(48):
        d = min(1.0, math.hypot((x - 23.5) / 24, (y - 15.5) / 16) / 1.25)
        edge.set_at((x, y), (14, 4, 20, int(150 * d ** 2.4)))
picture.blit(pygame.transform.smoothscale(edge, (MAP_W, MAP_H)), (0, 0))
pygame.image.save(picture, MAP_FILE)
print("saved", MAP_FILE)

# The acid mask: white where the acid shows (not under the bridges), see-through everywhere else
mask_low = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
for (x, y) in river_depth:
    colour = low.get_at((x, y))
    is_acid = False
    for shade in ACID + [ACID_LIGHT, ACID_FOAM]:
        if colour[0] == shade[0] and colour[1] == shade[1] and colour[2] == shade[2]:
            is_acid = True
    if is_acid:
        mask_low.set_at((x, y), (253, 253, 253, 253))
pygame.image.save(pygame.transform.scale(mask_low, (MAP_W, MAP_H)), RIVER_FILE)
print("saved", RIVER_FILE)
pygame.image.save(pygame.transform.scale(blocked, (MAP_W, MAP_H)), BLOCKED_FILE)
print("saved", BLOCKED_FILE)


# ---------------------------------------------------------------------------------------------------------------
# 4. The numbers for settings.py
# ---------------------------------------------------------------------------------------------------------------
def print_list(name, points, per_line):
    print(name)
    line = "        "
    for i in range(len(points)):
        line = line + "(" + str(points[i][0]) + ", " + str(points[i][1]) + "), "
        if (i + 1) % per_line == 0:
            print(line.rstrip())
            line = "        "
    if line.strip() != "":
        print(line.rstrip())


print_list("MAP_PATHS[3] (" + str(len(waypoints)) + " points):", waypoints, 6)
print("PORTALS[3]:", [(START_PORTAL[0], START_PORTAL[1], 60, 60, "out"), (EXIT_PORTAL[0], EXIT_PORTAL[1], 48, 66, "in")])

# Bubble spots: places on the acid where a whole bubble and its ripple fit (not near a bridge), left of the menu
screen_river = pygame.transform.scale(mask_low, (SCREEN_W, SCREEN_H))
river_screen_mask = pygame.mask.from_surface(screen_river)
spots = []
for i in range(0, len(river_line), 3):
    sx, sy = river_line[i]
    if sx < 40 or sx > 1080 or on_bridge(sx, sy, 40):
        continue
    fits = True
    for angle in range(0, 360, 30):
        px = int(sx + 20 * math.cos(math.radians(angle)))
        py = int(sy + 14 * math.sin(math.radians(angle)))
        if px < 0 or py < 0 or px >= SCREEN_W or py >= SCREEN_H or river_screen_mask.get_at((px, py)) == 0:
            fits = False
    far_enough = True
    for (ox, oy) in spots:
        if math.hypot(ox - sx, oy - sy) < 60:
            far_enough = False
    if fits and far_enough:
        spots.append((int(sx), int(sy)))
shown_spots = []
for (sx, sy) in spots:
    if 100 <= sx <= 1050:
        shown_spots.append((sx, sy))                        # (not under the defences bar or the hero powers)
print_list("POND_SPOTS[3]:", shown_spots, 6)

# Ground colours: the most common colours of the blurred map where towers should be allowed (like the other maps)
shown = pygame.transform.smoothscale(picture, (SCREEN_W, SCREEN_H))
blurred = pygame.transform.smoothscale(pygame.transform.smoothscale(shown, (SCREEN_W // 8, SCREEN_H // 8)),
                                       (SCREEN_W, SCREEN_H))
counts = {}
for x in range(0, SCREEN_W - 180, 4):
    for y in range(50, SCREEN_H, 4):
        lx, ly = to_low((x, y))
        lx = int(lx)
        ly = int(ly)
        if soil_mask.get_at((lx, ly)) == 1 or bank_mask.get_at((lx, ly)) == 1:
            continue
        colour = blurred.get_at((x, y))
        key = (colour[0] // 12 * 12, colour[1] // 12 * 12, colour[2] // 12 * 12)
        counts[key] = counts.get(key, 0) + 1
most_common = []
for count in range(10):
    best = None
    for key in counts:
        if key not in most_common and (best is None or counts[key] > counts[best]):
            best = key
    if best is not None:
        most_common.append(best)
total = 0
for key in counts:
    total = total + counts[key]
print("most common ground colours (blurred), with how much of the ground they cover:")
for key in most_common:
    print("   ", key, round(counts[key] * 100 / total, 1), "%")

# Previews: the map as it looks in the game (with the defences bar), and Maddox's picture next to it
pygame.image.save(shown, os.path.join(PREVIEW_DIR, "tutorial_map_new.png"))
if os.path.exists(SOURCE):
    source = pygame.image.load(SOURCE)
    flipped = pygame.transform.flip(source, True, False)
    both = pygame.Surface((SCREEN_W * 2 + 20, SCREEN_H + 60))
    both.fill((20, 16, 30))
    both.blit(pygame.transform.smoothscale(flipped, (SCREEN_W, SCREEN_H)), (0, 60))
    both.blit(shown, (SCREEN_W + 20, 60))
    font = pygame.font.Font(None, 40)
    both.blit(font.render("Maddox's picture (flipped left-to-right)", True, (255, 255, 255)), (20, 15))
    both.blit(font.render("The tutorial map in the game", True, (255, 255, 255)), (SCREEN_W + 40, 15))
    pygame.image.save(both, os.path.join(PREVIEW_DIR, "tutorial_map_before_after.png"))
    # the path and river traced over his picture, to check they follow it
    # (his picture is squashed into the space below the top bar, the way the layout was traced from it)
    traced = pygame.Surface((SCREEN_W, SCREEN_H))
    traced.blit(pygame.transform.smoothscale(flipped, (SCREEN_W, SCREEN_H - 100)), (0, 100))
    pygame.draw.lines(traced, (255, 60, 60), False, route, 4)
    pygame.draw.lines(traced, (60, 255, 60), False, river_line, 4)
    pygame.image.save(traced, os.path.join(PREVIEW_DIR, "tutorial_map_traced.png"))
print("done")
