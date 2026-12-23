# settings.py
# Stores constant values used across the whole game, so they can be changed in one place.

import os

# Window (R: 1280x720 window)
WIDTH = 1280
HEIGHT = 720
FPS = 60
TITLE = "Monster Mayhem TD"
# True = the game fills the whole screen, drawn at the screen's own resolution (change 192 - e.g. 1920 x 1080; all
# positions in the game stay 1280 x 720 "game pixels", see canvas.py)
# False = a normal 1280 x 720 window (useful while testing)
FULLSCREEN = True
TEST_SCREEN_SIZE = None     # for testing only: e.g. (1920, 1080) opens a window that size, as if the screen were that big

# Loading screen timings (in frames, 60 frames = 1 second)
LOADING_FRAMES = 225    # how long the bar takes to fill (3.75 seconds)
SLIDE_FRAMES = 48       # how long the logo takes to slide in, and to slide out
TEXT_FADE_FRAMES = 20   # fade step 1: the loading text and bar fade out to plain black
FADE_FRAMES = 63        # fade step 2 finishes here: the black fades away to show the title screen
# Pixel-art loading screen (change 144)
LOADING_BLOCKS = 20             # the loading bar is made of this many blocks (one lights up every 5%)
LOADING_BLUE = (0, 200, 255)    # the same blue as the Monster Mayhem logo
LOADING_STARS = 70              # small twinkling stars in the background
# The next-wave panel at the bottom of the game screen (change 145): towers can be built under it, and it fades
# to see-through when the mouse comes near it, while dragging a defence, or when the chosen tower is under it
PREVIEW_FADED_ALPHA = 55        # how solid it is when faded (255 = solid, 0 = invisible)
PREVIEW_FADE_SPEED = 25         # how much it fades in or out each frame (so it takes about 1/6 of a second)
FLYER_WARNING_WAVES = 3         # change 160: the next-wave panel warns about Flyers this many waves before they come
PREVIEW_FADE_MARGIN = 40        # the mouse makes it fade when it is this close to the panel
# Total = LOADING_FRAMES + FADE_FRAMES = 225 + 63 = 288 frames = 4.8 seconds

# Changing screen (e.g. clicking Battle): the old screen slowly fades into the new one instead of jumping
SCREEN_FADE_FRAMES = 30     # how long the fade takes (30 frames = half a second)

# "Night falls" transition after clicking PLAY on the title screen
NIGHT_FRAMES = 80       # step 1: the day scene slowly turns into the blood moon night (about 1.3 seconds)
MENU_APPEAR_FRAMES = 30 # step 2: the main menu title and buttons appear out of the dark (0.5 seconds)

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
UI_DIR = os.path.join(ASSETS_DIR, "UI")         # pixel-art pieces for the menus (buttons, frames, headings)
FRONTS_DIR = os.path.join(MAPS_DIR, "Fronts")   # see-through pictures of things that stand in front (e.g. a palm tree)
EFFECTS_DIR = os.path.join(MAPS_DIR, "Effects") # pictures of where the water is, for the flowing water
MONSTERS_DIR = os.path.join(ASSETS_DIR, "Monsters")   # each monster has its own folder in here (e.g. Monsters/Grunt)
TURRETS_DIR = os.path.join(ASSETS_DIR, "Turrets")
ART_DIR = os.path.join(ASSETS_DIR, "Art")           # change 191: the little pixel-art icons, saved as pictures
SOUND_DIR = os.path.join(ASSETS_DIR, "Sounds")     # the 8-bit sounds the game makes, saved after the first start
CRYSTAL_IMAGE = os.path.join(ASSETS_DIR, "Crystal Image.png")

# HUD (the information along the top of the game screen - no black bar, so the map isn't covered)
HEALTH_BAR = (60, 10, 220, 30)      # x, y, width, height of the health bar
HEALTH_RED = (220, 40, 40)          # the filled part of the health bar
HEALTH_EMPTY = (60, 15, 15)         # the empty part (shows when health goes down)
# (TEXT_OUTLINE was removed in change 162 - all writing is now pixel writing, which has its own outline)

# Shown under the difficulty buttons on the map select screen
DIFFICULTY_DESCRIPTIONS = {"Easy": "Perfect for new players",
                           "Medium": "A fair fight",
                           "Hard": "Only for monster experts!"}

# Gameplay values
START_HEALTH = 100
# A monster that gets through the exit portal takes its remaining health off the player, divided by this
# (rounded up): a full-health Grunt (200) takes 10, a hurt one less, a full-health Boss (2000) takes all 100
EXIT_DAMAGE_DIVIDER = 20
# multiplier: how many more monsters in each wave (Medium and Hard build up to it - see WARM_UP_STEP).
# crystals: what you start with - enough for the basic towers (Standard, Splash, Slowing, spikes, barriers) but
#           not Poison, Support or the Sniper, which have to be saved up for (changes 151 and 155).
# reward_rate: how much of a monster's cost you get for defeating it.
# income_base / income_growth: crystals paid after each wave = income_base + income_growth x the wave number.
#   Easy gets the fewest crystals and Hard the most (Easy has a third of Hard's monsters, so it needs fewer).
# health_growth: monsters get this many times tougher every wave (1.035 = +3.5% a wave, so wave 50 is 5.4x).
#   Medium's is only a little higher than Hard's - the Boss is never multiplied, so a higher number would make
#   Medium's Boss tougher than Hard's.
# Change 171: less crystals in the early waves (lower start crystals and wave income base, which then grows faster
# each wave), so the early game can't be stockpiled and the defence has to be built up bit by bit.
# Changes 133, 137, 143 and 154-158 were all checked with simulated games (a computer player building on the
# player's side): one that keeps building must be able to win, and one that stops building at wave 25 (goes
# AFK, like a tester did on Medium) must lose before wave 50.
# waves (change 246): how many waves there are to beat - Easy 25, Medium 40, Hard 50 (the first ones of WAVES below;
# the last wave of a shorter game is always called "Final boss" - it is a wave with a Boss in it)
# ai_think_gap / ai_choices: how well the AI rival plays ("vs AI" mode) - how many frames between its decisions,
# and how many of its best ideas it picks from at random (1 = always the best one)
DIFFICULTIES = {
    "Easy":   {"multiplier": 1, "crystals": 300, "reward_rate": 0.5, "health_growth": 1.04,
               "income_base": 100, "income_growth": 11,
               "ai_think_gap": 180, "ai_choices": 6, "tower_limit": 30, "waves": 25},
    "Medium": {"multiplier": 2, "crystals": 360, "reward_rate": 0.3, "health_growth": 1.035,
               "income_base": 110, "income_growth": 11,
               "ai_think_gap": 90, "ai_choices": 3, "tower_limit": 25, "waves": 40},
    "Hard":   {"multiplier": 3, "crystals": 400, "reward_rate": 0.27, "health_growth": 1.033,
               "income_base": 140, "income_growth": 14,
               "ai_think_gap": 30, "ai_choices": 1, "tower_limit": 20, "waves": 50},
}
# ----- "vs AI" mode: an AI rival defends its own copy of the map against the same waves -----
GAME_MODES = ["Solo", "vs AI"]  # chosen on the map screen (only offered by the version of the game with towers)
AI_TOWERS = ["Standard", "Splash", "Slowing", "Poison", "Sniper", "Support"]     # what the AI builds
AI_SPOT_GAP = 40                # the AI looks for building spots every 40 pixels across the map
AI_SPLASH_BONUS = 1.5           # Splash hits groups, so the AI counts its damage as 1.5x
AI_SLOWING_VALUE = 15           # the AI counts a Slowing tower's slow as worth 15 damage a second (ground only)
AI_POISON_EXTRA = 40            # poison damage after each Poison hit (12 ticks of 2 + 0.4% of a monster's health,
                                # about 3.3 on an ordinary monster - change 153)
AI_MIN_AIR_TOWERS = 2           # change 159: when Flyers are coming, the AI wants this many towers that hit the air,
                                # plus one for each Flyer (up to AI_MAX_AIR_TOWERS)...
AI_MAX_AIR_TOWERS = 12
AI_AIR_LOOKAHEAD = 4            # how many waves ahead the AI looks for Flyers
AI_AIR_URGENCY = 4              # ...and until it has them, it counts towers that hit the air as worth 4x as much
AI_SUPPORT_SHARE = 0.33         # a Support tower makes towers near it fire 1/0.75 = 1.33x as fast (+0.33)
RIVAL_VIEW = (8, 56, 320, 180)  # where the small live view of the AI's side goes (x, y, width, height)
# Sending monsters ("vs AI"): spend crystals to send an extra monster to the other side straight away.
# Every monster you send also adds "income" - extra crystals for you at the end of every wave from then on -
# so sending is an attack AND an investment. A type can only be sent once it has appeared in the waves.
SEND_TYPES = {
    "Grunt": {"cost": 30, "income": 2},
    "Runner": {"cost": 35, "income": 2},
    "Tank": {"cost": 150, "income": 10},
    "Flyer": {"cost": 80, "income": 5},
    "Splitter": {"cost": 110, "income": 7},
}
SEND_ORDER = ["Grunt", "Runner", "Tank", "Flyer", "Splitter"]      # the order of the cards on the Send tab
AI_SEND_RESERVE = 100           # the AI only sends if it still has this many crystals left for its defence...
AI_SEND_RESERVE_GROWTH = 10     # ...plus this many for each wave number (it needs more later on)
AI_INCOME_WEIGHT = 1.5          # how much the AI values +1 income compared with hurting the player
# Bubbles on the toxic ponds - they grow, float up, pop, then start again
# Places on each map's pond (screen x, y). The number is the map: 0 = Map 1, 1 = Map 2
# (change 103: the Dusty Dunes and Frozen Falls spots moved down with their maps, like Night Meadow in change 100)
POND_SPOTS = {
    0: [(740, 274), (762, 254), (760, 231), (790, 239), (825, 242), (855, 237),       # Night Meadow
        (795, 270), (775, 294), (810, 297), (845, 300), (880, 261)],
    1: [(801, 572), (831, 572), (861, 572), (891, 578), (783, 596), (813, 602), (843, 602), (873, 602), (903, 608), (759, 614)],      # Dusty Dunes (change 186: the pond moved)
    # Frozen Falls: only spots where the WHOLE bubble + ripple fits on the river (not snow, rocks or bridges)
    2: [(1044, 616), (1000, 650), (948, 599), (872, 532), (636, 422), (576, 395),
        (472, 375), (412, 358), (348, 328), (260, 298), (192, 298)],
    # The tutorial map (change 188): along its acid river, away from the bridges (made by tools/make_tutorial_map.py)
    3: [(1008, 314), (942, 318), (771, 343), (715, 365), (546, 488), (493, 527),
        (434, 556), (373, 581), (311, 604), (248, 624), (185, 642), (121, 658)],
}

# Flowing water: ripples slide along the water so it looks like it's moving
# For each map: (picture of where the water is, speed x, speed y, which way the ripples point)
FLOWING_WATER = {
    0: [("Map 1 pond.png", 0.35, 0.1, "across")],          # Night Meadow: the pond drifts slowly (still water)
    1: [("Map 2 pond.png", -0.35, 0.1, "across")],         # Dusty Dunes: the oasis drifts slowly the other way
    2: [("Map 3 river.png", 0.7, 0.35, "down-right"),     # Frozen Falls: the river flows down to the bottom-right (flipped, change 186)
        ("Map 3 waterfall.png", 0, 1.5, "down")],         # and the waterfall falls straight down, faster
    3: [("Map 4 river.png", -0.7, 0.35, "down-left")],     # The tutorial map: an acid river flowing to the bottom-left
}
# Monster paths: the waypoints (screen x, y) each monster walks between, in order, for each map.
# The first point is the entrance portal and the last point is the exit portal.
MAP_PATHS = {
    # Night Meadow: left portal -> bottom straight -> up onto the bottom-right loop, all the way round (up first)
    # -> up -> top straight -> down onto the top-left loop, all the way round (down first) -> down to the bottom portal
    # (change 100: the map now has more room at the top, so every y here moved down:
    #  new y = (old y + 111.2) x 720 / 831.2 - the top straight went from y 62 to y 150, so a Boss fits above it)
    0: [
        (20, 583), (130, 583), (840, 583), (880, 576), (902, 560), (912, 534),
        (912, 499), (910, 460), (906, 444), (896, 429), (878, 416), (856, 406),
        (830, 399), (802, 398), (774, 399), (748, 406), (726, 416), (708, 429),
        (698, 444), (694, 460), (698, 477), (708, 491), (726, 504), (748, 514),
        (774, 521), (802, 522), (830, 521),
        # leave the loop at the bottom and sweep round to the right, up into the column
        # (the column's stones go from x 1060 to 1116, so its middle is x 1088)
        (856, 517), (885, 514), (915, 508), (940, 495), (960, 477), (974, 456),
        (978, 434), (978, 218), (964, 183),
        (930, 159), (880, 150), (270, 150),
        # a wide, round corner from the top straight down onto the top-left loop
        (240, 153), (212, 164), (194, 179), (185, 199), (183, 218),
        (188, 248), (192, 274), (196, 290), (207, 306), (224, 320), (247, 330),
        (274, 336), (302, 339), (330, 336), (357, 330), (380, 320), (397, 306),
        (408, 290), (412, 274), (408, 257), (397, 242), (380, 228), (357, 218),
        (330, 212), (302, 209), (274, 211),
        # leave the loop at the top and sweep round to the left (staying high), down into the column
        # (the column's stones go from x 210 to 266, so its middle is x 238)
        (245, 213), (212, 219), (182, 231), (158, 246), (144, 263), (135, 283), (130, 304), (128, 323),
        (128, 583), (128, 692),
    ],
    # Dusty Dunes: left portal -> top-right square -> down the middle (2 crossings) -> left square -> right -> right loop -> down to the bottom portal
    # (change 103: more room at the top, like Night Meadow: new y = (old y + 82.3) x 720 / 802.3 - highest point 85 -> 150)
    1: [
        (27, 258), (40, 282), (430, 282), (600, 282), (632, 267), (636, 235),
        (636, 173), (620, 153), (590, 150), (470, 150), (440, 159), (435, 182),
        (435, 282), (435, 379), (435, 478), (425, 503), (400, 518), (250, 518),
        (232, 505), (230, 469), (230, 401), (245, 381), (270, 377), (435, 379),
        (760, 379), (800, 366), (815, 343), (815, 262), (828, 240), (850, 235),
        (950, 235), (965, 249), (968, 271), (968, 419), (955, 444), (930, 469),
        (620, 469), (600, 478), (593, 496), (594, 693),
    ],
    # Frozen Falls: top portal -> outer spiral (left bridge) -> back along the inside (middle bridge) -> S-bend (right bridge) -> right portal
    # (points every 25 pixels, measured from the map so they sit in the MIDDLE of the stones, even on the curves)
    # (change 103: more room at the top, like Night Meadow: new y = (old y + 139.2) x 720 / 859.2 - highest point 40 -> 150)
    2: [
        (272, 150), (272, 171), (271, 192), (272, 213), (282, 232), (300, 247),
        (322, 257), (346, 261), (371, 262), (396, 262), (420, 257), (444, 250),
        (468, 245), (493, 240), (515, 231), (539, 224), (563, 218), (587, 214),
        (612, 211), (637, 209), (662, 207), (687, 207), (712, 208), (737, 209),
        (762, 211), (786, 216), (810, 221), (833, 229), (857, 236), (880, 245),
        (902, 254), (923, 265), (943, 278), (960, 293), (975, 310), (988, 328),
        (999, 347), (1007, 367), (1012, 387), (1013, 408), (1012, 429), (1008, 450),
        (1000, 470), (990, 489), (978, 507), (962, 524), (944, 538), (926, 552),
        (909, 567), (892, 583), (875, 599), (856, 612), (835, 623), (812, 631),
        (788, 639), (765, 645), (740, 650), (716, 654), (691, 656), (666, 657),
        (641, 658), (616, 658), (591, 658), (566, 657), (541, 657), (516, 655),
        (491, 652), (467, 648), (442, 644), (419, 637), (396, 629), (373, 619),
        (352, 609), (333, 595), (321, 577), (319, 556), (332, 538), (354, 529),
        (379, 528), (403, 533), (426, 542), (448, 552), (470, 562), (493, 570),
        (517, 578), (541, 582), (566, 584), (591, 587), (616, 588), (641, 587),
        (665, 584), (690, 580), (713, 572), (735, 562), (758, 553), (780, 543),
        (800, 531), (817, 516), (833, 500), (849, 484), (865, 468), (872, 448),
        (874, 427), (877, 406), (874, 385), (864, 366), (850, 349), (833, 334),
        (813, 320), (792, 309), (770, 300), (746, 293), (721, 289), (697, 286),
        (672, 286), (647, 287), (623, 293), (606, 308), (604, 328), (617, 345),
        (639, 355), (663, 361), (686, 367), (708, 377), (725, 392), (732, 412),
        (726, 432), (712, 448), (694, 464), (675, 478), (656, 490), (634, 501),
        (610, 506), (585, 505), (561, 500), (539, 491), (517, 480), (498, 468),
        (478, 454), (456, 444), (432, 439), (408, 437), (383, 436), (358, 435),
        (333, 435), (308, 436), (283, 436), (258, 436), (233, 436), (208, 436),
        (183, 436), (158, 435), (133, 435), (108, 434), (83, 432), (59, 426),
        (36, 418),
    ],
    # The tutorial map (change 188), from Maddox's picture flipped left-to-right: top portal -> bridge over the acid
    # -> round the right loop -> left over the second bridge -> round the left loop (change 199: the path
    # crosses over itself as it goes into and out of each loop)
    # -> down to the exit portal on the left. Made by tools/make_tutorial_map.py (points every 25 pixels).
    # (change 195: the start portal moved up from (705, 212) to (705, 150), and the path crosses the river in a
    #  straight line, so the first bridge is straight)
    3: [
        (705, 150), (706, 175), (715, 198), (732, 217), (752, 231), (774, 242),
        (797, 253), (817, 268), (827, 290), (837, 313), (848, 335), (858, 359),
        (861, 383), (860, 408), (858, 433), (857, 458), (856, 483), (854, 508),
        (852, 533), (850, 558), (853, 583), (858, 607), (867, 630), (886, 647),
        (909, 656), (933, 662), (958, 664), (983, 661), (1007, 654), (1029, 643),
        (1047, 626), (1058, 603), (1062, 579), (1058, 554), (1048, 531), (1031, 513),
        (1009, 503), (985, 496), (960, 491), (936, 487), (911, 484), (886, 479),
        (863, 471), (838, 467), (813, 465), (788, 463), (763, 460), (738, 458),
        (714, 454), (689, 450), (664, 445), (640, 440), (616, 433), (592, 425),
        (569, 416), (545, 408), (521, 401), (497, 395), (473, 390), (448, 389),
        (423, 389), (398, 390), (373, 390), (348, 391), (323, 390), (298, 385),
        (274, 378), (252, 367), (232, 351), (216, 332), (202, 311), (191, 289),
        (184, 265), (182, 240), (187, 216), (196, 193), (212, 173), (232, 159),
        (255, 149), (279, 143), (304, 143), (329, 147), (352, 156), (374, 169),
        (390, 187), (401, 210), (407, 234), (407, 259), (401, 283), (392, 307),
        (380, 328), (364, 348), (346, 365), (325, 379), (304, 393), (283, 405),
        (261, 417), (238, 428), (215, 438), (192, 448), (170, 459), (148, 471),
        (127, 484), (105, 497), (84, 510), (63, 524), (42, 538), (26, 548),
    ],
}
PATH_SMOOTHING = 3             # how many times the corners of each path are rounded off (0 = sharp corners)
# Used if a map has no path in MAP_PATHS (so the game doesn't crash): straight across the middle
DEFAULT_PATH = [(0, 360), (1280, 360)]

# ----- Testing tools -----
# Off in the real game (main.py). dev_mode.py turns them on: the spawn-a-monster buttons and the test keys
# (X = +500 crystals, N = next wave, H = full health)
TEST_BUTTONS = False
# The spawn buttons go in a row along the bottom left: one for each monster in MONSTER_TYPES
SPAWN_BUTTON_X = 14             # where the first button starts
SPAWN_BUTTON_Y = 668            # top of the row
SPAWN_BUTTON_WIDTH = 104        # wide enough for the longest name ("Splitter")
SPAWN_BUTTON_HEIGHT = 40
SPAWN_BUTTON_GAP = 8            # space between the buttons
SPAWN_BUTTON_COLOUR = (120, 70, 160)    # purple (the Boss button is red so it stands out)
GAME_SPEEDS = [1, 2, 4]         # clicking the speed button goes 1x -> 2x -> 4x -> back to 1x
# Monster pictures (see-through PNGs, facing RIGHT) and how tall they are drawn on the map.
# Sizes are compared with a person: the path is about 44 pixels (about 1 metre) wide,
# so someone the size of an average human (about 1.75 metres) is about 76 pixels tall.
GRUNT_HEIGHT = 79               # pixels tall: the Grunt itself is 76 (an average human), plus a little space above its
                                # head in each walking frame so it isn't cut off when it bobs up (width keeps its shape)
MONSTER_FEET_OFFSET = 14        # the feet are drawn this many pixels below the path's centre line, so it stands ON the path
# Walking animations: each picture ("sprite sheet") has all the frames side by side, facing RIGHT.
# "side" = walking left or right (left is a mirror copy), "up" = seen from behind, "down" = seen from the front.
# If the up/down pictures don't exist yet, the side walk is used instead.
MONSTER_WALK_FRAMES = 16        # how many frames are in one full walk cycle (two steps)

# Every type of monster. Each one has its own folder in assets/Monsters with the same name (e.g. Monsters/Tank),
# and its pictures are named after it in small letters: tank_side.png (still picture), tank_walk_side.png,
# tank_walk_up.png and tank_walk_down.png. To add a new monster, add its folder and one line here.
#   size:   how tall it is drawn compared with the Grunt (1.6 = 1.6 times as tall)
#   stride: one full walk cycle moves it this many times its own height. It matches how far the legs swing,
#           so the foot on the ground stays still on the path instead of sliding (like a real walk)
#   speed:  pixels it moves each frame
#   health: how much damage it takes to defeat it (only tower_tester.py uses this for now)
#   fly_height: how many pixels above the path it flies (0 = walks on the path). A flying monster's
#               "walk" pictures are its flying animation (wings flapping), and one flap covers "stride"
#   slams:  True if it stops every so often to slam the ground (see SLAM_ settings below)
#   cost:   how much it is worth in crystals - the player gets "reward_rate" of this when they defeat it
MONSTER_TYPES = {
    "Grunt": {"size": 1, "stride": 0.540, "speed": 2, "health": 200, "fly_height": 0, "slams": False, "cost": 10},
    "Tank": {"size": 1.6, "stride": 0.347, "speed": 1, "health": 1000, "fly_height": 0, "slams": False, "cost": 60},
    "Flyer": {"size": 1.1, "stride": 0.6, "speed": 2.5, "health": 250, "fly_height": 30, "slams": False, "cost": 25},
    "Splitter": {"size": 1.2, "stride": 0.260, "speed": 1.5, "health": 600, "fly_height": 0, "slams": False,
                 "cost": 40},
    "Runner": {"size": 0.85, "stride": 1.025, "speed": 4, "health": 90, "fly_height": 0, "slams": False, "cost": 12},
    "Boss": {"size": 2, "stride": 0.214, "speed": 1, "health": 2000, "fly_height": 0, "slams": True, "cost": 400},
}
# Change 158: Flyer health 400 -> 250 and speed 3 -> 2.5 - with the long-range air towers now expensive (change
# 155), the Flyer waves couldn't be stopped (they crossed a tower's range in about a second). Still tougher than
# a Grunt and faster than the ground monsters, so it keeps its role.
# Change 185: monsters that look smaller walking up or down than sideways are drawn a bit bigger in those two views
VERTICAL_WALK_SCALE = {"Runner": 1.2}
# Grunt = the standard monster. Tank = very high health, slow. Flyer = flies, faster.
# Splitter = splits into Splitlings when beaten. Runner = very low health, extremely fast (gallops).
# Boss = about 2x a human, slams the ground.
# (The crystals for defeating a monster, and how much tougher monsters get each wave, depend on the
# difficulty - see "reward_rate" and "health_growth" in DIFFICULTIES)
SPLITLING_REWARD = 3            # crystals for defeating a Splitling (it isn't in MONSTER_TYPES)

# The Boss's ground slam: every so often it stops, lifts a leg and stamps it down. A shockwave spreads out
# from its foot, and the towers it reaches are stunned - they fire at half the rate they did before for a while
# (half of 1x normally, or half of the boosted rate if a Support tower is boosting them)
# Its slam pictures are boss_slam_side.png, boss_slam_up.png and boss_slam_down.png (the leg lifting up)
SLAM_FRAMES = 8                 # frames in each slam picture
SLAM_EVERY = 420                # frames of walking between slams (7 seconds)
SLAM_WIND_UP = 36               # frames it spends lifting its leg, standing still
SLAM_RECOVER = 30               # frames it stays still after stamping, before walking on
SLAM_SQUASH_FRAMES = 6          # frames it is squashed down a little as it lands (so the stamp looks heavy)
SLAM_RADIUS = 240               # pixels: how far the shockwave reaches from its foot
SHOCKWAVE_FRAMES = 30           # frames the shockwave ring takes to spread out (0.5 seconds)
SHOCKWAVE_COLOUR = (190, 110, 255)      # purple, like the flames on the Boss's claws
SLAM_STUN_TIME = 240            # frames a tower stays stunned (4 seconds)
SLAM_STUN_RATE = 0.5            # a stunned tower fires at this times the rate it did before
MONSTER_SHADOW_COLOUR = (0, 0, 0, 90)   # the see-through shadow under a flying monster
# When a Splitter is defeated it splits into smaller, weaker "Splitlings" (its own pictures, drawn smaller),
# so the player suddenly has more monsters to deal with
SPLIT_INTO = 3                  # how many Splitlings come out
SPLITLING_SIZE = 0.6            # how tall each one is, compared with the Grunt
SPLITLING_SPEED = 2.5           # quicker than the Splitter...
SPLITLING_HEALTH = 80           # ...but much weaker
SPLITLING_GAP = 45              # pixels between the Splitlings along the path (about half a body), so they don't overlap

# ----- Waves -----
# Each line is one wave: how many of each monster come out of the entrance portal (on Easy), and the special
# name shown when it starts (if it has one). On Medium there are 2x as many and on Hard 3x (the "multiplier"
# in DIFFICULTIES) - except the Boss, which is always just 1. Each type is spread out evenly through the wave.
WAVE_MONSTER_ORDER = ["Grunt", "Runner", "Tank", "Flyer", "Splitter", "Boss"]     # the order of the numbers below
WAVES = [
    # Grunt Runner Tank Flyer Splitter Boss   special name (shown when the wave starts)
    ( 5,  0,  0,  0,  0, 0, ""),    # wave 1
    ( 7,  0,  0,  0,  0, 0, ""),    # wave 2
    ( 9,  0,  0,  0,  0, 0, ""),    # wave 3
    (11,  2,  0,  0,  0, 0, "Runners appear"),    # wave 4
    (13,  3,  0,  0,  0, 0, ""),    # wave 5
    (15,  4,  0,  0,  0, 0, ""),    # wave 6
    (17,  5,  0,  0,  0, 0, ""),    # wave 7
    (19,  6,  1,  0,  0, 0, "Tanks appear"),    # wave 8
    (21,  7,  1,  0,  0, 0, ""),    # wave 9
    (19, 13,  2,  0,  0, 0, "Runner rush"),    # wave 10
    (23,  9,  2,  0,  0, 0, ""),    # wave 11
    (24, 10,  3,  2,  0, 0, "Flyers appear"),    # wave 12
    (24, 11,  3,  2,  0, 0, ""),    # wave 13
    (25, 12,  4,  3,  0, 0, ""),    # wave 14
    (25, 13,  4,  3,  0, 0, ""),    # wave 15
    (26, 14,  5,  4,  1, 0, "Splitters appear"),    # wave 16
    (26, 15,  5,  4,  1, 0, ""),    # wave 17
    (27, 16,  6,  5,  2, 0, ""),    # wave 18
    (27, 17,  6,  5,  2, 0, ""),    # wave 19
    (17, 14, 12,  5,  2, 0, "Tank wall"),    # wave 20
    (28, 19,  7,  6,  3, 0, ""),    # wave 21
    (29, 20,  8,  7,  4, 0, ""),    # wave 22
    (29, 21,  8,  7,  4, 0, ""),    # wave 23
    (30, 22,  9,  8,  5, 0, ""),    # wave 24
    (22, 15,  9,  9,  4, 1, "Mini-boss"),    # wave 25
    (31, 24, 10,  9,  6, 0, ""),    # wave 26
    (31, 25, 10,  9,  6, 0, ""),    # wave 27
    (32, 26, 11, 10,  7, 0, ""),    # wave 28
    (32, 27, 11, 10,  7, 0, ""),    # wave 29
    (30, 25, 11, 20,  7, 0, "Flyer swarm"),    # wave 30
    (33, 29, 12, 11,  8, 0, ""),    # wave 31
    (32, 30, 13, 12,  9, 0, ""),    # wave 32
    (32, 30, 13, 12,  9, 0, ""),    # wave 33
    (31, 30, 14, 13, 10, 0, ""),    # wave 34
    (26, 25, 12, 11, 18, 0, "Splitter swarm"),    # wave 35
    (30, 30, 15, 14, 11, 0, ""),    # wave 36
    (30, 30, 15, 14, 11, 0, ""),    # wave 37
    (29, 30, 16, 15, 12, 0, ""),    # wave 38
    (29, 30, 16, 15, 12, 0, ""),    # wave 39
    (30, 22, 18, 18, 15, 1, "Mini-boss"),    # wave 40
    (28, 30, 17, 16, 13, 0, ""),    # wave 41
    (27, 30, 18, 17, 14, 0, ""),    # wave 42
    (27, 30, 18, 17, 14, 0, ""),    # wave 43
    (26, 30, 19, 18, 15, 0, ""),    # wave 44
    (34, 26, 21, 21, 17, 0, "Everything rush"),    # wave 45
    (25, 30, 20, 19, 16, 0, ""),    # wave 46
    (25, 30, 20, 19, 16, 0, ""),    # wave 47
    (24, 30, 21, 20, 17, 0, ""),    # wave 48
    (24, 30, 21, 20, 17, 0, ""),    # wave 49
    (20, 20, 15, 15, 15, 1, "Final boss"),    # wave 50
]
def get_wave_list(difficulty):
    """Change 246: the waves for one difficulty - the first "waves" lines of WAVES (Easy 25, Medium 40, Hard 50).
    The last wave of every game is the "Final boss" wave (waves 25 and 40 already have a Boss in them, they were
    called "Mini-boss"). Validation: an unknown difficulty gets all the waves."""
    count = len(WAVES)
    if difficulty in DIFFICULTIES:
        count = DIFFICULTIES[difficulty]["waves"]
    chosen = []
    for number in range(count):
        chosen.append(WAVES[number])
    last = chosen[count - 1]
    chosen[count - 1] = last[:len(WAVE_MONSTER_ORDER)] + ("Final boss",)
    return chosen


def get_wave_total(difficulty):
    """How many waves a game on this difficulty has (50 if the difficulty isn't known)."""
    if difficulty in DIFFICULTIES:
        return DIFFICULTIES[difficulty]["waves"]
    return len(WAVES)


# Income: when a wave is over, every side gets crystals to spend on more defences (the bigger waves later on
# pay more, so you can keep up with them)
# (change 143: how much is paid is now different for each difficulty - see "income_base" and "income_growth" in
# DIFFICULTIES near the top of this file. It used to be 150 + 8 x the wave number on every difficulty.)
INCOME_MESSAGE_FRAMES = 150     # how long "Wave 3 complete! +130 crystals" shows (2.5 seconds)
SPAWN_GAP = 40                  # frames between monsters coming out (on Easy) - divided by the multiplier,
                                # so a Hard wave (3x the monsters) comes out 3x as fast and takes the same time
# Change 158: warm-up waves - on Medium and Hard the extra monsters build up over the first waves: wave 1 has the
# same number as Easy, then each wave adds this much to the multiplier until it reaches the difficulty's own
# (Medium reaches 2x in wave 3, Hard reaches 3x in wave 5)
WARM_UP_STEP = 0.5
WAVE_BANNER_FRAMES = 150        # how long "Wave 4 - Runners appear!" shows in the middle of the screen (2.5 s)
WAVE_BUTTON = (1050, 660, 150, 46)      # x, y, width, height of the "Start Wave" button (left of the speed button)
# When a monster turns (e.g. from walking right to walking up), the old view fades out over the new one
# for this many frames (12 frames = 0.2 seconds), so it doesn't suddenly swap pictures
TURN_BLEND_FRAMES = 12

# Portals: where each one is on the screen (measured from the green ring round each hole),
# so the glow and sparks are drawn exactly on top of it
# (centre x, centre y, width, height, "out" = monsters come out / "in" = monsters go in)
# (change 103: Dusty Dunes and Frozen Falls portals moved down with their maps - heights squashed the same amount)
PORTALS = {
    0: [(36, 541, 67, 74, "out"), (129, 689, 84, 29, "in")],        # Night Meadow: left -> bottom (change 230: the left portal is the round one from Frozen Falls)
    1: [(25, 243, 45, 76, "out"), (593, 688, 88, 31, "in")],        # Dusty Dunes: left -> bottom
    2: [(278, 148, 59, 62, "out"), (36, 397, 67, 74, "in")],      # Frozen Falls: top -> right
    3: [(705, 150, 48, 70, "out"), (26, 548, 48, 66, "in")],        # The tutorial map: top -> bottom left
    #   (change 195: the start portal moved up from y 212, and is a tall oval now, not a circle)
}
PORTAL_SPARKS = 12              # sparks swirling round each portal
PORTAL_GLOW_COLOUR = (90, 255, 90)
PORTAL_SPARK_COLOURS = [(210, 255, 170), (140, 245, 100), (70, 200, 60)]   # bright -> dark

RIPPLE_TILE_SIZE = 96       # size of the square ripple pattern that is repeated across the water
WATER_PIECE_SIZE = 64       # change 192: the water is drawn in squares this big, missing out the ones with no water
RIPPLE_COUNT = 14           # how many ripples are in one square
RIPPLE_COLOUR = (190, 255, 140, 170)   # light toxic green, a bit see-through
NUMBER_OF_BUBBLES = 3
BUBBLE_GROW_FRAMES = 45     # growing on the surface: small -> medium -> big
BUBBLE_RISE_FRAMES = 40     # floating up into the air
BUBBLE_POP_FRAMES = 12      # popping
BUBBLE_RISE_HEIGHT = 18     # how many pixels it floats up
BUBBLE_PIXEL = 3            # size of one "art pixel", so the bubbles look pixelated

# Pixel-art pictures for the bubble: each letter is one art pixel, "." = see-through
BUBBLE_PICTURES = {
    "small":  [".#.",
               "#L#",
               ".#."],
    "medium": [".##.",
               "#Wl#",
               "#lk#",
               ".##."],
    "big":    [".###.",
               "#WLl#",
               "#Lll#",
               "#llk#",
               ".###."],
    "ripple": [".rrrrr.",
               "r.....r",
               ".rrrrr."],
    "pop_1":  [".ooo.",
               "o...o",
               "o...o",
               "o...o",
               ".ooo."],
    "pop_2":  ["o.....o",
               ".......",
               "...o...",
               ".o...o.",
               "...o...",
               ".......",
               "o.....o"],
}
BUBBLE_COLOURS = {"#": (26, 66, 20), "l": (120, 212, 62), "k": (78, 160, 44), "L": (176, 242, 110),
                  "W": (236, 255, 210), "r": (36, 100, 26), "o": (190, 255, 140)}

# ----- Towers (the defences) -----
METRE = 15                      # 1 metre = 15 pixels on the screen
BASE_RADIUS = 24                # size of a tower's round base (used when placing it)
PATH_RADIUS = 16                # size of spikes / barriers (used when placing them)
MENU_WIDTH = 180                # width of the side menu
HUD_HEIGHT = 50                 # height of the HUD row at the top (nothing can be placed under it)
RANGE_GREY = (170, 170, 170)    # colour of the range circle
PARTS_DIR = os.path.join(TURRETS_DIR, "Parts")

TURN_SPEED = 6                  # degrees a gun can turn each frame while aiming
IDLE_TURN_SPEED = 0.6           # degrees each frame while scanning (no monster in range)
AIM_TOLERANCE = 10              # only fire when the gun is within 10 degrees of the target
FLASH_TIME = 6                  # frames the firing picture and bullet line stay on screen
RECOIL = 3                      # pixels a gun kicks back when it fires

# Every defence. Range is in metres, fire_delay is frames between shots (60 frames = 1 second).
# (Change 125: every range was made 1.5x bigger. Change 133: every damage was made about 1.5x bigger.)
# Change 155: every defence costs more (a tester reached wave 25 and then didn't need to do anything). The start
# crystals (DIFFICULTIES) only buy the basic towers - Standard, Splash, Slowing - and spikes / barriers. Poison,
# Support and Sniper cost more than you start with, so they have to be saved up for.
# Change 173: more damage for the other towers (the Sniper's 60 made them feel weak): Standard 15 -> 20,
# Splash 28 -> 34, Slowing 8 -> 12, Poison 5 -> 8.
# Change 151: the Sniper costs the most (was 200) - it could be bought straight away in wave 1.
# Change 153: Slowing, Poison and Splash made stronger so they are worth using (they were rarely picked):
#   Splash damage 22 -> 28 (and a bigger explosion, SPLASH_RADIUS), Slowing damage 5 -> 8 and range 7.5 -> 8.5
#   (and it slows for longer, SLOW_TIME), Poison damage 3 -> 5 (and its poison hurts more, POISON_TICK_DAMAGE
#   and POISON_PERCENT, so it is good against tanky monsters even in late waves)
TOWER_TYPES = {
    "Standard": {"cost": 65, "range": 10, "damage": 20, "fire_delay": 30, "targets": "Ground",
                 "placed_on": "ground", "shot_colour": (255, 170, 40),
                 "description": "Basic single-target tower. Cheap, so it's a good first defence."},
    "Splash": {"cost": 160, "range": 8, "damage": 34, "fire_delay": 60, "targets": "Ground & Air",
               "placed_on": "ground", "shot_colour": (255, 110, 30),
               "description": "Explodes on impact, damaging groups of monsters at once."},
    "Slowing": {"cost": 90, "range": 8.5, "damage": 12, "fire_delay": 45, "targets": "Ground",
                "placed_on": "ground", "shot_colour": (120, 210, 255),
                "description": "Low damage, but freezes ground monsters so they move at half speed."},
    "Poison": {"cost": 450, "range": 9, "damage": 8, "fire_delay": 60, "targets": "Ground & Air",
               "placed_on": "ground", "shot_colour": (120, 230, 60),
               "description": "Poisons monsters so they keep losing health. Great against tanky ones."},
    "Sniper": {"cost": 650, "range": 15, "damage": 60, "fire_delay": 60, "targets": "Ground & Air",
               "placed_on": "ground", "shot_colour": YELLOW,
               "description": "Powerful long-range shots that can hit from across the map."},
    "Support": {"cost": 500, "range": 7.5, "damage": 0, "fire_delay": 0, "targets": "Towers",
                "placed_on": "ground", "shot_colour": YELLOW,
                "description": "Doesn't attack. Towers in its range fire 25% faster and reach 10% further."},
    "Spikes": {"cost": 35, "range": 0, "damage": 22, "fire_delay": 0, "targets": "Ground",
               "placed_on": "path", "shot_colour": WHITE,
               "description": "Placed on the path. Hurts monsters that walk over it, gone after 10."},
    "Barrier": {"cost": 70, "range": 0, "damage": 0, "fire_delay": 0, "targets": "Ground",
                "placed_on": "path", "shot_colour": WHITE,
                "description": "Placed on the path. Blocks monsters until they break through it."},
    # Change 150: only in your loadout after buying it in the Store (see SHOP_ITEMS). It doesn't attack.
    "Mine": {"cost": 300, "range": 0, "damage": 0, "fire_delay": 0, "targets": "Nothing",
             "placed_on": "ground", "shot_colour": (150, 220, 255),
             "description": "Doesn't attack. Digs up crystals at the end of every wave."},
}
MENU_ORDER = ["Standard", "Splash", "Slowing", "Poison", "Sniper", "Support", "Spikes", "Barrier"]

# Upgrades (change 142): every tower has 2 upgrade PATHS (the 2 buttons in the box that opens when you click
# the tower) and each path has 2 TIERS, bought in order - tier 1 first, then tier 2. The boxes next to each
# button show how many tiers of that path are bought (grey = not yet, green = bought). Tier 2 costs more and
# needs tier 1 first, so a fully upgraded tower is a big investment.
#   TOWER_UPGRADES[kind][path][tier] is one upgrade (path and tier are 0 or 1)
#   effect: what it improves - "range" (reach), "speed" (fires faster), "damage", "splash" (explosion size),
#           "effect" (how long the slow or poison lasts), "boost" (how much a Support tower speeds others up)
#   amount: how much: 1.25 = 25% more. Two upgrades that improve the same thing multiply together.
#           (for "boost" it is how many times faster boosted towers fire)
# Change 172: every upgrade is weaker again (towers became too strong when upgraded). The Support tower's
# Bass Boost (+30% reach), Surround Sound and Max Volume were liked and are unchanged.
# Change 152: the tier 2 upgrades were too strong (a fully upgraded tower was 3-7x as strong as a new one), so
# they now give +30% (was +50-60%). Change 155: every upgrade costs more, in line with the dearer towers.
TOWER_UPGRADES = {
    "Standard": [[{"name": "Long Barrel", "cost": 90, "effect": "range", "amount": 1.15,
                   "description": "Shoots 15% further"},
                  {"name": "Hardened Bullets", "cost": 220, "effect": "damage", "amount": 1.2,
                   "description": "Bullets do 20% more damage"}],
                 [{"name": "Rapid Fire", "cost": 135, "effect": "speed", "amount": 1.25,
                   "description": "Fires 25% faster"},
                  {"name": "Gatling Gun", "cost": 300, "effect": "speed", "amount": 1.2,
                   "description": "Fires another 20% faster"}]],
    "Splash": [[{"name": "Bigger Blast", "cost": 150, "effect": "splash", "amount": 1.35,
                 "description": "Explosions are 35% bigger"},
                {"name": "Long Range Mortar", "cost": 260, "effect": "range", "amount": 1.15,
                 "description": "Shoots 15% further"}],
               [{"name": "Heavy Shells", "cost": 220, "effect": "damage", "amount": 1.35,
                 "description": "Explosions do 35% more damage"},
                {"name": "Mega Shells", "cost": 420, "effect": "damage", "amount": 1.2,
                 "description": "Explosions do another 20% more"}]],
    "Slowing": [[{"name": "Deep Freeze", "cost": 100, "effect": "effect", "amount": 1.5,
                  "description": "Monsters stay slowed 50% longer"},
                 {"name": "Ice Storm", "cost": 220, "effect": "speed", "amount": 1.2,
                  "description": "Fires 20% faster"}],
                [{"name": "Frost Reach", "cost": 90, "effect": "range", "amount": 1.2,
                  "description": "Reaches 20% further"},
                 {"name": "Frostbite", "cost": 200, "effect": "damage", "amount": 1.3,
                  "description": "Ice shots do 30% more damage"}]],
    "Poison": [[{"name": "Strong Toxin", "cost": 250, "effect": "damage", "amount": 1.5,
                 "description": "Darts and poison do 50% more damage"},
                {"name": "Deadly Toxin", "cost": 450, "effect": "damage", "amount": 1.2,
                 "description": "Darts and poison do 20% more again"}],
               [{"name": "Lingering Poison", "cost": 200, "effect": "effect", "amount": 1.5,
                 "description": "Poison lasts 50% longer"},
                {"name": "Quick Darts", "cost": 400, "effect": "speed", "amount": 1.2,
                 "description": "Fires 20% faster"}]],
    "Sniper": [[{"name": "Armour Piercing", "cost": 400, "effect": "damage", "amount": 1.4,
                 "description": "Shots do 40% more damage"},
                {"name": "Deadly Aim", "cost": 750, "effect": "damage", "amount": 1.2,
                 "description": "Shots do another 20% more"}],
               [{"name": "Quick Reload", "cost": 380, "effect": "speed", "amount": 1.3,
                 "description": "Fires 30% faster"},
                {"name": "Semi-Auto", "cost": 700, "effect": "speed", "amount": 1.2,
                 "description": "Fires another 20% faster"}]],
    "Support": [[{"name": "Bass Boost", "cost": 250, "effect": "range", "amount": 1.3,
                  "description": "Boosts towers 30% further away"},
                 {"name": "Surround Sound", "cost": 400, "effect": "range", "amount": 1.15,
                  "description": "Boosts towers 15% further again"}],
                [{"name": "Overdrive", "cost": 400, "effect": "boost", "amount": 1.5,
                  "description": "Boosted towers fire 50% faster"},
                 {"name": "Max Volume", "cost": 700, "effect": "boost", "amount": 1.1,
                  "description": "Boosted towers fire 84% faster"}]],
    "Mine": [[{"name": "Bigger Drill", "cost": 200, "effect": "income", "amount": 1.5,
               "description": "Digs up 50% more crystals"},
              {"name": "Diamond Drill", "cost": 400, "effect": "income", "amount": 1.3,
               "description": "Digs up another 30% more"}],
             [{"name": "Night Shift", "cost": 180, "effect": "income", "amount": 1.25,
               "description": "Digs up 25% more crystals"},
              {"name": "Mine Carts", "cost": 350, "effect": "income", "amount": 1.2,
               "description": "Digs up another 20% more"}]],
}
UPGRADE_TIERS = 2

# ---------- The Crystal Mine, the Store and your loadout (change 150) ----------
MINE_INCOME = 40                # crystals a Crystal Mine digs up at the end of every wave (more with upgrades)
# Things to buy in the Store with coins. Coins are earned by playing: COINS_PER_WAVE for every wave you get
# through in a game, plus COINS_WIN_BONUS for winning. They are saved in SAVE_FILE.
SHOP_ITEMS = {"Mine": {"title": "Crystal Mine", "price": 150,
                       "lines": ["A second way to earn crystals:", "+40 crystals after every wave,",
                                 "more with its upgrades.", "Doesn't attack - it pays for", "itself after a few waves."]}}
COINS_PER_WAVE = 3
COINS_WIN_BONUS = 50
# The loadout: the defences you take into a game (the cards in the build menu, keys 1-8). TOWER_SLOTS towers you
# choose in the Store, plus Spikes and the Barrier, which are always in it and can't be swapped out.
TOWER_SLOTS = 6
DEFAULT_LOADOUT = ["Standard", "Splash", "Slowing", "Poison", "Sniper", "Support"]
FIXED_LOADOUT = ["Spikes", "Barrier"]
STORE_MESSAGE_FRAMES = 180      # how long a message in the Store shows (3 seconds)               # tiers in each upgrade path (the number of boxes next to each upgrade button)
# Pixel-art look for the towers (change 132): every tower picture except the Sniper's (which is already drawn
# that way) is rebuilt on a grid of PIXEL_BLOCK x PIXEL_BLOCK "art pixels" with hard edges, and each colour is
# rounded to the nearest PIXEL_SHADES, so fewer shades are used. The picture files themselves are not changed.
PIXEL_ART_TOWERS = True         # False = use the pictures exactly as they are
PIXEL_BLOCK = 2
PIXEL_SHADES = 20
SELL_RATE = 0.7                 # selling a defence gives back 70% of everything spent on it (upgrades too)
SUPPORT_BOOST = 1 / 0.75        # a Support tower makes towers near it fire 1.33x as fast (frames between shots x 0.75)

# How slowed and poisoned monsters look (change 135): an icy blue / pulsing green tint, ice sparkles circling a
# slowed monster and bubbles rising off a poisoned one
SLOW_TINT = (110, 190, 255)
POISON_TINT = (120, 235, 60)
ICE_SPARKLES = 4
POISON_BUBBLES = 3
SLOW_TIME = 180                 # frames a monster stays slowed (3 seconds - change 153: was 2)
POISON_TIME = 180               # frames a monster stays poisoned (3 seconds)
POISON_TICK = 15                # poison hurts every 15 frames...
POISON_TICK_DAMAGE = 2          # ...this much (change 153: was 1)...
POISON_PERCENT = 0.004          # ...plus 0.4% of the monster's full health, so it still matters against tough
                                # monsters in late waves (a 3000-health Tank loses 14 every tick)
SPLASH_RADIUS = 40              # size of the splash explosion (change 153: was 30)
SPLASH_AIR_BONUS = 2            # change 153: Splash explosions do 2x damage to Flyers (it's the anti-air tower)
SPIKE_USES = 10                 # spikes disappear after 10 monsters
# Spikes can go anywhere on the path, even on top of other spikes (change 156 - they used to snap onto a pile,
# change 139). A monster is hurt by every spike it walks over, so 5 overlapping spikes do 5 spikes' damage (and
# each of them uses up 1 of its uses).
SPIKE_TOUCH_DISTANCE = 26       # a monster this close to a spike's middle is standing on it
BARRIER_HEALTH = 600             # change 237: buffed (was 300), so it holds monsters back twice as long
# Change 183: the barrier doesn't hurt monsters (change 180 was undone). When monsters attack it, it rattles and
# shows claw slashes and sparks (from whichever side they hit it) for this many frames.
BARRIER_HIT_FRAMES = 12
BARRIER_FLAT_SCALE = 1.3        # the flat barrier picture (up/down paths) is drawn this much bigger so its poles reach the grass
# (each monster's own health is in MONSTER_TYPES in settings.py)

# The colours of the ground towers can be built on, for each map. These are the most common colours of each
# map's ground (measured from the maps, after blurring them so small details don't matter), including the darker
# ground in the shade next to the path and the lighter patches: (colour, how different a pixel's red/green/blue
# can be from it and still count)
GROUND_TOLERANCE = (22, 22, 22, 255)
# Change 248: flat stones that stand in the water but look like good places for a tower. Towers keep away from the
# water, so these are put back as ground: map number: [(x, y of the middle of the stone), ...]. A tower built on one
# stands with its middle on the stone (the circle is a little bigger than the stone, so the base fits).
STONE_SPOTS = {
    2: [(185, 278), (228, 305), (292, 332), (585, 425), (745, 495), (990, 617)],        # Frozen Falls: stones in the river
}
STONE_SPOT_RADIUS = 34          # the size of the circle of ground put back round the middle of each stone (a tower's base is 24)
GROUND_COLOURS = {
    0: [((84, 96, 36), GROUND_TOLERANCE), ((60, 72, 24), GROUND_TOLERANCE),          # Night Meadow: grass
        ((60, 60, 24), GROUND_TOLERANCE), ((48, 60, 24), GROUND_TOLERANCE),          #   (darker grass)
        ((72, 72, 24), GROUND_TOLERANCE), ((96, 108, 36), GROUND_TOLERANCE),
        ((100, 120, 54), GROUND_TOLERANCE)],                                         #   (lighter grass)
    1: [((144, 108, 60), GROUND_TOLERANCE), ((132, 96, 60), GROUND_TOLERANCE),       # Dusty Dunes: sand
        ((156, 120, 72), GROUND_TOLERANCE), ((120, 84, 48), GROUND_TOLERANCE),       #   (darker sand by the path)
        ((168, 120, 72), GROUND_TOLERANCE), ((168, 132, 72), GROUND_TOLERANCE),
        ((178, 135, 80), GROUND_TOLERANCE)],                                         #   (lighter sand)
    2: [((96, 108, 144), GROUND_TOLERANCE), ((84, 96, 120), GROUND_TOLERANCE),       # Frozen Falls: snow
        ((96, 108, 132), GROUND_TOLERANCE), ((72, 84, 108), GROUND_TOLERANCE),       #   (snow in the shade)
        ((108, 120, 156), GROUND_TOLERANCE), ((120, 132, 156), GROUND_TOLERANCE),
        ((138, 146, 168), GROUND_TOLERANCE)],                                        #   (lighter snow)
    3: [((48, 48, 24), GROUND_TOLERANCE), ((60, 60, 36), GROUND_TOLERANCE),         # The tutorial map: dead grass
        ((72, 72, 36), GROUND_TOLERANCE), ((60, 48, 36), GROUND_TOLERANCE)],         #   (and bare earth)
}
# The path is worked out from the monsters' waypoints (not its colour), so it is exactly where they walk
PATH_WIDTH = 44                 # how wide the stone path is (spikes and barriers go inside this)
SMALL_PATCH = 1800              # change 242: patches of non-ground smaller than this (pixels) can be built on
PATH_CLEARANCE = 2              # towers can go right up to the path (just 2 pixels away from its edge)
PATH_SIDE_RING = 18             # the ground this far out from the edge of the path always counts as buildable
                                # (it is in the path's shadow, so its colour is darker than the rest of the ground)
PORTAL_CLEARANCE = 20           # and this far away from a portal
WATER_CLEARANCE = 10            # and this far away from water (ponds, the river)
GROUND_NEEDED = 0.85            # how much of a tower's base has to be on ground (change 136: was 0.95, which
                                # stopped towers whenever the edge of the base touched the path's edge, a pond rim
                                # or a small rock - now the edge can overlap a little (about 7 pixels), but a tower
                                # still can't go on the path, in water, or on trees, cacti, crystals or big rocks)

# Where things are in the Sniper's watchtower picture (sniper_tower.png)
SNIPER_GROUND_X = 39            # middle of the stone base (the point that stands on the map)
SNIPER_GROUND_Y = 116
SNIPER_RIFLE_HEIGHT = 93        # the rifle turns on its mount this far above the ground point
SNIPER_BARREL_LENGTH = 42       # from the rifle's turning point to the end of the barrel
# Where you click to choose a tower (change 149: smaller, so towers built close together don't cover each other)
TOWER_CLICK_RADIUS = 20         # a circle around the middle of the tower (was 34)
SNIPER_CLICK_WIDTH = 32         # the Sniper: the bottom part of its watchtower (was the whole 60 x 131 picture)
SNIPER_CLICK_HEIGHT = 56


# ---------- Game feel, hero powers, achievements and saving (change 131) ----------
# Change 207: the announcement after the loading screen, and the Feedback box in Settings
ANNOUNCEMENT_WAIT_SECONDS = 0       # how long before it can be skipped (the copy shared with friends uses 3)
LONGEST_MESSAGE = 500               # the most characters in one feedback message
FEEDBACK_ADDRESS_FILE = os.path.join(BASE_DIR, "feedback_address.txt")   # the Formspree form address is in here
UNSENT_NAME = "feedback_not_sent.txt"       # messages that couldn't be sent are kept in this file

SAVE_FILE = os.path.join(BASE_DIR, "save_data.json")      # achievements and best waves are saved here
ART_PIXEL = 3                   # each "art pixel" of the little pixel-art icons is 3x3 screen pixels
MAX_PARTICLES = 700             # never more than this many particles on one side (so it can't slow down)
HIT_FLASH_FRAMES = 5            # a monster flashes white for this many frames when it is hit
SHAKE_FADE = 0.85               # screen shake gets this much smaller every frame
WAVE_COUNTDOWN = 20 * FPS       # after wave 1, the next wave starts by itself after 20 seconds...
EARLY_BONUS_PER_SECOND = 2      # ...or start it early for 2 crystals for every second left
LOW_HEALTH = 30                 # at or below this health a heartbeat plays (change 146: no more red edges)
COMBO_TIME = 90                 # defeat another monster within 1.5 seconds to keep a combo going
METEOR_RADIUS = 90              # Meteor Strike: how big the explosion is...
METEOR_DAMAGE = 300             # ...how much damage it does to every monster in it...
METEOR_FALL_FRAMES = 40         # ...how long the meteor takes to fall...
METEOR_COOLDOWN = 45 * FPS      # ...and how long until it can be used again
FROST_TIME = 240                # Frost Nova: slows every monster on the map for 4 seconds
FROST_COOLDOWN = 60 * FPS
BOUNTY_TIME = 10 * FPS          # Bounty: double crystals for defeating monsters for 10 seconds
BOUNTY_COOLDOWN = 90 * FPS
# Change 148: the cooldowns are the same, but each hero power can only be used this many times in a game, so
# they are saved for when they're really needed instead of being used every time they recharge
ABILITY_MAX_USES = 3
ARROW_PIXEL = 6                 # change 168: each square of the bouncing START arrow is this many pixels
MUSIC_CHANNELS = 12              # change 176: channels 0-11 are only for the music (3 main loops, 4 wave layers, 5 Support layers)
WAVES_PER_MUSIC_LEVEL = 10      # change 176: the music gets another layer every 10 waves
# ---------- The tutorial (change 178) ----------
# 10 waves that can't be lost, on the tutorial map. The first 5 waves are guided (the screen goes grey except where
# you have to click); the last 5 are yours to play. The monsters in each wave: Grunt, Runner, Tank, Flyer, Splitter, Boss.
TUTORIAL_MAP = 3                # the map number the tutorial is played on (change 188: its own map, "Map 4.png")
CHOOSABLE_MAPS = 3              # change 188: only the first 3 maps are on the map select screen (the 4th is the tutorial's)
TUTORIAL_WAVES = [(3, 0, 0, 0, 0, 0, ""), (4, 0, 0, 0, 0, 0, ""), (5, 0, 0, 0, 0, 0, ""), (5, 2, 0, 0, 0, 0, "Runners appear"),
                  (4, 2, 0, 1, 0, 0, "A Flyer!"), (6, 2, 0, 0, 0, 0, ""), (6, 3, 1, 0, 0, 0, "A Tank!"),
                  (7, 3, 1, 2, 0, 0, ""), (8, 4, 2, 2, 1, 0, "A Splitter!"), (6, 3, 2, 2, 1, 1, "The Boss!")]
# Where the tutorial tells you to build (x, y) on the tutorial map - checked to be free ground / on the path
TUTORIAL_SPOTS = {"Standard": (935, 410), "Splash": (936, 572), "Spikes": (859, 422)}
# (change 188, for the new tutorial map: the Standard tower on the grass by the path just after the first bridge,
#  the Splash tower in the middle of the right-hand circle, and the Spikes on the path between them)
TUTORIAL_START_CRYSTALS = 500   # enough to place everything the tutorial asks for
# Change 196: the tutorial's message box turns see-through after a few seconds (longer for longer messages)
TUTORIAL_BOX_SOLID_FRAMES = 180         # 3 seconds...
TUTORIAL_BOX_FRAMES_PER_LINE = 90       # ...plus 1.5 seconds for every line of writing
TUTORIAL_BOX_FADED_ALPHA = 60           # how solid it is when faded (255 = solid)
START_ARROW_ALONG = 90                  # how far along the path (pixels) the START arrow sits
TUTORIAL_MIN_HEALTH = 30        # the tutorial can't be lost: health never goes below this
TUTORIAL_POPUP_HEIGHT = 265     # change 190: the tutorial question's box (tall enough for the tick box)
TUTORIAL_COINS = 60             # coins for the Store for finishing the tutorial (once)
TUTORIAL_QUOTES = ["Well done, monster hunter! Now it's your turn...",
                   "You've got what it takes. The real monsters are waiting - go and show them!",
                   "Great defending! Every expert started exactly here. Now go and win on your own!"]
HISTORY_LENGTH = 10             # change 175: how many past games the History screen remembers
MAP_LAYOUT = 2                  # change 186: goes up whenever the maps change, so old saved games (with towers in the old places) are dropped
SAVE_SLOTS = 3                  # change 174: saved games for each map
# What each hero power says when you hover over its button (change 167)
ABILITY_INFO = {"Meteor Strike": ["Click where it lands: a big explosion", "that hurts every monster in it."],
                "Frost Nova": ["Slows every monster on the map", "for 4 seconds."],
                "Bounty": ["Monsters give DOUBLE crystals", "for 10 seconds."]}
TARGET_MODES = ["First", "Last", "Strongest", "Closest"]

# Colours of the letters used in the pixel-art pictures below ("." = see-through)
ART_COLOURS = {"k": (22, 14, 30), "w": (255, 255, 255), "r": (230, 50, 60), "R": (140, 20, 40),
               "y": (255, 214, 64), "Y": (214, 140, 30), "o": (255, 130, 40), "b": (150, 220, 255),
               "B": (60, 130, 230), "g": (120, 230, 80), "G": (40, 130, 50), "p": (190, 110, 255),
               "e": (150, 150, 160), "E": (80, 80, 92), "c": (255, 240, 200),
               "n": (150, 100, 50), "N": (95, 60, 30)}

HEART_ART = [".kk.kk.",
             "krrkrrk",
             "krwrrrk",
             "krrrrrk",
             ".krrRk.",
             "..kRk..",
             "...k..."]
SKULL_ART = ["..kkkkk..",
             ".kwwwwwk.",
             "kwwwwwwwk",
             "kwkkwkkwk",
             "kwkkwkkwk",
             "kwwwkwwwk",
             ".kwwwwwk.",
             "..kwkwk..",
             "..kkkkk.."]
STAR_ART = ["....k....",
            "...kyk...",
            "kkkkyykkk",
            "kyyyyyyyk",
            ".kyyyyyk.",
            ".kyyYyyk.",
            "kyyk.kyyk",
            "kkk...kkk"]
EMPTY_STAR_ART = ["....k....",
                  "...kEk...",
                  "kkkkEEkkk",
                  "kEEEEEEEk",
                  ".kEEEEEk.",
                  ".kEEEEEk.",
                  "kEEk.kEEk",
                  "kkk...kkk"]
METEOR_ART = ["y........",
              ".yo......",
              "..oo.....",
              "...orkk..",
              "....kEEk.",
              "...kEeEEk",
              "...kEEEek",
              "....kEEk.",
              ".....kk.."]
SNOWFLAKE_ART = ["....b....",
                 ".b..b..b.",
                 "..b.b.b..",
                 "...bbb...",
                 "bbbbwbbbb",
                 "...bbb...",
                 "..b.b.b..",
                 ".b..b..b.",
                 "....b...."]
COIN_ART = ["..kkkk..",                    # a coin (the Store's money, change 150)
            ".kyyyyk.",
            "kyywyyYk",
            "kywyyyYk",
            "kyyyyyYk",
            "kyyyyYYk",
            ".kYYYYk.",
            "..kkkk.."]
MINE_ART = ["......k...kk.....",          # the Crystal Mine (change 150): crystals poking out of a rock
            ".....kbk.kwbk....",          # with a wooden doorway
            "....kbwBkkbBk.k..",
            "....kbBBkkbBBkbk.",
            "..kkkBBBkkBBBkBk.",
            ".kEeeekkkkkkkeEk.",
            ".kEeeknnnnnnnkeEk",
            "kEeeekNkkkkkNkeek",
            "kEeEeknkNNNknkeEk",
            "kEeeeknkNNNknkeek",
            "kEEeeknkNNNknkEEk",
            "kEEEEknkNNNknkEEk",
            "kkkkkkkkkkkkkkkkk"]
BAG_ART = ["...kkk...",
           "....k....",
           "...kyk...",
           "..kyyyk..",
           ".kyyYyyk.",
           "kyyYyYyyk",
           "kyyyYyyyk",
           "kyyyyyyyk",
           ".kkkkkkk."]
TROPHY_ART = [".kkkkkkk.",
              "kkyyyyykk",
              "k.kyyyk.k",
              ".kkyyykk.",
              "...kyk...",
              "...kyk...",
              "...kyk...",
              "..kyyyk..",
              "..kkkkk.."]
CURSOR_ART = ["k..........",
              "kk.........",
              "kwk........",
              "kwwk.......",
              "kwwwk......",
              "kwwwwk.....",
              "kwwwwwk....",
              "kwwwwwwk...",
              "kwwwwwwwk..",
              "kwwwwwkkkk.",
              "kwwkwwk....",
              "kwk.kwwk...",
              "kk..kwwk...",
              "k....kwwk..",
              ".....kwwk..",
              "......kk..."]

# What the Almanac says about each monster (from Maddox's monster designs)
MONSTER_NOTES = {"Grunt": "The main horde. Comes in big numbers to swamp your defences.",
                 "Tank": "Huge health and slow. A meat shield for the monsters behind it.",
                 "Flyer": "Flies over spikes and barriers. Only towers that hit Air can reach it.",
                 "Splitter": "Splits into 3 quick Splitlings when it is beaten.",
                 "Runner": "Very weak but extremely fast. Slips past slow defences.",
                 "Boss": "Massive. Stamps the ground and stuns towers near it."}

# Achievements: (id, name, what you have to do)
ACHIEVEMENTS = [("tutorial", "Student of Mayhem", "Complete the tutorial"),
                ("monster_mash", "Monster Mash", "Defeat your first monster"),
                ("pest_control", "Pest Control", "Defeat 100 monsters in one game"),
                ("giant_slayer", "Giant Slayer", "Defeat a Boss"),
                ("not_today", "Not Today!", "Beat a wave without losing health"),
                ("fully_loaded", "Fully Loaded", "Buy every upgrade on one tower"),
                ("architect", "Architect", "Have 10 towers at once"),
                ("hoarder", "Crystal Hoarder", "Save up 1000 crystals"),
                ("early_bird", "Early Bird", "Call a wave early"),
                ("big_bang", "Big Bang", "Defeat 5 monsters with one Meteor"),
                ("mayhem", "MAYHEM!", "Get a 10 monster combo")]
