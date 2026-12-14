"""leg_walk_rigs.py - change 189: where everything is in Maddox's still pictures, for make_leg_walks.py.

All the numbers are pixel positions in the still picture (x across from the left, y down from the top),
found by drawing a grid over each picture and looking (run make_leg_walks.py <name> debug to see them drawn).

Side views - each leg has:
    thigh, shin, foot:  the shape (polygon) of each piece of the leg (they overlap a little at the joints,
                        so no gap opens when the knee bends)
    hip, knee, ankle:   the joints the pieces turn about
    toe:                the point of the foot that stands on the ground
    phase:              when in the walk cycle this foot lands (0 to 1)
    layer:              "front" (drawn over the body) or "back" (behind it, the far-side legs)
    same_as / shift / dark:  a far-side leg can be a copy of a near leg, moved by 'shift' and made darker
                        (the Grunt's walk does the same), so no half-hidden leg has to be cut out
    foot_x:             the x the foot is under, half way through its time on the ground
    plant_turn, push_turn, fold:  how the foot is turned (degrees) when it lands, when it pushes off, and how
                        much extra it folds up while it is in the air
Front/back views - each leg has 'upper' (thigh) and 'lower' (shin and foot) shapes, a hip and a knee.
Every view also has:
    remove: shapes taken off the body (all the legs, including ones that are replaced by copies)
    fill:   the shape the body should have where the legs were taken off (filled in with the colours round it)
    swing:  parts that sway (tail, cape): shape, pivot, how many degrees, phase
    gait:   stance (part of the cycle each foot is on the ground), step (pixels the foot moves back while it
            is on the ground), lift, bob, pitch...
    ground: the y the feet stand on.   centre_x: the x that is the middle of each frame in the game.
"""

RIGS = {}

# ---------------------------------------------------------------- RUNNER (a bounding gallop)
RUNNER_HIND = {
    "thigh": [(432, 178), (548, 178), (553, 250), (566, 284), (573, 305), (562, 323), (535, 325), (515, 306),
              (478, 291), (450, 281), (436, 255)],
    "shin": [(573, 292), (569, 322), (541, 329), (505, 322), (465, 320), (430, 335), (408, 346), (382, 343),
             (371, 325), (384, 302), (420, 290), (470, 278), (520, 273), (552, 280)],
    "foot": [(373, 320), (395, 303), (425, 308), (462, 318), (500, 362), (520, 385), (590, 392), (615, 420),
             (612, 476), (550, 477), (495, 477), (465, 470), (440, 425), (428, 395), (392, 352), (371, 334)],
    "hip": (490, 212), "knee": (548, 302), "ankle": (400, 323), "toe": (517, 472),
}
RUNNER_FRONT = {
    "thigh": [(720, 178), (690, 176), (655, 203), (598, 236), (594, 262), (612, 273), (640, 263), (705, 236),
              (728, 212)],
    "shin": [(593, 238), (626, 234), (700, 258), (745, 271), (783, 295), (788, 305), (788, 325), (770, 335),
             (700, 313), (640, 286), (600, 273), (588, 256)],
    "foot": [(738, 298), (782, 298), (788, 318), (794, 345), (803, 370), (806, 426), (760, 429), (740, 421),
             (700, 419), (648, 413), (648, 385), (667, 355), (669, 330), (700, 323)],
    "hip": (690, 197), "knee": (608, 256), "ankle": (765, 316), "toe": (768, 422),
}


def copy_leg(leg, extra):
    """A copy of a leg's shapes and joints, with the settings in 'extra' added."""
    new_leg = {}
    for key in leg:
        new_leg[key] = leg[key]
    for key in extra:
        new_leg[key] = extra[key]
    return new_leg


RIGS["runner_side"] = {
    "view": "side", "picture": "Runner/runner_side.png", "sheet": "runner_walk_side.png",
    "ground": 472, "centre_x": 560, "pitch_centre": (560, 250),
    "legs": [
        copy_leg(RUNNER_HIND, {"phase": 0.0, "layer": "back", "shift": (-40, -8), "dark": 150, "foot_x": 430}),
        copy_leg(RUNNER_FRONT, {"phase": 0.46, "layer": "back", "shift": (45, -8), "dark": 150, "foot_x": 800,
                                "plant_turn": 20, "push_turn": 20, "fold": -40}),
        copy_leg(RUNNER_HIND, {"phase": 0.08, "layer": "front", "foot_x": 470}),
        copy_leg(RUNNER_FRONT, {"phase": 0.54, "layer": "front", "foot_x": 750, "plant_turn": 20, "push_turn": 20,
                                "fold": -40}),
    ],
    "remove": [
        RUNNER_HIND["thigh"], RUNNER_HIND["shin"], RUNNER_HIND["foot"],
        RUNNER_FRONT["thigh"], RUNNER_FRONT["shin"], RUNNER_FRONT["foot"],
        # the far hind leg in the picture
        [(55, 330), (120, 325), (200, 283), (250, 276), (295, 266), (345, 262), (382, 296), (380, 342), (330, 346),
         (262, 322), (232, 332), (228, 420), (232, 462), (55, 462)],
        # the far front leg in the picture
        [(726, 214), (758, 198), (792, 236), (832, 262), (880, 288), (940, 302), (1000, 318), (1044, 326),
         (1044, 450), (860, 450), (850, 380), (806, 350), (806, 300), (790, 300), (745, 296), (718, 238)],
    ],
    "fill": [
        [(300, 170), (720, 150), (780, 180), (810, 232), (760, 248), (700, 232), (640, 248), (560, 262),
         (450, 262), (380, 272), (320, 262)],
    ],
    "swing": [
        {"poly": [(0, 40), (300, 40), (335, 150), (325, 205), (250, 215), (200, 232), (0, 232)],
         "cut": [(0, 40), (290, 40), (302, 150), (296, 192), (240, 200), (200, 190), (160, 200), (0, 200)],
         "pivot": (320, 175), "angle": 5, "phase": 0.1},
    ],
    "gait": {"stance": 0.3, "step": 150, "lift": 60, "bob": 9, "bobs": 2, "bob_low": 0.2,
             "pitch": 4, "pitch_phase": 0.3},
}

# ---------------------------------------------------------------- SPLITTER (a trot: diagonal legs together)
# Its legs come out from under its armour plates, so the near legs are drawn BEHIND the body too
# (the plates cover the tops of the legs). The far legs are darker copies of the near legs.
SPLITTER_HIND = {
    "thigh": [(192, 365), (240, 355), (291, 365), (294, 420), (306, 440), (240, 447), (196, 440)],
    "shin": [(196, 415), (300, 412), (322, 428), (318, 470), (260, 476), (204, 470), (194, 440)],
    "foot": [(192, 445), (240, 448), (300, 445), (340, 460), (358, 490), (356, 526), (300, 527), (240, 526),
             (205, 515), (190, 480)],
    "hip": (245, 392), "knee": (222, 428), "ankle": (262, 458), "toe": (300, 522),
}
SPLITTER_FRONT = {
    "thigh": [(552, 352), (610, 340), (655, 346), (678, 390), (670, 415), (625, 425), (590, 418), (550, 400)],
    "shin": [(572, 380), (640, 372), (680, 395), (698, 430), (688, 452), (640, 455), (598, 440), (578, 412)],
    "foot": [(528, 425), (600, 418), (680, 408), (716, 422), (728, 470), (722, 526), (640, 528), (560, 522),
             (522, 475)],
    "hip": (612, 372), "knee": (598, 412), "ankle": (645, 436), "toe": (651, 522),
}
RIGS["splitter_side"] = {
    "view": "side", "picture": "Splitter/splitter_side.png", "sheet": "splitter_walk_side.png",
    "ground": 522, "centre_x": 520, "pitch_centre": (500, 300),
    "legs": [
        copy_leg(SPLITTER_HIND, {"phase": 0.5, "layer": "back", "shift": (110, -12), "dark": 150}),
        copy_leg(SPLITTER_FRONT, {"phase": 0.0, "layer": "back", "shift": (120, -12), "dark": 150, "foot_x": 755}),
        copy_leg(SPLITTER_HIND, {"phase": 0.0, "layer": "back", "ghost": True}),
        copy_leg(SPLITTER_FRONT, {"phase": 0.5, "layer": "back", "ghost": True, "foot_x": 635}),
    ],
    # the legs are taken off only below the armour plates (the tops of the leg pieces reach up under the
    # plates, so no gap opens when a leg swings)
    "remove": [
        [(192, 388), (291, 388), (294, 420), (306, 440), (240, 447), (196, 440)],
        SPLITTER_HIND["shin"], SPLITTER_HIND["foot"],
        [(552, 372), (655, 366), (678, 390), (670, 415), (625, 425), (590, 418), (550, 400)],
        SPLITTER_FRONT["shin"], SPLITTER_FRONT["foot"],
        # the far legs in the picture
        [(330, 448), (380, 440), (420, 436), (460, 438), (520, 448), (520, 528), (330, 528)],
        [(700, 415), (740, 408), (770, 402), (800, 404), (883, 420), (883, 528), (700, 528)],
    ],
    "swing": [
        {"poly": [(0, 310), (215, 330), (225, 400), (200, 430), (150, 480), (60, 480), (0, 450)],
         "cut": [(0, 310), (200, 330), (200, 400), (150, 480), (60, 480), (0, 450)],
         "pivot": (210, 380), "angle": 6, "phase": 0.2},
    ],
    "gait": {"stance": 0.58, "step": 80, "lift": 32, "bob": 5, "bobs": 2, "bob_low": 0.25,
             "pitch": 1.5, "pitch_phase": 0.0},
}

# ---------------------------------------------------------------- BOSS (walks on two legs, and slams)
# Each foot is on the ground for 60% of the cycle, so in frame 0 BOTH feet are down (the game shows walk
# frame 0 as the stamp at the end of the slam). The far leg is a darker copy of the near leg.
BOSS_LEG = {
    "thigh": [(345, 470), (468, 462), (474, 500), (474, 560), (450, 580), (400, 575), (350, 548), (342, 510)],
    "shin": [(268, 560), (330, 540), (400, 540), (470, 550), (478, 600), (440, 640), (380, 650), (300, 650),
             (268, 620)],
    "foot": [(268, 615), (330, 608), (400, 615), (470, 630), (492, 660), (488, 684), (380, 684), (268, 684)],
    "hip": (420, 480), "knee": (430, 548), "ankle": (345, 630), "toe": (445, 678),
}
RIGS["boss_side"] = {
    "view": "side", "picture": "Boss/boss_side.png", "sheet": "boss_walk_side.png",
    "slam_sheet": "boss_slam_side.png",
    "ground": 680, "centre_x": 470, "pitch_centre": (420, 400),
    "legs": [
        copy_leg(BOSS_LEG, {"phase": 0.5, "layer": "back", "shift": (110, -12), "dark": 140, "foot_x": 568}),
        copy_leg(BOSS_LEG, {"phase": 0.0, "layer": "front", "ghost": True, "foot_x": 458}),
    ],
    "remove": [
        BOSS_LEG["thigh"], BOSS_LEG["shin"], BOSS_LEG["foot"],
        # the far leg in the picture (the red loincloth in front of it stays)
        [(470, 652), (498, 652), (512, 612), (532, 597), (540, 520), (600, 505), (660, 560), (660, 684),
         (470, 684)],
    ],
    "swing": [
        {"poly": [(0, 100), (235, 100), (222, 280), (212, 300), (212, 480), (250, 560), (250, 684), (0, 684)],
         "cut": [(0, 100), (205, 100), (192, 280), (182, 300), (182, 480), (228, 560), (228, 684), (0, 684)],
         "pivot": (215, 200), "angle": 3, "phase": 0.25},
    ],
    "gait": {"stance": 0.6, "step": 90, "lift": 38, "bob": 6, "bobs": 2, "bob_low": 0.0,
             "pitch": 0.0},
    # the slam: the near leg (number 1) lifts its foot high and a little forward, the body rises a little
    "slam": {"leg": 1, "lift": 116, "forward": 20, "turn": 10, "rise": 17},
}


# ---------------------------------------------------------------- FRONT AND BACK VIEWS
# Each leg: its 'shape' (following the leg's outline), 'cut_y' (the body keeps its own pixels above this line -
# e.g. armour plates or a cape that hang in front of the top of the leg), the hip (top of the thigh) and the
# knee (the shin and foot hang from here and lift up). towards = 1 for the front view (walking down, towards
# us), -1 for the back view. The legs keep the same timing (phase) as the side view, so the walk carries on in
# step when the monster turns. Legs hidden behind others in these views are their own (smaller, darker) pieces.

def leg(shape, cut_y, hip, knee, phase, layer, extra=None):
    """One front/back leg (see above). extra: any other settings (tuck, lift_scale, dark...)."""
    new_leg = {"shape": shape, "cut_y": cut_y, "hip": hip, "knee": knee, "phase": phase, "layer": layer}
    if extra is not None:
        for key in extra:
            new_leg[key] = extra[key]
    return new_leg


RIGS["runner_front"] = {
    "view": "front", "towards": 1, "picture": "Runner/runner_front.png", "sheet": "runner_walk_down.png",
    "centre_x": 255, "pitch_centre": (255, 300),
    "legs": [
        # the back legs, half hidden between the front legs
        leg([(140, 290), (205, 290), (207, 400), (210, 456), (154, 456), (150, 420), (138, 405)], 330,
            (172, 335), (175, 420), 0.0, "back", {"lift_scale": 0.45}),
        leg([(278, 290), (342, 290), (343, 405), (332, 420), (330, 456), (272, 456), (275, 400)], 330,
            (310, 335), (305, 420), 0.08, "back", {"lift_scale": 0.45}),
        # the front legs
        leg([(28, 252), (85, 246), (137, 256), (137, 300), (136, 405), (150, 420), (154, 500), (120, 508),
             (60, 516), (8, 505), (3, 440), (20, 398), (42, 378), (46, 330)], 320,
            (90, 325), (88, 388), 0.46, "front", {"tuck": 8}),
        leg([(345, 256), (400, 246), (455, 252), (462, 330), (468, 378), (485, 398), (485, 440), (480, 505),
             (430, 516), (370, 508), (334, 500), (334, 425), (342, 405), (342, 300)], 320,
            (400, 325), (405, 388), 0.54, "front", {"tuck": -8}),
    ],
    "remove": [],
    "gait": {"stance": 0.3, "lift": 34, "depth": 22, "grow": 0.06, "lift_grow": 0.05, "bob": 9, "bobs": 2,
             "bob_low": 0.2, "sway": 6, "sway_tilt": 0.15},
}
RIGS["runner_back"] = {
    "view": "back", "towards": -1, "picture": "Runner/runner_back.png", "sheet": "runner_walk_up.png",
    "centre_x": 200, "pitch_centre": (205, 300),
    "legs": [
        leg([(15, 300), (60, 290), (118, 290), (124, 330), (122, 400), (118, 440), (112, 487), (60, 492),
             (3, 488), (0, 440), (15, 400)], 335, (70, 340), (68, 420), 0.0, "front", {"tuck": 8}),
        leg([(272, 300), (285, 290), (340, 290), (395, 300), (406, 400), (406, 488), (350, 492), (282, 488),
             (276, 440), (270, 400)], 335, (338, 340), (340, 420), 0.08, "front", {"tuck": -8}),
    ],
    "remove": [],
    "swing": [
        {"poly": [(122, 395), (250, 395), (250, 587), (100, 587), (100, 494), (118, 490)],
         "cut": [(124, 410), (248, 410), (248, 587), (102, 587), (102, 496), (120, 492)],
         "pivot": (206, 405), "angle": 8, "phase": 0.1, "front": True},
    ],
    "gait": {"stance": 0.3, "lift": 50, "depth": 22, "grow": 0.06, "lift_grow": 0.05, "bob": 9, "bobs": 2,
             "bob_low": 0.2, "sway": 6, "sway_tilt": 0.15},
}

# The Splitter's legs come out from under its armour plates, so they are drawn behind the body.
RIGS["splitter_front"] = {
    "view": "front", "towards": 1, "picture": "Splitter/splitter_front.png", "sheet": "splitter_walk_down.png",
    "centre_x": 290, "pitch_centre": (290, 300),
    "legs": [
        leg([(157, 395), (245, 395), (248, 440), (250, 482), (157, 482), (155, 440)], 405,
            (200, 405), (200, 440), 0.5, "back", {"lift_scale": 0.6, "dark": 210}),
        leg([(302, 395), (400, 395), (404, 440), (404, 482), (300, 482), (298, 440)], 405,
            (352, 405), (352, 440), 0.0, "back", {"lift_scale": 0.6, "dark": 210}),
        leg([(40, 375), (140, 375), (150, 400), (152, 440), (158, 480), (160, 533), (10, 533), (8, 470),
             (25, 440), (35, 400)], 395, (92, 398), (92, 445), 0.0, "back", {"tuck": 6}),
        leg([(405, 375), (520, 375), (530, 400), (535, 440), (555, 470), (555, 533), (398, 533), (398, 470),
             (404, 440), (405, 400)], 395, (470, 398), (470, 445), 0.5, "back", {"tuck": -6}),
    ],
    "remove": [],
    "swing": [
        {"poly": [(525, 210), (622, 210), (622, 440), (530, 440), (520, 400), (520, 330), (530, 300), (545, 260)],
         "cut": [(530, 210), (622, 210), (622, 440), (535, 440), (527, 400), (527, 330), (535, 300),
                 (548, 260)],
         "pivot": (530, 405), "angle": 5, "phase": 0.2},
    ],
    "gait": {"stance": 0.58, "lift": 30, "depth": 16, "grow": 0.05, "lift_grow": 0.04, "bob": 5, "bobs": 2,
             "bob_low": 0.25, "sway": 7, "sway_tilt": 0.12},
}
RIGS["splitter_back"] = {
    "view": "back", "towards": -1, "picture": "Splitter/splitter_back.png", "sheet": "splitter_walk_up.png",
    "centre_x": 272, "pitch_centre": (272, 300),
    "legs": [
        leg([(45, 390), (155, 390), (162, 420), (168, 470), (168, 512), (8, 512), (8, 470), (35, 440),
             (42, 420)], 405, (100, 408), (100, 450), 0.5, "back", {"tuck": 6}),
        leg([(380, 390), (500, 390), (505, 420), (512, 440), (540, 470), (540, 512), (375, 512), (375, 470),
             (380, 420)], 405, (445, 408), (445, 450), 0.0, "back", {"tuck": -6}),
    ],
    "remove": [],
    "swing": [
        {"poly": [(234, 455), (338, 455), (338, 569), (234, 569)],
         "cut": [(236, 470), (336, 470), (336, 569), (236, 569)],
         "pivot": (286, 468), "angle": 7, "phase": 0.2, "front": True},
    ],
    "gait": {"stance": 0.58, "lift": 30, "depth": 16, "grow": 0.05, "lift_grow": 0.04, "bob": 5, "bobs": 2,
             "bob_low": 0.25, "sway": 7, "sway_tilt": 0.12},
}

RIGS["boss_front"] = {
    "view": "front", "towards": 1, "picture": "Boss/boss_front.png", "sheet": "boss_walk_down.png",
    "slam_sheet": "boss_slam_down.png",
    "centre_x": 340, "pitch_centre": (340, 400),
    "legs": [
        leg([(150, 490), (200, 470), (300, 470), (305, 520), (298, 580), (282, 610), (285, 684), (122, 684),
             (118, 640), (135, 600), (140, 540)], 500, (235, 500), (215, 590), 0.0, "front", {"tuck": 6}),
        leg([(410, 490), (470, 470), (560, 480), (585, 540), (580, 600), (578, 684), (405, 684), (400, 640),
             (410, 600), (402, 540)], 500, (490, 500), (495, 590), 0.5, "front", {"tuck": -6}),
    ],
    "remove": [],
    "gait": {"stance": 0.6, "lift": 40, "depth": 20, "grow": 0.05, "lift_grow": 0.05, "bob": 6, "bobs": 2,
             "bob_low": 0.0, "sway": 9, "sway_tilt": 0.12},
    # the slam: the first leg comes up high (2.9 x a normal step's lift) while the body rises a little
    "slam": {"leg": 0, "lift": 2.9, "forward": 0.3, "rise": 17},
}
# Seen from behind only the boots show below the cape (the cape hangs in front of the legs)
RIGS["boss_back"] = {
    "view": "back", "towards": -1, "picture": "Boss/boss_back.png", "sheet": "boss_walk_up.png",
    "slam_sheet": "boss_slam_up.png",
    "centre_x": 330, "pitch_centre": (330, 400),
    "legs": [
        leg([(115, 560), (255, 560), (262, 600), (268, 640), (260, 672), (100, 672), (100, 630), (110, 600)],
            600, (180, 575), (180, 615), 0.0, "back", {"tuck": 6}),
        leg([(395, 560), (520, 560), (525, 612), (560, 630), (560, 672), (388, 672), (390, 630), (395, 600)],
            612, (470, 575), (470, 615), 0.5, "back", {"tuck": -6}),
    ],
    "remove": [],
    "gait": {"stance": 0.6, "lift": 40, "depth": 20, "grow": 0.05, "lift_grow": 0.05, "bob": 6, "bobs": 2,
             "bob_low": 0.0, "sway": 9, "sway_tilt": 0.12},
    "slam": {"leg": 0, "lift": 2.9, "forward": 0.3, "rise": 17},
}
