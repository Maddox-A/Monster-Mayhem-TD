# intro.py
# Monster Mayhem TD - the intro (change 243).
# When the game has loaded, the player is asked "Watch the intro?" with two buttons, WATCH INTRO and SKIP INTRO.
# Watching plays a short pixel-art cutscene (about 29 seconds) that tells the story of the game:
#   1. a quiet human town at dusk, at the edge of a forest, next to some ruined buildings
#   2. night falls and something stirs in the forest (glowing eyes in the trees)
#   3. the zombie horde comes out of the forest, and it keeps growing
#   4. the lights go out and the people run
#   5. the first defence tower rises out of the ground and fires
#   6. the title, MONSTER MAYHEM TD, and "Protect the survivors"
# It uses the game's own pictures (the two backgrounds, the monsters' walking animations, the Sniper tower and the
# logo), which main.py has already loaded. The people, houses, ruins, lamp post and glowing eyes are pixel art
# drawn in code (below).
# It works like the Announcement in feedback.py: main.py calls start() once, and while showing is True it gives
# every event to handle_event(), calls update() once a frame and draw() after everything else. When the intro has
# finished (or been skipped) showing becomes False and done becomes True.
# Everything is made once in __init__ (pictures, writing, glows), so each frame only puts finished pictures on the
# screen and the game keeps running at 60 frames a second.

import math
import random
import pygame
from settings import *
from canvas import *
from effects import *


# ---------- Intro settings ----------
INTRO_LENGTH = 1720             # frames in the cutscene (about 29 seconds at 60 frames a second)
INTRO_SEED = 237                # the "random" dust and goo is the same every time the intro is played
BAR_HEIGHT = 56                 # the black film bars at the top and bottom of the cutscene
FADE_IN_FRAMES = 40             # the cutscene fades in from black
TO_BLACK_FRAMES = 24            # after WATCH INTRO is pressed, the question box fades to black
SKIP_LOCK_FRAMES = 20           # the cutscene can't be skipped for this long (so a double click doesn't skip it)
CHOICE_POP_FRAMES = 14          # the question box slides up into place
LETTER_FRAMES = 2               # each letter of the story writing takes this many frames to appear
CAPTION_FADE_FRAMES = 15        # the story writing fades out over this many frames
INTRO_PIXEL = 7                 # size (game pixels) of one "art pixel" in the people, houses, ruins and lamp
                                # (change 244: it was 4 - the people looked like ants next to the trees)
SUN_PIXEL = 4                   # size of one art pixel in the sun (the sun stays the same size)
SIZE_UP = INTRO_PIXEL / 4       # how much bigger than before the town is (smoke, glows and the "!" use it)
HORDE_SCALE = 1.7               # the monsters are drawn this many times bigger than in the game
TOWER_SCALE = 1.9               # and so is the tower
MIX_STRIPS = 6                 # while night falls, the background is mixed one strip at a time (see mix_background)
TOWER_RELOAD = 22               # frames between the tower's shots
TOWER_RANGE_LEFT = 300          # the tower only shoots monsters to the right of this

# Where things stand (game pixels down the screen)
FRONT_GROUND = 650              # the feet of the monsters at the front
BACK_GROUND = 604               # the feet of the smaller monsters further away
SKY_HEIGHT = 250                # how high the Flyers fly
HOUSE_GROUND = 608           # (change 245: the houses stand a little further back than the people, so people don't cover the windows)
PEOPLE_GROUND = 646
TOWER_X = 450
TOWER_GROUND = 656
MIDDLE_GROUND = 638             # the feet of the monsters just behind the front ones
BACK_ROW_SIZE = 0.6             # the monsters further away are drawn this much smaller...
BACK_ROW_SHADE = (110, 95, 130)     # ...and darker (each colour is multiplied by this / 255)
NIGHT_SHADE = (150, 135, 185)       # the town and its people at night (darker and bluer, lit windows stay bright)
HORDE_SHADE = (205, 190, 220)       # the monsters at the front, a little darker in the moonlight

# When each part of the story starts (frames into the cutscene)
NIGHT_START = 300               # the dusk turns into the blood moon night
NIGHT_END = 520
LOOK_START = 420                # the people stop and look at the forest
HORDE_START = 540               # the first monsters come out of the forest
FLEE_START = 900                # the people run and the lights go out
TOWER_START = 1140              # the tower starts to rise
TOWER_UP = 1200                 # the tower is up and starts firing
TITLE_START = 1440              # the screen darkens for the title...
TITLE_DARK = 1480               # ...until here
LOGO_DROP = 1466               # the logo starts to fall...
LOGO_LAND = 1490                # ...and lands here
SLOGAN_START = 1515             # "PROTECT THE SURVIVORS" fades in
TIP_START = 1550                # the line under it fades in
WORDS_FADE_OUT = 1690           # both fade out again from here, leaving just the logo

# The story writing in the bottom film bar: [first frame, last frame, words]
CAPTIONS = [
    [40, 290, "Deep in the forest, the last humans had built a small town."],
    [330, 530, "But as night fell, something stirred in the trees..."],
    [620, 885, "The dead had risen. A horde was marching on the town!"],
    [905, 1130, "The lights went out. The people ran for their lives."],
    [1150, 1430, "Then someone built a tower... and fought back."],
]

# Sound effects (from the game's SoundBank) at set frames: [frame, sound name]
SOUND_CUES = [
    [330, "heartbeat"], [400, "heartbeat"], [470, "heartbeat"],
    [560, "roar"], [905, "hurt"], [960, "roar"],
    [1140, "place"], [1200, "slam"], [1490, "boom"], [1530, "wave"],
]

# The horde: [monster type, row ("front", "middle", "back" or "sky"), frame it starts walking,
#             speed (game pixels a frame)]
# (Slower than in the game, so the horde builds up slowly and the tower can hold it back.)
HORDE = [
    ["Grunt", "front", 560, 0.9], ["Grunt", "middle", 600, 0.85], ["Runner", "front", 650, 1.3],
    ["Splitter", "middle", 680, 0.7], ["Grunt", "front", 720, 0.9], ["Runner", "middle", 770, 1.3],
    ["Tank", "middle", 800, 0.55], ["Grunt", "front", 840, 0.9], ["Grunt", "middle", 880, 0.85],
    ["Boss", "middle", 940, 0.5], ["Runner", "front", 1000, 1.3], ["Grunt", "front", 1050, 0.9],
    ["Grunt", "middle", 1120, 0.85], ["Splitter", "front", 1180, 0.7], ["Runner", "middle", 1250, 1.3],
    ["Grunt", "front", 1300, 0.9], ["Grunt", "middle", 1360, 0.85],
    ["Runner", "front", 590, 1.1], ["Grunt", "middle", 620, 0.8],
    ["Grunt", "back", 545, 0.7], ["Grunt", "back", 585, 0.65], ["Runner", "back", 600, 0.9],
    ["Grunt", "back", 570, 0.6], ["Runner", "back", 620, 0.8], ["Grunt", "back", 670, 0.55],
    ["Splitter", "back", 730, 0.45], ["Grunt", "back", 790, 0.6], ["Tank", "back", 850, 0.4],
    ["Grunt", "back", 910, 0.55], ["Runner", "back", 970, 0.8], ["Grunt", "back", 1030, 0.6],
    ["Grunt", "back", 1100, 0.55], ["Splitter", "back", 1170, 0.45], ["Grunt", "back", 1240, 0.6],
    ["Runner", "back", 1310, 0.8], ["Grunt", "back", 1380, 0.55],
    ["Flyer", "sky", 700, 1.2], ["Flyer", "sky", 820, 1.1], ["Flyer", "sky", 1000, 1.25],
]

# Glowing eyes in the forest: [x, y, frame they open]
EYES = [
    [70, 470, 360], [205, 520, 385], [140, 420, 410], [290, 560, 430], [40, 560, 450], [250, 455, 465],
    [110, 530, 480], [320, 500, 495], [180, 585, 505], [60, 405, 515], [270, 395, 525], [15, 500, 535],
]

# ---------- Pixel art drawn in code ----------
# Each letter is one art pixel; "." is see-through. The people face right.
PERSON_STAND = [
    "...HHHH...",
    "..HHHHHH..",
    "..HHSSSE..",
    "..HSSSSS..",
    "...SSSS...",
    "....SS....",
    "...CCCC...",
    "..CCCCCC..",
    "..DCCCCD..",
    "..DCCCCD..",
    "..SCCCCS..",
    "...PPPPP..",
    "...PPPPP..",
    "...PP.PP..",
    "...PP.PP..",
    "..BBB.BBB.",
]
PERSON_RUN_A = [
    "....HHHH..",
    "...HHHHHH.",
    "...HHSSSE.",
    "...HSSSSS.",
    "....SSSS..",
    ".....SS...",
    "....CCCC..",
    "...CCCCCD.",
    "..DCCCCCDS",
    ".SDCCCC...",
    "....CCCC..",
    "....PPPP..",
    "...PP..PP.",
    "..PP....PP",
    ".PP.....BB",
    "BB........",
]
PERSON_RUN_B = [
    "..........",
    "....HHHH..",
    "...HHHHHH.",
    "...HHSSSE.",
    "...HSSSSS.",
    "....SSSS..",
    ".....SS...",
    "....CCCC..",
    "...CCCCCC.",
    "...DCCCCD.",
    "...SCCCCS.",
    "....PPPP..",
    "....PPPP..",
    "....PP.PP.",
    "...PP..BB.",
    "...BB.....",
]
# Each person has their own hair, skin and clothes colours
PERSON_LOOKS = [
    {"H": (70, 45, 30), "S": (232, 186, 146), "E": (30, 20, 20), "C": (196, 62, 58), "D": (146, 42, 46),
     "P": (52, 60, 108), "B": (40, 30, 30)},
    {"H": (30, 24, 22), "S": (160, 110, 76), "E": (25, 15, 15), "C": (62, 118, 196), "D": (40, 80, 146),
     "P": (70, 62, 52), "B": (36, 28, 26)},
    {"H": (214, 170, 80), "S": (240, 200, 165), "E": (30, 20, 20), "C": (78, 160, 84), "D": (50, 112, 58),
     "P": (48, 48, 62), "B": (44, 34, 30)},
    {"H": (120, 60, 34), "S": (204, 150, 112), "E": (30, 20, 20), "C": (226, 184, 60), "D": (170, 130, 40),
     "P": (60, 70, 96), "B": (40, 30, 30)},
    {"H": (150, 150, 160), "S": (226, 180, 140), "E": (30, 20, 20), "C": (140, 80, 170), "D": (100, 54, 126),
     "P": (66, 54, 46), "B": (36, 28, 26)},
]
# The people: [look number, x, stroll from x, stroll to x, frames after FLEE_START that they run, run speed]
PEOPLE = [
    [0, 690, 680, 720, 0, 2.6], [1, 810, 810, 810, 14, 2.9], [2, 915, 895, 925, 6, 2.4],
    [3, 1010, 1010, 1010, 22, 3.1], [4, 1215, 1195, 1235, 30, 2.2],
]

HOUSE_COLOURS = [
    {"R": (128, 52, 48), "r": (66, 28, 30), "L": (160, 72, 60), "W": (150, 112, 80), "w": (104, 74, 54),
     "F": (70, 50, 40), "G": (255, 214, 110), "N": (40, 44, 66), "D": (90, 56, 40), "O": (220, 190, 90),
     "K": (104, 100, 110)},
    {"R": (62, 82, 120), "r": (32, 40, 64), "L": (84, 106, 146), "W": (168, 148, 120), "w": (118, 100, 82),
     "F": (70, 56, 46), "G": (255, 222, 120), "N": (40, 44, 66), "D": (100, 66, 44), "O": (220, 190, 90),
     "K": (98, 96, 104)},
    {"R": (86, 104, 58), "r": (44, 56, 30), "L": (110, 130, 74), "W": (140, 104, 78), "w": (96, 70, 52),
     "F": (66, 48, 38), "G": (255, 206, 100), "N": (40, 44, 66), "D": (84, 52, 38), "O": (220, 190, 90),
     "K": (100, 98, 108)},
]
# The houses: [colours number, wall width (art pixels), wall height (art pixels), x of the middle,
#              window columns, door column, frames after FLEE_START that the lights go out]
HOUSES = [
    [0, 22, 14, 610, [3, 15], 10, 30],
    [1, 28, 17, 860, [3, 11, 21], 17, 75],
    [2, 20, 13, 1100, [12], 4, 120],
]

LAMP_ROWS = [
    ".TTT.",
    "TTTTT",
    ".YYY.",
    ".YYY.",
    ".YYY.",
    "TTTTT",
    "..P..", "..P..", "..P..", "..P..", "..P..", "..P..", "..P..", "..P..", "..P..", "..P..", "..P..",
    ".PPP.",
    "PPPPP",
]
LAMP_COLOURS = {"T": (40, 36, 46), "P": (54, 50, 60), "Y": (255, 230, 140), "N": (60, 62, 80)}

# How tall each column of the ruined building is (art pixels), left to right - the jagged top is where it broke,
# and the low part in the middle is where it fell down
RUIN_HEIGHTS = [6, 8, 26, 27, 27, 28, 28, 27, 26, 27, 25, 22, 18, 12, 7, 5, 4, 4, 5, 6, 4, 5, 8, 14, 20, 23, 25,
                26, 30, 31, 30, 24, 16, 10, 6, 4]
# The holes in its walls (windows and a doorway): [left column, right column, lowest row, highest row]
# (rows are counted up from the ground)
RUIN_HOLES = [[6, 8, 13, 19], [3, 5, 0, 7], [26, 28, 14, 21]]
RUIN_COLOURS = {"A": (84, 80, 98), "a": (50, 46, 62), "M": (58, 84, 54), "m": (40, 60, 40)}
RUIN_X = 300                    # the middle of the ruins
RUIN_GROUND = 612

EYE_ROWS = ["R...R"]
EYE_COLOURS = {"R": (255, 50, 40)}

# The question box before the intro
CHOICE_PANEL = (30, 22, 52, 255)
WATCH_COLOUR = (50, 150, 70)
SKIP_COLOUR = (150, 60, 72)
HINT_COLOUR = (185, 175, 215)


# ---------- Helper functions ----------

def make_pixel_picture(rows, colours, pixel):
    """Turns a picture made of letters into a Surface, each letter a pixel x pixel square (like make_art in
    effects.py, but with its own colours). Its sharp copy (for a bigger screen, see canvas.py) is drawn from the
    same letters at the bigger size, so every art pixel is a crisp, even square instead of a stretched one.
    Letters that aren't in colours (like ".") are left see-through.
    Validation: an empty list of rows gives a tiny see-through picture instead of crashing."""
    columns = 0
    for row in rows:
        if len(row) > columns:
            columns = len(row)
    if columns == 0 or pixel < 1:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    picture = pygame.Surface((columns * pixel, len(rows) * pixel), pygame.SRCALPHA)
    scale = get_render_scale()
    sharp = None
    if scale != 1:
        sharp = pygame.Surface(get_sharp_size(picture.get_size()), pygame.SRCALPHA)
    for y in range(len(rows)):
        for x in range(len(rows[y])):
            letter = rows[y][x]
            if letter in colours:
                colour = colours[letter]
                picture.fill(colour, (x * pixel, y * pixel, pixel, pixel))
                if sharp is not None:
                    # each edge is worked out on its own, so the squares touch with no gaps
                    left = round(x * pixel * scale)
                    top = round(y * pixel * scale)
                    right = round((x + 1) * pixel * scale)
                    bottom = round((y + 1) * pixel * scale)
                    sharp.fill(colour, (left, top, right - left, bottom - top))
    if sharp is not None:
        set_sharp(picture, sharp)
    return picture


def shade_colours(colours, shade, keep):
    """A copy of a colour dictionary with every colour made darker (multiplied by shade / 255), except the letters
    in keep (e.g. "G" so lit windows stay bright at night)."""
    shaded = {}
    for letter in colours:
        colour = colours[letter]
        if letter in keep:
            shaded[letter] = colour
        else:
            red = colour[0] * shade[0] // 255
            green = colour[1] * shade[1] // 255
            blue = colour[2] * shade[2] // 255
            shaded[letter] = (red, green, blue)
    return shaded


def make_fog(width, height, colour, strongest):
    """A soft band of mist: see-through at its top and bottom edges and thickest in the middle (strongest = its
    alpha there). It is made from one column of pixels stretched across, so it has no hard edges."""
    column = pygame.Surface((1, height), pygame.SRCALPHA)
    for y in range(height):
        amount = math.sin(math.pi * (y + 0.5) / height)
        column.set_at((0, y), (colour[0], colour[1], colour[2], int(strongest * amount)))
    fog = pygame.transform.scale(column, (width, height))
    if get_render_scale() != 1:
        set_sharp(fog, pygame.transform.smoothscale(column, get_sharp_size((width, height))))
    return fog


def swap_letter(rows, old, new):
    """A copy of a letter picture with one letter changed to another (e.g. lit windows -> dark windows)."""
    changed = []
    for row in rows:
        changed.append(row.replace(old, new))
    return changed


def make_glow(radius, colour):
    """A soft round glow (the light from a window, a lamp, eyes, or a gun firing). It is black round the outside and
    bright in the middle, and it is drawn with BLEND_RGB_ADD (its colours are added to what is under it), so the
    black adds nothing and the middle lights things up."""
    if radius < 1:
        radius = 1                      # validation
    size = radius * 2
    glow = pygame.Surface((size, size))
    glow.fill(BLACK)
    steps = 12
    for step in range(steps):
        amount = (step + 1) / steps
        amount = amount * amount        # fades off quickly towards the edge
        ring_radius = round(radius * (1 - step / steps))
        if ring_radius < 1:
            ring_radius = 1
        ring_colour = (int(colour[0] * amount), int(colour[1] * amount), int(colour[2] * amount))
        pygame.draw.circle(glow, ring_colour, (radius, radius), ring_radius)
    if get_render_scale() != 1:
        # (it is soft anyway, so its sharp copy can just be made bigger smoothly)
        set_sharp(glow, pygame.transform.smoothscale(glow, get_sharp_size((size, size))))
    return glow


def make_tint(size, colours):
    """A picture that goes smoothly from one colour to the next, top to bottom. colours: a list of at least 2
    (R, G, B) colours, spread evenly down the picture. Used to colour the day background like a sunset."""
    width = size[0]
    height = size[1]
    column = pygame.Surface((1, height))
    gaps = len(colours) - 1
    for y in range(height):
        position = y / height * gaps            # e.g. 1.5 = half way from the 2nd colour to the 3rd
        number = int(position)
        if number >= gaps:
            number = gaps - 1
        amount = position - number
        first = colours[number]
        second = colours[number + 1]
        red = int(first[0] + (second[0] - first[0]) * amount)
        green = int(first[1] + (second[1] - first[1]) * amount)
        blue = int(first[2] + (second[2] - first[2]) * amount)
        column.set_at((0, y), (red, green, blue))
    return pygame.transform.scale(column, (width, height))


def make_circle_rows(radius, colour_letter, core_letter):
    """A round pixel-art disc as letters (the setting sun): core_letter in the middle, colour_letter round it."""
    rows = []
    for y in range(radius * 2):
        row = ""
        for x in range(radius * 2):
            dx = x - radius + 0.5
            dy = y - radius + 0.5
            distance = math.sqrt(dx * dx + dy * dy)
            if distance < radius * 0.6:
                row = row + core_letter
            elif distance < radius:
                row = row + colour_letter
            else:
                row = row + "."
        rows.append(row)
    return rows


def make_house(width, wall_rows, window_columns, door_column):
    """Builds the letters for one house (see HOUSE_COLOURS): a pointed roof that hangs over the walls, a chimney,
    plank walls on a stone base, 4 x 4 windows and a door. width: the wall's width in art pixels.
    Returns a dictionary: "rows" (the letters, windows lit), "lights" (the middle of each window, in game pixels
    from the picture's top left) and "chimney" (the top of the chimney, the same way)."""
    total_width = width + 2                     # the roof hangs over the walls by 1 art pixel on each side
    roof_rows = total_width // 2
    chimney_rows = 3                            # the chimney sticks up this far above the roof
    height = chimney_rows + roof_rows + wall_rows
    grid = []
    for row in range(height):
        line = []
        for column in range(total_width):
            line.append(".")
        grid.append(line)
    # The chimney, near the right of the roof (drawn first, so the roof covers its bottom). It sticks up 3 art
    # pixels above the slope of the roof, with a dark top.
    chimney_column = total_width - 6
    middle = total_width // 2
    chimney_top = chimney_column + 1 - middle
    chimney_bottom = chimney_rows + chimney_column + 1 - middle
    for row in range(chimney_top, chimney_bottom + 1):
        letter = "K"
        if row == chimney_top:
            letter = "r"
        grid[row][chimney_column] = letter
        grid[row][chimney_column + 1] = letter
    # The roof: a triangle, 2 wide at the top and the full width at the bottom, with lighter tiles here and there
    for row in range(roof_rows):
        y = chimney_rows + row
        left = middle - 1 - row
        right = middle + row
        for column in range(left, right + 1):
            if column == left or column == right or row == roof_rows - 1:
                grid[y][column] = "r"
            elif (column + row * 3) % 5 == 0:
                grid[y][column] = "L"
            else:
                grid[y][column] = "R"
    # The walls: planks with a darker line every 3 rows, and a stone row along the bottom
    wall_top = chimney_rows + roof_rows
    for row in range(wall_rows):
        y = wall_top + row
        for column in range(1, width + 1):
            if row == wall_rows - 1:
                grid[y][column] = "K"
            elif column == 1 or column == width or row % 3 == 0:
                grid[y][column] = "w"
            else:
                grid[y][column] = "W"
    # The windows: a frame round 2 x 2 lit glass
    lights = []
    for window in window_columns:
        left = window + 1
        top = wall_top + 2
        for row in range(4):
            for column in range(4):
                if left + column <= width:
                    if row == 0 or row == 3 or column == 0 or column == 3:
                        grid[top + row][left + column] = "F"
                    else:
                        grid[top + row][left + column] = "G"
        lights.append(((left + 2) * INTRO_PIXEL, (top + 2) * INTRO_PIXEL))
    # The door: 3 wide and 6 tall, standing on the stone row, with a door knob
    door_left = door_column + 1
    door_top = wall_top + wall_rows - 7
    for row in range(6):
        for column in range(3):
            if door_left + column <= width:
                grid[door_top + row][door_left + column] = "D"
    if door_left + 2 <= width:
        grid[door_top + 3][door_left + 2] = "O"
    # Turn each row of the grid back into a string
    rows = []
    for line in grid:
        text = ""
        for letter in line:
            text = text + letter
        rows.append(text)
    chimney = ((chimney_column + 1) * INTRO_PIXEL, chimney_top * INTRO_PIXEL)
    return {"rows": rows, "lights": lights, "chimney": chimney}


def is_in_ruin_hole(column, row_from_ground):
    """True if this art pixel of the ruins is inside one of RUIN_HOLES (a window or the doorway)."""
    for hole in RUIN_HOLES:
        if column >= hole[0] and column <= hole[1]:
            if row_from_ground >= hole[2] and row_from_ground <= hole[3]:
                return True
    return False


def make_ruin_rows():
    """Builds the letters for the ruined building: broken stone walls (RUIN_HEIGHTS says how tall each column is),
    with lines between the stones, moss on the broken top, and holes where the windows and doorway were."""
    tallest = 0
    for height in RUIN_HEIGHTS:
        if height > tallest:
            tallest = height
    rows = []
    for row in range(tallest):
        text = ""
        for column in range(len(RUIN_HEIGHTS)):
            top = tallest - RUIN_HEIGHTS[column]       # the first row this column has stone in
            in_hole = is_in_ruin_hole(column, tallest - 1 - row)
            if row < top or in_hole:
                text = text + "."
            elif row == top:
                if column % 3 == 1:
                    text = text + "m"
                else:
                    text = text + "M"
            elif row % 4 == 3:
                text = text + "a"                       # the line between two rows of stones
            elif (column + (row // 4) * 3) % 6 == 0:
                text = text + "a"                       # the line between two stones (moves along each row)
            else:
                text = text + "A"
        rows.append(text)
    return rows


def make_shaded_frames(frames, size, shade):
    """Smaller, darker copies of a monster's walking frames (and their sharp copies), for the monsters further away.
    size: how much smaller (0.6 = 60%). shade: each colour is multiplied by this (R, G, B) / 255."""
    shaded = []
    for frame in frames:
        width = round(frame.get_width() * size)
        height = round(frame.get_height() * size)
        smaller = resize_picture(frame, (width, height), True)
        smaller.fill(shade, special_flags=pygame.BLEND_RGB_MULT)
        if get_render_scale() != 1:
            # (on a 1280 x 720 screen the sharp copy IS the picture, so it mustn't be darkened twice)
            get_sharp(smaller).fill(shade, special_flags=pygame.BLEND_RGB_MULT)
        shaded.append(smaller)
    return shaded


def get_feet_gap(frames):
    """How many empty (see-through) pixels there are under the monster's feet in its walking frames, so it can be
    drawn standing exactly on the ground."""
    lowest = 0
    for frame in frames:
        box = frame.get_bounding_rect()
        if box.height > 0 and box.bottom > lowest:
            lowest = box.bottom
    if lowest == 0:
        return 0
    return frames[0].get_height() - lowest


def ease_out(amount):
    """Goes from 0 to 1 quickly at first, then slows down at the end (for things sliding into place).
    Validation: anything below 0 counts as 0 and anything above 1 counts as 1."""
    if amount < 0:
        amount = 0
    if amount > 1:
        amount = 1
    return 1 - (1 - amount) * (1 - amount) * (1 - amount)


def between(frame, start, end):
    """How far frame is between start and end, from 0 (at start or before) to 1 (at end or after)."""
    if end <= start:
        return 1
    amount = (frame - start) / (end - start)
    if amount < 0:
        return 0
    if amount > 1:
        return 1
    return amount


def draw_dusk_to_night(canvas, dusk_picture, night_picture, rect, night):
    """Draws something that has a dusk picture and a darker night picture. night: 0 = dusk, 1 = night; in between,
    the night picture is drawn more and more solid over the dusk one, so it darkens smoothly as night falls."""
    if night < 1:
        canvas.blit(dusk_picture, rect)
    if night > 0:
        if night < 1:
            night_picture.set_alpha(int(255 * night))
        else:
            night_picture.set_alpha(255)
        canvas.blit(night_picture, rect)


def blit_left(canvas, picture, position):
    """Draws a picture with its top left corner at position. On the Canvas, writing is lined up on its left edge
    (see Canvas.blit), so it doesn't wobble as more letters appear."""
    if isinstance(canvas, Canvas):
        canvas.blit(picture, position, line_up="left")
    else:
        canvas.blit(picture, position)


# ---------- The things in the cutscene ----------

class IntroZombie:
    """One monster in the horde. From its start frame it walks (or flies) to the right, from just off the left of
    the screen, using the game's own walking animation. Its legs move at the right speed for how fast it goes (like
    "stride" in the game), so its feet don't slide."""

    def __init__(self, frames, start_frame, speed, ground_y, stride, flying):
        """frames: its walking frames (facing right). start_frame: the cutscene frame it starts walking.
        speed: game pixels a frame. ground_y: where its feet are. stride: game pixels moved in one whole walk
        cycle. flying: True for a Flyer (it bobs up and down in the sky)."""
        self.frames = frames
        self.start_frame = start_frame
        self.speed = speed
        self.ground_y = ground_y
        if stride <= 0:
            stride = 40                 # validation: a stride of 0 would mean dividing by 0 below
        self.stride = stride
        self.flying = flying
        self.feet_gap = get_feet_gap(frames)
        self.x = 0 - frames[0].get_width() / 2 - 10     # just off the left edge of the screen
        self.step = 0.0                 # which walking frame it is on (goes up a little every frame)
        self.alive = True

    def has_started(self, frame):
        """True once it has started walking (before that it is waiting off the screen)."""
        return frame >= self.start_frame

    def update(self, frame):
        """Moves it along, and its walking animation on, by one frame."""
        if not self.has_started(frame):
            return
        self.x = self.x + self.speed
        self.step = self.step + self.speed * len(self.frames) / self.stride
        while self.step >= len(self.frames):
            self.step = self.step - len(self.frames)

    def get_picture(self):
        """The walking frame to show now."""
        number = int(self.step)
        if number >= len(self.frames):
            number = 0
        return self.frames[number]

    def get_feet_y(self, frame):
        """Where its feet are (a Flyer bobs up and down as it flaps)."""
        if self.flying:
            return self.ground_y + 10 * math.sin((frame + self.start_frame) * 0.06)
        return self.ground_y

    def get_body_centre(self, frame):
        """The middle of its body (where the tower aims)."""
        picture = self.get_picture()
        return (self.x, self.get_feet_y(frame) - picture.get_height() / 2 + self.feet_gap)

    def draw(self, canvas, frame):
        """Draws it standing (or flying) at its place."""
        if not self.has_started(frame) or not self.alive:
            return
        picture = self.get_picture()
        bottom = round(self.get_feet_y(frame) + self.feet_gap)
        canvas.blit(picture, picture.get_rect(midbottom=(round(self.x), bottom)))


class IntroPerson:
    """One of the townspeople (pixel art drawn in code). At dusk they stroll about the town, when something stirs
    they stop and look at the forest, and when the horde comes they run away to the right."""

    def __init__(self, dusk_pictures, night_pictures, x, stroll_from, stroll_to, flee_frame, flee_speed):
        """dusk_pictures / night_pictures: dictionaries with "stand_right", "stand_left", "walk_right" and
        "walk_left" (2 frames each) - the night ones are darker. x: where they start. stroll_from / stroll_to: how
        far left and right they stroll (the same = they stand still). flee_frame: the frame they start running.
        flee_speed: game pixels a frame."""
        self.dusk_pictures = dusk_pictures
        self.night_pictures = night_pictures
        self.x = x
        self.stroll_from = stroll_from
        self.stroll_to = stroll_to
        self.flee_frame = flee_frame
        self.flee_speed = flee_speed
        self.facing = "right"
        self.moving = False

    def update(self, frame):
        """Strolls, stops to look, or runs - depending on which part of the story it is."""
        self.moving = False
        if frame >= self.flee_frame:
            self.facing = "right"
            self.moving = True
            self.x = self.x + self.flee_speed
        elif frame >= LOOK_START:
            self.facing = "left"        # looking towards the forest
        elif self.stroll_to > self.stroll_from:
            self.moving = True
            if self.facing == "right":
                self.x = self.x + 0.35
                if self.x >= self.stroll_to:
                    self.facing = "left"
            else:
                self.x = self.x - 0.35
                if self.x <= self.stroll_from:
                    self.facing = "right"

    def draw(self, canvas, frame, night):
        """Draws them (2 running frames swap over quickly when running, slowly when strolling).
        night: 0 = dusk, 1 = night (see draw_dusk_to_night)."""
        if self.x > WIDTH + 40:
            return                      # they have run off the screen
        if self.moving:
            if frame >= self.flee_frame:
                number = (frame // 6) % 2
            else:
                number = (frame // 14) % 2
            dusk_picture = self.dusk_pictures["walk_" + self.facing][number]
            night_picture = self.night_pictures["walk_" + self.facing][number]
        else:
            dusk_picture = self.dusk_pictures["stand_" + self.facing]
            night_picture = self.night_pictures["stand_" + self.facing]
        rect = dusk_picture.get_rect(midbottom=(round(self.x), PEOPLE_GROUND))
        draw_dusk_to_night(canvas, dusk_picture, night_picture, rect, night)


class IntroBuilding:
    """A house or the lamp post in the town. It has 3 pictures: at dusk, at night with its lights on, and at night
    with them off. Its lights glow, flicker just before they go out, and then stay off."""

    def __init__(self, dusk_picture, lit_picture, dark_picture, x, ground_y, lights, lights_out_frame, chimney):
        """x: the middle of its bottom edge. lights: the middle of each light (game pixels from the picture's top
        left). lights_out_frame: when its lights go out. chimney: the top of its chimney the same way, or None."""
        self.dusk_picture = dusk_picture
        self.lit_picture = lit_picture
        self.dark_picture = dark_picture
        self.rect = lit_picture.get_rect(midbottom=(x, ground_y))
        self.lights = lights
        self.lights_out_frame = lights_out_frame
        self.chimney = chimney

    def is_lit(self, frame):
        """True while its lights are on (they flicker on and off for a moment before going out)."""
        if frame < self.lights_out_frame - 24:
            return True
        if frame >= self.lights_out_frame:
            return False
        return (frame // 4) % 2 == 0

    def draw(self, canvas, frame, glow, night):
        """Draws it, with a glow round each light while its lights are on.
        night: 0 = dusk, 1 = night (see draw_dusk_to_night)."""
        if self.is_lit(frame):
            draw_dusk_to_night(canvas, self.dusk_picture, self.lit_picture, self.rect, night)
            for light in self.lights:
                centre = (self.rect.x + light[0], self.rect.y + light[1])
                canvas.blit(glow, glow.get_rect(center=centre), None, pygame.BLEND_RGB_ADD)
        else:
            canvas.blit(self.dark_picture, self.rect)

    def draw_smoke(self, canvas, frame):
        """Grey puffs of smoke rising from the chimney and drifting away (worked out from the frame number, so
        nothing has to be remembered)."""
        if self.chimney is None:
            return
        for puff in range(5):
            age = (frame + puff * 24) % 120             # 0 = just out of the chimney, 119 = gone
            x = self.rect.x + self.chimney[0] + 4 * SIZE_UP * math.sin((frame + puff * 30) * 0.05) + age * 0.18 * SIZE_UP
            y = self.rect.y + self.chimney[1] - 6 * SIZE_UP - age * 0.45 * SIZE_UP
            size = round((6 + (age // 30) * 2) * SIZE_UP)
            alpha = int(110 * (1 - age / 120))
            fill_see_through(canvas, (96, 90, 106, alpha), (round(x - size / 2), round(y - size / 2), size, size))


class IntroTower:
    """The first defence tower - the game's Sniper tower. It rises out of the ground, then turns its rifle towards
    a monster and fires (the Intro decides which monster)."""

    def __init__(self, tower_picture, rifle_picture, x, ground_y):
        """tower_picture: the watchtower. rifle_picture: the rifle pointing LEFT (or None if it is missing)."""
        # (change 244: the tower and its rifle are drawn TOWER_SCALE times bigger, so every measurement is too)
        self.tower_picture = resize_picture(tower_picture, (tower_picture.get_width() * TOWER_SCALE,
                                                           tower_picture.get_height() * TOWER_SCALE), True)
        self.rifle_picture = rifle_picture
        if rifle_picture is not None:
            self.rifle_picture = resize_picture(rifle_picture, (rifle_picture.get_width() * TOWER_SCALE,
                                                               rifle_picture.get_height() * TOWER_SCALE), True)
        self.x = x
        self.ground_y = ground_y
        self.shadow = None              # the soft shadow under it (the Intro gives it the game's one)
        self.turned_rifle = TurnedPicture()
        self.turn = 0.0                # how far the rifle is turned (degrees, anticlockwise from pointing left)
        self.reload = 0                 # frames until it can fire again
        self.flash = 0                  # frames left of the flash at the end of the barrel

    def get_pivot(self):
        """The point the rifle turns round (high up on the tower, like in the game)."""
        return (self.x, self.ground_y - SNIPER_RIFLE_HEIGHT * TOWER_SCALE)

    def aim_at(self, point):
        """Turns the rifle a little way towards point each frame (so it swings round smoothly)."""
        pivot = self.get_pivot()
        dx = point[0] - pivot[0]
        dy = point[1] - pivot[1]
        if dx == 0 and dy == 0:
            return
        direction = math.degrees(math.atan2(0 - dy, dx))     # 0 = right, 90 = up, 180 = left
        wanted = direction - 180                              # the rifle picture points left
        while wanted < -180:
            wanted = wanted + 360
        while wanted > 180:
            wanted = wanted - 360
        self.turn = self.turn + (wanted - self.turn) * 0.3

    def get_muzzle(self):
        """The end of the rifle's barrel (where the shots come out)."""
        pivot = self.get_pivot()
        angle = math.radians(self.turn + 180)
        x = pivot[0] + math.cos(angle) * SNIPER_BARREL_LENGTH * TOWER_SCALE
        y = pivot[1] - math.sin(angle) * SNIPER_BARREL_LENGTH * TOWER_SCALE
        return (x, y)

    def update(self):
        """Counts down the reload time and the flash."""
        if self.reload > 0:
            self.reload = self.reload - 1
        if self.flash > 0:
            self.flash = self.flash - 1

    def draw(self, canvas, frame, flash_glow):
        """Draws the tower rising out of the ground (only the part above the ground shows), then the rifle."""
        if frame < TOWER_START:
            return
        risen = ease_out(between(frame, TOWER_START, TOWER_UP))
        picture = self.tower_picture
        full_height = picture.get_height()
        shown = round(full_height * risen)
        if shown <= 0:
            return
        if self.shadow is not None:
            canvas.blit(self.shadow, self.shadow.get_rect(center=(self.x + 6, self.ground_y + 6)))
        left = self.x - SNIPER_GROUND_X * TOWER_SCALE
        final_top = self.ground_y - SNIPER_GROUND_Y * TOWER_SCALE
        top = final_top + full_height - shown
        canvas.blit(picture, (left, top), (0, 0, picture.get_width(), shown))
        if risen >= 1 and self.rifle_picture is not None:
            self.turned_rifle.draw(canvas, self.rifle_picture, self.turn, self.get_pivot())
            if self.flash > 0:
                muzzle = self.get_muzzle()
                canvas.blit(flash_glow, flash_glow.get_rect(center=(round(muzzle[0]), round(muzzle[1]))),
                            None, pygame.BLEND_RGB_ADD)


class Tracer:
    """The bright line of a shot, from the tower's rifle to the monster it hit. It fades in a few frames."""

    def __init__(self, start, end):
        """start: the end of the barrel. end: where the shot hit."""
        self.start = start
        self.end = end
        self.life = 7

    def update(self):
        """One frame older."""
        self.life = self.life - 1

    def is_finished(self):
        """True when it has faded away."""
        return self.life <= 0

    def draw(self, canvas):
        """A yellow line that gets thinner and darker as it fades."""
        amount = self.life / 7
        colour = (255, int(140 + 100 * amount), int(60 * amount))
        width = 1 + int(3 * amount)
        draw_line(canvas, colour, self.start, self.end, width)


# ---------- The intro itself ----------

class Intro:
    """The intro: first the "Watch the intro?" question, then (if WATCH INTRO is chosen) the cutscene.
    stage is "waiting" (not started), "choice" (the question), "to_black" (fading out after WATCH INTRO),
    "cutscene" or "finished". main.py only has to look at showing (draw it, give it the events) and done."""

    def __init__(self, day_background, night_background, monster_animations, tower_pictures, title_picture,
                 play_sound=None):
        """Makes every picture the intro needs, once.
        day_background / night_background: the title screen and main menu backgrounds (1280 x 720).
        monster_animations: the game's walking frames, e.g. monster_animations["Grunt"]["right"].
        tower_pictures: the game's tower pictures (the intro uses tower_pictures["Sniper"]).
        title_picture: the MONSTER MAYHEM TD logo. play_sound: the game's play_sound method (or None for silence).
        Validation: a missing picture is just left out, so the intro never crashes."""
        self.play_sound = play_sound
        self.title_picture = title_picture
        self.showing = False
        self.done = False
        self.just_finished = False      # True just after it finishes, until main.py asks (see has_just_finished)
        self.stage = "waiting"
        self.stage_frame = 0            # frames since the question (or the fade to black) started
        self.frame = 0                  # frames into the cutscene
        self.mouse = (-1000, -1000)     # where the mouse is (game pixels)
        self.random = random.Random(INTRO_SEED)     # its own "random" numbers, the same every time
        self.shake = 0.0
        self.title_backdrop = None      # a picture of the darkened scene behind the title (see draw_cutscene)
        self.particles = []             # dust, goo and leaves in the scene
        self.title_particles = []       # the pixels that burst out when the logo lands (drawn on top of the dark)
        self.ghosts = []
        self.tracers = []

        self.make_backgrounds(day_background, night_background)
        self.make_town()
        self.make_horde(monster_animations)
        self.make_tower(tower_pictures)
        self.make_writing()
        # Glows (drawn with BLEND_RGB_ADD)
        self.window_glow = make_glow(round(26 * SIZE_UP), (150, 110, 40))
        self.lamp_glow = make_glow(round(46 * SIZE_UP), (150, 120, 50))
        self.eye_glow = make_glow(14, (120, 20, 10))
        self.flash_glow = make_glow(round(30 * TOWER_SCALE), (255, 220, 140))
        self.eye_picture = make_pixel_picture(EYE_ROWS, EYE_COLOURS, 3)
        # The buttons on the question box
        self.watch_rect = pygame.Rect(368, 392, 260, 70)
        self.skip_rect = pygame.Rect(652, 392, 260, 70)
        self.cutscene_skip_rect = pygame.Rect(1116, 11, 150, 34)
        # A few far-away monsters that walk along the bottom of the question screen
        self.choice_walkers = []
        if "Grunt" in self.back_frames:
            for number in range(6):
                walker = IntroZombie(self.back_frames["Grunt"], 0, 0.6, HEIGHT - 6,
                                     self.back_strides["Grunt"], False)
                walker.x = number * 230 - 60
                walker.step = number * 3
                self.choice_walkers.append(walker)

    # ----- Making the pictures (once) -----

    def make_backgrounds(self, day_background, night_background):
        """The dusk background (the day background coloured like a sunset, with the sun going down) and the night
        background (the blood moon one), both with dark edges (a "vignette") already on them, so it costs nothing
        to draw them each frame."""
        vignette = make_vignette((0, 0, 0))
        self.dusk = None
        self.night = None
        if day_background is not None:
            self.dusk = self.make_dusk(day_background, vignette)
        if night_background is not None:
            self.night = night_background.copy()
            self.night.blit(vignette, (0, 0))
            self.night = self.night.convert()       # (solid, so it is quick to draw)
            if get_render_scale() != 1:
                sharp = get_sharp(night_background).copy()
                sharp.blit(get_sharp(vignette), (0, 0))
                set_sharp(self.night, sharp.convert())
        # The background while night is falling: dusk with the night slowly mixed in (see mix_background)
        self.mixed = None
        if self.dusk is not None:
            self.mixed = copy_picture(self.dusk)

    def make_dusk(self, day_background, vignette):
        """The day background turned into dusk: coloured purple at the top and orange near the ground, with a
        pixel-art sun going down behind the bushes."""
        sky = [(96, 70, 140), (170, 100, 150), (255, 150, 105), (190, 110, 105)]
        sun = make_pixel_picture(make_circle_rows(14, "Y", "W"),
                                 {"Y": (255, 168, 80), "W": (255, 220, 150)}, SUN_PIXEL)
        sun_glow = make_glow(110, (110, 60, 30))
        horizon = 540                   # the sun is cut off below this (it is behind the bushes)
        sun_rect = sun.get_rect(center=(640, 512))
        dusk = day_background.copy()
        dusk.blit(make_tint(dusk.get_size(), sky), (0, 0), None, pygame.BLEND_RGB_MULT)
        dusk.blit(sun_glow, sun_glow.get_rect(center=sun_rect.center), None, pygame.BLEND_RGB_ADD)
        dusk.blit(sun, sun_rect, (0, 0, sun_rect.width, horizon - sun_rect.y))
        dusk.blit(vignette, (0, 0))
        dusk = dusk.convert()                   # (solid, so it is quick to draw)
        if get_render_scale() != 1:
            sharp = get_sharp(day_background).copy()
            sharp.blit(make_tint(sharp.get_size(), sky), (0, 0), None, pygame.BLEND_RGB_MULT)
            sharp_glow = get_sharp(sun_glow)
            sharp_sun = get_sharp(sun)
            sharp_centre = scale_point(sun_rect.center)
            sharp.blit(sharp_glow, sharp_glow.get_rect(center=sharp_centre), None, pygame.BLEND_RGB_ADD)
            sun_top = sharp_centre[1] - sharp_sun.get_height() // 2
            sun_left = sharp_centre[0] - sharp_sun.get_width() // 2
            cut = round(horizon * get_render_scale()) - sun_top
            sharp.blit(sharp_sun, (sun_left, sun_top), (0, 0, sharp_sun.get_width(), cut))
            sharp.blit(get_sharp(vignette), (0, 0))
            set_sharp(dusk, sharp.convert())        # (solid, so it is quick to draw)
        return dusk

    def make_town(self):
        """The houses, the lamp post, the ruined building and the people."""
        self.buildings = []
        for house in HOUSES:
            colours = HOUSE_COLOURS[house[0]]
            night_colours = shade_colours(colours, NIGHT_SHADE, "G")       # (lit windows stay bright)
            plan = make_house(house[1], house[2], house[4], house[5])
            dusk = make_pixel_picture(plan["rows"], colours, INTRO_PIXEL)
            lit = make_pixel_picture(plan["rows"], night_colours, INTRO_PIXEL)
            dark = make_pixel_picture(swap_letter(plan["rows"], "G", "N"), night_colours, INTRO_PIXEL)
            self.buildings.append(IntroBuilding(dusk, lit, dark, house[3], HOUSE_GROUND, plan["lights"],
                                                FLEE_START + house[6], plan["chimney"]))
        night_colours = shade_colours(LAMP_COLOURS, NIGHT_SHADE, "Y")
        lamp_dusk = make_pixel_picture(LAMP_ROWS, LAMP_COLOURS, INTRO_PIXEL)
        lamp_lit = make_pixel_picture(LAMP_ROWS, night_colours, INTRO_PIXEL)
        lamp_dark = make_pixel_picture(swap_letter(LAMP_ROWS, "Y", "N"), night_colours, INTRO_PIXEL)
        self.lamp = IntroBuilding(lamp_dusk, lamp_lit, lamp_dark, 745, PEOPLE_GROUND - 2, [(round(2.5 * INTRO_PIXEL), round(3.5 * INTRO_PIXEL))],
                                  FLEE_START + 50, None)
        self.ruins = make_pixel_picture(make_ruin_rows(), RUIN_COLOURS, INTRO_PIXEL)
        # The mist that rolls in over the far-away monsters at night
        self.fog = make_fog(WIDTH, 110, (70, 50, 90), 150)
        # The people: each one's pictures are made once, at dusk and at night, standing and walking both ways
        self.people = []
        for person in PEOPLE:
            look = PERSON_LOOKS[person[0]]
            dusk_pictures = self.make_person_pictures(look)
            night_pictures = self.make_person_pictures(shade_colours(look, NIGHT_SHADE, ""))
            self.people.append(IntroPerson(dusk_pictures, night_pictures, person[1], person[2], person[3],
                                           FLEE_START + person[4], person[5]))

    def make_person_pictures(self, look):
        """One person's pictures in one set of colours: standing and walking (2 frames), facing right and left."""
        stand = make_pixel_picture(PERSON_STAND, look, INTRO_PIXEL)
        run_a = make_pixel_picture(PERSON_RUN_A, look, INTRO_PIXEL)
        run_b = make_pixel_picture(PERSON_RUN_B, look, INTRO_PIXEL)
        return {"stand_right": stand, "stand_left": flip_picture(stand),
                "walk_right": [run_a, run_b], "walk_left": [flip_picture(run_a), flip_picture(run_b)]}

    def make_horde(self, monster_animations):
        """The monsters in HORDE, using the game's walking frames (a little darker, as it is night). The ones further
        away (the back row) use smaller, much darker copies. A monster whose pictures are missing is left out."""
        self.front_frames = {}
        self.back_frames = {}
        self.back_strides = {}
        if monster_animations is None:
            monster_animations = {}
        # Only the types of monster the horde uses are copied (to save time when the game loads)
        used = []
        for entry in HORDE:
            if entry[0] not in used:
                used.append(entry[0])
        for name in used:
            if name in monster_animations:
                animations = monster_animations[name]
                if isinstance(animations, dict) and "right" in animations and animations["right"]:
                    self.front_frames[name] = make_shaded_frames(animations["right"], HORDE_SCALE, HORDE_SHADE)
                    if name != "Boss" and name != "Flyer":
                        self.back_frames[name] = make_shaded_frames(animations["right"], BACK_ROW_SIZE * HORDE_SCALE,
                                                                    BACK_ROW_SHADE)
                        self.back_strides[name] = self.get_stride(name, self.back_frames[name])
        self.back_row = []
        self.middle_row = []
        self.front_row = []
        self.sky_row = []
        for entry in HORDE:
            name = entry[0]
            row = entry[1]
            if row == "back":
                if name in self.back_frames:
                    self.back_row.append(IntroZombie(self.back_frames[name], entry[2], entry[3], BACK_GROUND,
                                                     self.back_strides[name], False))
            elif name in self.front_frames:
                frames = self.front_frames[name]
                stride = self.get_stride(name, frames)
                if row == "sky":
                    height = SKY_HEIGHT + len(self.sky_row) * 40
                    self.sky_row.append(IntroZombie(frames, entry[2], entry[3], height, stride, True))
                elif row == "middle":
                    self.middle_row.append(IntroZombie(frames, entry[2], entry[3], MIDDLE_GROUND, stride, False))
                else:
                    self.front_row.append(IntroZombie(frames, entry[2], entry[3], FRONT_GROUND, stride, False))

    def get_stride(self, name, frames):
        """How far (game pixels) one of these monsters moves in one whole walk cycle: its "stride" from
        MONSTER_TYPES times how tall it is drawn (so its feet don't slide)."""
        stride = 0.5
        if name in MONSTER_TYPES and "stride" in MONSTER_TYPES[name]:
            stride = MONSTER_TYPES[name]["stride"]
        return stride * frames[0].get_height()

    def make_tower(self, tower_pictures):
        """The Sniper tower from the game's tower pictures (None if they are missing - then there is no tower)."""
        self.tower = None
        if tower_pictures is None or "Sniper" not in tower_pictures:
            return
        sniper = tower_pictures["Sniper"]
        if "tower" not in sniper:
            return
        rifle = None
        if "rifle_left" in sniper:
            rifle = sniper["rifle_left"]
        self.tower = IntroTower(sniper["tower"], rifle, TOWER_X, TOWER_GROUND)
        if "shadow" in sniper:
            shadow = sniper["shadow"]
            self.tower.shadow = resize_picture(shadow, (shadow.get_width() * TOWER_SCALE,
                                                        shadow.get_height() * TOWER_SCALE), True)

    def make_writing(self):
        """Every piece of writing, made once (in the game's pixel font). The writing that fades has its own copy,
        so it can be made see-through without changing the normal one."""
        self.caption_pictures = []
        self.caption_faders = []
        for caption in CAPTIONS:
            picture = make_pixel_text(caption[2], 30, WHITE)
            self.caption_pictures.append(picture)
            self.caption_faders.append(copy_picture(picture))
        self.slogan = copy_picture(make_pixel_text("PROTECT THE SURVIVORS", 52, YELLOW))
        self.tip = copy_picture(make_pixel_text("Build towers. Survive the waves. Save as many humans as you can.",
                                                26, WHITE))
        self.alarm = make_pixel_text("!", 44, YELLOW)
        self.texts = {}
        self.texts["question"] = make_pixel_text("WATCH THE INTRO?", 52, YELLOW)
        self.texts["about"] = make_pixel_text("See how the zombie invasion began.", 28, WHITE)
        self.texts["length"] = make_pixel_text("(about 30 seconds)", 22, HINT_COLOUR)
        self.texts["watch"] = make_pixel_text("WATCH INTRO", 32, WHITE)
        self.texts["skip"] = make_pixel_text("SKIP INTRO", 32, WHITE)
        self.texts["enter"] = make_pixel_text("Enter", 20, HINT_COLOUR)
        self.texts["esc"] = make_pixel_text("Esc", 20, HINT_COLOUR)
        self.texts["skip_small"] = make_pixel_text("SKIP  Esc", 22, WHITE)

    # ----- Starting, finishing and the player's clicks and keys -----

    def start(self):
        """Shows the "Watch the intro?" question (main.py calls this once, when the title screen first appears)."""
        self.showing = True
        self.done = False
        self.stage = "choice"
        self.stage_frame = 0
        position = pygame.mouse.get_pos()
        self.mouse = screen_to_game(position[0], position[1])

    def watch(self):
        """WATCH INTRO: the question fades to black, then the cutscene starts."""
        self.stage = "to_black"
        self.stage_frame = 0
        self.sound("pick")

    def finish(self):
        """The intro is over (or was skipped): it stops showing and main.py carries on to the title screen."""
        self.stage = "finished"
        self.showing = False
        self.done = True
        self.just_finished = True
        # The intro is only shown once, so its biggest pictures are let go (frees memory for the rest of the game)
        self.dusk = None
        self.night = None
        self.mixed = None
        self.title_backdrop = None
        self.back_row = []
        self.middle_row = []
        self.front_row = []
        self.sky_row = []
        self.front_frames = {}
        self.back_frames = {}
        self.choice_walkers = []

    def covers_screen(self):
        """True while the cutscene is playing: it covers the whole screen, so main.py doesn't need to draw the
        title screen underneath it (which saves time every frame)."""
        return self.showing and self.stage == "cutscene"

    def has_just_finished(self):
        """True only once: the first time it is asked after the intro has finished (whether it ended or was
        skipped). main.py asks every frame, so it knows when to fade the last picture of the intro away."""
        if self.just_finished:
            self.just_finished = False
            return True
        return False

    def sound(self, name):
        """Plays one of the game's sounds (if the game gave the intro a way to play them)."""
        if self.play_sound is not None:
            self.play_sound(name)

    def handle_event(self, event):
        """Uses every click and key press while the intro is showing (main.py gives them all to it)."""
        if not self.showing:
            return
        if event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
            return
        pressed_go = False              # Enter or Space
        pressed_escape = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER or event.key == pygame.K_SPACE:
                pressed_go = True
            elif event.key == pygame.K_ESCAPE:
                pressed_escape = True
        clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        if self.stage == "choice":
            if pressed_go:
                self.watch()
            elif pressed_escape:
                self.finish()
            elif clicked and self.watch_rect.collidepoint(event.pos):
                self.watch()
            elif clicked and self.skip_rect.collidepoint(event.pos):
                self.finish()
        elif self.stage == "cutscene" and self.frame >= SKIP_LOCK_FRAMES:
            if pressed_go or pressed_escape:
                self.finish()
            elif clicked and self.frame < TITLE_START and self.cutscene_skip_rect.collidepoint(event.pos):
                self.finish()           # (the SKIP button - it slides away for the title, so then only keys skip)

    # ----- Moving everything on (once a frame) -----

    def update(self):
        """Moves the intro on by one frame."""
        if not self.showing:
            return
        if self.stage == "choice":
            self.stage_frame = self.stage_frame + 1
            for walker in self.choice_walkers:
                walker.update(0)
                if walker.x > WIDTH + 80:
                    walker.x = walker.x - 6 * 230      # back round to the left
        elif self.stage == "to_black":
            self.stage_frame = self.stage_frame + 1
            if self.stage_frame >= TO_BLACK_FRAMES:
                self.stage = "cutscene"
                self.frame = 0
        elif self.stage == "cutscene":
            self.update_cutscene()
            self.frame = self.frame + 1
            if self.frame >= INTRO_LENGTH:
                self.finish()

    def update_cutscene(self):
        """Everything in the cutscene moves on one frame: sounds, people, monsters, the tower and the effects."""
        frame = self.frame
        for cue in SOUND_CUES:
            if cue[0] == frame:
                self.sound(cue[1])
        if frame == HORDE_START + 20 or frame == 940:
            self.shake = 5                              # the roar shakes the screen
        for person in self.people:
            person.update(frame)
        for row in self.get_rows():
            for zombie in row:
                zombie.update(frame)
        # Leaves fall from the trees while something moves in the forest
        if frame >= NIGHT_START + 60 and frame < HORDE_START + 60 and frame % 9 == 0:
            x = self.random.uniform(20, 330)
            y = self.random.uniform(380, 540)
            self.particles.append(Particle(x, y, self.random.uniform(-0.4, 0.6), 0.3, (40, 70, 40), 5, 70, 0.02))
        # The tower rising: dust and a rumble
        if frame >= TOWER_START and frame < TOWER_UP:
            self.shake = 2.5
            if frame % 3 == 0:
                x = TOWER_X + self.random.uniform(-40, 40) * TOWER_SCALE
                self.particles.append(Particle(x, TOWER_GROUND, self.random.uniform(-1.5, 1.5),
                                               self.random.uniform(-2.5, -0.8), (150, 130, 110), 6, 30, 0.08))
        if frame == TOWER_UP:
            self.shake = 6
            for number in range(24):                    # a puff of dust as it locks into place
                x = TOWER_X + self.random.uniform(-50, 50) * TOWER_SCALE
                self.particles.append(Particle(x, TOWER_GROUND - 4, self.random.uniform(-3, 3),
                                               self.random.uniform(-3, -0.5), (170, 150, 125), 7, 36, 0.1))
        self.update_tower()
        if frame == LOGO_LAND:
            self.shake = 10
            self.logo_burst()
        self.update_effects()
        self.shake = self.shake * 0.88
        if self.shake < 0.3:
            self.shake = 0

    def update_tower(self):
        """Once the tower is up, it aims at the monster closest to the town and fires every TOWER_RELOAD frames."""
        if self.tower is None or self.frame < TOWER_UP or self.frame >= TITLE_START:
            return                      # (it stops firing for the title, so the shots don't drown it out)
        self.tower.update()
        target = self.find_target()
        if target is None:
            return
        self.tower.aim_at(target.get_body_centre(self.frame))
        if self.tower.reload == 0:
            self.fire_at(target)

    def find_target(self):
        """The living monster furthest to the right (closest to the town) that is in the tower's range,
        or None if there isn't one."""
        best = None
        for row in self.get_rows():
            for zombie in row:
                if zombie.alive and zombie.has_started(self.frame) and zombie.x > TOWER_RANGE_LEFT:
                    if zombie.x < TOWER_X + 400:
                        if best is None or zombie.x > best.x:
                            best = zombie
        return best

    def fire_at(self, target):
        """The tower fires: a flash, a shot line, a sound, and the monster is beaten (it flattens and fades like in
        the game, and green goo flies out)."""
        self.tower.reload = TOWER_RELOAD
        self.tower.flash = 5
        centre = target.get_body_centre(self.frame)
        self.tracers.append(Tracer(self.tower.get_muzzle(), centre))
        self.sound("shoot_Sniper")
        self.sound("pop")
        target.alive = False
        feet_y = target.get_feet_y(self.frame) + target.feet_gap
        self.ghosts.append(DeathGhost(target.get_picture(), target.x, feet_y))
        for number in range(14):
            colour = (90, 200, 60)
            if number % 3 == 0:
                colour = (40, 110, 40)
            self.particles.append(Particle(centre[0], centre[1], self.random.uniform(-3, 3),
                                           self.random.uniform(-4, 0.5), colour, 6, 28, 0.25))
        self.remove_beaten()

    def remove_beaten(self):
        """Takes the beaten monsters out of the horde's lists."""
        self.front_row = self.get_living(self.front_row)
        self.middle_row = self.get_living(self.middle_row)
        self.back_row = self.get_living(self.back_row)
        self.sky_row = self.get_living(self.sky_row)

    def get_rows(self):
        """Every row of the horde, furthest away first."""
        return [self.back_row, self.middle_row, self.front_row, self.sky_row]

    def get_living(self, zombies):
        """A new list of just the monsters that are still alive."""
        living = []
        for zombie in zombies:
            if zombie.alive:
                living.append(zombie)
        return living

    def logo_burst(self):
        """Blue and white pixels burst out from under the logo when it lands."""
        for number in range(40):
            colour = LOADING_BLUE
            if number % 4 == 0:
                colour = WHITE
            x = 640 + self.random.uniform(-330, 330)
            self.title_particles.append(Particle(x, 400, self.random.uniform(-2, 2), self.random.uniform(-5, -1),
                                                 colour, 7, 40, 0.18))

    def update_effects(self):
        """Moves the particles, fading monsters and shot lines on, and drops the ones that have finished."""
        still_going = []
        for particle in self.particles:
            particle.update()
            if not particle.is_finished():
                still_going.append(particle)
        self.particles = still_going
        still_going = []
        for particle in self.title_particles:
            particle.update()
            if not particle.is_finished():
                still_going.append(particle)
        self.title_particles = still_going
        still_going = []
        for ghost in self.ghosts:
            ghost.update()
            if not ghost.is_finished():
                still_going.append(ghost)
        self.ghosts = still_going
        still_going = []
        for tracer in self.tracers:
            tracer.update()
            if not tracer.is_finished():
                still_going.append(tracer)
        self.tracers = still_going

    # ----- Drawing -----

    def draw(self, canvas):
        """Draws the intro on top of everything else (main.py calls this last)."""
        if not self.showing:
            return
        if self.stage == "choice":
            self.draw_choice(canvas)
        elif self.stage == "to_black":
            self.draw_choice(canvas)
            darkness = int(255 * between(self.stage_frame, 0, TO_BLACK_FRAMES))
            fill_see_through(canvas, (0, 0, 0, darkness))
        elif self.stage == "cutscene":
            self.draw_cutscene(canvas)

    def draw_choice(self, canvas):
        """The question: the title screen goes dark, far-away monsters walk along the bottom, and a box slides up
        with WATCH INTRO and SKIP INTRO."""
        appear = ease_out(between(self.stage_frame, 0, CHOICE_POP_FRAMES))
        fill_see_through(canvas, (10, 6, 20, int(225 * appear)))
        for walker in self.choice_walkers:
            walker.draw(canvas, 0)
        slide = round((1 - appear) * 40)
        box = pygame.Rect(330, 226 + slide, 620, 290)
        draw_pixel_panel(canvas, box, CHOICE_PANEL)
        texts = self.texts
        canvas.blit(texts["question"], texts["question"].get_rect(center=(640, box.y + 50)))
        canvas.blit(texts["about"], texts["about"].get_rect(center=(640, box.y + 100)))
        canvas.blit(texts["length"], texts["length"].get_rect(center=(640, box.y + 132)))
        watch = self.watch_rect.move(0, slide)
        skip = self.skip_rect.move(0, slide)
        self.draw_button(canvas, watch, texts["watch"], WATCH_COLOUR, watch.collidepoint(self.mouse))
        self.draw_button(canvas, skip, texts["skip"], SKIP_COLOUR, skip.collidepoint(self.mouse))
        canvas.blit(texts["enter"], texts["enter"].get_rect(center=(watch.centerx, watch.bottom + 22)))
        canvas.blit(texts["esc"], texts["esc"].get_rect(center=(skip.centerx, skip.bottom + 22)))

    def draw_button(self, canvas, rect, words, colour, mouse_over):
        """A chunky pixel button. With the mouse over it, it grows a little, gets lighter and has a gold edge."""
        if mouse_over:
            rect = rect.inflate(8, 8)
            colour = (min(colour[0] + 40, 255), min(colour[1] + 40, 255), min(colour[2] + 40, 255))
        draw_pixel_panel(canvas, rect, (colour[0], colour[1], colour[2], 255))
        if mouse_over:
            draw_rect(canvas, YELLOW, rect, 3)
        canvas.blit(words, words.get_rect(center=rect.center))

    def draw_cutscene(self, canvas):
        """One frame of the cutscene: the scene, the title, the fade in from black, the film bars and SKIP.
        Once the scene has gone dark behind the title, one picture of it is kept (title_backdrop) and drawn
        instead, as it can hardly be seen and drawing the whole scene and the darkness is slow."""
        frame = self.frame
        if self.title_backdrop is not None:
            canvas.blit(self.title_backdrop, (0, 0))
        else:
            self.draw_scene(canvas)
            if frame >= TITLE_START:
                darkness = int(215 * between(frame, TITLE_START, TITLE_DARK))
                fill_see_through(canvas, (6, 4, 14, darkness))
                if frame >= TITLE_DARK:
                    self.title_backdrop = canvas.copy()
        self.draw_title_card(canvas)
        if self.shake > 0:
            # the screen shake: everything drawn so far is moved a little (like the game's shake)
            dx = round(self.shake * math.sin(frame * 1.7))
            dy = round(self.shake * math.cos(frame * 2.3))
            canvas.scroll(dx, dy)
        if frame < FADE_IN_FRAMES:
            darkness = int(255 * (1 - between(frame, 0, FADE_IN_FRAMES)))
            fill_see_through(canvas, (0, 0, 0, darkness))
        self.draw_bars(canvas)
        self.draw_skip_button(canvas)

    def draw_scene(self, canvas):
        """The scene itself, back to front: the sky, the forest's eyes, the ruins, the horde, the town, its people,
        the tower and the effects."""
        frame = self.frame
        night = between(frame, NIGHT_START, NIGHT_END)      # 0 = dusk, 1 = night
        self.draw_background(canvas)
        self.draw_eyes(canvas)
        canvas.blit(self.ruins, self.ruins.get_rect(midbottom=(RUIN_X, RUIN_GROUND)))
        for zombie in self.back_row:
            zombie.draw(canvas, frame)
        # A low mist rolls in over the far-away monsters and the ruins as night falls, so they look further away
        if night > 0:
            self.fog.set_alpha(int(255 * night))
            canvas.blit(self.fog, (0, BACK_GROUND - 70))
        for building in self.buildings:
            building.draw_smoke(canvas, frame)
            building.draw(canvas, frame, self.window_glow, night)
        self.lamp.draw(canvas, frame, self.lamp_glow, night)
        for person in self.people:
            person.draw(canvas, frame, night)
            if frame >= HORDE_START + 20 and frame < FLEE_START + 20:
                hop = abs(math.sin(frame * 0.2)) * 6 * SIZE_UP        # the "!" bounces over their heads
                centre = (round(person.x), round(PEOPLE_GROUND - 16 * INTRO_PIXEL - 20 - hop))
                canvas.blit(self.alarm, self.alarm.get_rect(center=centre))
        for ghost in self.ghosts:
            ghost.draw(canvas)
        for zombie in self.middle_row:
            zombie.draw(canvas, frame)
        for zombie in self.front_row:
            zombie.draw(canvas, frame)
        if self.tower is not None:
            self.tower.draw(canvas, frame, self.flash_glow)
        for zombie in self.sky_row:
            zombie.draw(canvas, frame)
        for tracer in self.tracers:
            tracer.draw(canvas)
        for particle in self.particles:
            particle.draw(canvas)

    def draw_background(self, canvas):
        """Dusk, which slowly turns into the blood moon night. While night is falling the mixed background is
        drawn (see mix_background)."""
        if self.dusk is None or self.night is None:
            canvas.fill((20, 16, 32))               # validation: a background is missing - just a dark sky
            return
        if self.frame < NIGHT_START:
            canvas.blit(self.dusk, (0, 0))
        elif self.frame < NIGHT_END + MIX_STRIPS:
            self.mix_background()
            canvas.blit(self.mixed, (0, 0))
        else:
            canvas.blit(self.night, (0, 0))

    def mix_background(self):
        """Mixes a little more of the night background into the dusk one. Mixing the whole screen every frame
        (drawing the night over the dusk, part see-through) is slow on a big screen, so the mixed picture is kept,
        and each frame only one strip of it (1 / MIX_STRIPS of the screen) is mixed again. Each strip is at most a
        few frames behind, which can't be seen, and each frame does much less work."""
        night = between(self.frame, NIGHT_START, NIGHT_END)
        strip = self.frame % MIX_STRIPS
        area = pygame.Rect(0, strip * HEIGHT // MIX_STRIPS, WIDTH, HEIGHT // MIX_STRIPS)
        target = self.mixed
        dusk = self.dusk
        night_picture = self.night
        if get_render_scale() != 1:
            # on a bigger screen it is the sharp copies that are drawn, so they are the ones mixed
            target = get_sharp(self.mixed)
            dusk = get_sharp(self.dusk)
            night_picture = get_sharp(self.night)
            area = scale_rect(area)
        if night >= 1:
            target.blit(night_picture, area.topleft, area)      # all night: no mixing needed
            return
        target.blit(dusk, area.topleft, area)
        night_picture.set_alpha(int(255 * night))
        target.blit(night_picture, area.topleft, area)
        night_picture.set_alpha(None)               # (solid again - the quickest way to draw it)

    def draw_eyes(self, canvas):
        """Red eyes open one by one in the dark forest, and blink now and then."""
        if self.frame >= FLEE_START + 120:
            return
        for eye in EYES:
            if self.frame >= eye[2]:
                blinking = (self.frame + eye[0]) % 170 < 7
                if not blinking:
                    rect = self.eye_picture.get_rect(center=(eye[0], eye[1]))
                    canvas.blit(self.eye_glow, self.eye_glow.get_rect(center=rect.center), None,
                                pygame.BLEND_RGB_ADD)
                    canvas.blit(self.eye_picture, rect)

    def draw_title_card(self, canvas):
        """The end (after the scene has gone dark - see draw_cutscene): the MONSTER MAYHEM TD logo crashes down (in
        the same place as on the title screen, so the fade into the title screen is smooth), then "PROTECT THE
        SURVIVORS" fades in."""
        frame = self.frame
        if frame < TITLE_START:
            return
        if frame >= LOGO_DROP and self.title_picture is not None:
            fall = between(frame, LOGO_DROP, LOGO_LAND)
            fall = fall * fall                          # falls faster and faster
            y = -200 + (294 + 200) * fall
            canvas.blit(self.title_picture, self.title_picture.get_rect(center=(WIDTH // 2, round(y))))
        for particle in self.title_particles:
            particle.draw(canvas)
        # The writing fades out again just before the end, so only the logo is left - the same as on the title
        # screen, which the game fades in next
        fade_out = 1 - between(frame, WORDS_FADE_OUT, INTRO_LENGTH - 5)
        if frame >= SLOGAN_START:
            amount = between(frame, SLOGAN_START, SLOGAN_START + 25) * fade_out
            self.draw_faded(canvas, self.slogan, amount, 470)
        if frame >= TIP_START:
            amount = between(frame, TIP_START, TIP_START + 25) * fade_out
            self.draw_faded(canvas, self.tip, amount, 525)

    def draw_faded(self, canvas, picture, amount, y):
        """Draws a piece of writing (its own copy) in the middle across, amount see-through (0 = invisible)."""
        alpha = int(255 * amount)
        if picture.get_alpha() != alpha:
            picture.set_alpha(alpha)
        canvas.blit(picture, picture.get_rect(center=(WIDTH // 2, y)))

    def draw_bars(self, canvas):
        """The black film bars at the top and bottom (they slide away for the title), with the story writing
        appearing letter by letter in the bottom one."""
        height = round(BAR_HEIGHT * (1 - between(self.frame, TITLE_START, TITLE_DARK)))
        if height <= 0:
            return
        draw_rect(canvas, BLACK, (0, 0, WIDTH, height))
        draw_rect(canvas, BLACK, (0, HEIGHT - height, WIDTH, height))
        for number in range(len(CAPTIONS)):
            caption = CAPTIONS[number]
            if self.frame >= caption[0] and self.frame < caption[1]:
                self.draw_caption(canvas, number, HEIGHT - height // 2)

    def draw_caption(self, canvas, number, middle_y):
        """One line of the story. It is typed out letter by letter (lined up on its left, so the letters stay
        still), and fades out at the end."""
        caption = CAPTIONS[number]
        full = self.caption_pictures[number]
        left = WIDTH // 2 - full.get_width() // 2
        top = middle_y - full.get_height() // 2
        letters = (self.frame - caption[0]) // LETTER_FRAMES + 1
        words = caption[2]
        if letters < len(words):
            picture = make_pixel_text(words[:letters], 30, WHITE)       # (each one is only made once)
            blit_left(canvas, picture, (left, top))
            return
        frames_left = caption[1] - self.frame
        if frames_left < CAPTION_FADE_FRAMES:
            fader = self.caption_faders[number]
            fader.set_alpha(int(255 * frames_left / CAPTION_FADE_FRAMES))
            blit_left(canvas, fader, (left, top))
        else:
            blit_left(canvas, full, (left, top))

    def draw_skip_button(self, canvas):
        """The small SKIP button in the top right corner (Esc or Enter skip too). It sits in the top film bar, and
        slides up out of sight with it for the title."""
        if self.frame < SKIP_LOCK_FRAMES or self.frame >= TITLE_DARK:
            return
        bar_height = round(BAR_HEIGHT * (1 - between(self.frame, TITLE_START, TITLE_DARK)))
        rect = self.cutscene_skip_rect.move(0, bar_height - BAR_HEIGHT)
        colour = (40, 32, 60, 255)
        if rect.collidepoint(self.mouse):
            colour = (90, 72, 130, 255)
        draw_pixel_panel(canvas, rect, colour)
        words = self.texts["skip_small"]
        canvas.blit(words, words.get_rect(center=rect.center))
