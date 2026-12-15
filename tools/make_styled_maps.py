"""
make_styled_maps.py - redraws maps 1, 2 and 3 in the same pixel-art style as the tutorial map (change 195).

Maddox liked the look of the tutorial map (made by make_tutorial_map.py): crisp pixel art, clean stone paving, the
glowing acid, and little things on the ground (bones, gravestones, broken fences, dead trees) that towers can be
built on top of if they are small. This script draws the other three maps the same way, keeping each map's theme and
its layout - the path, the portals and the water are in exactly the same places, so MAP_PATHS, PORTALS and
POND_SPOTS in settings.py still work:
  Map 1 - Night Meadow: grass at night, a toxic pond, leafy trees, an old graveyard corner, glowing mushrooms
  Map 2 - Dusty Dunes:  sand, an oasis pond, palm trees, cacti, red rocks, bones and cow skulls, a broken wagon
  Map 3 - Frozen Falls: snow, an icy cliff with an acid waterfall, the acid river with 3 wooden bridges, snowy pine
                        trees, ice crystals, a broken sled
Each map is drawn small (384 x 256, one "art pixel" each) and made 4 times bigger (1536 x 1024, like the others).

Maddox's rule for building on things: anything SMALLER than a Standard tower's base (a circle TOWER_SIZE pixels
across on the screen) doesn't stop a tower being built on top of it, but anything BIGGER does. The game reads:
  assets/Maps/Effects/Map N small.png    where the small things are (counts as ground)
  assets/Maps/Effects/Map N blocked.png  where the big things are (towers can't go there)

Run it from the project folder:   python tools/make_styled_maps.py      (or  python tools/make_styled_maps.py 2
to make only Map 2). It makes, for each map:
  assets/Maps/Map N.png                      the map picture
  assets/Maps/Effects/(the water masks)      where the acid is (for the flowing ripples, and no building in it)
  assets/Maps/Effects/Map N small.png / blocked.png
  assets/Maps/Fronts/Map 2 front.png         the palm tree that leans over the oasis (drawn in front of the bubbles)
and prints the GROUND_COLOURS for settings.py and checks that every POND_SPOTS bubble is still on the acid.
The water shapes are read from the copies saved before this change, in assets/Originals/Effects/... (before the
change 195).png, so the script can be run again and again. All positions below are SCREEN pixels (1280 x 720).
"""

import math
import os
import random
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT)
from settings import MAP_PATHS, PORTALS, POND_SPOTS, PATH_SMOOTHING, PATH_WIDTH, BASE_RADIUS, PORTAL_CLEARANCE

MAPS_FOLDER = os.path.join(PROJECT, "assets", "Maps")
EFFECTS_FOLDER = os.path.join(MAPS_FOLDER, "Effects")
FRONTS_FOLDER = os.path.join(MAPS_FOLDER, "Fronts")
ORIGINALS_FOLDER = os.path.join(PROJECT, "assets", "Originals")

SCREEN_W = 1280         # the game screen (all the positions in this file are screen pixels)
SCREEN_H = 720
MAP_W = 1536            # the size of the map pictures
MAP_H = 1024
ART = 4                 # each "art pixel" is 4 x 4 map pixels
LOW_W = MAP_W // ART    # the map is drawn small (384 x 256) and then made 4 times bigger
LOW_H = MAP_H // ART
SCALE_X = LOW_W / SCREEN_W
SCALE_Y = LOW_H / SCREEN_H

PATH_STONES = 48        # how wide the stones are (the monsters walk in the middle 44 pixels) - change 218: was 56
SLAB_LENGTH = 40        # how long each slab is along the path
BRIDGE_WIDTH = 56       # across the path (a bit wider than the stones) - change 218: was 64
BRIDGE_OVERHANG = 4     # each bridge reaches this far onto dry land past the river's bank
JOIN_ROUNDING = 3       # how much the inside corners are rounded where the path meets itself (small-drawing pixels)
JOIN_RADIUS = 90        # ...within this distance of the place where it meets itself
TOWER_SIZE = BASE_RADIUS * 2    # a Standard tower's base, across (48 screen pixels)
SMALL_EDGE = 4          # a small thing's "ground" area reaches this far round it (small-drawing pixels)
BIG_EDGE = 2            # big things are made this much fatter in the blocked picture (small-drawing pixels)

# The parts of the screen that are covered: the top bar, the defences menu, the hero powers (bottom left) and the
# Start Wave / speed buttons (bottom right). No trees or little things go there.
COVERED = [pygame.Rect(0, 0, SCREEN_W, 50), pygame.Rect(1100, 0, 180, SCREEN_H),
           pygame.Rect(14, 640, 214, 66), pygame.Rect(870, 656, 216, 52)]

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]   # for pixel-art "dithering" of blends

# The colours that are the same on every map (the same as the tutorial map)
STONE = [(126, 120, 108), (134, 127, 113), (120, 114, 103), (140, 133, 118)]
STONE_LIGHT = (158, 151, 134)
STONE_SHADE = (104, 98, 88)
STONE_LINE = (76, 70, 62)
ACID = [(40, 92, 20), (52, 118, 24), (64, 142, 28), (74, 166, 34), (86, 186, 40)]
ACID_LIGHT = (140, 228, 80)
ACID_FOAM = (190, 255, 130)
WOOD = [(78, 66, 46), (70, 60, 42), (86, 72, 50)]
WOOD_DARK = (46, 38, 28)
WOOD_LINE = (32, 26, 20)
WOOD_LIGHT = (104, 88, 62)
SLIME = (88, 180, 36)
SLIME_LIGHT = (150, 236, 90)

# Each map's own colours. "ground": 5 shades, darkest first. "things": the colours of the little pictures, by letter:
#   W w s k  bone (light, middle, shade) and the dark holes in a skull     G g h m  gravestone and moss
#   B b n N  wood (light, middle, dark) and pale cut wood                   R r q    rock (light, middle, dark)
#   P p v V  leaves / plants (light, middle, dark, darkest)                 M U u    glowing mushrooms
#   S z      snow (light, shade)          I i j  ice (light, middle, dark)  X x      metal (light, dark)
#   C c      cactus (light, middle)       F      flowers
STYLES = {
    1: {"name": "Night Meadow", "ground": [(50, 62, 24), (62, 76, 28), (74, 88, 33), (86, 100, 39), (98, 112, 46)],
        "tuft": (112, 128, 56), "patch": [(70, 66, 38), (80, 74, 42), (92, 84, 48)], "patch_level": 205,
        "soil": (52, 44, 28), "stone_edge": (40, 36, 26), "outline": (22, 28, 14), "shadow": (14, 22, 6, 100),
        "bank": (150, 128, 86), "bank_light": (176, 154, 106), "bank_dark": (100, 84, 56),
        "edge_colour": (6, 10, 30), "edge_strength": 165, "fog": (150, 200, 170),
        "things": {"W": (200, 196, 170), "w": (166, 160, 136), "s": (118, 112, 94), "k": (36, 34, 26),
                   "G": (150, 150, 142), "g": (116, 116, 110), "h": (80, 80, 78), "m": (70, 92, 40),
                   "B": (126, 96, 62), "b": (94, 70, 44), "n": (62, 44, 28), "N": (150, 120, 80),
                   "R": (128, 126, 112), "r": (98, 94, 80), "q": (64, 62, 52),
                   "P": (84, 138, 58), "p": (56, 104, 44), "v": (36, 74, 34), "V": (24, 50, 26),
                   "M": (130, 236, 196), "U": (60, 164, 146), "u": (196, 196, 176), "F": (190, 200, 240),
                   "S": (220, 226, 230), "z": (170, 178, 190), "I": (200, 240, 255), "i": (130, 200, 240),
                   "j": (80, 140, 200), "X": (130, 130, 126), "x": (80, 80, 78), "C": (90, 130, 60),
                   "c": (60, 100, 44)}},
    2: {"name": "Dusty Dunes", "ground": [(128, 94, 56), (142, 106, 62), (154, 117, 68), (166, 128, 74), (178, 138, 82)],
        "tuft": (192, 152, 94), "patch": [(150, 100, 60), (160, 108, 64), (170, 116, 70)], "patch_level": 210,
        "soil": (122, 84, 50), "stone_edge": (78, 52, 34), "outline": (70, 40, 28), "shadow": (96, 58, 34, 100),
        "bank": (110, 78, 48), "bank_light": (138, 100, 62), "bank_dark": (78, 54, 34),
        "edge_colour": (60, 24, 10), "edge_strength": 120, "fog": None,
        "things": {"W": (238, 228, 202), "w": (208, 194, 162), "s": (162, 142, 112), "k": (72, 44, 34),
                   "G": (196, 170, 136), "g": (164, 138, 108), "h": (120, 96, 74), "m": (110, 112, 60),
                   "B": (156, 114, 72), "b": (122, 86, 54), "n": (84, 56, 38), "N": (180, 140, 92),
                   "R": (150, 84, 62), "r": (120, 64, 50), "q": (82, 42, 38),
                   "P": (150, 124, 70), "p": (120, 94, 54), "v": (86, 64, 40), "V": (66, 48, 32),
                   "M": (130, 236, 196), "U": (60, 164, 146), "u": (196, 196, 176), "F": (236, 120, 150),
                   "S": (240, 240, 240), "z": (200, 200, 210), "I": (200, 240, 255), "i": (130, 200, 240),
                   "j": (80, 140, 200), "X": (124, 116, 110), "x": (78, 70, 66), "C": (110, 140, 70),
                   "c": (78, 108, 52)}},
    3: {"name": "Frozen Falls", "ground": [(86, 98, 132), (98, 110, 146), (110, 122, 156), (122, 134, 166), (136, 146, 176)],
        "tuft": (166, 176, 206), "patch": [(80, 92, 126), (90, 102, 136), (100, 112, 146)], "patch_level": 215,
        "soil": (70, 82, 116), "stone_edge": (44, 52, 80), "outline": (30, 36, 60), "shadow": (40, 56, 100, 100),
        "stone_tint": (-6, 0, 10), "stone_line": (88, 86, 86),        # (bluer stones, lighter gaps, for the snow)
        "bank": (150, 170, 208), "bank_light": (186, 204, 236), "bank_dark": (64, 76, 110),
        "edge_colour": (8, 14, 44), "edge_strength": 130, "fog": None,
        "things": {"W": (214, 224, 240), "w": (172, 184, 208), "s": (128, 138, 168), "k": (48, 54, 80),
                   "G": (142, 148, 170), "g": (110, 116, 140), "h": (80, 86, 110), "m": (90, 120, 120),
                   "B": (112, 94, 82), "b": (86, 70, 64), "n": (60, 48, 50), "N": (132, 114, 98),
                   "R": (82, 92, 122), "r": (62, 70, 98), "q": (44, 50, 74),
                   "P": (60, 112, 104), "p": (40, 86, 86), "v": (28, 62, 70), "V": (20, 44, 54),
                   "M": (130, 236, 196), "U": (60, 164, 146), "u": (196, 196, 176), "F": (200, 220, 255),
                   "S": (204, 216, 238), "z": (156, 170, 204), "I": (206, 242, 255), "i": (136, 204, 244),
                   "j": (84, 144, 206), "X": (156, 162, 178), "x": (98, 104, 126), "C": (90, 200, 70),
                   "c": (50, 150, 46)}},
}

# The water on each map: (the picture of where it is, saved before this change, the file it is saved to now, kind)
WATER_FILES = {
    1: [("Map 1 pond", "pond")],
    2: [("Map 2 pond", "pond")],
    3: [("Map 3 waterfall", "waterfall")],      # (Map 3's river is drawn from its middle line, below)
}
# Frozen Falls' river: points along its middle (x, y) and how wide it is there. Traced from the old river picture -
# the old picture has gaps under the bridges, so the river is drawn whole from this line and the bridges go on top.
# (It is narrower where the bridges cross it, like before, so the bridges aren't too long.)
FROZEN_RIVER = [(122, 258, 44), (160, 272, 60), (200, 288, 70), (240, 305, 72), (280, 323, 70), (320, 336, 68),
                (360, 348, 62), (400, 360, 54), (440, 371, 48), (480, 384, 48), (520, 398, 58), (560, 410, 76),
                (600, 428, 70), (640, 440, 62), (680, 452, 50), (720, 473, 44), (760, 494, 44), (800, 512, 42),
                (840, 530, 48), (880, 550, 58), (920, 578, 58), (960, 604, 76), (1000, 626, 88), (1040, 645, 100),
                (1080, 663, 108), (1120, 679, 106), (1160, 693, 98), (1210, 707, 92), (1260, 718, 86), (1330, 736, 86)]
# Frozen Falls' waterfall: points down its middle (x, y) and how wide it is, from the top of the screen to where it
# falls into the river (traced from the old waterfall picture, but smooth)
FROZEN_WATERFALL = [(78, -10, 40), (96, 30, 46), (114, 70, 50), (118, 120, 50), (120, 170, 52), (124, 215, 54),
                    (128, 255, 50)]


# ---------------------------------------------------------------------------------------------------------------
# Helpers for the shapes
# ---------------------------------------------------------------------------------------------------------------
def to_low(point):
    """Screen pixels -> the small drawing (384 x 256)."""
    return (point[0] * SCALE_X, point[1] * SCALE_Y)


def to_screen(lx, ly):
    """The middle of a pixel of the small drawing -> screen pixels."""
    return ((lx + 0.5) / SCALE_X, (ly + 0.5) / SCALE_Y)


def smooth_path(points, passes):
    """The same corner cutting the game does (smooth_path in main.py), so the stones are exactly where the
    monsters walk."""
    for count in range(passes):
        new_points = [points[0]]
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            new_points.append((x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25))
            new_points.append((x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75))
        new_points.append(points[-1])
        points = new_points
    return points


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
            values = []
            for k in range(len(p1)):
                values.append(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                     + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3))
            curve.append(tuple(values))
    curve.append(points[-1])
    return curve


def resample(points, spacing):
    """The same line, but with a point every 'spacing' pixels along it."""
    result = [points[0]]
    left_over = 0.0
    for i in range(len(points) - 1):
        x1, y1 = points[i][0], points[i][1]
        x2, y2 = points[i + 1][0], points[i + 1][1]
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
        result.append((points[-1][0], points[-1][1]))
    else:
        result[-1] = (points[-1][0], points[-1][1])
    return result


def direction_at(line, index):
    """The direction (unit vector) of a line at one of its points."""
    a = line[max(0, index - 2)]
    b = line[min(len(line) - 1, index + 2)]
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length == 0:
        return (1.0, 0.0)
    return ((b[0] - a[0]) / length, (b[1] - a[1]) / length)


def smooth_noise(cells_x, cells_y, seed):
    """Soft random blotches the size of the small picture (random squares blurred together). Values 0-255."""
    random.seed(seed)
    small = pygame.Surface((cells_x, cells_y))
    for x in range(cells_x):
        for y in range(cells_y):
            value = random.randint(0, 255)
            small.set_at((x, y), (value, value, value))
    return pygame.transform.smoothscale(small, (LOW_W, LOW_H))


def distance_to_segment(px, py, ax, ay, bx, by):
    """How far the point (px, py) is from the line between (ax, ay) and (bx, by)."""
    length_squared = (bx - ax) ** 2 + (by - ay) ** 2
    if length_squared == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / length_squared
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def brightness(colour):
    """How bright a colour looks (green looks brightest, blue darkest)."""
    return colour[0] * 0.3 + colour[1] * 0.59 + colour[2] * 0.11


# ---------------------------------------------------------------------------------------------------------------
# The little pictures (art pixels). "." = see-through. The letters are the colours in STYLES "things".
# ---------------------------------------------------------------------------------------------------------------
HEADSTONE = ["..ggggg..",
             ".gGGgggh.",
             "gGggggggh",
             "gGhhhhggh",
             "ggggggghh",
             "gGghhhghh",
             "ggggggggh",
             "mgggggmhh",
             "mmggggmmh"]
CROSS = ["..gh..",
         "..Gh..",
         "gGGggh",
         "hhgghh",
         "..gh..",
         "..gh..",
         "..gh..",
         ".mghm."]
BROKEN_STONE = ["..g.....",
                ".gGg....",
                "gGggg...",
                "gGhhgg..",
                "ggggghh.",
                "gGghhggh",
                "mggggghh"]
SKULL = [".WWWW.",
         "WWWWWw",
         "WkWWkw",
         ".wWWw.",
         ".WsWs."]
BONE = ["W...W",
        "sWWWs",
        "w...w"]
BONE_2 = ["WW...",
          "WsW..",
          "..sW.",
          "...Ww",
          "...ws"]
COW_SKULL = ["W.........W",
             "Ws.......sW",
             ".sWWWWWWWs.",
             "..WWWWWWW..",
             "..WkWWWkW..",
             "...WWWWW...",
             "...WwWwW...",
             "....WsW...."]
MUSHROOMS = [".MMM....",
             "MMMMU...",
             "UUUUU.MM",
             "..u..MUU",
             "..u...u.",
             ".pup.pup"]
STUMP = ["..bbbbb..",
         ".bNNNNNb.",
         "bNNBBBNNb",
         "bNBNNNBNb",
         "nbNNNNNbn",
         "nbbbbbbbn",
         "nbBnbbnbn",
         "nnbnbbnnn",
         ".n.n.n.n."]
ICE_CRYSTALS = ["...I...",
                "..IIj..",
                "..Iij..",
                "I.Iij.I",
                "IjIijIj",
                "IjIijIj",
                "iiIijij",
                ".jiijj."]
FLOWERS = ["F...F.",
           "p.F.p.",
           ".p.p.F",
           ".v.v.p"]


def from_rows(rows, palette):
    """Makes a see-through picture from rows of letters."""
    width = 0
    for row in rows:
        width = max(width, len(row))
    picture = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    for y in range(len(rows)):
        for x in range(len(rows[y])):
            letter = rows[y][x]
            if letter != ".":
                picture.set_at((x, y), palette[letter])
    return picture


def add_snow(picture, palette):
    """Puts snow on top of a picture: the top pixel of every column turns to snow (and some of the ones below)."""
    width, height = picture.get_size()
    for x in range(width):
        for y in range(height):
            if picture.get_at((x, y)).a > 0:
                picture.set_at((x, y), palette["S"])
                if y + 1 < height and picture.get_at((x, y + 1)).a > 0 and x % 3 != 1:
                    picture.set_at((x, y + 1), palette["z"])
                break
    return picture


def rock(width, height, seed, palette, snowy=False, cracked=True):
    """A rock: a lumpy oval, lit from the top left, darker at the bottom right, maybe with a crack."""
    random.seed(seed)
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    middle_x = (width - 1) / 2
    middle_y = (height - 1) / 2
    for x in range(width):
        for y in range(height):
            dx = (x - middle_x) / (width / 2)
            dy = (y - middle_y) / (height / 2)
            bump = 0.12 * math.sin(x * 1.7 + seed) + 0.1 * math.cos(y * 2.3 + seed)
            if dx * dx + dy * dy <= 1 + bump:
                light = -dx * 0.6 - dy * 0.9 + random.uniform(-0.15, 0.15)
                if light > 0.35:
                    colour = palette["R"]
                elif light > -0.45:
                    colour = palette["r"]
                else:
                    colour = palette["q"]
                picture.set_at((x, y), colour)
    if cracked:
        x = int(middle_x) + random.choice([-1, 0, 1])
        y = 1
        while y < height - 1:
            if picture.get_at((x, y)).a > 0:
                picture.set_at((x, y), palette["q"])
            x = x + random.choice([-1, 0, 1])
            y = y + 1
    if snowy:
        add_snow(picture, palette)
    return picture


def rock_pile(palette, seed, snowy=False):
    """Three rocks together (a big thing)."""
    picture = pygame.Surface((20, 13), pygame.SRCALPHA)
    picture.blit(rock(10, 8, seed + 1, palette, snowy), (0, 5))
    picture.blit(rock(9, 7, seed + 2, palette, snowy), (11, 6))
    picture.blit(rock(12, 10, seed, palette, snowy), (4, 0))
    return picture


def dry_bush(palette, seed):
    """A dry, twiggy bush (a tumbleweed): a ball of crossing twigs."""
    random.seed(seed)
    picture = pygame.Surface((11, 8), pygame.SRCALPHA)
    for count in range(9):
        angle = random.uniform(0, math.pi)
        length = random.uniform(3, 5.5)
        middle_x = 5 + random.uniform(-1.5, 1.5)
        middle_y = 4 + random.uniform(-1, 1)
        start = (middle_x - math.cos(angle) * length, middle_y - math.sin(angle) * length * 0.7)
        end = (middle_x + math.cos(angle) * length, middle_y + math.sin(angle) * length * 0.7)
        colour = palette["p"]
        if start[1] + end[1] < 7:
            colour = palette["P"]                               # twigs on top catch the light
        elif random.random() < 0.5:
            colour = palette["v"]
        pygame.draw.line(picture, colour, start, end)
    return picture


def wagon_wheel(palette, size=13):
    """An old broken wagon wheel: a wooden rim with a piece missing, spokes and a hub. size: how many art
    pixels across (13 on the wagon; 11 on its own, so it is smaller than a tower)."""
    picture = pygame.Surface((size, size), pygame.SRCALPHA)
    middle = size // 2
    for x in range(size):
        for y in range(size):
            distance = math.hypot(x - middle, y - middle)
            angle = math.degrees(math.atan2(y - middle, x - middle)) % 360
            if middle - 1.4 <= distance <= middle + 0.3 and not (20 <= angle <= 75):          # the rim (broken at the bottom right)
                colour = palette["b"]
                if 180 < angle < 300:
                    colour = palette["B"]                       # the top of the rim is in the light
                elif angle < 100:
                    colour = palette["n"]
                picture.set_at((x, y), colour)
    for angle in [0, 90, 135, 180, 225, 270, 315]:              # spokes (one is missing)
        for step in range(2, middle - 1):
            x = int(round(middle + math.cos(math.radians(angle)) * step))
            y = int(round(middle + math.sin(math.radians(angle)) * step))
            picture.set_at((x, y), palette["n"])
    pygame.draw.rect(picture, palette["N"], (middle - 1, middle - 1, 3, 3))
    picture.set_at((middle, middle), palette["n"])
    return picture


def broken_fence(palette, snowy=False):
    """An old picket fence with pickets missing and one fallen over (like the tutorial map's)."""
    picture = pygame.Surface((31, 11), pygame.SRCALPHA)
    pygame.draw.line(picture, palette["b"], (0, 4), (30, 4))
    pygame.draw.line(picture, palette["b"], (0, 8), (19, 8))
    pygame.draw.line(picture, palette["n"], (20, 8), (29, 10))                  # a rail that has dropped
    for x in [1, 5, 9, 17, 25, 29]:                                             # (some pickets are missing)
        pygame.draw.line(picture, palette["B"], (x, 2), (x, 10))
        pygame.draw.line(picture, palette["n"], (x + 1, 3), (x + 1, 10))
        picture.set_at((x, 1), palette["B"])
    pygame.draw.line(picture, palette["B"], (12, 10), (15, 6))                  # one leaning over
    if snowy:
        add_snow(picture, palette)
    return picture


def fallen_log(palette):
    """A mossy fallen log, with the pale rings showing at its end."""
    picture = pygame.Surface((24, 8), pygame.SRCALPHA)
    pygame.draw.rect(picture, palette["b"], (1, 1, 19, 6))
    pygame.draw.line(picture, palette["B"], (1, 1), (19, 1))                    # light along the top
    pygame.draw.line(picture, palette["n"], (1, 6), (19, 6))                    # shade underneath
    for x in [4, 9, 15]:
        pygame.draw.line(picture, palette["n"], (x, 3), (x + 2, 3))             # bark lines
    pygame.draw.ellipse(picture, palette["N"], (18, 0, 6, 8))                   # the cut end
    pygame.draw.ellipse(picture, palette["b"], (20, 2, 2, 4))
    picture.set_at((21, 3), palette["N"])
    for (x, y) in [(3, 1), (4, 1), (5, 2), (11, 1), (12, 1), (12, 2), (16, 6)]:
        picture.set_at((x, y), palette["p"])                                    # moss
    return picture


def broken_wagon(palette):
    """An old broken-down wagon: a tilted wooden bed with one wheel on, the other fallen off."""
    picture = pygame.Surface((30, 16), pygame.SRCALPHA)
    for x in range(4, 26):
        drop = int((26 - x) * 0.22)
        top = 3 + drop
        pygame.draw.line(picture, palette["b"], (x, top), (x, top + 5))
        picture.set_at((x, top), palette["B"])
        picture.set_at((x, top + 5), palette["n"])
        if x % 5 == 0:
            pygame.draw.line(picture, palette["n"], (x, top + 1), (x, top + 4))     # gaps between planks
    pygame.draw.line(picture, palette["n"], (4, 11), (0, 14))                   # the shaft, resting on the ground
    picture.blit(wagon_wheel(palette), (17, 3))                                 # the wheel still on
    pygame.draw.ellipse(picture, palette["b"], (1, 12, 10, 4))                  # the wheel that fell off
    pygame.draw.ellipse(picture, palette["n"], (3, 13, 6, 2))
    picture.set_at((6, 13), palette["N"])
    return picture


def broken_sled(palette):
    """A broken wooden sled: metal runners curling up at the front, wooden slats (one snapped)."""
    picture = pygame.Surface((22, 9), pygame.SRCALPHA)
    pygame.draw.line(picture, palette["x"], (2, 8), (17, 8))                    # the runner
    pygame.draw.line(picture, palette["X"], (17, 8), (20, 6))                   # curling up at the front
    pygame.draw.line(picture, palette["X"], (20, 6), (20, 3))
    picture.set_at((19, 3), palette["X"])
    for x in [4, 9, 14]:
        pygame.draw.line(picture, palette["n"], (x, 8), (x, 5))                 # legs
    for (x, y, length) in [(2, 3, 5), (8, 3, 4), (14, 3, 5)]:                   # slats (one has snapped)
        pygame.draw.rect(picture, palette["b"], (x, y, length, 2))
        pygame.draw.line(picture, palette["B"], (x, y), (x + length - 1, y))
    pygame.draw.line(picture, palette["b"], (11, 6), (13, 4))                   # the snapped piece, sticking up
    add_snow(picture, palette)
    return picture


def dead_tree(size, seed, palette, snowy=False):
    """A bare, twisted dead tree (the same as on the tutorial map)."""
    random.seed(seed)
    w = 26 + size * 8
    h = 30 + size * 9
    picture = pygame.Surface((w, h), pygame.SRCALPHA)
    bark = palette["b"]
    bark_dark = palette["n"]
    bark_light = palette["B"]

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
    pygame.draw.rect(picture, bark_dark, (middle - 1, h - 9, 2, 3))           # a hole in the trunk
    if snowy:
        add_snow(picture, palette)
    return picture


def leafy_tree(width, height, seed, palette):
    """A round, leafy tree: a short trunk and a bushy top made of overlapping round clumps of leaves, lit from the
    top left (light leaves), with darker leaves underneath and at the bottom right."""
    random.seed(seed)
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    trunk_w = max(3, width // 7)
    middle = width // 2
    canopy_bottom = int(height * 0.72)
    # the trunk and roots
    pygame.draw.rect(picture, palette["b"], (middle - trunk_w // 2, canopy_bottom - 4, trunk_w, height - canopy_bottom + 4))
    pygame.draw.line(picture, palette["n"], (middle + trunk_w // 2, canopy_bottom - 2), (middle + trunk_w // 2, height - 1))
    pygame.draw.line(picture, palette["B"], (middle - trunk_w // 2, canopy_bottom), (middle - trunk_w // 2, height - 2))
    pygame.draw.line(picture, palette["n"], (middle - trunk_w // 2 - 2, height - 1), (middle + trunk_w // 2 + 2, height - 1))
    # the clumps of leaves
    clumps = []
    for count in range(9):
        cx = random.uniform(width * 0.25, width * 0.75)
        cy = random.uniform(height * 0.22, canopy_bottom - height * 0.18)
        radius = random.uniform(width * 0.16, width * 0.26)
        clumps.append((cx, cy, radius))
    clumps.append((middle, height * 0.4, width * 0.3))
    for x in range(width):
        for y in range(canopy_bottom + 2):
            best = None
            for (cx, cy, radius) in clumps:
                d = math.hypot(x - cx, y - cy) / radius
                if d <= 1 and (best is None or d < best[0]):
                    best = (d, cx, cy, radius)
            if best is None:
                continue
            d, cx, cy, radius = best
            # light: the top left of each clump, and the top of the whole tree
            light = -(x - cx) / radius * 0.5 - (y - cy) / radius * 0.8 - (y - height * 0.4) / height * 1.2
            light = light + (BAYER[y % 4][x % 4] - 7.5) * 0.04
            if light > 0.55:
                colour = palette["P"]
            elif light > -0.05:
                colour = palette["p"]
            elif light > -0.7:
                colour = palette["v"]
            else:
                colour = palette["V"]
            picture.set_at((x, y), colour)
    return picture


def bush(width, height, seed, palette, berries=False):
    """A small round bush (like a tiny leafy tree with no trunk)."""
    random.seed(seed)
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    for x in range(width):
        for y in range(height):
            dx = (x - (width - 1) / 2) / (width / 2)
            dy = (y - (height - 1) / 2) / (height / 2)
            bump = 0.15 * math.sin(x * 2.1 + seed)
            if dx * dx + dy * dy <= 1 + bump:
                light = -dx * 0.5 - dy * 0.9 + (BAYER[y % 4][x % 4] - 7.5) * 0.05
                if light > 0.4:
                    colour = palette["P"]
                elif light > -0.3:
                    colour = palette["p"]
                else:
                    colour = palette["v"]
                picture.set_at((x, y), colour)
    if berries:
        for count in range(3):
            x = random.randint(2, width - 3)
            y = random.randint(2, height - 3)
            if picture.get_at((x, y)).a > 0:
                picture.set_at((x, y), palette["F"])
    return picture


def pine_tree(width, height, palette, snowy=True):
    """A pine tree: layers of branches (triangles), wider at the bottom, with snow on the top of each layer."""
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    middle = (width - 1) / 2
    trunk_h = max(3, height // 8)
    pygame.draw.rect(picture, palette["b"], (int(middle) - 1, height - trunk_h, 3, trunk_h))
    picture.set_at((int(middle) - 1, height - trunk_h), palette["B"])
    layers = 4
    for layer in range(layers):
        top = int(layer * (height - trunk_h) * 0.22)
        bottom = int(top + (height - trunk_h) * 0.4)
        if layer == layers - 1:
            bottom = height - trunk_h
        half = (width / 2) * (0.45 + 0.55 * (layer + 1) / layers)
        for y in range(top, bottom + 1):
            t = (y - top) / max(1, bottom - top)
            reach = half * t + 1
            for x in range(width):
                if abs(x - middle) <= reach:
                    side = (x - middle) / max(1.0, reach)
                    if y >= bottom - 1:
                        colour = palette["V"]                   # the shadow under each layer
                    elif side < -0.3:
                        colour = palette["p"]
                    elif side < 0.4:
                        colour = palette["v"]
                    else:
                        colour = palette["V"]
                    if snowy and (y - top) <= 1 + (abs(side) < 0.6) and side < 0.5:
                        colour = palette["S"]
                    elif snowy and (y - top) == 2 and side < -0.2:
                        colour = palette["z"]
                    picture.set_at((x, y), colour)
    return picture


def palm_tree(palette, lean, seed):
    """A palm tree: a curved trunk with rings, and long drooping fronds at the top. lean: which way it leans
    (-1 = left, 1 = right)."""
    random.seed(seed)
    width = 42
    height = 42
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    base_x = width // 2 - lean * 6
    top_x = width // 2 + lean * 4
    top_y = 13
    previous = None
    for step in range(0, 29):
        t = step / 28
        x = base_x + (top_x - base_x) * (t ** 1.6)
        y = height - 1 - (height - 1 - top_y) * t
        colour = palette["b"]
        if step % 3 == 0:
            colour = palette["n"]                               # rings on the trunk
        pygame.draw.line(picture, colour, (x - 1, y), (x + 1, y))
        picture.set_at((int(x) - 1, int(y)), palette["B"])
        previous = (x, y)
    # the fronds: wide leaves that get thinner towards their tips and droop down, light on top and darker
    # underneath, with a jagged lower edge. The ones at the back are drawn first (darker), then the front ones.
    # (angles: 0 = right, 90 = straight up, 180 = left)
    fronds = [(95, 7, "v", "V"), (135, 12, "p", "v"), (45, 12, "p", "v"),
              (205, 12, "p", "v"), (335, 12, "p", "v"), (168, 17, "P", "p"), (12, 17, "P", "p")]
    for (angle, length, top_colour, under_colour) in fronds:
        upper = []
        lower = []
        for step in range(length + 1):
            t = step / length
            fx = top_x + math.cos(math.radians(angle)) * step
            droop = 8
            if math.sin(math.radians(angle)) > 0.5:
                droop = 3                                       # (the fronds pointing up droop less)
            fy = top_y - math.sin(math.radians(angle)) * step * 0.9 + (t * t) * droop
            half = 1.8 * (1 - t) + 0.3
            upper.append((fx, fy - half))
            lower.append((fx, fy + half))
        lower.reverse()
        pygame.draw.polygon(picture, palette[under_colour], upper + lower)
        pygame.draw.lines(picture, palette[top_colour], False, upper)
        for step in range(1, length, 2):
            x, y = lower[len(lower) - 1 - step]
            if 0 <= x < width and 0 <= y + 1 < height:
                picture.set_at((int(x), int(y) + 1), palette[under_colour])     # the jagged edge
    pygame.draw.rect(picture, palette["v"], (int(top_x) - 2, top_y - 1, 5, 3))     # the middle of the crown
    for (dx, dy) in [(-1, 2), (1, 2), (0, 3)]:
        picture.set_at((int(top_x) + dx, top_y + dy), palette["n"])     # coconuts
    return picture


def cactus(height, palette, seed, flower=True):
    """A tall cactus with two arms, light on its left side, with little spines and a flower on top."""
    random.seed(seed)
    width = 13
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    middle = 6

    def column(left, top, bottom, column_width):
        for y in range(top, bottom + 1):
            for x in range(left, left + column_width):
                colour = palette["c"]
                if x == left:
                    colour = palette["C"]                       # lit side
                elif x == left + column_width - 1:
                    colour = palette["v"]                       # shade side
                picture.set_at((x, y), colour)
        picture.set_at((left, top), (0, 0, 0, 0))               # rounded top
        picture.set_at((left + column_width - 1, top), (0, 0, 0, 0))

    column(middle - 2, 1, height - 1, 5)
    arm_left = random.randint(int(height * 0.35), int(height * 0.55))
    arm_right = random.randint(int(height * 0.3), int(height * 0.5))
    column(1, arm_left - 5, arm_left + 1, 3)                    # the left arm (going up)
    pygame.draw.line(picture, palette["c"], (3, arm_left + 1), (middle - 2, arm_left + 1))
    pygame.draw.line(picture, palette["c"], (3, arm_left), (middle - 2, arm_left))
    column(width - 4, arm_right - 4, arm_right + 1, 3)          # the right arm
    pygame.draw.line(picture, palette["v"], (middle + 2, arm_right + 1), (width - 4, arm_right + 1))
    pygame.draw.line(picture, palette["c"], (middle + 2, arm_right), (width - 4, arm_right))
    for y in range(3, height - 1, 3):
        picture.set_at((middle, y), palette["v"])               # the ribs
        picture.set_at((middle - 2, y + 1), palette["P"])       # spines
    if flower:
        picture.set_at((middle, 0), palette["F"])
        picture.set_at((middle - 1, 1), palette["F"])
        picture.set_at((middle + 1, 1), palette["F"])
    return picture


def crystal_cluster(palette, big, seed):
    """A cluster of glowing crystals (light faces on the left, dark on the right). big = True for a large one."""
    random.seed(seed)
    if big:
        width = 17
        height = 17
        shards = [(8, 0, 3, 16), (3, 5, 2, 15), (13, 4, 2, 15), (5, 9, 2, 16), (11, 8, 2, 16)]
    else:
        width = 9
        height = 9
        shards = [(4, 0, 2, 8), (1, 3, 1, 8), (7, 2, 1, 8)]
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    for (x, top, half, bottom) in shards:
        for y in range(top, min(height, bottom + 1)):
            reach = min(half, (y - top) * 0.7 + 0.5)
            for dx in range(-half, half + 1):
                if abs(dx) <= reach:
                    colour = palette["C"]
                    if dx > 0:
                        colour = palette["c"]                   # the face in the shade
                    if dx == 0 and y < top + 4:
                        colour = palette["S"]                   # a shine near the tip
                    if 0 <= x + dx < width:
                        picture.set_at((x + dx, y), colour)
    return picture


# ---------------------------------------------------------------------------------------------------------------
# One map
# ---------------------------------------------------------------------------------------------------------------
class StyledMap:
    """Draws one map (on a small 384 x 256 picture) in the tutorial map's style."""

    def __init__(self, number):
        self.number = number                    # 1, 2 or 3 (the file names); settings.py numbers it 0, 1, 2
        self.style = STYLES[number]
        self.things = self.style["things"]
        self.low = pygame.Surface((LOW_W, LOW_H))
        self.front = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)       # things drawn in front of the bubbles
        self.small = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
        self.blocked = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
        self.water = {}                         # (x, y) -> "pond", "river" or "waterfall"
        self.bank = {}                          # (x, y) of the water's edge (mud, sand or ice)
        self.bridge_pixels = {}                 # (x, y) of the bridges' planks
        self.counts = {"small": 0, "BIG": 0}
        self.path = smooth_path(MAP_PATHS[number - 1], PATH_SMOOTHING)
        self.line = resample(self.path, 2)
        self.directions = []
        for i in range(len(self.line)):
            self.directions.append(direction_at(self.line, i))
        self.lengths = [0.0]
        for i in range(1, len(self.line)):
            step = math.hypot(self.line[i][0] - self.line[i - 1][0], self.line[i][1] - self.line[i - 1][1])
            self.lengths.append(self.lengths[i - 1] + step)
        self.soil_mask = self.line_mask(PATH_STONES + 14)

    def line_mask(self, width):
        """A mask (small picture size) of the path, 'width' screen pixels wide."""
        drawing = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
        radius_x = width / 2 * SCALE_X
        radius_y = width / 2 * SCALE_Y
        for point in self.line:
            lx, ly = to_low(point)
            pygame.draw.ellipse(drawing, (255, 255, 255), (lx - radius_x, ly - radius_y, radius_x * 2, radius_y * 2))
        return pygame.mask.from_surface(drawing)

    # ----- 1. The ground -----
    def draw_ground(self, seed):
        """The ground: soft lighter and darker patches, speckles, some patches of a different colour, and little
        tufts (grass), ripples (sand) or sparkles (snow) depending on the map."""
        ground = self.style["ground"]
        big_blotches = smooth_noise(9, 6, seed)
        small_blotches = smooth_noise(36, 24, seed + 1)
        patch_blotches = smooth_noise(18, 12, seed + 2)
        random.seed(seed)
        self.ground_kind = []
        for x in range(LOW_W):
            column = []
            for y in range(LOW_H):
                value = big_blotches.get_at((x, y))[0] * 0.7 + small_blotches.get_at((x, y))[0] * 0.3
                value = value + (BAYER[y % 4][x % 4] - 7.5) * 2.4
                shade = 2 + int(round((value - 128) / 34))
                if random.random() < 0.22:
                    shade = shade + random.choice([-1, 1])     # speckles, so it isn't flat like paint
                shade = max(1, min(len(ground) - 1, shade))
                colour = ground[shade]
                kind = "ground"
                patch = patch_blotches.get_at((x, y))[0] + (BAYER[y % 4][x % 4] - 7.5) * 2.5
                if patch > self.style["patch_level"]:
                    colour = self.style["patch"][1]
                    kind = "patch"
                    if random.random() < 0.2:
                        colour = self.style["patch"][random.randint(0, 2)]
                elif patch > self.style["patch_level"] - 7 and random.random() < 0.5:
                    colour = self.style["patch"][2]
                    kind = "patch"
                self.low.set_at((x, y), colour)
                column.append(kind)
            self.ground_kind.append(column)
        tuft = self.style["tuft"]
        if self.number == 1:
            # grass tufts: little two-pixel blades, lighter on top, and a few tiny pale flowers
            for count in range(2600):
                x = random.randint(0, LOW_W - 1)
                y = random.randint(1, LOW_H - 1)
                if self.ground_kind[x][y] == "ground":
                    if random.random() < 0.5:
                        self.low.set_at((x, y), ground[1])
                        self.low.set_at((x, y - 1), ground[3])
                    else:
                        self.low.set_at((x, y), ground[2])
                        self.low.set_at((x, y - 1), tuft)
            for count in range(60):
                x = random.randint(0, LOW_W - 1)
                y = random.randint(0, LOW_H - 1)
                if self.ground_kind[x][y] == "ground":
                    self.low.set_at((x, y), self.things["F"])
        elif self.number == 2:
            # ripples in the sand made by the wind: short light lines with a darker line under them
            for count in range(700):
                x = random.randint(0, LOW_W - 6)
                y = random.randint(0, LOW_H - 2)
                length = random.randint(3, 6)
                for step in range(length):
                    if self.ground_kind[x + step][y] == "ground":
                        self.low.set_at((x + step, y), tuft)
                        self.low.set_at((x + step, y + 1), ground[1])
            for count in range(300):                            # little pebbles
                x = random.randint(0, LOW_W - 1)
                y = random.randint(0, LOW_H - 1)
                self.low.set_at((x, y), self.style["patch"][0])
        else:
            # snow: sparkles and soft blue dips
            for count in range(1400):
                x = random.randint(0, LOW_W - 2)
                y = random.randint(1, LOW_H - 1)
                if random.random() < 0.6:
                    self.low.set_at((x, y), tuft)
                else:
                    self.low.set_at((x, y), ground[1])
                    self.low.set_at((x + 1, y), ground[1])

    # ----- 2. Water -----
    def add_water_picture(self, name, kind):
        """Reads where the water is from the picture saved before this change (filling in any holes in it)."""
        path = os.path.join(ORIGINALS_FOLDER, "Effects", name + " (before the change 195).png")
        picture = pygame.image.load(path).convert_alpha()
        small = pygame.transform.smoothscale(picture, (LOW_W, LOW_H))
        wet = {}
        for x in range(LOW_W):
            for y in range(LOW_H):
                if small.get_at((x, y)).a > 60:
                    wet[(x, y)] = True
        # fill the holes (e.g. lily pads, stones): anything that can't be reached from outside the water is water
        if kind == "pond":
            outside = {}
            queue = []
            for x in range(LOW_W):
                for y in [0, LOW_H - 1]:
                    if (x, y) not in wet:
                        outside[(x, y)] = True
                        queue.append((x, y))
            for y in range(LOW_H):
                for x in [0, LOW_W - 1]:
                    if (x, y) not in wet and (x, y) not in outside:
                        outside[(x, y)] = True
                        queue.append((x, y))
            position = 0
            while position < len(queue):
                x, y = queue[position]
                position = position + 1
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx = x + dx
                    ny = y + dy
                    if 0 <= nx < LOW_W and 0 <= ny < LOW_H and (nx, ny) not in wet and (nx, ny) not in outside:
                        outside[(nx, ny)] = True
                        queue.append((nx, ny))
            for x in range(LOW_W):
                for y in range(LOW_H):
                    if (x, y) not in outside:
                        wet[(x, y)] = True
        for key in wet:
            self.water[key] = kind

    def add_river(self, points, kind="river"):
        """A river (or waterfall) from its middle line: points of (x, y, width) in screen pixels."""
        curve = catmull_rom(points, 12)
        for (sx, sy, width) in curve:
            lx, ly = to_low((sx, sy))
            radius_x = width / 2 * SCALE_X
            radius_y = width / 2 * SCALE_Y
            for x in range(int(lx - radius_x) - 1, int(lx + radius_x) + 2):
                for y in range(int(ly - radius_y) - 1, int(ly + radius_y) + 2):
                    if 0 <= x < LOW_W and 0 <= y < LOW_H:
                        if ((x + 0.5 - lx) / radius_x) ** 2 + ((y + 0.5 - ly) / radius_y) ** 2 <= 1:
                            if (x, y) not in self.water:
                                self.water[(x, y)] = kind
        if kind != "river":
            return
        self.river_line = []
        for (sx, sy, width) in curve:
            self.river_line.append((sx, sy))

    def make_bank(self, size):
        """The edge round the water: every pixel within 'size' pixels of it (but not the waterfall's sides)."""
        for (x, y) in self.water:
            if self.water[(x, y)] == "waterfall":
                continue
            for dx in range(-size, size + 1):
                for dy in range(-size, size + 1):
                    nx = x + dx
                    ny = y + dy
                    if dx * dx + dy * dy <= size * size + 1 and 0 <= nx < LOW_W and 0 <= ny < LOW_H:
                        if (nx, ny) not in self.water:
                            self.bank[(nx, ny)] = True

    def draw_water(self):
        """The bank, then the acid: darker at the edges, lighter streaks in the middle."""
        random.seed(self.number * 10)
        for (x, y) in self.bank:
            if random.random() < 0.1:
                continue                                        # ragged edge
            colour = self.style["bank"]
            if (x, y + 1) in self.water or (x, y + 2) in self.water:
                colour = self.style["bank_dark"]                # wet, darker just above the water
            elif (x, y - 1) in self.water:
                colour = self.style["bank_light"]               # the lit edge below the water
            self.low.set_at((x, y), colour)
        # how far each water pixel is from the edge (for the shading)
        depth = {}
        queue = []
        for (x, y) in self.water:
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                if (x + dx, y + dy) not in self.water and 0 <= x + dx < LOW_W and 0 <= y + dy < LOW_H:
                    depth[(x, y)] = 0
                    queue.append((x, y))
                    break
        position = 0
        while position < len(queue):
            x, y = queue[position]
            position = position + 1
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                key = (x + dx, y + dy)
                if key in self.water and key not in depth:
                    depth[key] = depth[(x, y)] + 1
                    queue.append(key)
        for key in self.water:
            if key not in depth:
                depth[key] = 5
        self.water_depth = depth
        ripple = smooth_noise(30, 20, self.number + 40)
        # long thin streaks for a waterfall (noise that is stretched a lot from top to bottom)
        random.seed(self.number + 41)
        streak_cells = pygame.Surface((LOW_W // 2, 6))
        for x in range(LOW_W // 2):
            for y in range(6):
                value = random.randint(0, 255)
                streak_cells.set_at((x, y), (value, value, value))
        streaks = pygame.transform.smoothscale(streak_cells, (LOW_W, LOW_H))
        for (x, y) in self.water:
            d = depth[(x, y)]
            if self.water[(x, y)] == "waterfall":
                # falling acid: streaks of light and dark running straight down
                value = streaks.get_at((x, y))[0] + (BAYER[y % 4][x % 4] - 7.5) * 5
                colour = ACID[2]
                if value > 160:
                    colour = ACID[4]
                elif value > 120:
                    colour = ACID[3]
                elif value < 70:
                    colour = ACID[1]
                if d == 0:
                    colour = ACID[0]
                elif d == 1:
                    colour = ACID[1]
                self.low.set_at((x, y), colour)
                continue
            if d <= 1:
                colour = ACID[0]                                # darker at the edge
            elif d == 2:
                colour = ACID[1]
            else:
                value = ripple.get_at((x, y))[0] + (BAYER[y % 4][x % 4] - 7.5) * 4
                if value > 150:
                    colour = ACID[4]
                elif value > 105:
                    colour = ACID[3]
                else:
                    colour = ACID[2]
            self.low.set_at((x, y), colour)
        # light streaks: along the flow in a river, little glints on a still pond
        if self.number == 3:
            for count in range(420):
                i = random.randint(0, len(self.river_line) - 6)
                sx, sy = self.river_line[i]
                fx, fy = direction_at(self.river_line, i)
                side = random.uniform(-20, 20)
                lx, ly = to_low((sx - fy * side, sy + fx * side))
                colour = ACID_LIGHT
                if random.random() < 0.15:
                    colour = ACID_FOAM
                for step in range(random.randint(2, 4)):
                    px = int(lx + fx * step * 1.1)
                    py = int(ly + fy * step * 1.1)
                    if (px, py) in depth and depth[(px, py)] >= 2 and self.water[(px, py)] == "river":
                        self.low.set_at((px, py), colour)
            # light drops falling down the waterfall, and foam where it lands in the river
            for (x, y) in self.water:
                if self.water[(x, y)] == "waterfall" and depth[(x, y)] >= 2 and random.random() < 0.05:
                    for step in range(random.randint(2, 4)):
                        if (x, y + step) in self.water and self.water[(x, y + step)] == "waterfall":
                            self.low.set_at((x, y + step), ACID_LIGHT)
            for (x, y) in self.water:
                if self.water[(x, y)] != "river":
                    continue
                close = False
                for dy in range(-5, 1):
                    if self.water.get((x, y + dy)) == "waterfall":
                        close = True
                if close and depth[(x, y)] >= 1 and random.random() < 0.6:
                    colour = ACID_LIGHT
                    if random.random() < 0.4:
                        colour = ACID_FOAM
                    self.low.set_at((x, y), colour)
        else:
            keys = list(self.water.keys())
            for count in range(len(keys) // 25):
                x, y = keys[random.randint(0, len(keys) - 1)]
                if depth[(x, y)] >= 2 and (x + 1, y) in depth and depth[(x + 1, y)] >= 2:
                    self.low.set_at((x, y), ACID_LIGHT)
                    self.low.set_at((x + 1, y), ACID_LIGHT)

    # ----- 3. The path -----
    def find_joins(self):
        """Places where the path meets or crosses itself. Returns (crossings, joins): a crossing is where it goes
        straight across itself (a square slab goes there); a join is where it runs into or alongside itself (like a
        loop coming back to where it started) - the corners there are rounded off."""
        crossings = []
        joins = []
        for i in range(0, len(self.line), 3):
            for j in range(i + 1, len(self.line), 3):
                if self.lengths[j] - self.lengths[i] < 150:
                    continue
                distance = math.hypot(self.line[i][0] - self.line[j][0], self.line[i][1] - self.line[j][1])
                if distance > PATH_STONES * 0.9:
                    continue
                ux, uy = self.directions[i]
                vx, vy = self.directions[j]
                if distance < 4 and abs(ux * vx + uy * vy) < 0.5:
                    near = False
                    for (cx, cy, d) in crossings:
                        if math.hypot(cx - self.line[i][0], cy - self.line[i][1]) < 30:
                            near = True
                    if not near:
                        crossings.append((self.line[i][0], self.line[i][1], self.directions[i]))
                else:
                    near = False
                    for (cx, cy) in joins:
                        if math.hypot(cx - self.line[i][0], cy - self.line[i][1]) < 40:
                            near = True
                    if not near:
                        joins.append((self.line[i][0], self.line[i][1]))
        return crossings, joins

    def split_at_water(self):
        """Cuts the path into land parts (stones) and bridge parts where any of its width touches the river."""
        wet = []
        for i in range(len(self.line)):
            ux, uy = self.directions[i]
            found = False
            for step in range(-4, 5):
                across = step * (BRIDGE_WIDTH / 2) / 4
                lx, ly = to_low((self.line[i][0] - uy * across, self.line[i][1] + ux * across))
                key = (int(lx), int(ly))
                if key in self.water or key in self.bank:
                    found = True
            wet.append(found)
        reach = BRIDGE_OVERHANG // 2
        on_bridge = []
        for i in range(len(self.line)):
            found = False
            for j in range(max(0, i - reach), min(len(self.line), i + reach + 1)):
                if wet[j]:
                    found = True
            on_bridge.append(found)
        land = []
        bridges = []
        current = []
        current_is_bridge = on_bridge[0]
        for i in range(len(self.line)):
            if on_bridge[i] != current_is_bridge:
                current.append(i)                               # the cut point belongs to both parts
                if current_is_bridge:
                    bridges.append(current)
                else:
                    land.append(current)
                current = []
                current_is_bridge = on_bridge[i]
            current.append(i)
        if len(current) >= 2:
            if current_is_bridge:
                bridges.append(current)
            else:
                land.append(current)
        return land, bridges

    def lay_path(self):
        """The stones (laid pixel by pixel: each pixel belongs to the slab of the nearest bit of path), square
        slabs where the path crosses itself, rounded corners where it joins itself, and dark earth along the edges."""
        land, bridges = self.split_at_water()
        self.bridge_parts = bridges
        crossings, joins = self.find_joins()
        print("   path:", len(land), "stone parts,", len(bridges), "bridges,", len(crossings), "crossings,",
              len(joins), "joins")
        on_land = {}
        part_end = {}                                           # the first and last point of each stone part
        for part in land:
            for i in part:
                on_land[i] = True
            part_end[part[0]] = "start"
            part_end[part[-1]] = "end"
        bucket_size = 16
        buckets = {}
        for i in on_land:
            key = (int(self.line[i][0] // bucket_size), int(self.line[i][1] // bucket_size))
            if key not in buckets:
                buckets[key] = []
            buckets[key].append(i)
        # Where the slabs start and end along the path. The edges of each crossing's square slab are always slab
        # edges too (so there are no thin slivers of stone next to the square); in between, the slabs are as close
        # to SLAB_LENGTH long as they can be.
        anchors = [0.0, self.lengths[-1]]
        for (cx, cy, direction) in crossings:
            for i in range(len(self.line)):
                if math.hypot(self.line[i][0] - cx, self.line[i][1] - cy) < 2.5:
                    for edge in [self.lengths[i] - PATH_STONES / 2, self.lengths[i] + PATH_STONES / 2]:
                        if 0 < edge < self.lengths[-1]:
                            anchors.append(edge)
        anchors.sort()
        kept_anchors = []
        for anchor in anchors:
            if len(kept_anchors) == 0 or anchor - kept_anchors[-1] > 12:
                kept_anchors.append(anchor)
        slab_edges = [0.0]
        for k in range(len(kept_anchors) - 1):
            gap = kept_anchors[k + 1] - kept_anchors[k]
            pieces = max(1, int(round(gap / SLAB_LENGTH)))
            for piece in range(1, pieces + 1):
                slab_edges.append(kept_anchors[k] + gap * piece / pieces)

        def slab_number_at(length_along):
            number = 1
            while number < len(slab_edges) and slab_edges[number] < length_along:
                number = number + 1
            return number

        def slab_at_point(sx, sy, any_distance):
            for (cx, cy, (ux, uy)) in crossings:
                along = (sx - cx) * ux + (sy - cy) * uy
                across = -(sx - cx) * uy + (sy - cy) * ux
                if abs(along) <= PATH_STONES / 2 and abs(across) <= PATH_STONES / 2:
                    return 100000 + int(cx)                     # the square slab at a crossing
            best = None
            best_distance = 0
            bx = int(sx // bucket_size)
            by = int(sy // bucket_size)
            for kx in range(bx - 3, bx + 4):
                for ky in range(by - 3, by + 4):
                    if (kx, ky) not in buckets:
                        continue
                    for i in buckets[(kx, ky)]:
                        px, py = self.line[i]
                        ux, uy = self.directions[i]
                        along = (sx - px) * ux + (sy - py) * uy
                        across = -(sx - px) * uy + (sy - py) * ux
                        if part_end.get(i) == "start" and along < 0:
                            continue                            # cut straight across at the end of a part
                        if part_end.get(i) == "end" and along > 0:
                            continue
                        if not any_distance and abs(across) > PATH_STONES / 2:
                            continue
                        distance = math.hypot(sx - px, sy - py)
                        if best is None or distance < best_distance:
                            best = i
                            best_distance = distance
            if best is None:
                return 0
            return slab_number_at(self.lengths[best])

        grid = []
        for x in range(LOW_W):
            column = []
            for y in range(LOW_H):
                number = 0
                if self.soil_mask.get_at((x, y)) == 1:
                    sx, sy = to_screen(x, y)
                    number = slab_at_point(sx, sy, False)
                column.append(number)
            grid.append(column)
        # round off the inside corners at the joins ("closing" the shape: fill in pixels that every nearby pixel
        # around is stone or next to stone)
        r = JOIN_ROUNDING
        for (jx, jy) in joins:
            left, top = to_low((jx - JOIN_RADIUS, jy - JOIN_RADIUS))
            right, bottom = to_low((jx + JOIN_RADIUS, jy + JOIN_RADIUS))
            left = max(0, int(left))
            top = max(0, int(top))
            right = min(LOW_W - 1, int(right))
            bottom = min(LOW_H - 1, int(bottom))
            grown = {}
            for x in range(left - r, right + r + 1):
                for y in range(top - r, bottom + r + 1):
                    found = False
                    for dx in range(-r, r + 1):
                        for dy in range(-r, r + 1):
                            nx = x + dx
                            ny = y + dy
                            if dx * dx + dy * dy <= r * r and 0 <= nx < LOW_W and 0 <= ny < LOW_H and grid[nx][ny] != 0:
                                found = True
                    grown[(x, y)] = found
            for x in range(left, right + 1):
                for y in range(top, bottom + 1):
                    sx, sy = to_screen(x, y)
                    if grid[x][y] != 0 or math.hypot(sx - jx, sy - jy) > JOIN_RADIUS:
                        continue
                    if (x, y) in self.water or (x, y) in self.bank:
                        continue
                    keep = True
                    for dx in range(-r, r + 1):
                        for dy in range(-r, r + 1):
                            if dx * dx + dy * dy <= r * r and not grown.get((x + dx, y + dy), False):
                                keep = False
                    if keep:
                        grid[x][y] = slab_at_point(sx, sy, True)
        # tidy up: tiny bits of a slab are joined on to the slab next to them that they touch the most
        seen = {}
        for x in range(LOW_W):
            for y in range(LOW_H):
                number = grid[x][y]
                if number == 0 or (x, y) in seen:
                    continue
                bit = [(x, y)]
                seen[(x, y)] = True
                position = 0
                while position < len(bit):
                    px, py = bit[position]
                    position = position + 1
                    for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                        nx = px + dx
                        ny = py + dy
                        if 0 <= nx < LOW_W and 0 <= ny < LOW_H and (nx, ny) not in seen and grid[nx][ny] == number:
                            seen[(nx, ny)] = True
                            bit.append((nx, ny))
                if len(bit) >= 45:
                    continue
                touching = {}
                for (px, py) in bit:
                    for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                        nx = px + dx
                        ny = py + dy
                        if 0 <= nx < LOW_W and 0 <= ny < LOW_H:
                            other = grid[nx][ny]
                            if other != 0 and other != number:
                                touching[other] = touching.get(other, 0) + 1
                best = None
                for other in touching:
                    if best is None or touching[other] > touching[best]:
                        best = other
                if best is not None:
                    for (px, py) in bit:
                        grid[px][py] = best
        self.slab_grid = grid
        # dark earth along the edges
        random.seed(self.number + 70)
        for x in range(LOW_W):
            for y in range(LOW_H):
                if (x, y) in self.bank or (x, y) in self.water:
                    continue
                near_stone = False
                for (dx, dy) in [(0, 0), (2, 0), (-2, 0), (0, 2), (0, -2)]:
                    nx = x + dx
                    ny = y + dy
                    if 0 <= nx < LOW_W and 0 <= ny < LOW_H and grid[nx][ny] != 0:
                        near_stone = True
                if self.soil_mask.get_at((x, y)) == 1 or near_stone:
                    if not near_stone and random.random() < 0.18:
                        continue
                    self.low.set_at((x, y), self.style["soil"])
        # the stones
        slab_colours = {}
        for x in range(LOW_W):
            for y in range(LOW_H):
                number = self.slab(x, y)
                if number == 0:
                    continue
                if number not in slab_colours:
                    slab_colours[number] = self.tinted(STONE[random.randint(0, len(STONE) - 1)])
                left = self.slab(x - 1, y)
                right = self.slab(x + 1, y)
                up = self.slab(x, y - 1)
                down = self.slab(x, y + 1)
                if left == 0 or right == 0 or up == 0 or down == 0:
                    colour = self.style["stone_edge"]           # dark line round the outside of the path
                elif right != number or down != number:
                    colour = self.style.get("stone_line", STONE_LINE)     # the gap between two slabs
                elif (up != number and left != number) or (self.slab(x + 1, y - 1) != number and up != number and
                                                           self.slab(x + 2, y) != number):
                    colour = self.style.get("stone_line", STONE_LINE)     # rounded corners
                elif up != number or left != number:
                    colour = self.tinted(STONE_LIGHT)           # light catches the top-left edge of each slab
                elif self.slab(x + 1, y + 1) != number or self.slab(x, y + 2) != number:
                    colour = self.tinted(STONE_SHADE)           # and the bottom-right edge is in shade
                else:
                    colour = slab_colours[number]
                    if random.random() < 0.05:
                        colour = self.tinted(STONE_SHADE)       # little marks in the stone
                self.low.set_at((x, y), colour)

    def tinted(self, colour):
        """A stone colour, made a little bluer (or warmer) to suit the map (stone_tint in STYLES)."""
        tint = self.style.get("stone_tint", (0, 0, 0))
        result = []
        for k in range(3):
            result.append(max(0, min(255, colour[k] + tint[k])))
        return (result[0], result[1], result[2])

    def slab(self, x, y):
        """The number of the stone slab at a pixel of the small drawing (0 = not stone, or off the picture)."""
        if x < 0 or y < 0 or x >= LOW_W or y >= LOW_H:
            return 0
        return self.slab_grid[x][y]

    def draw_bridges(self):
        """Wooden bridges (rotten planks with green slime) on the bridge parts of the path. Each one bends with
        the path, and its ends are cut straight across at the same places as the stones."""
        random.seed(self.number + 90)
        for part in self.bridge_parts:
            points = []
            directions = []
            lengths = [0.0]
            for i in part:
                points.append(self.line[i])
                directions.append(self.directions[i])
            for k in range(1, len(points)):
                lengths.append(lengths[k - 1] + math.hypot(points[k][0] - points[k - 1][0], points[k][1] - points[k - 1][1]))
            total = lengths[-1]
            min_x = LOW_W
            max_x = 0
            min_y = LOW_H
            max_y = 0
            for point in points:
                lx, ly = to_low(point)
                min_x = max(0, min(min_x, int(lx) - 14))
                max_x = min(LOW_W - 1, max(max_x, int(lx) + 14))
                min_y = max(0, min(min_y, int(ly) - 14))
                max_y = min(LOW_H - 1, max(max_y, int(ly) + 14))
            plank_of = {}
            for x in range(min_x, max_x + 1):
                for y in range(min_y, max_y + 1):
                    sx, sy = to_screen(x, y)
                    best = 0
                    best_distance = None
                    for k in range(len(points)):
                        distance = math.hypot(sx - points[k][0], sy - points[k][1])
                        if best_distance is None or distance < best_distance:
                            best = k
                            best_distance = distance
                    ux, uy = directions[best]
                    along = lengths[best] + (sx - points[best][0]) * ux + (sy - points[best][1]) * uy
                    across = -(sx - points[best][0]) * uy + (sy - points[best][1]) * ux
                    if -1 <= along <= total + 1 and abs(across) <= BRIDGE_WIDTH / 2:
                        if abs(across) > BRIDGE_WIDTH / 2 - 7:
                            plank_of[(x, y)] = -1               # the beams along each side
                        else:
                            plank_of[(x, y)] = int((along + 1) // 10)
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
                        colour = SLIME
                self.low.set_at((x, y), colour)
                self.bridge_pixels[(x, y)] = True
            for (x, y) in plank_of:
                if (x, y + 1) not in plank_of and (x, y + 1) in self.water:
                    self.low.set_at((x, y + 1), ACID[0])        # the bridge's shadow on the acid
                if plank_of[(x, y)] == -1 and random.random() < 0.08:
                    self.low.set_at((x, y), SLIME)              # slime dripping from the edges
            for along in [5, total - 5]:                        # posts at the four corners
                index = 0
                for k in range(len(points)):
                    if abs(lengths[k] - along) < abs(lengths[index] - along):
                        index = k
                ux, uy = directions[index]
                for b in [-1, 1]:
                    lx, ly = to_low((points[index][0] - uy * (BRIDGE_WIDTH / 2) * b,
                                     points[index][1] + ux * (BRIDGE_WIDTH / 2) * b))
                    lx = int(lx)
                    ly = int(ly)
                    pygame.draw.rect(self.low, WOOD_LINE, (lx - 2, ly - 3, 5, 6))
                    pygame.draw.rect(self.low, WOOD_DARK, (lx - 1, ly - 2, 3, 4))
                    top_colour = WOOD_LIGHT
                    if self.number == 3:
                        top_colour = self.things["S"]           # snow on top of the posts
                    self.low.set_at((lx - 1, ly - 2), top_colour)
                    self.low.set_at((lx, ly - 2), top_colour)
            centre = points[len(points) // 2]
            print("   bridge at", (int(centre[0]), int(centre[1])), "length", int(total))

    # ----- 4. Portals -----
    def draw_portals(self):
        """Each portal: a hole in the ground with a raised earth rim and a glowing green edge, the size in PORTALS
        (the game adds the glow and sparks on top)."""
        for (centre_x, centre_y, width, height, kind) in PORTALS[self.number - 1]:
            lx, ly = to_low((centre_x, centre_y))
            lx = int(lx)
            ly = int(ly)
            rx = int(width / 2 * SCALE_X)
            ry = int(height / 2 * SCALE_Y)
            outline = self.style["outline"]
            pygame.draw.ellipse(self.low, outline, (lx - rx - 3, ly - ry - 3, rx * 2 + 6, ry * 2 + 7))
            pygame.draw.ellipse(self.low, (70, 48, 34), (lx - rx - 2, ly - ry - 1, rx * 2 + 4, ry * 2 + 4))
            pygame.draw.ellipse(self.low, (94, 66, 46), (lx - rx - 2, ly - ry - 2, rx * 2 + 4, ry * 2 + 3))
            pygame.draw.ellipse(self.low, (118, 86, 60), (lx - rx, ly - ry - 2, rx * 2, max(2, ry)))
            pygame.draw.ellipse(self.low, (60, 150, 44), (lx - rx, ly - ry, rx * 2, ry * 2))
            pygame.draw.ellipse(self.low, (150, 245, 95), (lx - rx + 1, ly - ry + 1, rx * 2 - 2, ry * 2 - 2))
            pygame.draw.ellipse(self.low, (40, 104, 34), (lx - rx + 2, ly - ry + 2, rx * 2 - 4, ry * 2 - 4))
            pygame.draw.ellipse(self.low, (6, 14, 8), (lx - rx + 3, ly - ry + 3, rx * 2 - 6, max(1, ry * 2 - 5)))
            self.low.set_at((lx - 1, ly), (60, 170, 50))
            self.low.set_at((lx + 1, ly + 1), (140, 255, 100))

    # ----- 5. Things on the ground -----
    def outlined(self, picture):
        """Adds a 1 pixel dark outline round everything on a see-through picture."""
        colour = self.style["outline"]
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
                        result.set_at((x, y), colour)
                        break
        return result

    def check_place(self, area, size, near_water):
        """Prints a warning if a thing (its screen rectangle) is somewhere it shouldn't be. Big things are kept
        further from the path than small ones. near_water: True if it is allowed next to the water."""
        gap = 6
        if size == "BIG":
            gap = 16
        problems = []
        for covered in COVERED:
            if area.colliderect(covered.inflate(12, 12)):
                problems.append("under the top bar, the menu or a button")
        for i in range(0, len(self.line) - 1, 2):
            ax, ay = self.line[i]
            for (px, py) in [area.topleft, area.topright, area.bottomleft, area.bottomright, area.center,
                             area.midtop, area.midbottom, area.midleft, area.midright]:
                if math.hypot(px - ax, py - ay) < PATH_STONES / 2 + gap:
                    problems.append("too close to the path")
                    break
            if area.collidepoint(ax, ay):
                problems.append("on the path")
        for (x, y) in self.water:
            sx, sy = to_screen(x, y)
            if not near_water and area.inflate(20, 20).collidepoint(sx, sy):
                problems.append("too close to the water")
                break
        for (centre_x, centre_y, width, height, kind) in PORTALS[self.number - 1]:
            portal = pygame.Rect(0, 0, width + PORTAL_CLEARANCE * 2, height + PORTAL_CLEARANCE * 2)
            portal.center = (centre_x, centre_y)
            if area.colliderect(portal):
                problems.append("too close to a portal")
        if len(problems) > 0:
            print("WARNING: map", self.number, "- the thing at", area.midbottom, "is", problems[0])

    def put(self, picture, screen_x, screen_y, with_shadow=True, in_front=False, near_water=False):
        """Draws a little picture (art pixels) with the middle of its bottom edge at a screen position, and marks
        it as small (towers can be built on it) or big (they can't) - see TOWER_SIZE."""
        picture = self.outlined(picture)
        lx, ly = to_low((screen_x, screen_y))
        lx = int(lx)
        ly = int(ly)
        width = picture.get_width()
        height = picture.get_height()
        left = lx - width // 2
        top = ly - height + 1
        if with_shadow:
            shadow = pygame.Surface((min(width + 2, 24), max(2, min(width + 2, 24) // 3)), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, self.style["shadow"], shadow.get_rect())
            self.low.blit(shadow, (lx - shadow.get_width() // 2 + 1, ly - shadow.get_height() // 2))
        self.low.blit(picture, (left, top))
        if in_front:
            self.front.blit(picture, (left, top))
        shape = pygame.mask.from_surface(picture)
        width_on_screen = width / SCALE_X
        height_on_screen = height / SCALE_Y
        if width_on_screen < TOWER_SIZE and height_on_screen < TOWER_SIZE:
            size = "small"
            pygame.draw.rect(self.small, (255, 255, 255, 255), (left - SMALL_EDGE, top - SMALL_EDGE,
                                                                width + SMALL_EDGE * 2, height + SMALL_EDGE * 2))
        else:
            size = "BIG"
            shape_picture = shape.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
            for dx in range(-BIG_EDGE, BIG_EDGE + 1):
                for dy in range(-BIG_EDGE, BIG_EDGE + 1):
                    self.blocked.blit(shape_picture, (left + dx, top + dy))
        self.counts[size] = self.counts[size] + 1
        area = pygame.Rect(int(left / SCALE_X), int(top / SCALE_Y), int(width_on_screen), int(height_on_screen))
        self.check_place(area, size, near_water)
        return size

    # ----- 6. Light, and saving -----
    def finish(self, extra_masks):
        """Makes the picture big, adds the light (darker round the edges, and fog on Night Meadow), and saves the
        map, the water pictures, the small / blocked pictures and the front picture."""
        picture = pygame.transform.scale(self.low, (MAP_W, MAP_H))
        if self.style["fog"] is not None:
            random.seed(7 + self.number)
            fog = pygame.Surface((MAP_W // 16, MAP_H // 16), pygame.SRCALPHA)
            for count in range(9):
                fx = random.randint(0, MAP_W // 16)
                fy = random.randint(0, MAP_H // 16)
                rx = random.randint(5, 11)
                ry = random.randint(2, 4)
                for y in range(fy - ry, fy + ry + 1):
                    for x in range(fx - rx, fx + rx + 1):
                        if 0 <= x < MAP_W // 16 and 0 <= y < MAP_H // 16:
                            d = math.hypot((x - fx) / rx, (y - fy) / ry)
                            if d < 1:
                                alpha = min(24, fog.get_at((x, y)).a + int(22 * (1 - d)))
                                fog.set_at((x, y), self.style["fog"] + (alpha,))
            picture.blit(pygame.transform.scale(fog, (MAP_W, MAP_H)), (0, 0))
        edge = pygame.Surface((48, 32), pygame.SRCALPHA)
        for y in range(32):
            for x in range(48):
                d = min(1.0, math.hypot((x - 23.5) / 24, (y - 15.5) / 16) / 1.25)
                edge.set_at((x, y), self.style["edge_colour"] + (int(self.style["edge_strength"] * d ** 2.4),))
        picture.blit(pygame.transform.smoothscale(edge, (MAP_W, MAP_H)), (0, 0))
        name = "Map " + str(self.number)
        pygame.image.save(picture, os.path.join(MAPS_FOLDER, name + ".png"))
        # the water pictures: white where the acid shows (not under a bridge)
        for (file_name, kinds) in extra_masks:
            mask_low = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
            for (x, y) in self.water:
                if self.water[(x, y)] in kinds and (x, y) not in self.bridge_pixels:
                    colour = self.low.get_at((x, y))
                    is_acid = False
                    for shade in ACID + [ACID_LIGHT, ACID_FOAM]:
                        if colour[0] == shade[0] and colour[1] == shade[1] and colour[2] == shade[2]:
                            is_acid = True
                    if is_acid:
                        mask_low.set_at((x, y), (253, 253, 253, 253))
            pygame.image.save(pygame.transform.scale(mask_low, (MAP_W, MAP_H)), os.path.join(EFFECTS_FOLDER, file_name + ".png"))
            print("   saved", file_name)
            self.check_bubbles(mask_low, file_name)
        for (x, y) in self.bridge_pixels:
            self.blocked.set_at((x, y), (255, 255, 255, 255))  # no towers hanging over the sides of the bridges
        pygame.image.save(pygame.transform.scale(self.small, (MAP_W, MAP_H)), os.path.join(EFFECTS_FOLDER, name + " small.png"))
        pygame.image.save(pygame.transform.scale(self.blocked, (MAP_W, MAP_H)), os.path.join(EFFECTS_FOLDER, name + " blocked.png"))
        if self.front.get_bounding_rect().width > 0:
            pygame.image.save(pygame.transform.scale(self.front, (MAP_W, MAP_H)), os.path.join(FRONTS_FOLDER, name + " front.png"))
            print("   saved", name, "front")
        print("saved", name, "-", self.counts["small"], "small things and", self.counts["BIG"], "big things")
        self.print_ground_colours(picture)

    def check_bubbles(self, mask_low, file_name):
        """Checks the bubble spots in POND_SPOTS: the middle of every bubble must be on the acid, and its edge (a
        20 x 14 oval) must be on the acid at least as much as it was on the water picture from before this change."""
        if "waterfall" in file_name:
            return
        new_mask = pygame.mask.from_surface(pygame.transform.scale(mask_low, (SCREEN_W, SCREEN_H)))
        old_picture = pygame.image.load(os.path.join(ORIGINALS_FOLDER, "Effects", file_name + " (before the change 195).png"))
        old_mask = pygame.mask.from_surface(pygame.transform.scale(old_picture.convert_alpha(), (SCREEN_W, SCREEN_H)))
        bad = []
        for (sx, sy) in POND_SPOTS.get(self.number - 1, []):
            new_misses = 0
            old_misses = 0
            for angle in range(0, 360, 30):
                px = int(sx + 20 * math.cos(math.radians(angle)))
                py = int(sy + 14 * math.sin(math.radians(angle)))
                if px < 0 or py < 0 or px >= SCREEN_W or py >= SCREEN_H or new_mask.get_at((px, py)) == 0:
                    new_misses = new_misses + 1
                if px < 0 or py < 0 or px >= SCREEN_W or py >= SCREEN_H or old_mask.get_at((px, py)) == 0:
                    old_misses = old_misses + 1
            if new_mask.get_at((sx, sy)) == 0 or new_misses > old_misses:
                bad.append(((sx, sy), new_misses, old_misses))
        if len(bad) > 0:
            print("WARNING: these POND_SPOTS bubbles are less on the acid than before ((spot), new, old):", bad)
        else:
            print("   all", len(POND_SPOTS.get(self.number - 1, [])), "bubble spots are on the acid (at least as well as before)")

    def print_ground_colours(self, picture):
        """The most common colours of the blurred ground (for GROUND_COLOURS in settings.py)."""
        shown = pygame.transform.smoothscale(picture, (SCREEN_W, SCREEN_H))
        blurred = pygame.transform.smoothscale(pygame.transform.smoothscale(shown, (SCREEN_W // 8, SCREEN_H // 8)),
                                               (SCREEN_W, SCREEN_H))
        counts = {}
        for x in range(0, SCREEN_W - 180, 4):
            for y in range(50, SCREEN_H, 4):
                lx, ly = to_low((x, y))
                key_low = (int(lx), int(ly))
                if self.soil_mask.get_at(key_low) == 1 or key_low in self.water or key_low in self.bank:
                    continue
                if self.blocked.get_at(key_low).a > 0:
                    continue
                colour = blurred.get_at((x, y))
                key = (colour[0] // 12 * 12, colour[1] // 12 * 12, colour[2] // 12 * 12)
                counts[key] = counts.get(key, 0) + 1
        total = 0
        for key in counts:
            total = total + counts[key]
        most_common = []
        for count in range(8):
            best = None
            for key in counts:
                if key not in most_common and (best is None or counts[key] > counts[best]):
                    best = key
            if best is not None:
                most_common.append(best)
        print("   most common ground colours (blurred) - for GROUND_COLOURS[" + str(self.number - 1) + "]:")
        for key in most_common:
            print("      ", key, round(counts[key] * 100 / total, 1), "%")


# ---------------------------------------------------------------------------------------------------------------
# The three maps
# ---------------------------------------------------------------------------------------------------------------
def night_meadow():
    """Map 1: grass at night, the toxic pond, leafy trees round the edges, an old graveyard corner at the top."""
    m = StyledMap(1)
    t = m.things
    m.draw_ground(11)
    m.add_water_picture("Map 1 pond", "pond")
    m.make_bank(3)
    m.draw_water()
    m.lay_path()
    m.draw_portals()
    # lily pads on the pond (where the old ones were)
    for (x, y) in [(712, 250)]:
        m.put(bush(8, 4, x, {"P": (70, 140, 60), "p": (46, 110, 44), "v": (30, 80, 34), "F": (220, 200, 240)}),
              x, y, with_shadow=False)
    # big things: trees round the edges, broken fences along the top, a fallen log
    m.put(leafy_tree(24, 32, 3, t), 1048, 150)
    m.put(leafy_tree(24, 30, 4, t), 1048, 640)
    m.put(leafy_tree(24, 28, 5, t), 330, 716)
    m.put(broken_fence(t), 330, 92, with_shadow=False)
    m.put(broken_fence(t), 700, 90, with_shadow=False)
    m.put(fallen_log(t), 560, 714)
    m.put(rock_pile(t, 3), 42, 410)
    # the old graveyard by the fences
    m.put(from_rows(HEADSTONE, t), 250, 96)
    m.put(from_rows(CROSS, t), 410, 98)
    m.put(from_rows(BROKEN_STONE, t), 620, 96)
    m.put(from_rows(HEADSTONE, t), 790, 96)
    # small things on the grass (towers can be built on top of them)
    m.put(from_rows(HEADSTONE, t), 1050, 520)
    m.put(from_rows(CROSS, t), 70, 480)
    m.put(from_rows(SKULL, t), 215, 470, with_shadow=False)
    for (x, y, rows) in [(380, 520, BONE), (560, 382, BONE_2), (520, 250, BONE), (1050, 420, BONE_2),
                         (70, 300, BONE), (680, 650, BONE_2), (420, 660, BONE)]:
        m.put(from_rows(rows, t), x, y, with_shadow=False)
    for (x, y) in [(600, 300), (1040, 230), (300, 400), (760, 650)]:
        m.put(from_rows(MUSHROOMS, t), x, y)
    for (x, y) in [(500, 470), (70, 200)]:
        m.put(from_rows(STUMP, t), x, y)
    for (x, y, seed) in [(480, 225, 1), (265, 650, 2), (800, 690, 3), (1050, 330, 4)]:
        m.put(bush(10, 7, seed, t, True), x, y)
    for (x, y) in [(185, 520), (620, 480), (880, 370), (950, 620)]:
        m.put(from_rows(FLOWERS, t), x, y, with_shadow=False)
    m.put(rock(7, 5, 1, t), 470, 300)
    m.put(rock(6, 4, 2, t), 912, 330)
    m.finish([("Map 1 pond", ["pond"])])


def dusty_dunes():
    """Map 2: sand, the oasis, palm trees, cacti, red rocks, bones and skulls, and a broken-down wagon."""
    m = StyledMap(2)
    t = m.things
    m.draw_ground(21)
    m.add_water_picture("Map 2 pond", "pond")
    m.make_bank(3)
    m.draw_water()
    m.lay_path()
    m.draw_portals()
    leaves = dict(t)
    leaves["P"] = (110, 150, 60)
    leaves["p"] = (80, 120, 46)
    leaves["v"] = (56, 90, 36)
    # big things
    m.put(rock_pile(t, 8), 150, 120)
    m.put(palm_tree(leaves, -1, 2), 1000, 646, in_front=True, near_water=True)       # leaning over the oasis
    m.put(cactus(18, t, 1), 40, 440)
    m.put(cactus(16, t, 2), 1052, 380)
    m.put(cactus(17, t, 3), 300, 700)
    m.put(cactus(15, t, 4), 900, 108)
    m.put(rock_pile(t, 5), 52, 175)
    m.put(rock_pile(t, 6), 1050, 560)
    m.put(broken_wagon(t), 740, 110)
    m.put(dead_tree(0, 21, t), 130, 620)
    # small things
    m.put(from_rows(COW_SKULL, t), 190, 215, with_shadow=False)
    m.put(from_rows(COW_SKULL, t), 860, 530, with_shadow=False)
    m.put(from_rows(SKULL, t), 330, 455, with_shadow=False)
    for (x, y, rows) in [(120, 350, BONE), (520, 600, BONE_2), (700, 300, BONE), (1040, 470, BONE_2),
                         (300, 120, BONE), (520, 210, BONE_2), (680, 560, BONE)]:
        m.put(from_rows(rows, t), x, y, with_shadow=False)
    m.put(dry_bush(t, 1), 560, 240)
    m.put(dry_bush(t, 2), 130, 520)
    m.put(dry_bush(t, 3), 680, 600)
    m.put(dry_bush(t, 4), 480, 650)
    m.put(dry_bush(t, 5), 400, 110)
    m.put(wagon_wheel(t, 11), 370, 625)
    m.put(rock(7, 5, 3, t), 720, 210)
    m.put(rock(6, 5, 4, t), 1060, 140)
    m.put(rock(7, 4, 6, t), 300, 200)
    m.put(rock(7, 5, 7, t), 820, 690)
    m.finish([("Map 2 pond", ["pond"])])


def frozen_falls():
    """Map 3: snow, the icy cliff with the acid waterfall, the acid river with its 3 bridges, snowy pine trees,
    ice crystals and a broken sled."""
    m = StyledMap(3)
    t = m.things
    m.draw_ground(31)
    # the cliff in the top left corner: blocks of dark rock with snow on top, with the waterfall coming down it
    draw_cliff(m)
    m.add_river(FROZEN_WATERFALL, "waterfall")
    m.add_river(FROZEN_RIVER)
    m.make_bank(2)
    m.draw_water()
    m.lay_path()
    m.draw_bridges()
    m.draw_portals()
    # big things
    m.put(pine_tree(15, 26, t), 1050, 250)
    m.put(pine_tree(17, 30, t), 40, 620)
    m.put(crystal_cluster(t, True, 1), 90, 540)
    m.put(broken_sled(t), 520, 100)
    m.put(broken_fence(t, True), 830, 92, with_shadow=False)
    # small things
    m.put(add_snow(from_rows(HEADSTONE, t), t), 400, 120)
    m.put(add_snow(from_rows(CROSS, t), t), 960, 210)
    m.put(add_snow(from_rows(HEADSTONE, t), t), 1068, 440)
    for (x, y, rows) in [(600, 160, BONE), (230, 490, SKULL), (180, 610, BONE_2), (740, 150, BONE_2),
                         (1000, 560, BONE)]:
        m.put(from_rows(rows, t), x, y, with_shadow=False)
    m.put(from_rows(ICE_CRYSTALS, t), 900, 170)
    m.put(from_rows(ICE_CRYSTALS, t), 260, 570)
    m.put(crystal_cluster(t, False, 2), 500, 318)
    m.put(add_snow(from_rows(STUMP, t), t), 720, 120)
    m.put(rock(7, 5, 7, t, True), 380, 180)
    m.put(rock(9, 6, 8, t, True), 120, 590)
    m.finish([("Map 3 river", ["river"]), ("Map 3 waterfall", ["waterfall"])])


def draw_cliff(m):
    """The icy cliff in Frozen Falls' top left corner: rock blocks (each lit on its top left, dark at its bottom
    right) with snow on top of each block. The cliff's edge is a wavy line."""
    t = m.things
    random.seed(55)
    # random points: each pixel of the cliff belongs to the block of the nearest point
    points = []
    for count in range(38):
        points.append((random.uniform(-10, 230), random.uniform(-10, 300)))
    block_of = {}
    for x in range(LOW_W):
        for y in range(LOW_H):
            sx, sy = to_screen(x, y)
            edge = 205 + 12 * math.sin(sy / 23.0)
            if sy > 240:
                edge = edge - (sy - 240) * 3.2
            if sx > edge or sy > 285:
                continue
            best = 0
            best_distance = None
            for k in range(len(points)):
                distance = math.hypot((sx - points[k][0]) * 1.0, (sy - points[k][1]) * 1.6)
                if best_distance is None or distance < best_distance:
                    best = k
                    best_distance = distance
            block_of[(x, y)] = best
    for (x, y) in block_of:
        number = block_of[(x, y)]
        up = block_of.get((x, y - 1), -1)
        up2 = block_of.get((x, y - 2), -1)
        left = block_of.get((x - 1, y), -1)
        right = block_of.get((x + 1, y), -1)
        down = block_of.get((x, y + 1), -1)
        crack_above = up != number and up != -1
        flat_top = block_of.get((x - 1, y - 1), -1) != number and block_of.get((x + 1, y - 1), -1) != number
        if (crack_above and flat_top) or (up == -1 and y > 0):
            colour = t["S"]                                     # snow on the flat top of each block
        elif up2 != number and up2 != -1 and flat_top:
            colour = t["z"]
        elif down != number or right != number or up != number:
            colour = m.style["outline"]                         # the cracks between the blocks
        elif left != number:
            colour = t["R"]
        elif number % 3 == 0:
            colour = t["q"]                                     # some blocks are darker than others
        elif (x * 3 + y * 5 + number) % 11 == 0:
            colour = t["q"]                                     # little marks in the rock
        else:
            colour = t["r"]
        m.low.set_at((x, y), colour)
        m.blocked.set_at((x, y), (255, 255, 255, 255))         # (no towers on the cliff)


pygame.init()
pygame.display.set_mode((1, 1))
which = [1, 2, 3]
if len(sys.argv) > 1:
    which = []
    for argument in sys.argv[1:]:
        which.append(int(argument))
STONES_ON_MAP_1 = 56    # change 223: Night Meadow goes back to the wide stones (56) of the original map, with its round loops
for number in which:
    print("Map", number, "-", STYLES[number]["name"])
    PATH_STONES = 48
    if number == 1:
        PATH_STONES = STONES_ON_MAP_1
    if number == 1:
        night_meadow()
    elif number == 2:
        dusty_dunes()
    elif number == 3:
        frozen_falls()
print("done")
