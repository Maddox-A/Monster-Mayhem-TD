"""make_leg_walks.py - change 189: makes the walking sprite sheets for the Runner, Splitter and Boss from
Maddox's still pictures, with the WHOLE leg moving (not just the toes).

How it works (puppet style, like the Grunt and Tank walks):
  * Each leg is cut out of the still picture in three pieces - thigh, shin and foot - using the shapes in
    leg_walk_rigs.py. The hip, knee, ankle and toe of each leg were marked by hand on the picture.
  * The legs are taken off the body, and the hole they leave in the body is filled in with the colours round
    it (with a dark outline along the new edge), so no gap opens when a leg swings away.
  * Every frame, each foot is put where it should be: on the ground it moves back steadily, at exactly the
    speed the monster walks (so it never slides on the path), and in the air it lifts and swings forward.
    Then the knee is worked out ("2-bone inverse kinematics": the thigh and shin keep their lengths and
    must join the hip to the ankle - there are only two ways to do that, and we pick the one that bends the
    same way as the picture). The thigh turns about the hip, the shin about the knee, the foot about the ankle.
  * The body bobs and tips a little with each step, and the tail / cape sways.
  * Side views face RIGHT. Front views (walking down) and back views (walking up) lift each leg towards or
    away from us: the shin and foot come up, the thigh gets shorter (it is pointing towards us), and the
    nearer foot gets a little bigger.

Usage (from the project folder):
    python tools/make_leg_walks.py                 makes every sheet
    python tools/make_leg_walks.py runner_side     makes one sheet (see the names in leg_walk_rigs.RIGS)
    python tools/make_leg_walks.py runner_side debug    also saves a picture of the cut-out shapes
It prints the "stride" to put in settings.py MONSTER_TYPES for the side views.
Only the sheets are written - Maddox's own pictures are only read, never changed.
"""
import math
import os
import sys
import pygame

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)
from leg_walk_rigs import RIGS

MONSTERS_DIR = os.path.join(os.path.dirname(TOOLS_DIR), "assets", "Monsters")
WALK_FRAMES = 16            # must match MONSTER_WALK_FRAMES in settings.py
SLAM_FRAMES = 8             # must match SLAM_FRAMES in settings.py
MARGIN = 260                # empty space round the picture while drawing, so swinging legs aren't cut off
SCALE_OUT = 2               # the sheets are saved at half size (the game shrinks them again anyway)
OUTLINE_COLOUR = (22, 14, 14)
OUTLINE_WIDTH = 6           # the dark outline drawn along the edge of a filled-in hole (picture pixels)


# ---------- Cutting the picture up ----------

def polygon_mask(size, points):
    """A mask (true/false for every pixel) that is true inside the polygon."""
    shape = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.polygon(shape, (255, 255, 255, 255), points)
    return pygame.mask.from_surface(shape, 127)


def polygons_mask(size, polygon_list):
    """One mask that is true inside ANY of the polygons."""
    total = pygame.mask.Mask(size)
    for points in polygon_list:
        total.draw(polygon_mask(size, points), (0, 0))
    return total


def cut_piece(image, points):
    """Cuts the pixels inside the polygon out of the picture. Only the biggest joined-up piece is kept, so no
    loose crumbs of outline come with it. Returns a dictionary: the cut-out (cropped) and where it was."""
    size = image.get_size()
    inside = polygon_mask(size, points).overlap_mask(pygame.mask.from_surface(image, 20), (0, 0))
    biggest = inside.connected_component()
    full = pygame.Surface(size, pygame.SRCALPHA)
    biggest.to_surface(full, setsurface=image, unsetcolor=(0, 0, 0, 0))
    box = biggest.get_bounding_rects()
    if len(box) == 0:
        print("WARNING: an empty piece", points[:2])
        return {"surface": pygame.Surface((1, 1), pygame.SRCALPHA), "pos": (0, 0)}
    rect = box[0]
    for other in box:
        rect = rect.union(other)
    return {"surface": full.subsurface(rect).copy(), "pos": (rect.x, rect.y)}


def darken(surface, amount):
    """A darker copy (amount 255 = the same, 0 = black). Used for the legs on the far side of the body."""
    dark = surface.copy()
    dark.fill((amount, amount, amount, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return dark


def grow_mask(mask, radius):
    """Makes the true area of a mask 'radius' pixels bigger all the way round."""
    disc = pygame.mask.Mask((2 * radius + 1, 2 * radius + 1))
    for y in range(2 * radius + 1):
        for x in range(2 * radius + 1):
            if (x - radius) ** 2 + (y - radius) ** 2 <= radius * radius:
                disc.set_at((x, y))
    grown = pygame.mask.Mask(mask.get_size())
    mask.convolve(disc, grown, (radius, radius))
    return grown


def fill_hole(picture, known, hole):
    """Fills the 'hole' pixels in from the outside in: each hole pixel next to a known pixel gets the average
    colour of its known neighbours, then those count as known, and so on until the hole is full."""
    width, height = picture.get_size()
    left = set()
    for rect in hole.get_bounding_rects():
        for y in range(rect.top, rect.bottom):
            for x in range(rect.left, rect.right):
                if hole.get_at((x, y)) and not known.get_at((x, y)):
                    left.add((x, y))
    # start with the hole pixels that touch a known pixel
    edge = []
    for (x, y) in left:
        touching = False
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx = x + dx
                ny = y + dy
                if 0 <= nx < width and 0 <= ny < height and known.get_at((nx, ny)):
                    touching = True
        if touching:
            edge.append((x, y))
    while len(edge) > 0:
        new_colours = []
        for (x, y) in edge:
            # the average of the known neighbours, leaving out the black outline if there is anything else
            # (otherwise the filled-in patch comes out nearly black)
            bright = [0, 0, 0, 0]
            dark = [0, 0, 0, 0]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx = x + dx
                    ny = y + dy
                    if 0 <= nx < width and 0 <= ny < height and known.get_at((nx, ny)):
                        colour = picture.get_at((nx, ny))
                        total = bright
                        if colour.r + colour.g + colour.b < 120:
                            total = dark
                        total[0] = total[0] + colour.r
                        total[1] = total[1] + colour.g
                        total[2] = total[2] + colour.b
                        total[3] = total[3] + 1
            total = bright
            if bright[3] == 0:
                total = dark
            if total[3] > 0:
                count = total[3]
                new_colours.append((x, y, (total[0] // count, total[1] // count, total[2] // count, 255)))
        next_edge = set()
        for (x, y, colour) in new_colours:
            picture.set_at((x, y), colour)
            known.set_at((x, y))
            left.discard((x, y))
        for (x, y, colour) in new_colours:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if (x + dx, y + dy) in left:
                        next_edge.add((x + dx, y + dy))
        edge = list(next_edge)


def make_body(image, rig):
    """The picture without its legs (and tail/cape pieces). The holes the legs leave inside the body's outline
    ('fill' shapes) are filled in with the colours round them and get a dark outline along their outer edge."""
    size = image.get_size()
    shapes = []
    for shape in rig["remove"]:
        shapes.append(shape)
    for part in rig.get("swing", []):
        if "cut" in part:
            shapes.append(part["cut"])        # a swaying part is taken off the body too
    for leg in rig.get("legs", []):
        if "shape" in leg:
            shapes.append(front_back_removal(leg))
    removed = polygons_mask(size, shapes)
    keep = pygame.mask.from_surface(image, 20)
    keep.erase(removed, (0, 0))
    # drop loose crumbs left behind (little bits of outline that belonged to a leg)
    tidy = pygame.mask.Mask(size)
    for piece in keep.connected_components(2500):
        tidy.draw(piece, (0, 0))
    body = pygame.Surface(size, pygame.SRCALPHA)
    tidy.to_surface(body, setsurface=image, unsetcolor=(0, 0, 0, 0))
    if len(rig.get("fill", [])) == 0:
        return body
    hole = polygons_mask(size, rig["fill"])
    hole.erase(tidy, (0, 0))
    known = tidy.copy()
    if "fill_colour" in rig:
        # a plain dark shadow colour (looks like the shadow under armour)
        for rect in hole.get_bounding_rects():
            for y in range(rect.top, rect.bottom):
                for x in range(rect.left, rect.right):
                    if hole.get_at((x, y)):
                        body.set_at((x, y), rig["fill_colour"] + (255,))
    else:
        fill_hole(body, known, hole)
    # dark outline along the new edge: hole pixels close to the outside
    inside = tidy.copy()
    inside.draw(hole, (0, 0))
    outside = inside.copy()
    outside.invert()
    near_outside = grow_mask(outside, OUTLINE_WIDTH)
    for rect in hole.get_bounding_rects():
        for y in range(rect.top, rect.bottom):
            for x in range(rect.left, rect.right):
                if hole.get_at((x, y)) and near_outside.get_at((x, y)):
                    body.set_at((x, y), OUTLINE_COLOUR + (255,))
    return body


# ---------- Turning and placing pieces ----------

def turn_vector(vector, angle):
    """Turns a vector by 'angle' degrees anticlockwise on the screen (the same way pygame.transform.rotate does)."""
    a = math.radians(angle)
    return (vector[0] * math.cos(a) + vector[1] * math.sin(a), -vector[0] * math.sin(a) + vector[1] * math.cos(a))


def screen_angle(vector):
    """The direction of a vector in degrees, anticlockwise on the screen (0 = pointing right)."""
    return math.degrees(math.atan2(-vector[1], vector[0]))


def draw_turned(canvas, piece, pivot, angle, place, scale_x=1.0, scale_y=1.0):
    """Draws a cut-out piece turned by 'angle' degrees about 'pivot' (a point in the still picture), so that the
    pivot lands on 'place' (a point on the canvas). scale_x / scale_y stretch it about the pivot first."""
    surface = piece["surface"]
    width = surface.get_width()
    height = surface.get_height()
    # where the pivot is inside the cut-out
    px = pivot[0] - piece["pos"][0]
    py = pivot[1] - piece["pos"][1]
    if scale_x != 1.0 or scale_y != 1.0:
        new_width = max(1, round(width * scale_x))
        new_height = max(1, round(height * scale_y))
        surface = pygame.transform.smoothscale(surface, (new_width, new_height))
        px = px * new_width / width
        py = py * new_height / height
        width = new_width
        height = new_height
    turned = pygame.transform.rotozoom(surface, angle, 1)
    # the vector from the middle of the piece to the pivot, turned with the piece
    offset = turn_vector((px - width / 2, py - height / 2), angle)
    middle_x = place[0] - offset[0]
    middle_y = place[1] - offset[1]
    canvas.blit(turned, (round(middle_x - turned.get_width() / 2), round(middle_y - turned.get_height() / 2)))


def find_knee(hip, ankle, thigh_length, shin_length, bend):
    """2-bone inverse kinematics: where the knee must be so a thigh and shin of these lengths join the hip to
    the ankle. bend (+1 or -1) says which side of the hip-ankle line the knee goes.
    If the ankle is too far away the leg is just straightened towards it."""
    dx = ankle[0] - hip[0]
    dy = ankle[1] - hip[1]
    distance = math.hypot(dx, dy)
    longest = thigh_length + shin_length - 0.5
    shortest = abs(thigh_length - shin_length) + 0.5
    reached = True
    if distance > longest:
        distance = longest
        reached = False
    if distance < shortest:
        distance = shortest
    # cosine rule: the angle at the hip between the hip-ankle line and the thigh
    cos_hip = (thigh_length ** 2 + distance ** 2 - shin_length ** 2) / (2 * thigh_length * distance)
    cos_hip = max(-1.0, min(1.0, cos_hip))
    hip_angle = math.degrees(math.acos(cos_hip))
    length = math.hypot(dx, dy)
    unit = (dx / length, dy / length)
    thigh_direction = turn_vector(unit, bend * hip_angle)
    knee = (hip[0] + thigh_direction[0] * thigh_length, hip[1] + thigh_direction[1] * thigh_length)
    return knee, reached


def which_bend(hip, knee, ankle):
    """+1 or -1: which side of the hip-ankle line the knee is on in the picture (find_knee uses the same)."""
    for bend in (1, -1):
        test, reached = find_knee(hip, ankle, distance(hip, knee), distance(knee, ankle), bend)
        if distance(test, knee) < 2:
            return bend
    return 1


def distance(a, b):
    """The straight-line distance between two points (Pythagoras)."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


# ---------- The walk ----------

def ease(u):
    """Smooth 0 to 1 (slow at both ends)."""
    return (1 - math.cos(math.pi * u)) / 2


def foot_motion(leg, gait, p):
    """Where a foot is at moment p (0-1) of the walk cycle, compared with its middle position.
    Returns (forward, lift, foot_turn, on_ground). On the ground (the first 'stance' part of its cycle) the foot
    moves back steadily by 'step' pixels - exactly as fast as the monster walks, so it doesn't slide on the
    path. In the air it lifts and swings forward again, smoothly."""
    q = (p + leg["phase"]) % 1
    stance = gait["stance"]
    step = gait["step"]
    if q < stance:
        k = q / stance
        forward = step / 2 - step * k
        lift = 0
        foot_turn = leg.get("plant_turn", 0) + (leg.get("push_turn", 0) - leg.get("plant_turn", 0)) * k
        return forward, lift, foot_turn, True
    u = (q - stance) / (1 - stance)
    forward = -step / 2 + step * ease(u)
    # the foot comes up quickly after it leaves the ground and comes down more gently
    lift = gait["lift"] * leg.get("lift_scale", 1.0) * math.sin(math.pi * u ** leg.get("lift_skew", 0.8))
    foot_turn = leg.get("push_turn", 0) + (leg.get("plant_turn", 0) - leg.get("push_turn", 0)) * ease(u)
    foot_turn = foot_turn + leg.get("fold", 0) * math.sin(math.pi * u ** 0.7)
    return forward, lift, foot_turn, False


def body_motion(rig, p):
    """How far the body is moved down (bob) and tipped (pitch, degrees) at moment p of the cycle."""
    gait = rig["gait"]
    bob = gait.get("bob", 0) * math.cos(2 * math.pi * gait.get("bobs", 2) * (p - gait.get("bob_low", 0)))
    pitch = gait.get("pitch", 0) * math.sin(2 * math.pi * (p - gait.get("pitch_phase", 0)))
    return bob, pitch


def move_with_body(point, rig, bob, pitch, ox, oy):
    """Where a point of the body (in the picture) ends up on the canvas after the body bobs and tips."""
    centre = rig["pitch_centre"]
    turned = turn_vector((point[0] - centre[0], point[1] - centre[1]), pitch)
    return (centre[0] + turned[0] + ox, centre[1] + turned[1] + bob + oy)


def prepare_legs(image, rig):
    """Cuts every leg into its pieces once (and darkens the far-side legs)."""
    legs = []
    for original in rig["legs"]:
        # a copied (far-side) leg is cut from the same shapes, then everything is moved by 'shift'
        shift = original.get("shift", (0, 0))
        leg = {}
        for key in original:
            leg[key] = original[key]
        for joint in ("hip", "knee", "ankle", "toe"):
            leg[joint] = (original[joint][0] + shift[0], original[joint][1] + shift[1])
        if "foot_x" not in leg:
            leg["foot_x"] = leg["toe"][0]
        pieces = {}
        for name in ("thigh", "shin", "foot"):
            piece = cut_piece(image, original[name])
            piece["pos"] = (piece["pos"][0] + shift[0], piece["pos"][1] + shift[1])
            if leg.get("dark", 255) < 255:
                piece["surface"] = darken(piece["surface"], leg["dark"])
            pieces[name] = piece
        ghost = {"surface": darken(pieces["thigh"]["surface"], 100), "pos": pieces["thigh"]["pos"]}
        info = {"leg": leg, "pieces": pieces, "ghost": ghost,
                "thigh_length": distance(leg["hip"], leg["knee"]),
                "shin_length": distance(leg["knee"], leg["ankle"]),
                "bend": which_bend(leg["hip"], leg["knee"], leg["ankle"])}
        legs.append(info)
    return legs


def prepare_swingers(image, rig):
    """Cuts out the parts that sway (tail, cape, arms)."""
    swingers = []
    for part in rig.get("swing", []):
        piece = cut_piece(image, part["poly"])
        swingers.append({"part": part, "piece": piece})
    return swingers


def draw_side_leg(canvas, info, rig, p, bob, pitch, ox, oy, slam=None):
    """Draws one leg at moment p: the foot is placed, the knee is worked out, then the foot, shin and thigh are
    drawn turned about the ankle, knee and hip. slam: (forward, lift, foot_turn) to use instead of walking."""
    leg = info["leg"]
    if slam is None:
        forward, lift, foot_turn, on_ground = foot_motion(leg, rig["gait"], p)
    else:
        forward, lift, foot_turn = slam
    ground = rig["ground"] + leg.get("ground_shift", leg.get("shift", (0, 0))[1])
    toe = (leg["foot_x"] + forward + ox, ground - lift + oy)
    toe_to_ankle = turn_vector((leg["ankle"][0] - leg["toe"][0], leg["ankle"][1] - leg["toe"][1]), foot_turn)
    ankle = (toe[0] + toe_to_ankle[0], toe[1] + toe_to_ankle[1])
    hip = move_with_body(leg["hip"], rig, bob, pitch, ox, oy)
    knee, reached = find_knee(hip, ankle, info["thigh_length"], info["shin_length"], info["bend"])
    if not reached:
        # the leg can't stretch that far: keep it straight and let the foot hang just short of the ground
        direction = (ankle[0] - hip[0], ankle[1] - hip[1])
        length = math.hypot(direction[0], direction[1])
        full = info["thigh_length"] + info["shin_length"] - 0.5
        ankle = (hip[0] + direction[0] / length * full, hip[1] + direction[1] / length * full)
    thigh_turn = screen_angle((knee[0] - hip[0], knee[1] - hip[1])) - screen_angle(
        (leg["knee"][0] - leg["hip"][0], leg["knee"][1] - leg["hip"][1]))
    shin_turn = screen_angle((ankle[0] - knee[0], ankle[1] - knee[1])) - screen_angle(
        (leg["ankle"][0] - leg["knee"][0], leg["ankle"][1] - leg["knee"][1]))
    places = {"thigh": (leg["hip"], thigh_turn, hip),
              "shin": (leg["knee"], shin_turn, knee),
              "foot": (leg["ankle"], foot_turn, ankle)}
    for name in leg.get("order", ["foot", "shin", "thigh"]):
        pivot, angle, place = places[name]
        draw_turned(canvas, info["pieces"][name], pivot, angle, place)
    return reached


def draw_swinger(canvas, item, rig, p, bob, pitch, ox, oy, extra_turn=0.0):
    """Draws a swaying part (tail, cape) turned about its pivot, moving with the body."""
    part = item["part"]
    angle = pitch + part["angle"] * math.sin(2 * math.pi * (part.get("sways", 1) * p - part.get("phase", 0)))
    angle = angle + extra_turn
    place = move_with_body(part["pivot"], rig, bob, pitch, ox, oy)
    draw_turned(canvas, item["piece"], part["pivot"], angle, place)


def side_frame(image_size, body, legs, swingers, rig, p, slam_poses=None, rise=0.0):
    """One frame of a side view. slam_poses: {leg number: (forward, lift, foot_turn)} for the Boss's slam."""
    width, height = image_size
    canvas = pygame.Surface((width + 2 * MARGIN, height + 2 * MARGIN), pygame.SRCALPHA)
    if slam_poses is None:
        bob, pitch = body_motion(rig, p)
    else:
        bob = -rise
        pitch = 0.0
    ox = MARGIN
    oy = MARGIN
    all_reached = True
    # a dark shadow of the top of a leg, where it joins the body, drawn first (it never moves from the body),
    # so if the leg swings away from the edge of the hole it was cut from, the gap is dark, not see-through
    for info in legs:
        if info["leg"].get("ghost", False):
            hip = info["leg"]["hip"]
            draw_turned(canvas, info["ghost"], hip, pitch, move_with_body(hip, rig, bob, pitch, ox, oy))
    for layer in ("back", "front"):
        if layer == "front":
            for item in swingers:
                if not item["part"].get("front", False):
                    draw_swinger(canvas, item, rig, p, bob, pitch, ox, oy)
            draw_turned(canvas, {"surface": body, "pos": (0, 0)}, rig["pitch_centre"], pitch,
                        move_with_body(rig["pitch_centre"], rig, bob, pitch, ox, oy))
            for item in swingers:
                if item["part"].get("front", False):
                    draw_swinger(canvas, item, rig, p, bob, pitch, ox, oy)
        for number in range(len(legs)):
            info = legs[number]
            if info["leg"].get("layer", "front") != layer:
                continue
            slam = None
            if slam_poses is not None:
                slam = slam_poses[number]
            if not draw_side_leg(canvas, info, rig, p, bob, pitch, ox, oy, slam):
                all_reached = False
    return canvas, all_reached


def side_slam_poses(rig, legs, k):
    """The Boss's slam, frame k (0 to 1 = how far the leg has come up). The slamming leg (slam_leg) lifts its
    foot high and a little forward, the knee coming up; the other leg stays planted. The body rises a little."""
    poses = {}
    slam = rig["slam"]
    lifting = math.sin(math.pi / 2 * k)
    for number in range(len(legs)):
        leg = legs[number]["leg"]
        start_forward, lift, start_turn, on_ground = foot_motion(leg, rig["gait"], 0.0)
        if number == slam["leg"]:
            forward = start_forward + slam["forward"] * lifting
            poses[number] = (forward, slam["lift"] * lifting, start_turn + slam["turn"] * lifting)
        else:
            poses[number] = (start_forward, 0.0, start_turn)
    return poses, slam["rise"] * lifting


# ---------- Front and back views ----------

def clip_polygon(points, line_y, keep_below):
    """Cuts a polygon along the line y = line_y and keeps the part below it (keep_below True) or above it.
    (One step of the Sutherland-Hodgman clipping method.)"""
    result = []
    count = len(points)
    for number in range(count):
        a = points[number]
        b = points[(number + 1) % count]
        if keep_below:
            a_inside = a[1] >= line_y
            b_inside = b[1] >= line_y
        else:
            a_inside = a[1] <= line_y
            b_inside = b[1] <= line_y
        if a_inside:
            result.append(a)
        if a_inside != b_inside:
            t = (line_y - a[1]) / (b[1] - a[1])
            result.append((a[0] + t * (b[0] - a[0]), line_y))
    return result


def front_back_removal(leg):
    """The part of a front/back leg taken off the body: its shape below 'cut_y' (above that line the body
    keeps its own pixels, e.g. under armour plates or a cape)."""
    return clip_polygon(leg["shape"], leg["cut_y"], True)


def prepare_front_back_legs(image, rig):
    """Front/back legs come in two pieces cut from the leg's shape: 'upper' (the thigh, from a little above
    the cut line - so no gap opens at the top when it moves - down to just below the knee) and 'lower' (the
    shin and foot, from just above the knee, which lifts as the knee bends). They overlap round the knee."""
    legs = []
    for leg in rig["legs"]:
        upper_shape = clip_polygon(clip_polygon(leg["shape"], leg["cut_y"] - 16, True), leg["knee"][1] + 14, False)
        lower_shape = clip_polygon(leg["shape"], leg["knee"][1] - 12, True)
        upper = cut_piece(image, upper_shape)
        lower = cut_piece(image, lower_shape)
        if leg.get("dark", 255) < 255:
            upper["surface"] = darken(upper["surface"], leg["dark"])
            lower["surface"] = darken(lower["surface"], leg["dark"])
        # a dark shadow of the thigh that stays put (drawn first): if the thigh leans away from the edge of
        # the hole it was cut from, the gap shows dark shadow instead of see-through
        # (only its top part, near the body - lower down it would show as a dark block when the leg lifts)
        ghost_surface = darken(upper["surface"], 90)
        keep_rows = leg["cut_y"] + 10 - upper["pos"][1]
        if keep_rows < ghost_surface.get_height():
            ghost_surface.fill((0, 0, 0, 0), (0, keep_rows, ghost_surface.get_width(), ghost_surface.get_height()))
        ghost = {"surface": ghost_surface, "pos": upper["pos"]}
        legs.append({"leg": leg, "upper": upper, "lower": lower, "ghost": ghost})
    return legs


def front_back_frame(image_size, body, legs, swingers, rig, p, slam_poses=None, rise=0.0):
    """One frame of a front (towards = 1) or back (towards = -1) view.
    For each leg: 'forward' goes from +1 (foot out in front) to -1 (behind) while it is on the ground, then it
    swings forward in the air. Seen from the front, a foot in front is nearer us: lower on the screen and a
    little bigger. A lifted foot comes up (the knee bends towards us / away from us), and the thigh looks
    shorter because it is pointing towards us. The body bobs and sways over the planted foot."""
    width, height = image_size
    gait = rig["gait"]
    towards = rig["towards"]
    canvas = pygame.Surface((width + 2 * MARGIN, height + 2 * MARGIN), pygame.SRCALPHA)
    ox = MARGIN
    oy = MARGIN
    if slam_poses is None:
        bob, pitch = body_motion(rig, p)
        sway = gait.get("sway", 0) * math.sin(2 * math.pi * (p - gait.get("sway_phase", 0)))
    else:
        bob = -rise
        sway = 0.0
    tilt = -sway * gait.get("sway_tilt", 0.0)          # the body leans a little as it sways
    # work out every leg first, so they can be drawn furthest first
    placed = []
    for number in range(len(legs)):
        info = legs[number]
        leg = info["leg"]
        if slam_poses is None:
            q = (p + leg["phase"]) % 1
            stance = gait["stance"]
            if q < stance:
                forward = 1 - 2 * q / stance
                lift = 0.0
            else:
                u = (q - stance) / (1 - stance)
                forward = -1 + 2 * ease(u)
                lift = math.sin(math.pi * u ** 0.8)
        else:
            forward, lift = slam_poses[number]
        nearness = towards * forward          # +1 = nearest us, -1 = furthest away
        placed.append((nearness + leg.get("depth", 0), number, forward, lift))
    placed.sort()
    hip_shift_x = sway
    for (order, number, forward, lift) in placed:
        if lift > 1.0:
            continue            # (a leg lifted right up for the slam: its shadow's straight bottom would show)
        hip = legs[number]["leg"]["hip"]
        draw_turned(canvas, legs[number]["ghost"], hip, tilt, (hip[0] + ox + hip_shift_x, hip[1] + oy + bob))
    for layer in ("back", "front"):
        if layer == "front":
            for item in swingers:
                part = item["part"]
                if not part.get("front", False):
                    angle = tilt + part["angle"] * math.sin(2 * math.pi * (p - part.get("phase", 0)))
                    draw_turned(canvas, item["piece"], part["pivot"], angle,
                                (part["pivot"][0] + ox + hip_shift_x, part["pivot"][1] + oy + bob))
            centre = rig["pitch_centre"]
            draw_turned(canvas, {"surface": body, "pos": (0, 0)}, centre, tilt,
                        (centre[0] + ox + hip_shift_x, centre[1] + oy + bob))
            for item in swingers:
                part = item["part"]
                if part.get("front", False):
                    angle = tilt + part["angle"] * math.sin(2 * math.pi * (p - part.get("phase", 0)))
                    draw_turned(canvas, item["piece"], part["pivot"], angle,
                                (part["pivot"][0] + ox + hip_shift_x, part["pivot"][1] + oy + bob))
        for (order, number, forward, lift) in placed:
            info = legs[number]
            leg = info["leg"]
            if leg.get("layer", "front") != layer:
                continue
            nearness = towards * forward
            # the foot: further away = higher up the screen and smaller; lifted = higher still
            depth = gait["depth"] * (nearness - 1) / 2         # 0 when nearest, -depth when furthest
            foot_y = leg["knee"][1] + depth - gait["lift"] * leg.get("lift_scale", 1.0) * lift
            grow = 1 + gait.get("grow", 0) * nearness + gait.get("lift_grow", 0) * lift * towards
            # the foot also follows the body's sway a little (the leg leans), and tucks in when lifted
            foot_x = leg["knee"][0] + hip_shift_x * 0.35 + leg.get("tuck", 0) * lift
            hip = (leg["hip"][0] + ox + hip_shift_x, leg["hip"][1] + oy + bob)
            knee_place = (foot_x + ox, foot_y + oy)
            # the thigh reaches from the hip down to the knee: it is squashed or stretched to fit
            thigh_drawn = leg["knee"][1] - leg["hip"][1]
            thigh_now = knee_place[1] - hip[1]
            squash = max(0.12, thigh_now / thigh_drawn)     # (very short when the knee comes right up)
            lean = screen_angle((knee_place[0] - hip[0], knee_place[1] - hip[1])) - screen_angle(
                (leg["knee"][0] - leg["hip"][0], leg["knee"][1] - leg["hip"][1]))
            # the shin and foot (pivot at the knee)
            shin_turn = leg.get("lift_turn", 0) * lift + lean
            # the shin looks a little shorter while the foot is up (it points towards / away from us), but a
            # big lift (the Boss's slam) raises the knee instead, so the shin keeps most of its length
            shin_squash = 1 - leg.get("shin_shrink", 0.25) * min(lift, 1.0)
            draw_order = ["lower", "upper"]          # the thigh's bottom edge covers the join at the knee
            if lift > 1.0 and towards == 1:
                draw_order = ["upper", "lower"]      # a knee raised high towards us is in front of the thigh
            for name in draw_order:
                if name == "upper":
                    draw_turned(canvas, info["upper"], leg["hip"], lean, hip, grow, squash)
                else:
                    draw_turned(canvas, info["lower"], leg["knee"], shin_turn, knee_place, grow, grow * shin_squash)
    return canvas, True


# ---------- Making the sheets ----------

def save_sheet(frames, left, top, frame_width, frame_height, path):
    """Puts the frames side by side (each cut to the same box) and saves the sheet at 1/SCALE_OUT size."""
    sheet = pygame.Surface((frame_width * len(frames), frame_height), pygame.SRCALPHA)
    for number in range(len(frames)):
        sheet.blit(frames[number], (number * frame_width, 0), (left, top, frame_width, frame_height))
    small = pygame.transform.smoothscale(sheet, (sheet.get_width() // SCALE_OUT, frame_height // SCALE_OUT))
    pygame.image.save(small, path)
    return small


def debug_picture(image, rig, body, path):
    """Saves the still with every cut shape drawn on it, next to the body with its legs taken off."""
    width, height = image.get_size()
    picture = pygame.Surface((width * 2 + 20, height))
    picture.fill((110, 160, 110))
    picture.blit(image, (0, 0))
    colours = {"thigh": (255, 60, 60), "shin": (60, 255, 60), "foot": (80, 120, 255),
               "shape": (255, 60, 60)}
    for shape in rig["remove"]:
        pygame.draw.polygon(picture, (255, 0, 255), shape, 1)
    for shape in rig.get("fill", []):
        pygame.draw.polygon(picture, (255, 255, 0), shape, 1)
    for leg in rig["legs"]:
        for name in colours:
            if name in leg:
                pygame.draw.polygon(picture, colours[name], leg[name], 2)
        for joint in ("hip", "knee", "ankle", "toe"):
            if joint in leg:
                pygame.draw.circle(picture, (255, 255, 255), leg[joint], 6, 2)
    for part in rig.get("swing", []):
        pygame.draw.polygon(picture, (0, 255, 255), part["poly"], 2)
        pygame.draw.circle(picture, (0, 255, 255), part["pivot"], 7, 2)
    if "ground" in rig:
        pygame.draw.line(picture, (255, 255, 255), (0, rig["ground"]), (width, rig["ground"]))
    pygame.draw.rect(picture, (150, 150, 150), (width + 20, 0, width, height))
    picture.blit(body, (width + 20, 0))
    pygame.image.save(picture, path)


def make_view(name, want_debug=False):
    """Makes the walk sheet (and the slam sheet for the Boss) for one rig. Returns the stride (side views)."""
    rig = RIGS[name]
    image = pygame.image.load(os.path.join(MONSTERS_DIR, rig["picture"])).convert_alpha()
    body = make_body(image, rig)
    swingers = prepare_swingers(image, rig)
    if want_debug:
        debug_picture(image, rig, body, os.path.join(TOOLS_DIR, "debug_" + name + ".png"))
    frames = []
    slam_frames = []
    problems = 0
    if rig["view"] == "side":
        legs = prepare_legs(image, rig)
        for number in range(WALK_FRAMES):
            frame, reached = side_frame(image.get_size(), body, legs, swingers, rig, number / WALK_FRAMES)
            frames.append(frame)
            if not reached:
                problems = problems + 1
        if "slam" in rig:
            for number in range(SLAM_FRAMES):
                poses, rise = side_slam_poses(rig, legs, (number + 1) / SLAM_FRAMES)
                frame, reached = side_frame(image.get_size(), body, legs, swingers, rig, 0.0, poses, rise)
                slam_frames.append(frame)
    else:
        legs = prepare_front_back_legs(image, rig)
        for number in range(WALK_FRAMES):
            frame, reached = front_back_frame(image.get_size(), body, legs, swingers, rig, number / WALK_FRAMES)
            frames.append(frame)
        if "slam" in rig:
            slam = rig["slam"]
            for number in range(SLAM_FRAMES):
                k = math.sin(math.pi / 2 * (number + 1) / SLAM_FRAMES)
                poses = {}
                for leg_number in range(len(legs)):
                    # start from where the foot is in walk frame 0 (the game shows that frame as the stamp)
                    q = legs[leg_number]["leg"]["phase"] % 1
                    start = 1 - 2 * q / rig["gait"]["stance"]
                    if leg_number == slam["leg"]:
                        poses[leg_number] = (start + (slam["forward"] - start) * k, slam["lift"] * k)
                    else:
                        poses[leg_number] = (start, 0.0)
                frame, reached = front_back_frame(image.get_size(), body, legs, swingers, rig, 0.0, poses,
                                                  slam["rise"] * k)
                slam_frames.append(frame)
    if problems > 0:
        print("  note:", problems, "frames had a leg that couldn't quite reach its foot")
    # one box round every frame (walk and slam together, so they line up exactly in the game)
    left = 10 ** 6
    top = 10 ** 6
    right = -1
    bottom = -1
    for frame in frames + slam_frames:
        box = frame.get_bounding_rect()
        left = min(left, box.left)
        top = min(top, box.top)
        right = max(right, box.right)
        bottom = max(bottom, box.bottom)
    if "ground" in rig:
        bottom = rig["ground"] + MARGIN + 1         # the feet stand on the bottom of the frame
    centre = MARGIN + rig["centre_x"]
    half = max(centre - left, right - centre) + 2
    frame_width = 2 * half
    frame_width = frame_width + frame_width % (2 * SCALE_OUT)
    frame_height = bottom - top + 2
    frame_height = frame_height + (SCALE_OUT - frame_height % SCALE_OUT) % SCALE_OUT
    box_left = centre - frame_width // 2
    box_top = bottom - frame_height
    folder = os.path.join(MONSTERS_DIR, rig["picture"].split("/")[0])
    sheet = save_sheet(frames, box_left, box_top, frame_width, frame_height, os.path.join(folder, rig["sheet"]))
    print(name, "->", rig["sheet"], "sheet", sheet.get_size(), "frame", (frame_width // SCALE_OUT,
                                                                           frame_height // SCALE_OUT))
    if len(slam_frames) > 0:
        slam_sheet = save_sheet(slam_frames, box_left, box_top, frame_width, frame_height,
                                os.path.join(folder, rig["slam_sheet"]))
        print("   and", rig["slam_sheet"], slam_sheet.get_size())
    if rig["view"] == "side":
        cycle = rig["gait"]["step"] / rig["gait"]["stance"]
        stride = cycle / frame_height
        print("   one cycle = %.1f picture px = %.3f x the frame height (put this stride in settings.py)"
              % (cycle, stride))
        return stride
    return None


def main():
    """Makes the sheets named on the command line (or all of them), and the debug pictures if asked."""
    pygame.init()
    pygame.display.set_mode((1, 1))
    names = []
    want_debug = False
    for word in sys.argv[1:]:
        if word == "debug":
            want_debug = True
        else:
            names.append(word)
    if len(names) == 0:
        for name in RIGS:
            names.append(name)
    for name in names:
        if name not in RIGS:
            print("No rig called", name, "- choose from:", list(RIGS))
            continue
        make_view(name, want_debug)


if __name__ == "__main__":
    main()
