# main.py
# Monster Mayhem TD - the game (run this file to play).
# Loading screen, title screen, main menu, settings, map / difficulty / mode choice, and the game itself:
# waves of monsters walk the path, the player builds, upgrades and sells defences, and in "vs AI" mode an AI rival
# defends its own copy of the map and both sides send monsters at each other.
# It also has "game feel" (damage numbers, particles, screen shake, 8-bit sounds and music), hero powers,
# a next-wave preview and countdown, achievements and a results screen (change 131 - the pieces are in effects.py).
# (dev_mode.py runs this same game with testing tools switched on.)
# Change 192: everything is drawn on self.canvas (see canvas.py), which works in 1280 x 720 "game pixels" but draws
# at the screen's own full resolution (e.g. 1920 x 1080), so the writing, pictures and shapes are all sharp.

import os
import sys
import math
import random
import json
import pygame
from settings import *
from ai_rival import AIRival    # the computer player for "vs AI" mode
from effects import *           # particles, floating writing, sounds, hero power buttons...
from canvas import *            # change 192: the drawing layer - draws the game at the screen's full resolution
from feedback import *          # change 207: the announcement and the Feedback box
from intro import Intro         # change 243: the "Watch the intro?" question and the intro cutscene

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# Windows display scaling (e.g. 150% on a 1920 x 1080 laptop) made Windows stretch the game window
# itself, which blurred everything. This tells Windows the game does its own scaling, so it stays sharp.
# (It has to be set before pygame opens the window.)
os.environ["SDL_WINDOWS_DPI_AWARENESS"] = "permonitorv2"


# ---------- Helper functions ----------

def load_image(path, size=None, make_sharp=True, solid=False, painted=False):
    """Loads an image. If it's missing, returns a grey box so the game doesn't crash.
    Change 192: it also gets a sharp copy RENDER_SCALE times bigger, made from the original file (so a big picture,
    like a 1536 x 1024 map, keeps its detail on a 1920 x 1080 screen). make_sharp=False for pictures that are never
    drawn (like the masks of where the water is), to save time and memory. solid=True for pictures with no
    see-through parts (maps and backgrounds): their sharp copy is quicker to draw. painted=True for the maps: they
    are made bigger smoothly (they aren't pixel art, see make_sharp_from_file)."""
    try:
        original = pygame.image.load(path).convert_alpha()
        image = original
        if size:
            image = pygame.transform.scale(original, size)
        if make_sharp and get_render_scale() != 1:
            sharp = make_sharp_from_file(original, image.get_size(), painted)
            if solid:
                sharp = sharp.convert()         # no see-through pixels to work out, so drawing it is quicker
            set_sharp(image, sharp)
        return image
    except (FileNotFoundError, pygame.error):
        if size:
            box = pygame.Surface(size)
        else:
            box = pygame.Surface((100, 100))
        box.fill(GREY)
        return box


def pixelate(picture):
    """Gives a picture the pixel-art look (change 132), like the Sniper tower: it is shrunk to 1/PIXEL_BLOCK of
    its size (each new pixel is the average of a PIXEL_BLOCK x PIXEL_BLOCK square), then every pixel is made
    either solid or see-through (no soft edges) and its colour is rounded to the nearest PIXEL_SHADES, and finally
    it is blown back up to full size with hard edges, so each pixel becomes a crisp square block.
    Validation: does nothing if PIXEL_ART_TOWERS is False or the picture is too small."""
    width = picture.get_width() // PIXEL_BLOCK
    height = picture.get_height() // PIXEL_BLOCK
    if not PIXEL_ART_TOWERS or width < 1 or height < 1:
        return picture
    small = pygame.transform.smoothscale(picture, (width, height))
    blocky = pygame.Surface((width, height), pygame.SRCALPHA)       # starts completely see-through
    for y in range(height):
        for x in range(width):
            colour = small.get_at((x, y))
            if colour.a >= 110:             # mostly solid: make it fully solid (otherwise it stays see-through)
                red = min(255, round(colour.r / PIXEL_SHADES) * PIXEL_SHADES)
                green = min(255, round(colour.g / PIXEL_SHADES) * PIXEL_SHADES)
                blue = min(255, round(colour.b / PIXEL_SHADES) * PIXEL_SHADES)
                blocky.set_at((x, y), (red, green, blue, 255))
    return pygame.transform.scale(blocky, (width * PIXEL_BLOCK, height * PIXEL_BLOCK))


def trim_around_middle(picture):
    """Change 192: cuts off the empty space round a picture (a tower's gun), keeping its middle in the same place, so
    it still turns round the same point. It becomes the smallest rectangle with the same middle that still has every
    visible pixel in it (kept a multiple of PIXEL_BLOCK from the edge, so the pixel-art blocks stay lined up).
    Validation: a picture with nothing to cut off is kept as it is."""
    middle_x = picture.get_width() // 2
    middle_y = picture.get_height() // 2
    box = picture.get_bounding_rect()
    half_width = max(1, middle_x - box.left, box.right - middle_x)
    half_height = max(1, middle_y - box.top, box.bottom - middle_y)
    while (middle_x - half_width) % PIXEL_BLOCK != 0:
        half_width = half_width + 1
    while (middle_y - half_height) % PIXEL_BLOCK != 0:
        half_height = half_height + 1
    area = pygame.Rect(middle_x - half_width, middle_y - half_height, half_width * 2, half_height * 2)
    if not picture.get_rect().contains(area):
        return picture
    return crop_picture(picture, area)


def load_image_by_height(path, height):
    """Loads a picture and shrinks it to the given height, keeping its shape (so it isn't squashed).
    path: the image file. height: how tall it should be, in pixels.
    Returns the scaled image, or a grey box of that height if the file is missing or broken."""
    try:
        image = pygame.image.load(path).convert_alpha()
    except (FileNotFoundError, pygame.error):
        box = pygame.Surface((height, height))
        box.fill(GREY)
        return box
    width = round(image.get_width() * height / image.get_height())
    # smoothscale gives a cleaner result than scale when shrinking a big picture a lot
    picture = pygame.transform.smoothscale(image, (width, height))
    if get_render_scale() != 1:
        set_sharp(picture, make_sharp_from_file(image, (width, height)))      # (change 192)
    return picture


def load_animation(path, frame_count, height):
    """Cuts a sprite sheet (all the frames side by side, the same width each) into separate frames.
    path: the sprite sheet file. frame_count: how many frames are in it. height: how tall each frame should be.
    Returns a list of frames, or an empty list if the file is missing or broken (so the game can use something else)."""
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except (FileNotFoundError, pygame.error):
        return []
    frame_width = sheet.get_width() // frame_count
    width = round(frame_width * height / sheet.get_height())     # keep each frame's shape
    frames = []
    for number in range(frame_count):
        frame = sheet.subsurface((number * frame_width, 0, frame_width, sheet.get_height()))
        picture = pygame.transform.smoothscale(frame, (width, height))
        if get_render_scale() != 1:
            set_sharp(picture, make_sharp_from_file(frame, (width, height)))  # (change 192: from the big sheet)
        frames.append(picture)
    return frames


def mirror_frames(frames):
    """Returns mirror-image (flipped left-right) copies of a list of frames.
    Made once when the game loads, not every time a frame is drawn, to save time."""
    mirrored = []
    for frame in frames:
        mirrored.append(flip_picture(frame))        # (flips its sharp copy too - change 192)
    return mirrored


def get_monster_files(name):
    """Works out where one type of monster's pictures are. They are all in its own folder (e.g. Monsters/Tank)
    and named after it in small letters (e.g. tank_walk_side.png).
    name: the monster type, e.g. "Tank".
    Returns (sheets, still_picture): a dictionary of its walking sprite sheet files for "side", "up" and "down",
    and the file of its still picture (used if the side walk is missing)."""
    return get_animation_files(name, "walk")


def get_animation_files(name, action):
    """Like get_monster_files, for any of a monster's animations. action: "walk" or "slam".
    Returns (sheets, still_picture), e.g. for ("Boss", "slam"): Monsters/Boss/boss_slam_side.png, ..."""
    folder = os.path.join(MONSTERS_DIR, name)
    start = name.lower()
    sheets = {}
    for direction in ["side", "up", "down"]:
        sheets[direction] = os.path.join(folder, start + "_" + action + "_" + direction + ".png")
    still_picture = os.path.join(folder, start + "_side.png")
    return sheets, still_picture


def get_exit_damage(monster):
    """How much health the player loses when this monster gets through the exit portal:
    its remaining health divided by EXIT_DAMAGE_DIVIDER, rounded up (so even a nearly-beaten monster takes 1)."""
    damage = math.ceil(monster.health / EXIT_DAMAGE_DIVIDER)
    if damage < 1:
        damage = 1
    return damage


def get_reward(monster, difficulty):
    """Crystals the player earns for defeating this monster: the difficulty's "reward_rate" of its cost
    (Splitlings aren't in MONSTER_TYPES, so they give SPLITLING_REWARD)."""
    if monster.kind not in MONSTER_TYPES:
        return SPLITLING_REWARD
    if difficulty not in DIFFICULTIES:
        difficulty = "Easy"             # validation: unknown difficulty -> Easy, so it doesn't crash
    return int(MONSTER_TYPES[monster.kind]["cost"] * DIFFICULTIES[difficulty]["reward_rate"])


def get_monster_height(name):
    """How tall (in pixels) a type of monster is drawn: its size from MONSTER_TYPES times the Grunt's height."""
    return round(GRUNT_HEIGHT * MONSTER_TYPES[name]["size"])


mouse_hidden = False    # True while the announcement or feedback box covers the screen (change 207)
mouse_blocker = None    # a function that says "the tutorial has greyed out this spot" (change 211)


def get_mouse_position():
    """Returns where the mouse is, in game coordinates (0-1280 across, 0-720 down).
    pygame.mouse.get_pos() only finds out where the mouse is after the mouse MOVES, so if the game
    opens with the mouse already resting on a button, the button wouldn't grow until you moved it.
    Instead, this asks the computer where the cursor is on the whole screen and converts that
    into a position in the game. Returns: (x, y)."""
    if mouse_hidden:
        return (-1000, -1000)       # so the buttons behind don't grow
    position = get_real_mouse_position()
    if mouse_blocker is not None and mouse_blocker(position):
        return (-1000, -1000)       # pointing at something greyed out by the tutorial: it isn't pointed at
    return position


def get_real_mouse_position():
    """Where the mouse really is, whatever is covering it (see get_mouse_position)."""
    desktop_x, desktop_y = pygame.mouse.get_pos(desktop=True)
    window_x, window_y = pygame.display.get_window_position()
    # Change 192: the game is drawn at RENDER_SCALE (with black bars if the screen isn't 16:9), so the position in
    # the window is turned back into game pixels by screen_to_game (canvas.py)
    return screen_to_game(desktop_x - window_x, desktop_y - window_y)


def get_map_files():
    """Returns the paths of up to 4 map images from assets/Maps, sorted by name: the 3 maps on the map select
    screen, then the tutorial map ("Map 4.png", change 188)."""
    if not os.path.isdir(MAPS_DIR):
        return []

    # Find every .png file in the Maps folder
    files = []
    for file_name in os.listdir(MAPS_DIR):
        if file_name.lower().endswith(".png"):
            files.append(file_name)
    files.sort()

    # Turn the first 4 file names into full paths
    paths = []
    for file_name in files[:4]:
        paths.append(os.path.join(MAPS_DIR, file_name))
    return paths


# Loading a font is slow, so each size is loaded once and then kept here to be reused
font_cache = {}


def get_font(size):
    if size not in font_cache:
        font_cache[size] = pygame.font.Font(None, size)
    return font_cache[size]


def draw_text(surface, text, size, colour, centre):
    """Writing with its middle at centre. Change 162: it is now the game's pixel writing (hard edges and a black
    outline - see make_pixel_text in effects.py), so every screen that uses draw_text matches the pixel-art look.
    It used to be smooth writing."""
    draw_pixel_text(surface, text, size, colour, centre)


def draw_outlined_text(surface, text, size, colour, centre):
    """Writing that can be read on top of any map. The pixel writing already has a black outline round it, so
    (change 162) this is now the same as draw_text."""
    draw_pixel_text(surface, text, size, colour, centre)


# ---------- Button class ----------

class Button:
    """A clickable button. Shows an image if one is given, otherwise a coloured box."""

    def __init__(self, x, y, width, height, text, colour, round_shape=False, image_path=None,
                 selected_image_path=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.colour = colour
        self.round_shape = round_shape
        self.image = None
        self.selected_image = None      # a second picture, used when the button is the chosen one
        if image_path:
            img = load_image(image_path)
            # Cut off the empty see-through space around the picture, so the
            # button (and the area you can click) is only the visible part
            visible_area = img.get_bounding_rect(min_alpha=200)
            img = img.subsurface(visible_area)
            new_height = int(img.get_height() * width / img.get_width())   # keeps its shape
            self.image = self.make_picture(img, (width, new_height))
            # A mask remembers which pixels of the picture can be seen,
            # so the rounded corners of a button don't count as part of it
            self.mask = pygame.mask.from_surface(self.image)
            self.hover_image = self.make_picture(img, (int(width * 1.1), int(new_height * 1.1)))
            self.rect = self.image.get_rect(center=self.rect.center)
            if selected_image_path:
                # Same size as the normal picture, so it is cut and scaled the same way
                selected = load_image(selected_image_path).subsurface(visible_area)
                self.selected_image = self.make_picture(selected, (width, new_height))
                self.selected_hover_image = self.make_picture(selected, (int(width * 1.1), int(new_height * 1.1)))

    def make_picture(self, image, size):
        """The button's picture at one size, with a sharp copy made from the whole file (change 192)."""
        picture = pygame.transform.scale(image, size)
        if get_render_scale() != 1:
            set_sharp(picture, make_sharp_from_file(image, size))
        return picture

    def mouse_is_over(self, position):
        """True only if the position is on the button itself (not the see-through space around it)."""
        if not self.rect.collidepoint(position):
            return False
        if self.image is None:
            return True
        # Check the pixel under the mouse is a visible part of the picture
        return self.mask.get_at((position[0] - self.rect.x, position[1] - self.rect.y)) == 1

    def draw(self, surface, selected=False, can_hover=True):
        # can_hover is False when something (like the quit pop-up) is covering this button,
        # so it doesn't light up or grow when the mouse goes over it
        if can_hover:
            mouse_over = self.mouse_is_over(get_mouse_position())
        else:
            mouse_over = False

        # Image button: grows slightly when the mouse is over it
        if self.image:
            if selected and self.selected_image is not None:
                normal = self.selected_image
                bigger = self.selected_hover_image
            else:
                normal = self.image
                bigger = self.hover_image
            if mouse_over:
                surface.blit(bigger, bigger.get_rect(center=self.rect.center))
            else:
                surface.blit(normal, self.rect)
            return

        # Coloured box button (used until there is an image)
        # When the mouse is over it, make the colour lighter (add 40 to red, green and blue, max 255)
        if mouse_over:
            red = min(self.colour[0] + 40, 255)
            green = min(self.colour[1] + 40, 255)
            blue = min(self.colour[2] + 40, 255)
            colour = (red, green, blue)
        else:
            colour = self.colour

        if self.round_shape:
            draw_ellipse(surface, colour, self.rect)
            if selected:
                draw_ellipse(surface, YELLOW, self.rect, 4)
        else:
            # Change 165: a chunky pixel-art box (dark border, light top/left edge, dark bottom/right edge)
            # instead of a smooth rounded rectangle, to match the rest of the game
            draw_pixel_panel(surface, self.rect, (colour[0], colour[1], colour[2], 255))
            if selected:
                draw_rect(surface, YELLOW, self.rect, 4)
        draw_text(surface, self.text, 36, WHITE, self.rect.center)

    def is_clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.mouse_is_over(event.pos))


# ---------- Test monster (placeholder for the real Monster class) ----------

def smooth_path(points, passes):
    """Rounds off the corners of a path so monsters turn smoothly instead of snapping round corners.
    It uses "corner cutting" (Chaikin's method): every line between two points is replaced by
    two new points, a quarter and three quarters of the way along it, which cuts each corner off.
    Doing this more than once makes the corners rounder each time.
    points: list of (x, y) waypoints. passes: how many times to cut the corners.
    Returns a new list of (x, y) points. The first and last points (the portals) stay the same."""
    for count in range(passes):
        new_points = [points[0]]
        for i in range(len(points) - 1):
            x1 = points[i][0]
            y1 = points[i][1]
            x2 = points[i + 1][0]
            y2 = points[i + 1][1]
            new_points.append((x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25))     # a quarter of the way along
            new_points.append((x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75))     # three quarters of the way along
        new_points.append(points[-1])
        points = new_points
    return points


class Shockwave:
    """The ring that spreads out along the ground from the Boss's foot when it slams the ground.
    It grows from nothing to 'radius' pixels over SHOCKWAVE_FRAMES frames, fading out as it goes."""

    def __init__(self, x, y, radius):
        self.x = x                      # where the foot hit the ground
        self.y = y
        self.radius = radius
        self.age = 0                    # frames since the slam

    def update(self):
        self.age = self.age + 1

    def is_finished(self):
        return self.age >= SHOCKWAVE_FRAMES

    def draw(self, surface):
        progress = self.age / SHOCKWAVE_FRAMES          # 0 at the slam, 1 when it has spread right out
        size = int(self.radius * progress)
        if size < 4:
            return
        fade = int(230 * (1 - progress))                # see-through-ness: fades out as it spreads
        # Drawn on its own see-through surface so the rings can be partly see-through
        rings = make_layer(surface, (size * 2 + 8, size * 2 + 8))      # (sharp on the screen - change 192)
        centre = (size + 4, size + 4)
        red, green, blue = SHOCKWAVE_COLOUR
        draw_circle(rings, (red, green, blue, fade), centre, size, 6)                 # outer ring
        draw_circle(rings, (red, green, blue, fade // 2), centre, int(size * 0.7), 3)  # inner ring
        surface.blit(rings, (int(self.x) - size - 4, int(self.y) - size - 4))


class TestMonster:
    """Moves along a fixed list of waypoints (no pathfinding, as in the Analysis)."""

    def __init__(self, waypoints, animations, stride, speed=2, fly_height=0, slam_animations=None,
                 health=100, kind="Grunt"):
        """waypoints: list of (x, y) points to walk along.
        animations: dictionary of frame lists for "right", "left", "up_right", "up_left", "down_right" and
        "down_left" (the up/down ones can be None).
        stride: how many pixels it walks in one full walk cycle. speed: pixels moved each frame.
        fly_height: how many pixels above the path it flies (0 = it walks on the path).
        slam_animations: its leg-lifting pictures (same layout as animations) if it slams the ground
        every so often (the Boss), or None if it doesn't.
        health: how much damage it can take. kind: which type of monster it is, e.g. "Tank"."""
        self.kind = kind
        self.max_health = health
        self.health = health            # what's left of it decides how much it hurts the player at the exit
        self.waypoints = waypoints
        self.x = waypoints[0][0]        # start at the first waypoint
        self.y = waypoints[0][1]
        self.target_index = 1           # the waypoint it is walking towards
        self.speed = speed
        self.animations = animations
        self.stride = stride
        self.distance_walked = 0        # used to pick the walking frame, so the feet match the ground
        self.facing_right = True
        self.direction = "right"        # "right", "left", "up" or "down"
        self.animation_name = "right"   # the walking animation being shown now
        self.old_animation_name = "right"   # the one it was using before its last turn
        self.turn_frames_left = 0       # frames left of the old view fading out after a turn
        self.fly_height = fly_height
        # A flying monster has a see-through shadow on the path under it, so you can see where it is
        # (made once here, not every frame). Its width is a bit under half the monster's width.
        self.shadow = None
        if fly_height > 0:
            width = int(animations["right"][0].get_width() * 0.45)
            height = int(width * 0.3)
            self.shadow = pygame.Surface((width, height), pygame.SRCALPHA)
            draw_ellipse(self.shadow, MONSTER_SHADOW_COLOUR, (0, 0, width, height))
        # Ground slam (only if it has slam pictures)
        self.slam_animations = slam_animations
        self.slams = slam_animations is not None
        self.slam_timer = SLAM_EVERY    # frames until the next slam
        self.slam_frames_left = 0       # frames left of the slam it is doing now (0 = not slamming)
        self.slam_landed = False        # True only on the frame its foot hits the ground (so towers get stunned)
        self.shockwave = None           # the spreading ring from its last slam, or None
        self.reached_exit = False       # True once it has walked into the exit portal (then it is removed)

    def is_flying(self):
        """True if this monster flies (like the Flyer). Flying monsters go over Spikes and Barriers,
        and only towers that can hit the air can shoot them."""
        return self.fly_height > 0

    def update(self):
        """Moves the monster exactly 'speed' pixels along the path each frame.
        If it reaches a waypoint part-way through a frame, it uses the rest of that frame's
        movement to carry on towards the next waypoint, so it never slows down at waypoints.
        A monster that slams (the Boss) stands still while it is slamming."""
        self.slam_landed = False
        if self.shockwave is not None:
            self.shockwave.update()
            if self.shockwave.is_finished():
                self.shockwave = None
        if self.slams:
            if self.update_slam():
                return                          # standing still while it slams the ground

        if self.target_index >= len(self.waypoints):
            # Reached the exit portal: it is finished (the game removes it - it does NOT start again)
            self.reached_exit = True
            return

        start_x = self.x                    # remembered so we know which way it moved
        start_y = self.y
        distance_left = self.speed          # how far it can still move this frame
        while distance_left > 0 and self.target_index < len(self.waypoints):
            target_x = self.waypoints[self.target_index][0]
            target_y = self.waypoints[self.target_index][1]

            # How far away the next waypoint is (Pythagoras)
            dx = target_x - self.x
            dy = target_y - self.y
            distance = math.sqrt(dx * dx + dy * dy)

            if distance <= distance_left:
                # It can reach this waypoint this frame: go onto it, then keep going with what's left
                self.x = target_x
                self.y = target_y
                distance_left = distance_left - distance
                self.target_index = self.target_index + 1
            else:
                # Move the rest of the way towards the waypoint
                self.x = self.x + dx / distance * distance_left
                self.y = self.y + dy / distance * distance_left
                distance_left = 0

        moved_x = self.x - start_x
        moved_y = self.y - start_y
        self.distance_walked = self.distance_walked + self.speed
        self.update_direction(moved_x, moved_y)
        self.update_turn()

    def update_slam(self):
        """The ground slam. Counts down to the next slam. A slam has two parts: first it lifts its leg
        (SLAM_WIND_UP frames), then it stamps it down - a shockwave spreads out from its foot - and it waits
        SLAM_RECOVER frames before walking on. Returns True while it is slamming (so it doesn't move)."""
        if self.slam_frames_left == 0:
            self.slam_timer = self.slam_timer - 1
            if self.slam_timer > 0:
                return False                    # not time to slam yet: keep walking
            # Time to slam
            self.slam_timer = SLAM_EVERY
            self.slam_frames_left = SLAM_WIND_UP + SLAM_RECOVER

        self.slam_frames_left = self.slam_frames_left - 1
        if self.slam_frames_left == SLAM_RECOVER:
            # The leg is up and comes down: the foot hits the ground
            self.slam_landed = True
            self.shockwave = Shockwave(self.x, self.y + MONSTER_FEET_OFFSET, SLAM_RADIUS)
        if self.slam_frames_left == 0:
            self.distance_walked = 0            # walks on from the "both feet down" frame it landed on
        return True

    def update_direction(self, moved_x, moved_y):
        """Works out which way the monster is facing from how it moved this frame.
        moved_x, moved_y: how far it moved across and down. It only switches between side-on and
        up/down when one is clearly bigger (1.5 times), so it doesn't flicker on diagonal bends."""
        # It turns to face left or right when a good part of its movement (30%) is sideways. This is compared with
        # how far it moved, not a fixed number of pixels, so slow monsters (and slowed ones) turn round too
        moved = math.sqrt(moved_x * moved_x + moved_y * moved_y)
        if moved > 0:
            if moved_x > moved * 0.3:
                self.facing_right = True
            elif moved_x < -moved * 0.3:
                self.facing_right = False

        if self.direction == "up" or self.direction == "down":
            walking_up_or_down = abs(moved_x) * 1.5 < abs(moved_y)
        else:
            walking_up_or_down = abs(moved_y) > abs(moved_x) * 1.5

        if walking_up_or_down and moved_y < 0:
            self.direction = "up"           # walking up the screen = we see its back
        elif walking_up_or_down and moved_y > 0:
            self.direction = "down"         # walking down the screen = we see its front
        elif self.facing_right:
            self.direction = "right"
        else:
            self.direction = "left"

    def get_animation_name(self):
        """Returns which walking animation to use now, e.g. "right" or "up_left".
        Walking up or down, it looks towards the last side it walked to (its head is turned that way)."""
        if self.facing_right:
            side = "right"
        else:
            side = "left"
        if self.direction == "up" or self.direction == "down":
            name = self.direction + "_" + side
            if self.animations[name] is None:
                # No back/front pictures: use the side walk, facing the last side it walked towards
                name = side
        else:
            name = self.direction
        return name

    def update_turn(self):
        """Called every frame after moving. If the monster has just turned (its animation changed),
        it remembers the old animation so the old view can fade out over the new one."""
        name = self.get_animation_name()
        if name != self.animation_name:
            self.old_animation_name = self.animation_name
            self.animation_name = name
            if self.distance_walked > self.speed:
                self.turn_frames_left = TURN_BLEND_FRAMES
            # (on its very first step there is nothing to fade from, so it just starts the right way)
        elif self.turn_frames_left > 0:
            self.turn_frames_left = self.turn_frames_left - 1

    def get_frame(self, animation_name):
        """Returns the picture to draw this frame from the given animation. The frame number comes from
        how far it has walked, so one full walk cycle always covers the same distance (the planted foot
        doesn't slide). Every direction uses the same frame number, so the legs carry on in step when it turns."""
        frames = self.animations[animation_name]
        position_in_cycle = (self.distance_walked % self.stride) / self.stride    # 0 to just under 1
        number = int(position_in_cycle * len(frames))
        return frames[number]

    def get_slam_frame(self, animation_name):
        """The picture to draw while slamming. While lifting its leg it goes through its slam pictures
        (the leg coming up higher and higher). Then it shows the walk frame with both feet down, squashed
        down a little for a moment as it lands, so the stamp looks heavy."""
        if self.slam_frames_left > SLAM_RECOVER:
            lifting = self.slam_animations[animation_name]
            if lifting is None:
                lifting = self.slam_animations["right"]         # no front/back slam pictures: use the side ones
            frames_done = SLAM_WIND_UP + SLAM_RECOVER - self.slam_frames_left
            progress = frames_done / SLAM_WIND_UP              # 0 to just under 1 while the leg lifts
            number = int(len(lifting) * progress)
            return lifting[number]
        image = self.animations[animation_name][0]
        if self.slam_frames_left > SLAM_RECOVER - SLAM_SQUASH_FRAMES:
            width = int(image.get_width() * 1.04)               # a bit wider...
            height = int(image.get_height() * 0.94)             # ...and shorter
            image = resize_picture(image, (width, height), smooth=True)
        return image

    def draw_shockwave(self, surface):
        """Draws the shockwave ring from its last slam (if there is one). It is drawn separately, before
        the monsters and towers, because it spreads along the ground under them."""
        if self.shockwave is not None:
            self.shockwave.draw(surface)

    def draw(self, surface):
        """Draws the monster's current walking frame standing on its position on the path (feet on the path).
        A flying monster is drawn fly_height pixels higher, with its shadow on the path below it.
        While slamming it shows its slam pictures instead.
        Just after a turn, the old view is drawn on top, getting more see-through each frame."""
        ground = (int(self.x), int(self.y) + MONSTER_FEET_OFFSET)
        if self.shadow is not None:
            surface.blit(self.shadow, self.shadow.get_rect(center=ground))
        feet = (ground[0], ground[1] - self.fly_height)
        if self.slam_frames_left > 0:
            image = self.get_slam_frame(self.animation_name)
            surface.blit(image, image.get_rect(midbottom=feet))
            return
        image = self.get_frame(self.animation_name)
        surface.blit(image, image.get_rect(midbottom=feet))
        if self.turn_frames_left > 0:
            # A copy is used so the frame stored in the animation isn't left see-through
            old_image = copy_picture(self.get_frame(self.old_animation_name))
            old_image.set_alpha(int(255 * self.turn_frames_left / (TURN_BLEND_FRAMES + 1)))
            surface.blit(old_image, old_image.get_rect(midbottom=feet))


# ---------- Helper functions for the towers ----------

def distance_between(x1, y1, x2, y2):
    """Distance between two points (Pythagoras)."""
    dx = x2 - x1
    dy = y2 - y1
    return math.sqrt(dx * dx + dy * dy)


def get_direction(angle):
    """Turns an angle (0 = up) into a direction: how far right and how far down one step goes."""
    radians = math.radians(angle)
    step_right = -math.sin(radians)
    step_down = -math.cos(radians)
    return (step_right, step_down)


def draw_range_circle(surface, x, y, radius, colour):
    """Draws a see-through circle with a solid edge."""
    circle = make_layer(surface, (radius * 2, radius * 2))     # (sharp on the screen - change 192)
    draw_circle(circle, (colour[0], colour[1], colour[2], 70), (radius, radius), radius)
    draw_circle(circle, (colour[0], colour[1], colour[2], 220), (radius, radius), radius, 2)
    surface.blit(circle, (x - radius, y - radius))


def wrap_text(text, max_characters):
    """Splits a sentence into lines that are no longer than max_characters."""
    lines = []
    current = ""
    for word in text.split(" "):
        if len(current) + len(word) + 1 > max_characters:
            lines.append(current)
            current = word
        elif current == "":
            current = word
        else:
            current = current + " " + word
    lines.append(current)
    return lines


def fit_picture(picture, max_width, max_height):
    """Makes a picture smaller (keeping its shape) so it fits inside a box."""
    scale = min(max_width / picture.get_width(), max_height / picture.get_height(), 1)
    new_size = (int(picture.get_width() * scale), int(picture.get_height() * scale))
    return resize_picture(picture, new_size, smooth=True)       # (and its sharp copy - change 192)


def get_ground_y(thing):
    """Where a tower or monster touches the ground. Used to sort them top to bottom, so ones lower
    on the screen are drawn in front (looks 3D)."""
    if isinstance(thing, Monster):
        return thing.y + MONSTER_FEET_OFFSET        # a monster's feet are a little below its path point
    return thing.y                                  # a tower's y is the middle of its base


# ---------- Monster: a walking monster with health (inherits from TestMonster) ----------

class Monster(TestMonster):
    """A monster in the game: TestMonster (walking along the path, its pictures) plus taking damage, being
    slowed and poisoned, and being blocked by barriers. Every monster in the waves is one of these."""

    def __init__(self, waypoints, animations, stride, speed, health, size, fly_height=0, kind="Grunt",
                 slam_animations=None):
        """waypoints, animations, stride, speed, fly_height and slam_animations are the same as TestMonster.
        health: how much damage it takes to defeat it. size: 1 = Grunt, 2 = the Boss (twice as big).
        kind: which type of monster it is, e.g. "Splitter" (some types do something special when defeated)."""
        # (health and kind are kept by TestMonster, so it knows how much it hurts at the exit)
        TestMonster.__init__(self, waypoints, animations, stride, speed, fly_height, slam_animations, health, kind)
        # Set when it is defeated, so the game can react (e.g. a Splitter splits) - with where it was
        self.just_defeated = False
        self.defeated_at = None         # (x, y, target_index) where it was defeated
        self.normal_speed = speed
        self.size = size
        self.height = animations["right"][0].get_height()      # how tall its pictures are drawn
        self.slow_timer = 0
        self.poison_timer = 0
        self.poison_strength = 1        # how many times stronger its poison is (the poison tower's damage upgrades)
        self.defeated = 0               # how many times it has been "killed" (for testing)
        self.flash_timer = 0            # frames left of flashing white after a tower hit it
        self.announced = False          # has the game announced it arriving yet? (only the Boss is announced)
        self.status_frame = 0           # counts frames, to animate the slowed / poisoned effects

    def get_body_centre(self):
        """The middle of its body. Towers aim here, not at its feet (a flying monster's body is higher up)."""
        feet_y = self.y + MONSTER_FEET_OFFSET - self.fly_height
        return (self.x, feet_y - self.height * 0.45)

    def take_damage(self, amount):
        """Loses health. At 0 it is defeated: the game removes it at the end of this frame (and a Splitter splits)."""
        if self.just_defeated:
            return                      # already defeated this frame (e.g. hit by two towers at once)
        self.health = self.health - amount
        if self.health <= 0:
            # Defeated: remember where (for splitting)
            self.just_defeated = True
            self.defeated_at = (self.x, self.y, self.target_index)
            self.defeated = self.defeated + 1

    def update(self, barriers=None):
        """Moves the monster on by one frame (poison, slowing, being blocked by a barrier, then walking).
        barriers: the barriers on its side of the game (None = no barriers)."""
        if barriers is None:
            barriers = []
        if self.flash_timer > 0:
            self.flash_timer = self.flash_timer - 1
        self.status_frame = self.status_frame + 1
        # Poison: lose some health every POISON_TICK frames while poisoned (change 153: POISON_TICK_DAMAGE plus
        # POISON_PERCENT of its full health, times the poison tower's damage upgrades - was just 1)
        if self.poison_timer > 0:
            self.poison_timer = self.poison_timer - 1
            if self.poison_timer % POISON_TICK == 0:
                tick = (POISON_TICK_DAMAGE + POISON_PERCENT * self.max_health) * self.poison_strength
                self.take_damage(tick)

        # Slowed: half speed while the slow timer is running
        if self.slow_timer > 0:
            self.slow_timer = self.slow_timer - 1
            self.speed = self.normal_speed / 2
        else:
            self.speed = self.normal_speed

        # Blocked by a barrier: stop and attack it instead of moving (flying monsters just fly over it)
        if not self.is_flying():
            for barrier in barriers:
                if distance_between(self.x, self.y, barrier.x, barrier.y) < 30:
                    barrier.health = barrier.health - 2
                    barrier.register_hit(self.x, self.y)      # (shakes and sparks - change 183)
                    return

        TestMonster.update(self)            # move along the waypoints

    def get_shown_picture(self):
        """The picture TestMonster.draw shows this frame (the same choice it makes)."""
        if self.slam_frames_left > 0:
            return self.get_slam_frame(self.animation_name)
        return self.get_frame(self.animation_name)

    def get_feet(self):
        """Where the bottom middle of its picture is drawn."""
        return (int(self.x), int(self.y) + MONSTER_FEET_OFFSET - self.fly_height)

    def draw_status_effects(self, surface):
        """Animations on a monster that is slowed or poisoned (change 135), drawn on top of it:
        slowed = tinted icy blue, with ICE_SPARKLES little ice sparkles circling it and twinkling;
        poisoned = a green tint that pulses, with POISON_BUBBLES bubbles rising off it and popping.
        Everything is worked out from status_frame, so nothing has to be stored for each sparkle or bubble."""
        picture = self.get_shown_picture()
        feet = self.get_feet()
        centre = self.get_body_centre()
        if self.slow_timer > 0:
            tint = get_tinted_picture(picture, SLOW_TINT)
            tint.set_alpha(95)
            surface.blit(tint, tint.get_rect(midbottom=feet))
        if self.poison_timer > 0:
            pulse = (math.sin(self.status_frame * 0.15) + 1) / 2          # goes 0 -> 1 -> 0 over and over
            tint = get_tinted_picture(picture, POISON_TINT)
            tint.set_alpha(int(30 + 60 * pulse))
            surface.blit(tint, tint.get_rect(midbottom=feet))

        if self.slow_timer > 0:
            # Ice sparkles going round it in a flat circle (each a little pixel-art "+" that twinkles)
            for number in range(ICE_SPARKLES):
                angle = self.status_frame * 0.06 + number * 2 * math.pi / ICE_SPARKLES
                x = int(centre[0] + math.cos(angle) * 24 * self.size)
                y = int(centre[1] + math.sin(angle) * 10 * self.size + math.sin(angle * 2) * 8 * self.size)
                x = x - x % 2                               # line up to a 2-pixel grid, so it looks pixelated
                y = y - y % 2
                twinkle = (self.status_frame + number * 7) % 24
                draw_rect(surface, WHITE, (x - 2, y - 2, 4, 4))
                if twinkle < 12:                            # the arms show for half the time (twinkling)
                    draw_rect(surface, (150, 220, 255), (x - 6, y - 1, 12, 2))
                    draw_rect(surface, (150, 220, 255), (x - 1, y - 6, 2, 12))

        if self.poison_timer > 0:
            # Bubbles rising off its body: each grows as it rises, then pops (a little ring of dots)
            for number in range(POISON_BUBBLES):
                progress = ((self.status_frame + number * 17) % 50) / 50         # 0 = just appeared, 1 = gone
                x = int(centre[0] + (number - 1) * 12 * self.size + math.sin(self.status_frame * 0.1 + number) * 3)
                y = int(centre[1] - 10 * self.size - progress * 34 * self.size)
                x = x - x % 2
                y = y - y % 2
                if progress < 0.85:
                    radius = 3 + int(progress * 4)
                    draw_circle(surface, (30, 70, 20), (x, y), radius + 1)       # dark outline
                    draw_circle(surface, (120, 235, 60), (x, y), radius)
                    draw_rect(surface, (220, 255, 190), (x - radius // 2 - 1, y - radius // 2 - 1, 2, 2))
                else:
                    # Popping: 4 dots flying apart
                    spread = 6 + int((progress - 0.85) * 40)
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        draw_rect(surface, (160, 245, 100), (x + dx * spread - 1, y + dy * spread - 1, 2, 2))

    def draw(self, surface):
        feet_x = int(self.x)
        feet_y = int(self.y) + MONSTER_FEET_OFFSET
        # Frozen / poisoned rings on the ground round its feet (drawn first, so they are under it)
        ring = pygame.Rect(0, 0, 44 * self.size, 16 * self.size)
        ring.center = (feet_x, feet_y)
        if self.slow_timer > 0:
            draw_ellipse(surface, (120, 210, 255), ring, 3)                  # frozen ring
        if self.poison_timer > 0:
            draw_ellipse(surface, (120, 230, 60), ring.inflate(10, 4), 2)    # poison ring

        TestMonster.draw(self, surface)         # the walking animation
        if self.slow_timer > 0 or self.poison_timer > 0:
            self.draw_status_effects(surface)   # frozen / poisoned animations
        if self.flash_timer > 0:
            # Just been hit: a white copy of its picture on top, fading out
            white = get_white_picture(self.get_shown_picture())
            white.set_alpha(int(230 * self.flash_timer / HIT_FLASH_FRAMES))
            surface.blit(white, white.get_rect(midbottom=self.get_feet()))

        # Health bar above its head (kept on the screen if the monster is near the top).
        # The rings stay on the ground, but a flying monster's head is fly_height higher up.
        bar_width = 40 * self.size
        bar_x = feet_x - bar_width // 2
        bar_y = feet_y - self.fly_height - self.height - 8
        if bar_y < 2:
            bar_y = 2
        draw_rect(surface, BLACK, (bar_x - 1, bar_y - 1, bar_width + 2, 8))
        width = int(bar_width * self.health / self.max_health)
        draw_rect(surface, GREEN, (bar_x, bar_y, width, 6))


# ---------- Towers ----------

class Tower:
    """A tower that scans until a monster is in range, turns to face it, and fires once aimed."""

    def __init__(self, kind, x, y, pictures):
        self.kind = kind                    # e.g. "Standard"
        self.stats = TOWER_TYPES[kind]
        self.x = x                          # centre of the tower's base
        self.y = y
        self.pictures = pictures
        self.angle = 0                      # which way the gun points (0 = up)
        self.reload_timer = 0
        self.flash_timer = 0
        self.boosted = False                # True when a Support tower is nearby
        self.boost = 1                      # how many times faster a Support tower makes it fire (1 = not boosted)
        self.stun_timer = 0                 # frames left of being stunned by the Boss's ground slam
        self.last_target = None             # the monster it last fired at (for drawing the bullet line)
        self.upgrades = []                  # the names of the upgrades bought for it (see TOWER_UPGRADES)
        self.spent = self.stats["cost"]     # crystals spent on it so far (selling gives back SELL_RATE of this)
        self.defeated = 0                   # how many monsters its shots have defeated
        self.target_mode = "First"          # which monster it aims at (T changes it - see TARGET_MODES)
        self.turned_gun = TurnedPicture()   # draws the gun turned to aim (change 192 - see canvas.py)

    def get_multiplier(self, effect):
        """How much the upgrades bought improve one thing about it (e.g. "range"): 1 = no upgrade,
        1.25 = 25% better. If two upgrades improve the same thing, they multiply together."""
        multiplier = 1
        if self.kind in TOWER_UPGRADES:
            for path in TOWER_UPGRADES[self.kind]:
                for upgrade in path:
                    if upgrade["name"] in self.upgrades and upgrade["effect"] == effect:
                        multiplier = multiplier * upgrade["amount"]
        return multiplier

    def get_tier(self, path_number):
        """How many tiers of upgrade path 0 or 1 have been bought (0, 1 or 2). Change 142."""
        if self.kind not in TOWER_UPGRADES:
            return 0
        if path_number < 0 or path_number >= len(TOWER_UPGRADES[self.kind]):
            return 0
        tier = 0
        for upgrade in TOWER_UPGRADES[self.kind][path_number]:
            if upgrade["name"] in self.upgrades:
                tier = tier + 1
        return tier

    def get_next_upgrade(self, path_number):
        """The next upgrade that can be bought on path 0 or 1, or None if that path is maxed (or doesn't
        exist). Tiers are bought in order, so this is the first one on the path not bought yet."""
        if self.kind not in TOWER_UPGRADES:
            return None
        if path_number < 0 or path_number >= len(TOWER_UPGRADES[self.kind]):
            return None
        tier = self.get_tier(path_number)
        path = TOWER_UPGRADES[self.kind][path_number]
        if tier >= len(path):
            return None
        return path[tier]

    def is_fully_upgraded(self):
        """True when every tier of every path has been bought."""
        if self.kind not in TOWER_UPGRADES:
            return False
        for path_number in range(len(TOWER_UPGRADES[self.kind])):
            if self.get_next_upgrade(path_number) is not None:
                return False
        return True

    def get_range(self):
        """Range in pixels (10% further when boosted by a Support tower, and further with a range upgrade)."""
        tower_range = self.stats["range"] * METRE * self.get_multiplier("range")
        if self.boosted:
            tower_range = tower_range * 1.1
        return int(tower_range)

    def get_fire_delay(self):
        """Frames between shots (fewer = faster): faster with a "speed" upgrade, and when boosted by a Support
        tower (self.boost times as fast). When stunned by the Boss's slam it fires at SLAM_STUN_RATE (half) the
        rate it did before, so the frames between shots are divided by 0.5 (doubled) - boosted or not."""
        delay = self.stats["fire_delay"] / self.get_multiplier("speed")
        if self.boosted:
            delay = delay / self.boost
        delay = int(delay)
        if self.stun_timer > 0:
            delay = int(delay / SLAM_STUN_RATE)
        return delay

    def get_damage(self):
        """Damage of each shot (more with a "damage" upgrade)."""
        return self.stats["damage"] * self.get_multiplier("damage")

    def get_boost(self):
        """Support towers only: how many times faster the towers it boosts fire (more with Overdrive)."""
        boost = SUPPORT_BOOST
        if self.get_multiplier("boost") > 1:
            boost = self.get_multiplier("boost")
        return boost

    def is_stunned(self):
        return self.stun_timer > 0

    def get_gun_end(self):
        direction = get_direction(self.angle)
        length = self.pictures["barrel_length"]
        end_x = self.x + direction[0] * length
        end_y = self.y + self.pictures["pivot_offset"] + direction[1] * length
        return (int(end_x), int(end_y))

    def turn_towards(self, target_angle, speed):
        """Turns the gun a little towards target_angle, the short way round."""
        difference = (target_angle - self.angle + 180) % 360 - 180     # between -180 and 180
        if abs(difference) <= speed:
            self.angle = target_angle
        elif difference > 0:
            self.angle = self.angle + speed
        else:
            self.angle = self.angle - speed
        return difference

    def update(self, target):
        """target: the monster to shoot at (chosen by the game), or None if no monster is in range.
        Returns True on the frame the tower fires."""
        if self.reload_timer > 0:
            self.reload_timer = self.reload_timer - 1
        if self.flash_timer > 0:
            self.flash_timer = self.flash_timer - 1
        if self.stun_timer > 0:
            self.stun_timer = self.stun_timer - 1

        fired = False
        if target is not None:
            aim = target.get_body_centre()          # aim at its body, not its feet
            dx = aim[0] - self.x
            dy = aim[1] - (self.y + self.pictures["pivot_offset"])
            target_angle = math.degrees(math.atan2(-dy, dx)) - 90
            difference = self.turn_towards(target_angle, TURN_SPEED)
            if abs(difference) <= AIM_TOLERANCE and self.reload_timer == 0:
                self.reload_timer = self.get_fire_delay()
                self.flash_timer = FLASH_TIME
                self.last_target = target
                fired = True
        else:
            self.angle = self.angle + IDLE_TURN_SPEED      # nothing in range: slowly scan round
        self.angle = self.angle % 360
        return fired

    def draw(self, surface):
        base = self.pictures["base"]
        surface.blit(base, base.get_rect(center=(self.x, self.y + self.pictures["base_offset"])))

        # Use the firing picture (with flames / cloud / ice) just after a shot
        if self.flash_timer > 0:
            gun = self.pictures["gun_firing"]
            recoil = RECOIL
        else:
            gun = self.pictures["gun"]
            recoil = 0
        direction = get_direction(self.angle)
        gun_x = self.x - direction[0] * recoil
        gun_y = self.y + self.pictures["pivot_offset"] - direction[1] * recoil
        self.turned_gun.draw(surface, gun, self.angle, (int(gun_x), int(gun_y)))

        if self.boosted:
            draw_text(surface, "+", 30, YELLOW, (self.x + 26, self.y - 30))   # boosted by Support
        if self.is_stunned():
            self.draw_stunned(surface)

    def draw_stunned(self, surface):
        """Three purple sparks circling above the tower while it is stunned (like it's dizzy)."""
        for number in range(3):
            angle = math.radians(self.stun_timer * 6 + number * 120)       # they go round as the timer counts down
            spark_x = int(self.x + math.cos(angle) * 22)
            spark_y = int(self.y - 52 + math.sin(angle) * 7)
            draw_circle(surface, BLACK, (spark_x, spark_y), 7)               # dark edge so it shows up
            draw_circle(surface, SHOCKWAVE_COLOUR, (spark_x, spark_y), 5)
            draw_circle(surface, WHITE, (spark_x, spark_y), 2)

    def draw_shot(self, surface, target):
        """Bullet line from the end of the barrel to the target's body."""
        gun_end = self.get_gun_end()
        aim = target.get_body_centre()
        draw_line(surface, self.stats["shot_colour"], gun_end, (int(aim[0]), int(aim[1])), 3)

    def get_click_middle(self):
        """The middle of the part of the tower you click on (a little above its base)."""
        return (self.x, self.y - 8)

    def is_clicked(self, pos):
        """True if the mouse position is on this tower. Change 149: a smaller circle (TOWER_CLICK_RADIUS, was
        34 pixels) so towers built close together don't cover each other."""
        middle = self.get_click_middle()
        return distance_between(pos[0], pos[1], middle[0], middle[1]) <= TOWER_CLICK_RADIUS


class SniperTower(Tower):
    """The Long Range Sniper: a tall watchtower that stays still, with a rifle on top that swivels
    to aim. It inherits the aiming and firing from Tower, but is drawn differently."""

    def draw(self, surface):
        pictures = self.pictures
        # Soft shadow on the ground, so the tall tower looks like it's standing up (3D)
        shadow = pictures["shadow"]
        surface.blit(shadow, shadow.get_rect(center=(self.x + 6, self.y + 6)))
        tower = pictures["tower"]
        surface.blit(tower, (self.x - SNIPER_GROUND_X, self.y - SNIPER_GROUND_Y))

        # The rifle is drawn from the side, so when it aims left it is flipped (keeps the scope on top).
        # angle: 0 = up, 90 = left, 270 (-90) = right
        if 0 < self.angle < 180:
            rifle = pictures["rifle_left"]
            turn = self.angle - 90
        else:
            rifle = pictures["rifle_right"]
            turn = self.angle + 90
        recoil = 0
        if self.flash_timer > 0:
            recoil = RECOIL
        direction = get_direction(self.angle)
        rifle_x = self.x - direction[0] * recoil
        rifle_y = self.y - SNIPER_RIFLE_HEIGHT - direction[1] * recoil
        self.turned_gun.draw(surface, rifle, turn, (int(rifle_x), int(rifle_y)))

        if self.boosted:
            draw_text(surface, "+", 30, YELLOW, (self.x + 34, self.y - 120))   # boosted by Support
        if self.is_stunned():
            self.draw_stunned(surface)          # (from Tower)

    def draw_shot(self, surface, target):
        """Bullet line plus a muzzle flash at the end of the rifle."""
        Tower.draw_shot(self, surface, target)
        gun_end = self.get_gun_end()
        draw_circle(surface, (255, 170, 30), gun_end, 8)
        draw_circle(surface, YELLOW, gun_end, 5)
        draw_circle(surface, WHITE, gun_end, 2)

    def get_click_middle(self):
        return (self.x, self.y - SNIPER_CLICK_HEIGHT // 2)

    def is_clicked(self, pos):
        """The Sniper is tall: clicking the bottom part of the watchtower counts. Change 149: it used to be the
        whole picture (60 pixels wide, 131 tall), which covered the towers just above and beside it."""
        area = pygame.Rect(self.x - SNIPER_CLICK_WIDTH // 2, self.y - SNIPER_CLICK_HEIGHT,
                           SNIPER_CLICK_WIDTH, SNIPER_CLICK_HEIGHT + 12)
        return area.collidepoint(pos)


class SupportTower(Tower):
    """Doesn't shoot: it boosts other towers in its range. Inherits from Tower."""

    def __init__(self, kind, x, y, pictures):
        Tower.__init__(self, kind, x, y, pictures)
        self.animation_timer = 0

    def update(self, target):
        self.animation_timer = self.animation_timer + 1     # just animates
        return False

    def draw(self, surface):
        frames = self.pictures["frames"]
        frame_number = (self.animation_timer // 10) % len(frames)
        picture = frames[frame_number]
        surface.blit(picture, picture.get_rect(midbottom=(self.x, self.y + 22)))


class CrystalMine(Tower):
    """Change 150: the Crystal Mine - bought in the Store, then put in your loadout. It doesn't shoot: at the end
    of every wave it digs up crystals (MINE_INCOME, more with its "income" upgrades). Inherits from Tower, so it
    can be chosen, upgraded and sold like any other tower."""

    def __init__(self, kind, x, y, pictures):
        Tower.__init__(self, kind, x, y, pictures)
        self.animation_timer = 0
        self.dug_up = 0                     # crystals it has made so far this game (shown in its box)

    def get_income(self):
        """Crystals it digs up at the end of a wave."""
        return int(MINE_INCOME * self.get_multiplier("income"))

    def update(self, target):
        self.animation_timer = self.animation_timer + 1     # just animates - it never fires
        return False

    def draw(self, surface):
        picture = self.pictures["picture"]
        surface.blit(picture, picture.get_rect(midbottom=(self.x, self.y + 20)))
        # Every 1.5 seconds one of its crystals twinkles (a small white "+")
        twinkle = self.animation_timer % 90
        if twinkle < 12:
            size = 4 - abs(twinkle - 6) // 2
            spark_x = self.x - 10 + (self.animation_timer // 90) % 3 * 12
            spark_y = self.y + 20 - picture.get_height() + 8
            draw_line(surface, WHITE, (spark_x - size, spark_y), (spark_x + size, spark_y), 2)
            draw_line(surface, WHITE, (spark_x, spark_y - size), (spark_x, spark_y + size), 2)


class Spikes:
    """Barbed wire on the path: hurts every monster that walks over it, gone after SPIKE_USES monsters."""

    def __init__(self, x, y, picture):
        self.x = x
        self.y = y
        self.picture = picture
        self.uses_left = SPIKE_USES
        self.spent = TOWER_TYPES["Spikes"]["cost"]      # crystals spent on it (for selling)
        self.monsters_on_it = []            # the monsters standing on it right now

    def update(self, monsters):
        for monster in monsters:
            if monster.is_flying():
                continue                    # flying monsters go over the spikes without touching them
            on_it = distance_between(self.x, self.y, monster.x, monster.y) < SPIKE_TOUCH_DISTANCE
            if on_it and monster not in self.monsters_on_it:
                monster.take_damage(TOWER_TYPES["Spikes"]["damage"])     # stepped on: ouch
                self.monsters_on_it.append(monster)
            elif not on_it and monster in self.monsters_on_it:
                self.monsters_on_it.remove(monster)
                self.uses_left = self.uses_left - 1                      # walked off: one use gone

    def draw(self, surface):
        surface.blit(self.picture, self.picture.get_rect(center=(self.x, self.y)))


class Barrier:
    """A fence across the path that stops monsters until they break it."""

    def __init__(self, x, y, picture):
        self.x = x
        self.y = y
        self.picture = picture
        self.health = BARRIER_HEALTH
        self.spent = TOWER_TYPES["Barrier"]["cost"]     # crystals spent on it (for selling)
        self.hit_timer = 0                  # frames left of the "being attacked" animation (change 183)
        self.hit_from = (x, y)              # where the attacking monster is (the sparks fly from there)
        self.hits_taken = 0                 # counts the hits, so the sparks look different each time

    def register_hit(self, from_x, from_y):
        """Change 183: a monster is attacking this barrier from (from_x, from_y) - from ANY side. The barrier
        rattles, claw-slash marks and sparks show where it is being hit. The monster itself does the damage
        (see Monster.update). Flyers never get here: they fly over the barrier."""
        self.hit_timer = BARRIER_HIT_FRAMES
        self.hit_from = (from_x, from_y)
        self.hits_taken = self.hits_taken + 1

    def update(self, monsters=None):
        """Counts the animation down (called every frame by the Board)."""
        if self.hit_timer > 0:
            self.hit_timer = self.hit_timer - 1

    def draw_hit_effect(self, surface):
        """Claw slashes and sparks where the monster is hitting the barrier: half way between the barrier and the
        monster, pointing along the line between them, so it looks right whichever way the monster is facing."""
        if self.hit_timer <= 0:
            return
        dx = self.hit_from[0] - self.x
        dy = self.hit_from[1] - self.y
        length = max(1.0, math.sqrt(dx * dx + dy * dy))
        ux = dx / length
        uy = dy / length
        side_x = -uy
        side_y = ux
        age = BARRIER_HIT_FRAMES - self.hit_timer              # 0 just after the hit
        contact = (self.x + ux * 20, self.y - 8 + uy * 20)
        # three claw slashes across the line, each a little apart, growing then fading
        for slash in range(-1, 2):
            centre = (contact[0] + side_x * slash * 9, contact[1] + side_y * slash * 9)
            size = 10 + age
            start_point = (centre[0] - ux * 2 + side_x * 0, centre[1] - uy * 2)
            end_point = (centre[0] + ux * size * 0.6 + side_x * size * 0.9, centre[1] + uy * size * 0.6 + side_y * size * 0.9)
            draw_line(surface, (25, 20, 30), start_point, end_point, 5)
            draw_line(surface, WHITE, start_point, end_point, 2)
        # sparks flying out from the contact point
        for spark in range(5):
            angle = (spark * 1.26 + self.hits_taken * 0.9)
            spread = age * 2.4
            end = (contact[0] + math.cos(angle) * (4 + spread), contact[1] + math.sin(angle) * (4 + spread))
            draw_line(surface, YELLOW, contact, end, 2)

    def draw(self, surface):
        shake_x = 0
        shake_y = 0
        if self.hit_timer > 0:
            shake_x = (self.hit_timer % 3) - 1                  # it rattles while it is being hit
            shake_y = ((self.hit_timer + 1) % 3) - 1
        surface.blit(self.picture, self.picture.get_rect(center=(self.x + shake_x, self.y + shake_y)))
        self.draw_hit_effect(surface)
        if self.health < BARRIER_HEALTH:
            draw_rect(surface, BLACK, (self.x - 26, self.y - 46, 52, 8))
            width = int(50 * self.health / BARRIER_HEALTH)
            draw_rect(surface, (200, 160, 60), (self.x - 25, self.y - 45, width, 6))


class HitEffect:
    """A short expanding ring where a shot lands (bigger for Splash)."""

    def __init__(self, x, y, colour, size):
        self.x = int(x)
        self.y = int(y)
        self.colour = colour
        self.size = size
        self.timer = 12

    def update(self):
        self.timer = self.timer - 1

    def draw(self, surface):
        radius = int(self.size * (1 - self.timer / 12)) + 4
        draw_circle(surface, self.colour, (self.x, self.y), radius, 3)


# ---------- One side of the battle ----------

class Board:
    """One player's side of the game: their monsters, their defences, their health and crystals, and the rules
    that make them fight. The player has one Board. (In "vs AI" mode the AI rival has another Board, on the same
    map with the same waves - two objects of the same class.) The game itself (Game) owns the boards,
    and also the screen, the menus, the waves and the pictures."""

    def __init__(self, game):
        """game: the Game, for the path and the monster pictures."""
        self.game = game
        self.monsters = []
        self.towers = []                # Tower, SniperTower and SupportTower objects
        self.spikes = []
        self.barriers = []
        self.effects = []               # hit effects (rings where shots land)
        self.health = START_HEALTH
        self.crystals = 0
        self.defeated = 0               # how many monsters this side has defeated
        self.game_over = False          # True when this side's health has reached 0
        self.income = 0                 # extra crystals this side gets at the end of every wave (on top of the
                                        # normal wave income - e.g. for sending monsters in "vs AI")
        # Effects on this side (see effects.py): particles, floating writing, defeated monsters fading, rings
        self.particles = []
        self.texts = []
        self.ghosts = []
        self.rings = []

    def add_particle(self, particle):
        """Adds a particle (unless there are already MAX_PARTICLES, so it can never slow the game down)."""
        if len(self.particles) < MAX_PARTICLES:
            self.particles.append(particle)

    def burst(self, x, y, colours, count, speed, size, life, gravity=0.0):
        """count particles flying out from (x, y) in random directions, in random colours from the list."""
        for number in range(count):
            angle = random.uniform(0, math.pi * 2)
            how_fast = random.uniform(speed * 0.3, speed)
            speed_x = math.cos(angle) * how_fast
            speed_y = math.sin(angle) * how_fast
            colour = random.choice(colours)
            particle_life = int(random.uniform(life * 0.6, life))
            self.add_particle(Particle(x, y, speed_x, speed_y, colour, size, particle_life, gravity))

    # ----- Building -----
    def count_spikes_at(self, x, y):
        """How many spikes cover the spot (x, y) - a monster walking there is hurt by every one of them.
        (Change 156: spikes can be put anywhere on the path, even on top of other spikes, instead of snapping
        onto a pile like in change 139.)"""
        count = 0
        for spike in self.spikes:
            if distance_between(x, y, spike.x, spike.y) < SPIKE_TOUCH_DISTANCE:
                count = count + 1
        return count

    def place(self, name, x, y, barrier_direction=0):
        """Builds a defence (already checked with can_place) and pays for it. Returns the new defence."""
        pictures = self.game.tower_pictures
        self.crystals = self.crystals - TOWER_TYPES[name]["cost"]
        if self is self.game.player:
            self.game.stats["crystals_spent"] = self.game.stats["crystals_spent"] + TOWER_TYPES[name]["cost"]
        if name == "Spikes":
            new_thing = Spikes(x, y, pictures["Spikes"]["picture"])
            self.spikes.append(new_thing)
        elif name == "Barrier":
            new_thing = Barrier(x, y, pictures["Barrier"]["pictures"][barrier_direction])
            new_thing.direction = barrier_direction         # (which of the 4 pictures - saved with the game)
            self.barriers.append(new_thing)
        elif name == "Support":
            new_thing = SupportTower(name, x, y, pictures[name])
            self.towers.append(new_thing)
        elif name == "Sniper":
            new_thing = SniperTower(name, x, y, pictures[name])
            self.towers.append(new_thing)
        elif name == "Mine":
            new_thing = CrystalMine(name, x, y, pictures[name])
            self.towers.append(new_thing)
        else:
            new_thing = Tower(name, x, y, pictures[name])
            self.towers.append(new_thing)
        new_thing.spent = TOWER_TYPES[name]["cost"]     # (selling gives back SELL_RATE of what was spent)
        return new_thing

    def get_mines(self):
        """This side's Crystal Mines (change 150)."""
        mines = []
        for tower in self.towers:
            if tower.kind == "Mine":
                mines.append(tower)
        return mines

    def get_mine_income(self):
        """Crystals all this side's Crystal Mines dig up at the end of a wave."""
        total = 0
        for mine in self.get_mines():
            total = total + mine.get_income()
        return total

    # ----- Updating -----
    def update_one_step(self):
        """Moves this side on by one frame: monsters, towers, spikes and barriers."""
        # Which towers are boosted by a Support tower? (If two reach it, the stronger boost counts.)
        for tower in self.towers:
            tower.boosted = False
            tower.boost = 1
            for other in self.towers:
                if other.kind == "Support" and other is not tower and tower.kind != "Support":
                    if distance_between(tower.x, tower.y, other.x, other.y) <= other.get_range():
                        tower.boosted = True
                        if other.get_boost() > tower.boost:
                            tower.boost = other.get_boost()

        for monster in self.monsters:
            monster.update(self.barriers)
        self.remove_finished_monsters()         # monsters that reached the exit are gone, and hurt this side

        # A Boss whose foot has just hit the ground stuns the towers its shockwave reaches
        for monster in self.monsters:
            if monster.slam_landed:
                self.stun_towers(monster.x, monster.y + MONSTER_FEET_OFFSET)
                self.game.boss_slammed(self, monster)           # (shake, dust and a thud)
            if monster.kind == "Boss" and not monster.announced:
                monster.announced = True
                self.game.boss_arrived(self, monster)           # "A BOSS APPROACHES!"

        for tower in self.towers:
            fired = tower.update(self.choose_target(tower))
            if fired:
                self.shot_hits(tower)

        for spike in self.spikes:
            spike.update(self.monsters)
        for barrier in self.barriers:
            barrier.update(self.monsters)           # (barriers fight back - change 180)

        # Monsters defeated this frame are removed for good, and a defeated Splitter splits into Splitlings
        # (the Splitters are found first and split afterwards, so the list isn't changed while looping over it)
        still_here = []
        splitters = []
        for monster in self.monsters:
            if monster.just_defeated:
                self.defeated = self.defeated + 1
                self.crystals = self.crystals + get_reward(monster, self.game.selected_difficulty)  # its crystals
                self.game.monster_defeated(self, monster)               # (goo, "+5", a sound, stats)
                if monster.kind == "Splitter":
                    splitters.append(monster)
            else:
                still_here.append(monster)
        self.monsters = still_here
        for splitter in splitters:
            self.split(splitter)

        # Remove used-up spikes, broken barriers and finished effects
        still_here = []
        for spike in self.spikes:
            if spike.uses_left > 0:
                still_here.append(spike)
        self.spikes = still_here
        still_here = []
        for barrier in self.barriers:
            if barrier.health > 0:
                still_here.append(barrier)
        self.barriers = still_here
        still_here = []
        for effect in self.effects:
            effect.update()
            if effect.timer > 0:
                still_here.append(effect)
        self.effects = still_here
        self.particles = self.update_list(self.particles)
        self.texts = self.update_list(self.texts)
        self.ghosts = self.update_list(self.ghosts)
        self.rings = self.update_list(self.rings)

    def update_list(self, effects):
        """Moves every effect in a list on by one frame. Returns a new list of the ones that haven't finished."""
        still_here = []
        for effect in effects:
            effect.update()
            if not effect.is_finished():
                still_here.append(effect)
        return still_here

    def remove_finished_monsters(self):
        """Monsters that walked into the exit portal are removed for good, and each one takes its remaining
        health (see get_exit_damage) off this side's health. At 0 this side has lost.
        Returns the list of monsters that got through."""
        still_walking = []
        escaped = []
        for monster in self.monsters:
            if monster.reached_exit:
                escaped.append(monster)
                damage = get_exit_damage(monster)
                if self.game.tutorial is not None:
                    damage = self.game.tutorial.exit_damage(damage)     # (change 196: see Tutorial.exit_damage)
                self.health = self.health - damage
                if damage > 0:
                    self.game.monster_escaped(self, monster)    # (red flash, shake, "-10")
            else:
                still_walking.append(monster)
        self.monsters = still_walking
        if self.game.tutorial is not None and self.health < TUTORIAL_MIN_HEALTH:
            self.health = TUTORIAL_MIN_HEALTH           # the tutorial can't be lost (change 178)
        if self.health <= 0:
            self.health = 0
            self.game_over = True
        return escaped

    def stun_towers(self, x, y):
        """The Boss slammed the ground at (x, y): every tower within SLAM_RADIUS is stunned for SLAM_STUN_TIME
        frames (it fires at half its rate). The Support tower doesn't fire, so it isn't affected - it keeps boosting."""
        for tower in self.towers:
            if tower.kind != "Support" and distance_between(tower.x, tower.y, x, y) <= SLAM_RADIUS:
                tower.stun_timer = SLAM_STUN_TIME

    def split(self, splitter):
        """A Splitter has just been defeated: SPLIT_INTO small Splitlings come out where it was,
        one behind the other along the path. They are removed for good when defeated (they don't split again)."""
        x, y, target_index = splitter.defeated_at
        stride = MONSTER_TYPES["Splitter"]["stride"] * GRUNT_HEIGHT * SPLITLING_SIZE    # feet don't slide
        for number in range(SPLIT_INTO):
            health = int(SPLITLING_HEALTH * self.game.get_health_multiplier())     # (tougher in later waves)
            splitling = Monster(self.game.path, self.game.splitling_animations, stride, SPLITLING_SPEED,
                                      health, SPLITLING_SIZE, 0, "Splitling")
            splitling.x = x
            splitling.y = y
            splitling.target_index = target_index
            # Spread them out in a line along the path: each one is moved forward a different distance
            # (the first one furthest ahead), using the normal moving code with a one-off bigger speed
            gap = SPLITLING_GAP * (SPLIT_INTO - 1 - number)
            if gap > 0:
                splitling.speed = gap
                TestMonster.update(splitling)
                splitling.speed = SPLITLING_SPEED
            self.monsters.append(splitling)

    def choose_target(self, tower):
        """Which monster a tower should shoot, out of the monsters in its range, using its targeting mode (T):
        "First" = furthest along the path (closest to the exit portal, like most tower defence games),
        "Last" = furthest back, "Strongest" = most health left, "Closest" = nearest to the tower.
        Returns None if none are in range. A tower that only "targets" "Ground" (see TOWER_TYPES) can't shoot
        flying monsters."""
        best = None
        best_score = 0
        for monster in self.monsters:
            if monster.is_flying() and "Air" not in tower.stats["targets"]:
                continue                    # this tower can't reach monsters in the air
            distance = distance_between(tower.x, tower.y, monster.x, monster.y)
            if distance > tower.get_range():
                continue
            # A higher score = a better target (a monster walking towards a later waypoint is further along)
            if tower.target_mode == "Last":
                score = -monster.target_index
            elif tower.target_mode == "Strongest":
                score = monster.health
            elif tower.target_mode == "Closest":
                score = -distance
            else:
                score = monster.target_index
            if best is None or score > best_score:
                best = monster
                best_score = score
        return best

    def shot_hits(self, tower):
        """What happens to the monster when a tower's shot lands (upgrades make it stronger - see Tower)."""
        monster = tower.last_target
        colour = tower.stats["shot_colour"]
        damage = tower.get_damage()
        # Remember where it was hit first (where the splash explodes and the hit effect is drawn)
        hit = monster.get_body_centre()
        hit_x = monster.x
        hit_y = monster.y
        if tower.kind == "Splash":
            # The explosion hurts every monster near where it landed
            radius = int(SPLASH_RADIUS * tower.get_multiplier("splash"))
            for other in self.monsters:
                if distance_between(other.x, other.y, hit_x, hit_y) <= radius:
                    if other.is_flying():
                        self.hurt(other, damage * SPLASH_AIR_BONUS, tower)     # flak (change 153)
                    else:
                        self.hurt(other, damage, tower)
            self.effects.append(HitEffect(hit[0], hit[1], colour, radius))
        elif tower.kind == "Slowing":
            self.hurt(monster, damage, tower)
            monster.slow_timer = int(SLOW_TIME * tower.get_multiplier("effect"))
            self.effects.append(HitEffect(hit[0], hit[1], colour, 14))
        elif tower.kind == "Poison":
            self.hurt(monster, damage, tower)
            monster.poison_timer = int(POISON_TIME * tower.get_multiplier("effect"))
            monster.poison_strength = tower.get_multiplier("damage")
            self.effects.append(HitEffect(hit[0], hit[1], colour, 14))
        else:
            self.hurt(monster, damage, tower)
            self.effects.append(HitEffect(hit[0], hit[1], WHITE, 8))
        self.game.tower_fired(self, tower)          # (its shooting sound)

    def hurt(self, monster, damage, tower):
        """A tower's shot hurts a monster. If that shot defeats it, the tower gets the credit.
        The monster flashes white and the game shows how much damage it did."""
        already_defeated = monster.just_defeated
        health_before = monster.health
        monster.take_damage(damage)
        if monster.just_defeated and not already_defeated:
            tower.defeated = tower.defeated + 1
        if not already_defeated:
            dealt = health_before - monster.health
            if monster.health < 0:
                dealt = health_before           # (only count the health it actually had)
            monster.flash_timer = HIT_FLASH_FRAMES
            self.game.monster_hit(self, monster, dealt, tower)

    # ----- Upgrading and selling -----
    def buy_upgrade(self, tower, number):
        """Buys the next tier of upgrade path number 0 or 1 for one of this side's towers (change 142: each
        path has 2 tiers, bought in order). Returns True if it was bought.
        Validation: not if it has no such path, the path is already maxed, or this side can't afford it."""
        upgrade = tower.get_next_upgrade(number)
        if upgrade is None:
            return False
        if self.crystals < upgrade["cost"]:
            return False
        self.crystals = self.crystals - upgrade["cost"]
        tower.upgrades.append(upgrade["name"])
        tower.spent = tower.spent + upgrade["cost"]
        if self is self.game.player:
            self.game.stats["crystals_spent"] = self.game.stats["crystals_spent"] + upgrade["cost"]
        return True

    def get_sell_price(self, thing):
        """What selling a defence gives back: SELL_RATE of everything spent on it (rounded down)."""
        return int(thing.spent * SELL_RATE)

    def sell(self, thing):
        """Sells one of this side's towers: it is removed and SELL_RATE of what was spent on it comes back as
        crystals. Spikes and barriers can't be sold (change 204). Returns the crystals given back (0 if it isn't
        a tower on this side)."""
        price = self.get_sell_price(thing)
        if thing in self.towers:
            self.towers.remove(thing)
        else:
            return 0
        self.crystals = self.crystals + price
        return price

    # ----- Drawing -----
    def draw(self, surface, selected=None):
        """Draws this side's defences, monsters, shots and hit effects (on top of the map).
        selected: the defence whose range circle to show, or None."""
        for spike in self.spikes:
            spike.draw(surface)
        for barrier in self.barriers:
            barrier.draw(surface)

        # Range circle of the selected tower goes under the towers
        if selected in self.towers and selected.get_range() > 0:       # (a Crystal Mine has no range)
            if selected.kind == "Support":
                draw_range_circle(surface, selected.x, selected.y, selected.get_range(), YELLOW)
            else:
                draw_range_circle(surface, selected.x, selected.y, selected.get_range(), RANGE_GREY)

        # The Boss's shockwave spreads along the ground, so it goes under the towers and monsters
        for monster in self.monsters:
            monster.draw_shockwave(surface)

        # Draw towers and monsters from the top of the screen down, so whatever is further down appears
        # in front (looks 3D) - e.g. a monster walking behind a tower is hidden by the tower
        towers_and_monsters = self.towers + self.monsters
        for thing in sorted(towers_and_monsters, key=get_ground_y):
            thing.draw(surface)
        for tower in self.towers:
            if tower.flash_timer > 0 and tower.last_target is not None:
                tower.draw_shot(surface, tower.last_target)
        for effect in self.effects:
            effect.draw(surface)
        # A small star under a tower for every upgrade it has (change 192: one picture of the whole row of stars)
        for tower in self.towers:
            if len(tower.upgrades) > 0:
                stars = self.game.get_star_row(len(tower.upgrades))
                surface.blit(stars, stars.get_rect(center=(tower.x, tower.y + 30)))
        for ghost in self.ghosts:
            ghost.draw(surface)
        for ring in self.rings:
            ring.draw(surface)
        for particle in self.particles:
            particle.draw(surface)
        for text in self.texts:
            text.draw(surface)


# ---------- Bubbles on the toxic pond (Map 1) ----------

def draw_pixel_art(surface, rows, centre_x, centre_y):
    """Draws a picture made of letters (see BUBBLE_PICTURES), each letter as one square art pixel."""
    width = len(rows[0]) * BUBBLE_PIXEL
    height = len(rows) * BUBBLE_PIXEL
    left = int(centre_x - width / 2)
    top = int(centre_y - height / 2)
    # Line it up to the pixel grid so it stays sharp and blocky
    left = left - left % BUBBLE_PIXEL
    top = top - top % BUBBLE_PIXEL
    for row in range(len(rows)):
        for column in range(len(rows[row])):
            letter = rows[row][column]
            if letter != ".":
                x = left + column * BUBBLE_PIXEL
                y = top + row * BUBBLE_PIXEL
                draw_rect(surface, BUBBLE_COLOURS[letter], (x, y, BUBBLE_PIXEL, BUBBLE_PIXEL))


class Bubble:
    """A bubble on the toxic pond: it grows, floats up, pops, then starts again at a different spot."""

    def __init__(self, wait, spots, other_bubbles):
        self.wait = wait        # frames to wait before it starts (so the bubbles don't all start together)
        self.timer = 0          # frames since this bubble started growing
        self.spots = spots      # the places on this map's pond where it can appear
        self.x = 0
        self.y = 0
        self.choose_spot(other_bubbles)

    def choose_spot(self, other_bubbles):
        """Picks a random spot on the pond that no other bubble is using."""
        spot_is_used = True
        while spot_is_used:
            spot = random.choice(self.spots)
            spot_is_used = False
            for other in other_bubbles:
                if other != self and other.x == spot[0] and other.y == spot[1]:
                    spot_is_used = True
        self.x = spot[0]
        self.y = spot[1]

    def update(self, other_bubbles):
        if self.wait > 0:
            self.wait = self.wait - 1
            return
        self.timer = self.timer + 1
        if self.timer > BUBBLE_GROW_FRAMES + BUBBLE_RISE_FRAMES + BUBBLE_POP_FRAMES:
            # Finished popping: wait a little, then start again somewhere else on the pond
            self.timer = 0
            self.wait = random.randint(20, 90)
            self.choose_spot(other_bubbles)

    def draw(self, surface):
        if self.wait > 0:
            return
        if self.timer <= BUBBLE_GROW_FRAMES:
            # 1. Growing on the surface of the sludge, with a ripple around it
            if self.timer < BUBBLE_GROW_FRAMES / 3:
                picture = "small"
            elif self.timer < BUBBLE_GROW_FRAMES * 2 / 3:
                picture = "medium"
            else:
                picture = "big"
            draw_pixel_art(surface, BUBBLE_PICTURES["ripple"], self.x, self.y + 2 * BUBBLE_PIXEL)
            draw_pixel_art(surface, BUBBLE_PICTURES[picture], self.x, self.y)
        elif self.timer <= BUBBLE_GROW_FRAMES + BUBBLE_RISE_FRAMES:
            # 2. Floating up, wobbling a little from side to side
            progress = (self.timer - BUBBLE_GROW_FRAMES) / BUBBLE_RISE_FRAMES     # 0 at the start, 1 at the top
            y = self.y - progress * BUBBLE_RISE_HEIGHT
            x = self.x + math.sin(self.timer / 4) * BUBBLE_PIXEL
            if progress < 0.5:
                # the ripple it left behind is still on the sludge for a moment
                draw_pixel_art(surface, BUBBLE_PICTURES["ripple"], self.x, self.y + 2 * BUBBLE_PIXEL)
            draw_pixel_art(surface, BUBBLE_PICTURES["big"], x, y)
        else:
            # 3. Popping: a ring, then little splashes flying outwards
            y = self.y - BUBBLE_RISE_HEIGHT
            if self.timer <= BUBBLE_GROW_FRAMES + BUBBLE_RISE_FRAMES + BUBBLE_POP_FRAMES / 2:
                draw_pixel_art(surface, BUBBLE_PICTURES["pop_1"], self.x, y)
            else:
                draw_pixel_art(surface, BUBBLE_PICTURES["pop_2"], self.x, y)


# ---------- Flowing water (Frozen Falls' river and waterfall) ----------

def make_ripple_tile(direction):
    """A see-through square with little pixel-art ripple dashes on it. It is repeated across the water."""
    tile = pygame.Surface((RIPPLE_TILE_SIZE, RIPPLE_TILE_SIZE), pygame.SRCALPHA)
    random.seed(7)                  # the same pattern every time
    for i in range(RIPPLE_COUNT):
        x = random.randint(3, RIPPLE_TILE_SIZE // BUBBLE_PIXEL - 4) * BUBBLE_PIXEL
        y = random.randint(1, RIPPLE_TILE_SIZE // BUBBLE_PIXEL - 4) * BUBBLE_PIXEL
        if direction == "down":
            pieces = [(0, 0), (0, 1), (0, 2)]           # a short line going straight down
        elif direction == "across":
            pieces = [(0, 0), (1, 0)]                   # a tiny flat line, like a ripple on still pond water
        elif direction == "down-right":
            pieces = [(0, 0), (1, 0), (2, 1)]           # a short line going down-right (the flipped river)
        else:
            pieces = [(0, 0), (-1, 0), (-2, 1)]         # a short line going down-left, along the river
        for (px, py) in pieces:
            draw_rect(tile, RIPPLE_COLOUR, (x + px * BUBBLE_PIXEL, y + py * BUBBLE_PIXEL,
                                                    BUBBLE_PIXEL, BUBBLE_PIXEL))
    random.seed()                   # back to normal random numbers
    return tile


class Spark:
    """One little pixel spark that swirls round a portal (into it, or out of it)."""

    def __init__(self, going_in):
        self.going_in = going_in
        self.reset()

    def reset(self):
        self.angle = random.uniform(0, 2 * math.pi)
        self.speed = random.uniform(0.008, 0.016)        # how fast it moves in or out
        if self.going_in:
            self.distance = random.uniform(1.1, 1.6)     # starts outside the ring...
        else:
            self.distance = random.uniform(0.1, 0.4)     # ...or starts in the middle of the hole

    def update(self):
        self.angle = self.angle + 0.05                   # swirl round
        if self.going_in:
            self.distance = self.distance - self.speed
            if self.distance < 0.1:                      # reached the middle: start again
                self.reset()
        else:
            self.distance = self.distance + self.speed
            if self.distance > 1.6:                      # flew away: start again
                self.reset()


class PortalEffect:
    """A pulsing green glow and swirling sparks drawn on top of a portal in the map picture."""

    def __init__(self, centre_x, centre_y, width, height, kind, small_glow=False):
        self.centre_x = centre_x
        self.centre_y = centre_y
        self.half_width = width / 2
        self.half_height = height / 2
        self.timer = random.randint(0, 100)              # so the portals don't pulse in time with each other
        self.sparks = []
        for i in range(PORTAL_SPARKS):
            spark = Spark(kind == "in")
            # spread the sparks out so they don't all start together
            for step in range(random.randint(0, 60)):
                spark.update()
            self.sparks.append(spark)
        if small_glow:
            # the glow is only as big as the hole, so it does not spread onto the ground (change 256)
            self.glow = self.make_glow(width * 1.2, height * 1.2)
        else:
            self.glow = self.make_glow(width * 2, height * 2)

    def make_glow(self, width, height):
        """A soft ring of light round the hole (the middle stays dark so it still looks deep),
        drawn small and made 3x bigger so it looks pixelated."""
        small_w = max(1, int(width // BUBBLE_PIXEL))
        small_h = max(1, int(height // BUBBLE_PIXEL))
        glow = pygame.Surface((small_w, small_h), pygame.SRCALPHA)
        for y in range(small_h):
            for x in range(small_w):
                # how far from the middle (0 = middle, 1 = edge of the oval)
                dx = (x + 0.5 - small_w / 2) / (small_w / 2)
                dy = (y + 0.5 - small_h / 2) / (small_h / 2)
                distance = math.sqrt(dx * dx + dy * dy)
                # brightest at 0.55 (the edge of the hole), fading towards the middle and the outside
                ring = 1 - abs(distance - 0.55) / 0.45
                if ring > 0:
                    glow.set_at((x, y), PORTAL_GLOW_COLOUR + (int(170 * ring * ring),))
        return pygame.transform.scale(glow, (small_w * BUBBLE_PIXEL, small_h * BUBBLE_PIXEL))

    def update(self):
        self.timer = self.timer + 1
        for spark in self.sparks:
            spark.update()

    def draw(self, surface):
        # The glow slowly gets brighter and dimmer (a sine wave goes smoothly up and down)
        self.glow.set_alpha(int(150 + 90 * math.sin(self.timer * 0.05)))
        surface.blit(self.glow, self.glow.get_rect(center=(self.centre_x, self.centre_y)))
        for spark in self.sparks:
            x = self.centre_x + math.cos(spark.angle) * spark.distance * self.half_width
            y = self.centre_y + math.sin(spark.angle) * spark.distance * self.half_height
            # snap to the 3-pixel grid so the sparks look like pixel art
            x = int(x // BUBBLE_PIXEL) * BUBBLE_PIXEL
            y = int(y // BUBBLE_PIXEL) * BUBBLE_PIXEL
            # bright near the hole, darker further away
            if spark.distance < 0.6:
                colour = PORTAL_SPARK_COLOURS[0]
            elif spark.distance < 1.1:
                colour = PORTAL_SPARK_COLOURS[1]
            else:
                colour = PORTAL_SPARK_COLOURS[2]
            draw_rect(surface, colour, (x, y, BUBBLE_PIXEL, BUBBLE_PIXEL))


class FlowingWater:
    """Ripples that slide along a river or waterfall so the water looks like it's moving.
    The ripples only show where the water is, using a 'mask' picture (white = water, see-through = not water)."""

    def __init__(self, mask_file, speed_x, speed_y, direction):
        mask = load_image(os.path.join(EFFECTS_DIR, mask_file), (WIDTH, HEIGHT), make_sharp=False)
        self.area = mask.get_bounding_rect()            # only the part of the screen that has water
        self.mask = mask.subsurface(self.area).copy()
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.offset_x = 0
        self.offset_y = 0
        # Repeat the ripple square across one big sheet ONCE here (not every frame, which was slow).
        # It is one square bigger on each side, so it can slide by up to one square.
        tile = make_ripple_tile(direction)
        self.sheet = pygame.Surface((self.area.width + RIPPLE_TILE_SIZE * 2, self.area.height + RIPPLE_TILE_SIZE * 2),
                                    pygame.SRCALPHA)
        for x in range(0, self.sheet.get_width(), RIPPLE_TILE_SIZE):
            for y in range(0, self.sheet.get_height(), RIPPLE_TILE_SIZE):
                self.sheet.blit(tile, (x, y))
        self.layer = pygame.Surface(self.area.size, pygame.SRCALPHA)   # the finished ripples, reused every frame
        self.last_shift = None
        # Change 192: the water's area is cut into squares, and only the squares with some water in them are drawn.
        # A river crossing the whole map only covers about a fifth of its area, and on a 1920 x 1080 screen each
        # square has to be made 1.5 times bigger whenever the ripples move - so this saves a lot of time.
        self.pieces = []                # the squares (Rects inside the area) that have water in them
        self.piece_pictures = []        # the ripples in each of those squares (remade when the ripples move)
        water_mask = pygame.mask.from_surface(self.mask)
        for y in range(0, self.area.height, WATER_PIECE_SIZE):
            for x in range(0, self.area.width, WATER_PIECE_SIZE):
                piece = pygame.Rect(x, y, WATER_PIECE_SIZE, WATER_PIECE_SIZE).clip(pygame.Rect((0, 0), self.area.size))
                if water_mask.overlap_area(pygame.mask.Mask(piece.size, fill=True), piece.topleft) > 0:
                    self.pieces.append(piece)

    def update(self):
        # Move the pattern a little each frame, and wrap round when it has moved one whole square
        self.offset_x = (self.offset_x + self.speed_x) % RIPPLE_TILE_SIZE
        self.offset_y = (self.offset_y + self.speed_y) % RIPPLE_TILE_SIZE

    def draw(self, surface):
        # Keep the ripples on the pixel grid so they stay blocky
        shift_x = int(self.offset_x) - int(self.offset_x) % BUBBLE_PIXEL
        shift_y = int(self.offset_y) - int(self.offset_y) % BUBBLE_PIXEL
        # The ripples only move one art pixel every few frames, so only remake them when they have moved
        if (shift_x, shift_y) != self.last_shift:
            self.layer.fill((0, 0, 0, 0))
            self.layer.blit(self.sheet, (shift_x - RIPPLE_TILE_SIZE, shift_y - RIPPLE_TILE_SIZE))
            # Cut the ripples to the shape of the water
            self.layer.blit(self.mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self.last_shift = (shift_x, shift_y)
            # The squares with water in them: new pictures (each a part of the layer), so new sharp copies are made
            self.piece_pictures = []
            for piece in self.pieces:
                self.piece_pictures.append(self.layer.subsurface(piece))
        for number in range(len(self.pieces)):
            piece = self.pieces[number]
            surface.blit(self.piece_pictures[number], (self.area.x + piece.x, self.area.y + piece.y))


# ---------- Waves of monsters ----------

def get_wave_multiplier(wave_number, multiplier):
    """How many times more monsters this wave has on this difficulty. Change 158: on Medium (2x) and Hard (3x)
    the extra monsters build up over the first few waves (WARM_UP_STEP more each wave) instead of all arriving
    in wave 1 - with the dearer towers (change 155) nobody could build enough to stop 3x as many monsters in
    wave 1. Wave 1 is 1x, wave 2 is 1.5x, wave 3 is 2x... up to the difficulty's own multiplier."""
    warm_up = 1 + (wave_number - 1) * WARM_UP_STEP
    if warm_up < multiplier:
        return warm_up
    return multiplier


def make_wave_queue(wave, multiplier):
    """Makes the list of monsters for one wave, in the order they come out of the entrance portal.
    wave: one line of WAVES (how many of each type, in WAVE_MONSTER_ORDER, then its special name).
    multiplier: 1 on Easy, 2 on Medium, 3 on Hard (the Boss isn't multiplied - there's only ever one).
    Each type is spread evenly through the wave instead of all coming out together: e.g. with 11 Grunts and
    2 Runners, the Runners come out about a quarter and three-quarters of the way through. Every monster
    gets a "place" from 0 (the start of the wave) to 1 (the end), then they are sorted by place.
    The Boss comes out last, after everything else."""
    places = []
    for column in range(len(WAVE_MONSTER_ORDER)):
        name = WAVE_MONSTER_ORDER[column]
        count = wave[column]
        if name != "Boss":
            count = int(count * multiplier + 0.5)       # (rounded to the nearest whole monster)
        for number in range(count):
            if name == "Boss":
                place = 2                               # after everything else
            else:
                place = (number + 0.5) / count          # spread evenly between 0 and 1
            places.append((place, column, name))        # (column too, so ties always sort the same way)
    places.sort()
    queue = []
    for place, column, name in places:
        queue.append(name)
    return queue


class WaveManager:
    """Keeps track of the waves: which wave it is, which monsters are still to come out of the entrance
    portal in this wave (a queue - first in, first out), and when the next one comes out."""

    def __init__(self, multiplier, wave_list=None):
        """multiplier: from DIFFICULTIES (1 = Easy, 2 = Medium, 3 = Hard). wave_list: the waves to play
        (change 178: the tutorial has its own 10 waves) - all 50 WAVES if none is given (change 246: the game gives
        the waves for its difficulty, see get_wave_list)."""
        if wave_list is None:
            wave_list = WAVES
        self.wave_list = wave_list
        self.multiplier = multiplier
        self.wave_number = 0            # 0 = the first wave hasn't started yet
        self.queue = []                 # names of the monsters still to come out this wave, in order
        self.spawn_gap = SPAWN_GAP / multiplier     # more monsters on Hard come out faster (same wave length)
        self.spawn_timer = 0            # frames until the next monster comes out
        self.banner_timer = 0           # frames left of showing "Wave 4 - Runners appear!"
        self.special = ""               # the current wave's special name (or the AI's message)

    def total(self):
        """How many waves there are in this game (50, or 10 in the tutorial)."""
        return len(self.wave_list)

    def has_more_waves(self):
        return self.wave_number < len(self.wave_list)

    def get_special(self):
        """The special name of the current wave (e.g. "Runner rush"), or "" if it hasn't got one."""
        return self.special

    def start_next_wave(self):
        """Starts the next wave in WAVES (times the difficulty multiplier).
        Validation: does nothing if all the waves are done."""
        if not self.has_more_waves():
            return
        self.wave_number = self.wave_number + 1
        wave = self.wave_list[self.wave_number - 1]
        self.queue = make_wave_queue(wave, get_wave_multiplier(self.wave_number, self.multiplier))
        self.special = wave[len(WAVE_MONSTER_ORDER)]
        self.spawn_timer = 1            # the first monster comes out on the very next frame
        self.banner_timer = WAVE_BANNER_FRAMES

    def is_spawning(self):
        """True while this wave still has monsters waiting to come out."""
        return len(self.queue) > 0

    def update(self):
        """Called every frame. Returns the name of the monster that comes out this frame, or None."""
        if self.banner_timer > 0:
            self.banner_timer = self.banner_timer - 1
        if len(self.queue) == 0:
            return None
        self.spawn_timer = self.spawn_timer - 1
        if self.spawn_timer > 0:
            return None
        self.spawn_timer = self.spawn_timer + self.spawn_gap      # (keeps any fraction, so Hard stays exact)
        return self.queue.pop(0)                                  # the front of the queue comes out first


# ---------- Main game class ----------

def get_path_point(path, distance):
    """The point that is 'distance' game pixels along the path from its start, and the direction the path goes
    there, as (x, y, direction_x, direction_y). Used by the START arrow and the tutorial's building spots."""
    travelled = 0
    for i in range(len(path) - 1):
        start = path[i]
        end = path[i + 1]
        length = distance_between(start[0], start[1], end[0], end[1])
        if length == 0:
            continue
        if travelled + length >= distance:
            part = (distance - travelled) / length
            return (start[0] + (end[0] - start[0]) * part, start[1] + (end[1] - start[1]) * part,
                    (end[0] - start[0]) / length, (end[1] - start[1]) / length)
        travelled = travelled + length
    return (path[-1][0], path[-1][1], 1.0, 0.0)


def get_path_length(path):
    total = 0
    for i in range(len(path) - 1):
        total = total + distance_between(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1])
    return total


class Tutorial:
    """Change 178 (rebuilt in change 196): the guide for the tutorial. It is a list of steps. Each step shows a
    message, and most of them grey out the screen except for one place (a tower, a card, a button...). The player
    can only click or build where the step points, so it can't go wrong. After 5 guided waves the tutorial
    carries on from wave 5 (change 215) and the player plays the last 5 waves on their own.
    Kinds of step: "info", "card", "monster" and "warning", "finish" (click to carry on), "place" (build in the circle),
    "start_wave", "wave" (watch it), "click_tower", "upgrade", "ability", "fast_forward" and "free".
    ("warning" is a big warning about the Flyers, change 214, and "finish" ends the guided waves, change 215.)"""

    def __init__(self, game):
        self.step_number = 0
        self.tower = None                   # the first tower the player builds (used in the later steps)
        self.free = False                   # True when the player plays on their own
        self.alert = False                  # True while "a monster got through" is up (the game is frozen)
        self.escape_seen = False            # a monster has got to the exit and it has been explained
        self.box_age = 0                    # frames the message box has shown (it turns see-through after a while)
        self.last_box = pygame.Rect(0, 0, 0, 0)     # where the message box was drawn last (change 211)
        self.spot = None                    # where the current "place" step wants the defence (x, y)
        self.start_count = 0                # how many of that defence there were when the step began
        self.start_speed = 0
        self.steps = self.make_steps()

    def make_steps(self):
        """All the steps, in order. region: what to leave bright - "hud", "health", "wave_button", "speed",
        "spot" (where to build), "tower", "upgrade", ("card", tower) or ("ability", number)."""
        steps = []
        self.add_info(steps, ["Welcome to Monster Mayhem TD!",
                              "Monsters come out of the START portal and walk along the path to the exit.",
                              "Build defences to stop them before they get there."], [])
        self.add_info(steps, ["This is your top bar: your HEALTH on the left and your",
                              "CRYSTALS (your money) next to it. Monsters that reach the exit",
                              "take away health."], ["hud"])
        self.add_place(steps, "Standard", 0.14, ["Let's build your first tower. Click the STANDARD tower (card 1,",
                                                 "or press 1), then click inside the glowing circle."])
        self.add_step(steps, "start_wave", ["Now click START WAVE (or press Space) to send the first monsters."],
                      ["wave_button"])
        self.add_step(steps, "wave", ["Your tower shoots monsters that come into its range.",
                                      "Every monster you beat gives you crystals. Watch!"], [])
        self.add_info(steps, ["If a monster reaches the exit, your health here goes down.",
                              "At 0 health you lose - but you can't lose the tutorial."], ["health"])
        steps[-1]["only_if_no_escape"] = True
        self.add_step(steps, "click_tower", ["Click your tower to open its box."], ["tower"])
        self.add_step(steps, "upgrade", ["Upgrades make a tower stronger. Each tower has 2 paths with 2 tiers.",
                                         "Buy the first one now. (SELL gives back 70%, T changes its target.)"],
                      ["upgrade"])
        self.add_info(steps, ["CONTROLS:  1-8 pick a defence   Space start wave   F fast forward",
                              "P pause   T change what a tower aims at   C controls   Esc menu",
                              "Q / W / E hero powers.  Right click cancels.",
                              "A number on a card turns RED when you can't afford it."], [])
        self.add_info(steps, ["SAVE: this button (top right) saves your game in one of 3 slots, so you",
                              "can carry on later. It also appears when you try to leave a game.",
                              "(The tutorial itself can't be saved.)"], ["save"])
        # ----- every defence, one at a time -----
        self.add_card(steps, "Standard", ["STANDARD TOWER", "Cheap and quick. Shoots one", "monster at a time. Ground only."])
        self.add_card(steps, "Splash", ["SPLASH TOWER", "Explosions hurt groups. Hits", "ground AND flying monsters."])
        self.add_card(steps, "Slowing", ["SLOWING TOWER", "Ice shots slow monsters, so", "your towers get more hits."])
        self.add_card(steps, "Poison", ["POISON TOWER", "Monsters keep losing health.", "Great against tough ones."])
        self.add_card(steps, "Sniper", ["SNIPER", "Huge range and damage, but", "expensive. Hits air too."])
        self.add_card(steps, "Support", ["SUPPORT TOWER", "Doesn't shoot. Towers near it", "fire faster."])
        self.add_card(steps, "Spikes", ["SPIKES", "Go ON the path and hurt what", "walks over them (10 monsters)."])
        self.add_card(steps, "Barrier", ["BARRIER", "Blocks the path until monsters", "break it. Flyers fly over it."])
        # ----- every monster, one at a time -----
        for name in ["Grunt", "Runner", "Tank", "Flyer", "Splitter", "Boss"]:
            self.add_step(steps, "monster", [name.upper()] + wrap_text(MONSTER_NOTES[name], 30), [])
            steps[-1]["monster"] = name
        # ----- waves 2 to 5, building more as you go -----
        self.add_place(steps, "Splash", 0.24, ["Build a SPLASH tower (card 2) in the circle."])
        self.add_place(steps, "Standard", 0.34, ["More towers means fewer monsters get through. Add a STANDARD."])
        self.add_step(steps, "start_wave", ["Start wave 2."], ["wave_button"])
        self.add_step(steps, "fast_forward", ["FAST FORWARD: click the button (or press F) to speed up the game."],
                      ["speed"])
        self.add_step(steps, "wave", ["Press the button or F again to change the speed. Keep watching."], [])
        self.add_place(steps, "Slowing", 0.19, ["Build a SLOWING tower (card 3) to slow them down."])
        self.add_place(steps, "Standard", 0.46, ["Another STANDARD tower here."])
        self.add_place(steps, "Spikes", 0.6, ["Now SPIKES (card 7), on the path. Stack them for more damage."])
        self.add_step(steps, "start_wave", ["Start wave 3."], ["wave_button"])
        self.add_step(steps, "wave", ["Spikes and towers working together. Nice."], [])
        self.add_step(steps, "warning", ["Only SPLASH, POISON and the SNIPER can reach them.",
                                         "The panel at the bottom warns you a few waves before they arrive."], [])
        self.add_place(steps, "Splash", 0.55, ["Add a second SPLASH tower for the Flyers."])
        self.add_place(steps, "Standard", 0.66, ["And a STANDARD tower further along."])
        self.add_step(steps, "start_wave", ["Start wave 4."], ["wave_button"])
        self.add_step(steps, "ability", ["HERO POWERS (bottom left): a cooldown and 3 uses per game each.",
                                         "Q Meteor Strike   W Frost Nova (slows ALL)   E Bounty (crystals x2)",
                                         "Click FROST NOVA now (or press W)."], [("ability", 1)])
        steps[-1]["number"] = 1
        self.add_step(steps, "wave", ["Save your hero powers for tough moments!"], [])
        self.add_place(steps, "Standard", 0.78, ["One more STANDARD tower near the end."])
        self.add_place(steps, "Splash", 0.86, ["And a SPLASH tower to finish off what's left."])
        self.add_step(steps, "start_wave", ["Start wave 5."], ["wave_button"])
        self.add_step(steps, "wave", ["Watch your defence work."], [])
        self.add_info(steps, ["STARS: beat ALL the waves with 80+ health for 3 stars,",
                              "40+ health for 2 stars, or less for 1. The real game has 25 to 50 waves!"], [])
        self.add_step(steps, "finish", ["Well done - you know everything now!",
                                        "The tutorial carries on from wave 5: YOU play waves 6 to 10."], [])
        self.add_step(steps, "free", ["Your turn! Build, upgrade and use your powers. Start the waves yourself."], [])
        return steps

    def add_step(self, steps, kind, text, region):
        steps.append({"kind": kind, "text": text, "region": region})

    def add_info(self, steps, text, region):
        self.add_step(steps, "info", text, region)

    def add_place(self, steps, name, along, text):
        """A step that asks for a defence near a point 'along' the path (0 = the start, 1 = the exit)."""
        self.add_step(steps, "place", text, ["spot", ("card", name)])
        steps[-1]["tower"] = name
        steps[-1]["along"] = along

    def add_card(self, steps, name, text):
        self.add_step(steps, "card", text, [("card", name)])
        steps[-1]["tower"] = name

    def current(self):
        if self.step_number >= len(self.steps):
            return None
        return self.steps[self.step_number]

    def is_info_step(self, step):
        return step["kind"] in ["info", "card", "monster", "warning", "finish"]

    def advance(self, game):
        """Goes to the next step and gets it ready."""
        self.step_number = self.step_number + 1
        self.box_age = 0
        game.play_sound("pick")
        step = self.current()
        if step is None:
            return
        if "only_if_no_escape" in step and self.escape_seen:
            self.advance(game)                  # the health was already explained when a monster got through
            return
        if step["kind"] == "free":
            self.free = True
        if step["kind"] == "click_tower":
            game.selected = None                # (a new tower is chosen when built - the player has to click it)
        if step["kind"] == "fast_forward":
            self.start_speed = game.speed_number
        if step["kind"] == "place":
            self.prepare_place(game, step)

    def continue_info(self, game):
        """"Click to continue" was clicked."""
        self.advance(game)

    def prepare_place(self, game, step):
        """Finds where this step's defence should go, makes sure there are enough crystals and counts how many
        of it there are already (so building one more finishes the step)."""
        self.start_count = self.count_built(game, step["tower"])
        cost = TOWER_TYPES[step["tower"]]["cost"]
        if game.player.crystals < cost:
            game.player.crystals = cost         # the tutorial gives you what you need
        self.spot = self.find_spot(game, step["tower"], step["along"])

    def count_built(self, game, name):
        if name == "Spikes":
            return len(game.player.spikes)
        if name == "Barrier":
            return len(game.player.barriers)
        count = 0
        for tower in game.player.towers:
            if tower.kind == name:
                count = count + 1
        return count

    def find_spot(self, game, name, along):
        """A place the defence can really be built, near the point 'along' the path: a linear search outwards in
        rings (spikes go on the path itself). Working it out here means it still fits if the map changes."""
        length = get_path_length(game.path)
        guide = game.tutorial
        game.tutorial = None                    # (so can_place only checks the map, not the tutorial's rule)
        found = None
        for shift in [0, 30, -30, 60, -60, 100, -100, 150, -150]:
            point = get_path_point(game.path, max(0, min(length, along * length + shift)))
            if TOWER_TYPES[name]["placed_on"] == "path":
                if game.can_place(name, int(point[0]), int(point[1])):
                    found = (int(point[0]), int(point[1]))
                    break
                continue
            for radius in [62, 75, 90, 110]:
                for turn in range(0, 360, 20):
                    x = int(point[0] + math.cos(math.radians(turn)) * radius)
                    y = int(point[1] + math.sin(math.radians(turn)) * radius)
                    if found is None and 60 < x < WIDTH - MENU_WIDTH - 40 and 230 < y < HEIGHT - 110:
                        if game.can_place(name, x, y):
                            found = (x, y)
            if found is not None:
                break
        game.tutorial = guide
        if found is None:
            found = (WIDTH // 2, HEIGHT // 2)   # (validation: should never happen)
        return found

    def get_regions(self, game):
        """The places the current step leaves bright, as ("circle", x, y, radius) or ("rect", Rect)."""
        health = ("rect", pygame.Rect(60, 8, 255, 34))
        if self.alert:
            return [health]
        step = self.current()
        regions = []
        if step is None:
            return regions
        for name in step["region"]:
            if isinstance(name, tuple) and name[0] == "card":
                number = game.get_menu_order().index(name[1])
                regions.append(("rect", game.get_card_rect(number)))
            elif isinstance(name, tuple) and name[0] == "ability":
                regions.append(("rect", game.abilities[name[1]].rect))
            elif name == "hud":
                regions.append(("rect", pygame.Rect(0, 0, WIDTH, HUD_HEIGHT)))
            elif name == "health":
                regions.append(health)
            elif name == "save":
                regions.append(("rect", game.save_hud_rect))
            elif name == "wave_button":
                regions.append(("rect", game.wave_button.rect))
            elif name == "speed":
                regions.append(("rect", game.speed_button.rect))
            elif name == "spot" and self.spot is not None:
                regions.append(("circle", self.spot[0], self.spot[1], 46))
            elif name == "tower" and self.tower is not None:
                regions.append(("circle", self.tower.x, self.tower.y - 8, 40))
            elif name == "upgrade":
                panel = game.get_panel_rect()
                if panel is not None:
                    regions.append(("rect", game.get_upgrade_button(panel, 0)))
                elif self.tower is not None:
                    # the box was closed (right click): the tower is highlighted so it can be opened again
                    regions.append(("circle", self.tower.x, self.tower.y - 8, 40))
        return regions

    def is_greyed_at(self, game, pos):
        """Is the spot pos greyed out by the tutorial right now? (Change 209: nothing greyed out can be pointed at,
        so a tower doesn't show its range while the tutorial is pointing at something else.)"""
        step = self.current()
        if step is None or self.free or step["kind"] == "wave":
            return False
        regions = self.get_regions(game)
        always_grey = self.alert or step["kind"] in ["monster", "card", "warning", "finish"]
        if not always_grey and len(regions) == 0:
            return False                        # nothing is greyed on this step
        for region in regions:
            if self.in_region(region, pos):
                return False
        return True

    def in_region(self, region, pos):
        if region[0] == "circle":
            return distance_between(pos[0], pos[1], region[1], region[2]) <= region[3]
        return region[1].collidepoint(pos)

    def allows_place(self, game, name, x, y):
        """Can the player put this defence here? Only where a "place" step points (anywhere in free play)."""
        step = self.current()
        if self.free or step is None:
            return True
        if step["kind"] != "place" or name != step["tower"] or self.spot is None:
            return False
        return distance_between(x, y, self.spot[0], self.spot[1]) <= 46

    def exit_damage(self, damage):
        """A monster got to the exit: how much health it takes. The first time in the guided part it takes health
        (so you can see it go down), then the game freezes to explain it, and after that monsters do no damage."""
        if self.free:
            return damage
        if not self.escape_seen:
            self.escape_seen = True
            self.alert = True
            self.box_age = 0
            return damage
        return 0

    def handle_event(self, game, event):
        """Called for every click and key press in the game. Returns True if the tutorial dealt with it (so the
        game ignores it)."""
        escape = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        if self.alert:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.alert = False
                self.box_age = 0
                game.play_sound("pick")
            return not escape
        step = self.current()
        if step is None or self.free or step["kind"] == "wave" or escape:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_info_step(step):
                self.continue_info(game)
                return True
            for region in self.get_regions(game):
                if self.in_region(region, event.pos):
                    return False
            if game.dragging is not None and step["kind"] == "place":
                return False                    # (dropping the tower - can_place decides if it is allowed)
            game.play_sound("nope")
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_c:
            return False                        # the controls screen can be opened at any time (change 200)
        if event.type == pygame.KEYDOWN:
            if self.is_info_step(step):
                if event.key in [pygame.K_SPACE, pygame.K_RETURN]:
                    self.continue_info(game)
                return True
            allowed = None
            if step["kind"] == "place":
                allowed = pygame.K_1 + game.get_menu_order().index(step["tower"])
            elif step["kind"] == "start_wave":
                allowed = pygame.K_SPACE
            elif step["kind"] == "ability":
                allowed = [pygame.K_q, pygame.K_w, pygame.K_e][step["number"]]
            elif step["kind"] == "fast_forward":
                allowed = pygame.K_f
            return event.key != allowed
        return False

    def update(self, game):
        """Every frame: has the player done what the current step asks? If so, go on to the next step."""
        self.box_age = self.box_age + 1
        step = self.current()
        # Change 210: while a grey message is showing, nothing is held or chosen - a held tower, a chosen tower
        # or a meteor being aimed would be sitting on top of the grey screen and look wrong
        if self.alert or (step is not None and step["kind"] in ["info", "monster", "card", "warning", "finish"]):
            game.dragging = None
            game.selected = None
            game.aiming = False
        if step is None or self.alert:
            return
        kind = step["kind"]
        done = False
        if kind == "place":
            done = self.count_built(game, step["tower"]) > self.start_count
            if done and self.tower is None and step["tower"] == "Standard":
                self.tower = game.player.towers[-1]
        elif kind == "start_wave":
            done = game.wave_is_running()
        elif kind == "wave":
            done = not game.wave_is_running()
        elif kind == "click_tower":
            done = game.selected is self.tower
        elif kind == "upgrade":
            done = self.tower is not None and len(self.tower.upgrades) >= 1
        elif kind == "ability":
            done = game.abilities[step["number"]].uses_left < ABILITY_MAX_USES
        elif kind == "fast_forward":
            done = game.speed_number != self.start_speed
        if done:
            self.advance(game)

    # ----- Drawing -----
    def draw_dim(self, screen, regions):
        """Greys out the screen except the regions, with a pulsing yellow ring round each one."""
        dark = make_layer(screen, (WIDTH, HEIGHT))
        dark.fill((0, 0, 0, 150))
        for region in regions:
            if region[0] == "circle":
                draw_circle(dark, (0, 0, 0, 0), (region[1], region[2]), region[3])
            else:
                draw_rect(dark, (0, 0, 0, 0), region[1].inflate(10, 10), border_radius=8)
        screen.blit(dark, (0, 0))
        pulse = 3 + int(3 * math.sin(pygame.time.get_ticks() / 150))
        for region in regions:
            if region[0] == "circle":
                draw_circle(screen, YELLOW, (region[1], region[2]), region[3] + pulse, 3)
            else:
                draw_rect(screen, YELLOW, region[1].inflate(10 + 2 * pulse, 10 + 2 * pulse), 3, border_radius=8)

    def get_box_alpha(self, box, lines):
        """The message box turns see-through after a while (longer messages stay solid longer), so the top of the
        map can be seen. Putting the mouse back on it makes it solid again."""
        if box.collidepoint(get_mouse_position()):
            return 255
        solid_frames = TUTORIAL_BOX_SOLID_FRAMES + TUTORIAL_BOX_FRAMES_PER_LINE * lines
        if self.box_age <= solid_frames:
            return 255
        return max(TUTORIAL_BOX_FADED_ALPHA, 255 - (self.box_age - solid_frames) * 6)

    def draw_continue(self, screen, centre):
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            draw_pixel_text(screen, "Click to continue", 22, YELLOW, centre)

    def draw_box(self, screen, box, lines, click_text, can_fade):
        """The message box, drawn on its own layer so it can fade."""
        self.last_box = box                 # (the box can be pointed at, even though it is on the grey part)
        layer = make_layer(screen, (box.width, box.height))
        draw_pixel_panel(layer, pygame.Rect(0, 0, box.width, box.height), (22, 16, 40, 240))
        y = 36
        for line in lines:
            draw_pixel_text(layer, line, 26, WHITE, (box.width // 2, y))
            y = y + 30
        if click_text:
            self.draw_continue(layer, (box.width // 2, box.height - 16))
        draw_pixel_text(layer, "TUTORIAL", 20, (170, 170, 220), (50, 13))
        if can_fade:
            layer.set_alpha(self.get_box_alpha(box, len(lines)))
        screen.blit(layer, box.topleft)

    def draw(self, game):
        step = self.current()
        self.last_box = pygame.Rect(0, 0, 0, 0)
        if step is None:
            return
        screen = game.canvas
        if self.alert:
            self.draw_dim(screen, self.get_regions(game))
            lines = ["A monster got through! Each one that reaches the exit takes health",
                     "(see it at the top left). Don't worry: for the rest of this lesson",
                     "they can't take any more."]
            self.draw_box(screen, pygame.Rect(130, 250, 880, 160), lines, True, False)
            return
        if step["kind"] == "monster":
            self.draw_monster_card(game, screen, step)
            return
        if step["kind"] == "card":
            self.draw_tower_card(game, screen, step)
            return
        if step["kind"] == "warning":
            self.draw_warning(game, screen, step)
            return
        if step["kind"] == "finish":
            self.draw_dim(screen, [])
            self.draw_box(screen, pygame.Rect(130, 250, 880, 140), step["text"], True, False)
            return
        regions = self.get_regions(game)
        if len(regions) > 0:
            self.draw_dim(screen, regions)
        lines = step["text"]
        height = 36 + 30 * len(lines) + 16
        # The box sits low on the map, so it doesn't hide the portal at the top where the monsters come out.
        # If that would cover something that is highlighted, it goes to the top instead
        box = pygame.Rect((WIDTH - MENU_WIDTH - 880) // 2, HEIGHT - 160 - height, 880, height)
        for region in regions:
            if region[0] == "circle":
                area = pygame.Rect(region[1] - region[3], region[2] - region[3], region[3] * 2, region[3] * 2)
            else:
                area = region[1]
            if box.colliderect(area):
                box.y = 60
        panel = game.get_panel_rect()           # nor the box of the tower that has been clicked on
        if panel is not None and box.colliderect(panel):
            box.y = 60
        self.draw_box(screen, box, lines, self.is_info_step(step), True)

    def draw_tower_card(self, game, screen, step):
        """A tower introduction: everything grey but its card, with a box coming off the card."""
        regions = self.get_regions(game)
        self.draw_dim(screen, regions)
        card = regions[0][1]
        box = pygame.Rect(card.x - 470, min(max(card.y, 70), HEIGHT - 260), 420, 180)
        draw_line(screen, YELLOW, (box.right, box.centery), (card.x - 6, card.centery), 4)
        draw_pixel_panel(screen, box, (22, 16, 40, 245))
        draw_pixel_text(screen, step["text"][0], 34, YELLOW, (box.centerx, box.y + 32))
        y = box.y + 76
        for line in step["text"][1:]:
            draw_pixel_text(screen, line, 26, WHITE, (box.centerx, y))
            y = y + 30
        self.draw_continue(screen, (box.centerx, box.bottom - 18))

    def draw_warning(self, game, screen, step):
        """Change 214: a big flashing warning about the Flyers, with their picture and the defences that can hit them."""
        self.draw_dim(screen, [])
        box = pygame.Rect(130, 90, 1020, 540)
        draw_pixel_panel(screen, box, (40, 12, 16, 250))
        flash = (pygame.time.get_ticks() // 300) % 2
        edge = HEALTH_RED
        if flash == 1:
            edge = YELLOW
        draw_rect(screen, edge, box.inflate(10, 10), 6)
        draw_pixel_text(screen, "WARNING!!", 110, edge, (box.centerx, box.y + 70))
        # the Flyer, big, on the left
        frames = game.monster_animations["Flyer"]["right"]
        picture = frames[(pygame.time.get_ticks() // 70) % len(frames)]
        scale = 200 / picture.get_height()
        picture = pygame.transform.scale(picture, (int(picture.get_width() * scale), 200))
        screen.blit(picture, picture.get_rect(center=(box.x + 190, box.y + 245)))
        draw_pixel_text(screen, "FLYERS ARE COMING!", 52, YELLOW, (box.x + 640, box.y + 190))
        draw_pixel_text(screen, "They fly over Spikes and Barriers.", 28, WHITE, (box.x + 640, box.y + 240))
        # the defences that can shoot them down
        draw_pixel_text(screen, "Only these can shoot them down:", 30, WHITE, (box.x + 640, box.y + 290))
        names = ["Splash", "Poison", "Sniper"]
        for number in range(len(names)):
            icon = game.icons[names[number]]
            scale = 90 / icon.get_height()
            icon = pygame.transform.scale(icon, (int(icon.get_width() * scale), 90))
            x = box.x + 470 + number * 170
            screen.blit(icon, icon.get_rect(center=(x, box.y + 365)))
            draw_pixel_text(screen, names[number].upper(), 26, YELLOW, (x, box.y + 430))
        draw_pixel_text(screen, step["text"][1], 26, WHITE, (box.centerx, box.y + 478))
        self.draw_continue(screen, (box.centerx, box.bottom - 24))

    def draw_monster_card(self, game, screen, step):
        """A monster introduction: its walking picture and what it does, over the greyed screen."""
        self.draw_dim(screen, [])
        box = pygame.Rect(200, 190, 760, 300)
        draw_pixel_panel(screen, box, (22, 16, 40, 245))
        frames = game.monster_animations[step["monster"]]["right"]
        picture = frames[(pygame.time.get_ticks() // 70) % len(frames)]
        screen.blit(picture, picture.get_rect(center=(box.x + 160, box.centery + 14)))
        draw_pixel_text(screen, "MEET THE MONSTERS", 26, (170, 170, 220), (box.centerx, box.y + 26))
        draw_pixel_text(screen, step["text"][0], 48, YELLOW, (box.x + 510, box.y + 84))
        y = box.y + 136
        for line in step["text"][1:]:
            draw_pixel_text(screen, line, 26, WHITE, (box.x + 510, y))
            y = y + 30
        self.draw_continue(screen, (box.centerx, box.bottom - 20))


class Game:
    def __init__(self):
        # The player's side of the game (monsters, defences, health, crystals). It is made first, because the
        # "properties" further down (self.monsters, self.health ...) pass straight through to it
        self.player = Board(self)
        pygame.init()
        # Change 192: the game used to be drawn at 1280 x 720 and stretched to fit the screen (SCALED), which made it
        # look blurry and jagged on a 1920 x 1080 screen. Now the window is the screen's own size and everything is
        # drawn on self.canvas, which works in 1280 x 720 game pixels but draws at the screen's full resolution
        # (see canvas.py). self.screen is the real screen.
        self.screen, self.canvas = open_window(FULLSCREEN, TEST_SCREEN_SIZE)
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.state = "loading"          # which screen is showing
        self.loading_progress = 0       # 0 to 100
        self.loading_frame = 0          # counts frames since the loading screen started
        self.fade_frame = 0             # counts frames since the fade started
        self.transition_frame = 0       # counts frames since PLAY was clicked (night falling)
        self.old_screen = None          # a picture of the last screen, faded out over the new one
        self.screen_fade_left = 0       # frames left of that fade (0 = not fading)

        # Show the first frame of the loading screen straight away (change 138), so the window isn't just black
        # while all the pictures and sounds below are loading. (At frame 0 the logo is still off the left edge.)
        titles = os.path.join(ASSETS_DIR, "Titles")
        self.title_img = load_image(os.path.join(titles, "monster_mayhem.png"), (780, 277))
        self.draw_loading()
        pygame.display.flip()
        pygame.event.pump()             # (lets Windows know the game is working, not frozen)

        # Load map images
        self.map_paths = get_map_files()
        self.map_previews = []
        for path in self.map_paths[:CHOOSABLE_MAPS]:       # (no card for the tutorial map - change 188)
            self.map_previews.append(load_image(path, (336, 188)))     # fits the hole in the card frame
        self.selected_map = 0
        self.selected_difficulty = "Easy"
        # Monster pictures are loaded once here, not every frame: one set of walking animations
        # for each type of monster in MONSTER_TYPES, kept in a dictionary (e.g. self.monster_animations["Tank"])
        self.monster_animations = {}
        self.slam_animations = {}       # only for monsters that slam the ground (the Boss)
        for name in MONSTER_TYPES:
            sheets, still_picture = get_monster_files(name)
            self.monster_animations[name] = self.load_walk_animations(sheets, MONSTER_WALK_FRAMES, still_picture,
                                                                      get_monster_height(name),
                                                                      VERTICAL_WALK_SCALE.get(name, 1.0))
            if MONSTER_TYPES[name]["slams"]:
                sheets, still_picture = get_animation_files(name, "slam")
                self.slam_animations[name] = self.load_walk_animations(sheets, SLAM_FRAMES, still_picture,
                                                                       get_monster_height(name))

        # Title screen images (smaller sizes = more compact). The logo (self.title_img) was loaded above.
        self.background = load_image(os.path.join(ASSETS_DIR, "Backgrounds", "background.png"), (WIDTH, HEIGHT),
                                     solid=True)
        # Zombie apocalypse version (blood moon, graves, fog) used once you're past the title screen
        self.menu_background = load_image(os.path.join(ASSETS_DIR, "Backgrounds", "background_blood_moon.png"),
                                          (WIDTH, HEIGHT), solid=True)
        self.welcome_img = load_image(os.path.join(titles, "welcome.png"), (380, 89))
        self.small_title_img = copy_picture(self.title_img)      # (the same picture, so it isn't loaded twice)
        # PLAY is a normal Button now, so the see-through space round the picture is cut off
        # and it only grows when the mouse is actually on the button (centre stays at 640, 520)
        self.play_button = Button(WIDTH // 2 - 130, 470, 260, 100, "Play", GREEN,
                                  image_path=os.path.join(titles, "play.png"))

        # Main menu buttons - staggered left, right, left, right
        self.battle_button = Button(WIDTH // 2 - 260, 320, 440, 58, "Battle", GREEN,
                                    image_path=os.path.join(titles, "battle.png"))
        # This picture's bar is longer (for the longer words), so it's 501 wide to stay the same height as the others
        self.towers_button = Button(WIDTH // 2 - 180, 392, 501, 58, "Towers & Monsters", BLUE,
                                    image_path=os.path.join(titles, "tower&monsters.png"))
        self.store_button = Button(WIDTH // 2 - 260, 464, 440, 58, "Store", GREY,
                                   image_path=os.path.join(titles, "store.png"))
        self.quit_button = Button(WIDTH // 2 - 180, 536, 440, 58, "Quit", RED,
                                  image_path=os.path.join(titles, "quit.png"))

        # Quit pop-up
        self.show_quit_popup = False
        self.tutorial = None                # the Tutorial guide while the tutorial is being played (change 178)
        self.show_tutorial_popup = False    # "Do you want to play the tutorial first?"
        self.tutorial_button = Button(75, 515, 210, 60, "Tutorial", (120, 70, 160))
        self.tutorial_quit_button = Button(WIDTH // 2 - 130, 560, 260, 64, "Quit", RED)
        self.tutorial_quote = ""            # the motivational line at the end of the tutorial
        self.coins_earned = 0
        # Save slots pop-up (change 174): None, "save" (pick a slot to save the game in) or "load" (continue a saved
        # game or start a new one)
        self.slot_popup = None
        self.slot_confirm = None        # an occupied slot that was clicked once: click it again to overwrite
        self.slot_message = ""
        self.popup_rect = pygame.Rect(WIDTH // 2 - 270, HEIGHT // 2 - 115, 540, 230)
        self.yes_button = Button(WIDTH // 2 - 215, HEIGHT // 2 + 10, 190, 65, "Yes", RED,
                                 image_path=os.path.join(titles, "yes.png"))
        self.no_button = Button(WIDTH // 2 + 25, HEIGHT // 2 + 10, 190, 65, "No", GREEN,
                                image_path=os.path.join(titles, "no.png"))

        # Settings button (top left of the main menu, and a smaller one in the game's top bar)
        self.show_settings = False
        self.settings_button = Button(20, 20, 56, 56, "Settings", GREY,
                                      image_path=os.path.join(titles, "settings.png"))
        self.game_settings_button = Button(8, 5, 40, 40, "Settings", GREY,
                                           image_path=os.path.join(titles, "settings.png"))

        # Starts the next wave of monsters (only shown between waves)
        x, y, width, height = WAVE_BUTTON
        self.wave_button = Button(x, y, width, height, "Start Wave", GREEN)
        # Shown when the player's health reaches 0
        self.game_over = False
        # (change 222: the two buttons sit side by side in the middle of the results box - History was outside it)
        self.game_over_button = Button(WIDTH // 2 + 10, 584, 260, 64, "Main Menu", BLUE)     # (on the results box)
        self.history_button = Button(WIDTH // 2 - 270, 584, 260, 64, "History", (120, 70, 160))   # (change 175)
        self.history_return = "playing"     # the screen the History screen's Back button goes back to

        # Testing buttons: speed up the game (bottom right of the game screen)...
        self.speed_button = Button(1214, 656, 52, 52, "Speed", GREY,
                                   image_path=os.path.join(titles, "fast_forward.png"))
        # ...and a row along the bottom left with a spawn button for each type of monster in MONSTER_TYPES.
        # They are made in a loop, so a new monster added to MONSTER_TYPES gets its own button automatically.
        # The dictionary links each button to its monster's name, e.g. self.spawn_buttons["Tank"]
        self.spawn_buttons = {}
        x = SPAWN_BUTTON_X
        for name in MONSTER_TYPES:
            if name == "Boss":
                colour = RED                # the Boss button is red so it stands out
            else:
                colour = SPAWN_BUTTON_COLOUR
            self.spawn_buttons[name] = Button(x, SPAWN_BUTTON_Y, SPAWN_BUTTON_WIDTH, SPAWN_BUTTON_HEIGHT,
                                              name, colour)
            x = x + SPAWN_BUTTON_WIDTH + SPAWN_BUTTON_GAP
        self.speed_number = 0           # which of GAME_SPEEDS is being used (0 = the first one, normal speed)

        # Settings panel: each button's text is the label shown next to it
        # (Game speed is not in here - it will be its own feature in the game itself)
        # The panel is just big enough for one column of options, so it looks neat
        self.settings_rect = pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 - 225, 400, 450)
        column_x = self.settings_rect.x + 70
        top_y = self.settings_rect.y + 85
        gap = 72                        # distance from one option to the next

        # Sound is ONE button that swaps between on and off when clicked.
        # There are two pictures in the same place, and only the one that matches is shown.
        self.sound_on = True            # sound starts on
        self.sound_on_button = Button(column_x, top_y, 56, 56, "Sound: On", BLUE,
                                      image_path=os.path.join(titles, "sound_on.png"))
        self.sound_off_button = Button(column_x, top_y, 56, 56, "Sound: Off", BLUE,
                                       image_path=os.path.join(titles, "sound_off.png"))

        # Music works the same way: the "off" picture has a red line across the note
        self.music_on = True            # music starts on
        self.music_on_button = Button(column_x, top_y + gap, 56, 56, "Music: On", BLUE,
                                      image_path=os.path.join(titles, "music.png"))
        self.music_off_button = Button(column_x, top_y + gap, 56, 56, "Music: Off", BLUE,
                                       image_path=os.path.join(titles, "music_off.png"))

        # Help button, and the controls screen that opens when it's clicked (or when C is pressed)
        self.help_button = Button(column_x, top_y + gap * 2, 56, 56, "Controls", BLUE,
                                  image_path=os.path.join(titles, "help.png"))
        self.show_help = False
        self.keyboard_help = KeyboardHelp()
        self.help_close_button = Button(WIDTH - 62, 14, 44, 44,
                                        "Close", RED, image_path=os.path.join(titles, "close.png"))
        self.close_settings_button = Button(self.settings_rect.right - 58, self.settings_rect.y + 12, 44, 44,
                                            "Close", RED, image_path=os.path.join(titles, "close.png"))
        # Change 216: saving moved out of Settings (it is only for sound, music, help and feedback). There is a SAVE
        # button with a floppy disk in the top bar, and one in the "Are you sure you want to leave?" pop-up
        # (change 217: both use the stone button picture save.png, like the other buttons)
        self.save_hud_rect = pygame.Rect(WIDTH - 118, 5, 106, 40)         # the word SAVE and the button
        self.save_hud_button = Button(WIDTH - 52, 5, 40, 40, "Save", GREY,
                                      image_path=os.path.join(titles, "save.png"))
        self.quit_save_rect = pygame.Rect(WIDTH // 2 - 215, HEIGHT // 2 + 92, 430, 60)
        self.quit_save_button = Button(WIDTH // 2 - 195, HEIGHT // 2 + 92, 56, 56, "Save", GREY,
                                       image_path=os.path.join(titles, "save.png"))
        # Feedback (change 207): the 4th option in Settings, and the announcement that asks for it
        self.feedback_button = pygame.Rect(column_x, top_y + gap * 3, 56, 56)
        self.feedback = FeedbackBox()
        # Change 241: the 5th option in Settings - leave the game (or close it), so Esc isn't the only way
        self.settings_quit_button = Button(column_x, top_y + gap * 4, 56, 56, "Quit game", RED,
                                           image_path=os.path.join(titles, "close.png"))
        grunt = self.monster_animations["Grunt"]["right"][0]
        self.announcement = Announcement(pygame.transform.scale_by(grunt, 2))
        self.announced = False          # it is shown once, when the loading screen has finished

        # Map select screen: pixel-art headings (drawn 4x bigger so they match the PLAY button)
        self.choose_map_heading = load_image(os.path.join(UI_DIR, "heading_choose_map.png"))
        # See-through dark layer over the background, so the maps and buttons stand out
        self.dark_shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.dark_shade.fill((8, 6, 16, 175))

        # Map cards: a pixel-art frame round each map picture, with the map's name underneath
        self.card_frame = load_image(os.path.join(UI_DIR, "card_frame.png"))
        self.card_frame_hover = load_image(os.path.join(UI_DIR, "card_frame_hover.png"))
        self.card_frame_selected = load_image(os.path.join(UI_DIR, "card_frame_selected.png"))
        self.map_names = []                 # white name for each map
        self.map_names_selected = []        # gold name, used for the chosen map
        for i in range(CHOOSABLE_MAPS):
            self.map_names.append(load_image(os.path.join(UI_DIR, f"map_name_{i + 1}.png")))
            self.map_names_selected.append(load_image(os.path.join(UI_DIR, f"map_name_{i + 1}_selected.png")))
        # Soft gold glow drawn behind the chosen card
        self.card_glow = pygame.Surface((380, 276), pygame.SRCALPHA)
        draw_rect(self.card_glow, (255, 200, 60, 60), self.card_glow.get_rect(), border_radius=18)

        # 3 map cards side by side (360 x 256 each), each 410 pixels further right
        self.map_boxes = []
        for i in range(CHOOSABLE_MAPS):
            self.map_boxes.append(pygame.Rect(50 + i * 410, 106, 360, 256))

        # Easy / Medium / Hard pixel-art buttons (the chosen one has a gold border)
        self.difficulty_heading = load_image(os.path.join(UI_DIR, "heading_difficulty.png"))
        self.difficulty_buttons = []
        names = ["Easy", "Medium", "Hard"]
        for i in range(3):
            file_name = names[i].lower()
            self.difficulty_buttons.append(Button(272 + i * 260, 430, 216, 80, names[i], BLUE,
                                                  image_path=os.path.join(UI_DIR, f"button_{file_name}.png"),
                                                  selected_image_path=os.path.join(UI_DIR, f"button_{file_name}_selected.png")))
        # Game mode: "Solo" or "vs AI" (an AI rival defends its own copy of the map against the same waves).
        # Two pixel-art buttons between Back and Play (change 134: like the Easy / Medium / Hard ones) - the
        # chosen one has a gold border. Their pictures are button_solo.png and button_vs_ai.png
        self.offers_modes = True        # (the map screen shows the Solo / vs AI choice)
        self.selected_mode = "Solo"
        self.mode_buttons = []
        for i in range(len(GAME_MODES)):
            file_name = GAME_MODES[i].lower().replace(" ", "_")         # "Solo" -> "solo", "vs AI" -> "vs_ai"
            self.mode_buttons.append(Button(420 + i * 230, 600, 216, 80, GAME_MODES[i], SPAWN_BUTTON_COLOUR,
                                            image_path=os.path.join(UI_DIR, f"button_{file_name}.png"),
                                            selected_image_path=os.path.join(UI_DIR, f"button_{file_name}_selected.png")))
        # Back (bottom left) and Play (bottom right) are the same size, level with each other
        self.start_button = Button(975, 600, 230, 80, "Play", GREEN,
                                   image_path=os.path.join(titles, "play.png"))
        self.back_button = Button(75, 600, 230, 80, "Back", GREY,
                                  image_path=os.path.join(UI_DIR, "button_back.png"))
        # The Store (change 150)
        self.store_picked = None        # the tower picked in "Your towers", ready to put in a loadout slot
        self.store_message = ""         # e.g. "Crystal Mine bought!" (shown for STORE_MESSAGE_FRAMES)
        self.store_message_timer = 0
        self.coin_icon = get_art("coin", COIN_ART, 3)

        # ----- Building defences -----
        # The Splitter's pictures, drawn smaller, for the Splitlings it splits into (loaded once here)
        sheets, still_picture = get_monster_files("Splitter")
        self.splitling_animations = self.load_walk_animations(sheets, MONSTER_WALK_FRAMES, still_picture,
                                                              round(GRUNT_HEIGHT * SPLITLING_SIZE))
        self.tower_pictures = {}
        self.load_tower_pictures()
        self.icons = {}
        self.make_icons()
        self.selected = None            # the thing whose range / info is showing
        self.dragging = None            # name of the defence being held, waiting to be placed, or None
        self.picked_with_mouse = False  # True if it was picked up by pressing on its card (letting go drops it)
        self.menu_open = True
        self.build_menu_layer = None    # the side menu, drawn once and kept until it changes (change 192)
        self.build_menu_shows = None    # what that picture shows (see draw_build_menu)
        self.ground_mask = None
        self.path_mask = None
        # Round "stamps" used to check what's under a tower or a path object
        self.base_mask = self.make_stamp(BASE_RADIUS)
        self.path_stamp = self.make_stamp(PATH_RADIUS)

        # ----- "vs AI": an AI rival defends its own copy of the map against the same waves -----
        self.rival = None               # the AI's Board in "vs AI" mode (None in Solo)
        self.ai = None                  # the AIRival that builds the AI's towers
        self.watching_ai = False        # True while the player is watching the AI's side (Tab)
        self.winner = None              # "player", "ai" or "draw" when a "vs AI" game is decided
        self.rival_view = None          # the small picture of the AI's side (remade every few frames)
        self.rival_view_timer = 0
        self.menu_page = "Build"        # which tab of the side menu is showing: "Build" or "Send"
        # Small pictures of the monsters for the Send cards (made once here)
        self.send_icons = {}
        for name in SEND_ORDER:
            self.send_icons[name] = fit_picture(self.monster_animations[name]["right"][0], 70, 70)

        # ----- Game feel, hero powers and achievements (change 131) -----
        self.sounds = SoundBank()       # every sound effect and the music (made in code - see effects.py)
        # Change 243: the intro - offered once, when the title screen first appears (see intro.py)
        self.intro = Intro(self.background, self.menu_background, self.monster_animations, self.tower_pictures,
                           self.title_img, self.play_sound)

        # Pixel-art pictures (made once)
        self.heart_icon = get_art("heart", HEART_ART, ART_PIXEL)
        self.skull_icon = get_art("skull", SKULL_ART, ART_PIXEL)
        self.star_picture = get_art("star", STAR_ART, 6)
        self.empty_star_picture = get_art("star_empty", EMPTY_STAR_ART, 6)
        self.small_star = get_art("star_small", STAR_ART, 2)
        self.star_rows = {}             # pictures of 1, 2, 3... small stars in a row (see get_star_row)
        self.trophy_icon = get_art("trophy", TROPHY_ART, 4)
        self.meteor_picture = get_art("meteor", METEOR_ART, 6)
        self.crystal_icon = load_image_by_height(CRYSTAL_IMAGE, 32)
        self.red_vignette = make_vignette((220, 20, 30))
        self.blue_vignette = make_vignette((120, 200, 255))
        self.firefly_glow = pygame.Surface((24, 24), pygame.SRCALPHA)
        for radius in range(12, 0, -2):
            draw_circle(self.firefly_glow, (200, 255, 120, 14), (12, 12), radius)
        self.preview_icons = {}
        for name in MONSTER_TYPES:
            self.preview_icons[name] = fit_picture(self.monster_animations[name]["right"][0], 44, 40)
        self.almanac_frames = None      # the Almanac's walking pictures (made the first time it is opened)
        self.almanac_timer = 0

        # A pixel-art mouse pointer (if the computer allows it)
        try:
            pointer = get_art("cursor", CURSOR_ART, 2)
            if get_render_scale() != 1:
                pointer = get_sharp(pointer)        # the same size on a bigger screen (change 192)
            pygame.mouse.set_cursor(pygame.cursors.Cursor((0, 0), pointer))
        except (pygame.error, TypeError):
            pass

        # Hero powers along the bottom left (above the spawn buttons in dev_mode.py)
        y = HEIGHT - 80
        if TEST_BUTTONS:
            y = SPAWN_BUTTON_Y - 76
        self.abilities = [Ability("Meteor Strike", "Q", get_art("power_meteor", METEOR_ART, 5), METEOR_COOLDOWN, 14, y),
                          Ability("Frost Nova", "W", get_art("power_frost", SNOWFLAKE_ART, 5), FROST_COOLDOWN, 88, y),
                          Ability("Bounty", "E", get_art("power_bounty", BAG_ART, 5), BOUNTY_COOLDOWN, 162, y)]
        # Saved progress (achievements and best waves)
        self.save_data = self.load_save()
        self.toasts = []
        self.reset_extras()

    # ----- Main loop -----
    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

    def handle_events(self):
        for event in pygame.event.get():
            event = convert_mouse_event(event)      # (mouse positions -> game pixels, change 192)
            if event.type == pygame.QUIT:
                self.quit()

            # Change 243: while the intro is showing, it gets every click and key
            if self.intro.showing:
                self.intro.handle_event(event)
                continue

            # While the announcement or the feedback box is showing, nothing else gets the clicks and keys
            if self.announcement.showing:
                self.announcement.use_event(event)
                continue
            if self.feedback.showing:
                self.feedback.use_event(event)
                continue

            # While the tutorial question is open, only Yes and No work (change 178)
            if self.show_tutorial_popup:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.get_dont_show_rect().collidepoint(event.pos):
                    # the "Don't show this again" tick box (change 184) - saved straight away
                    self.save_data["hide_tutorial_prompt"] = not self.save_data["hide_tutorial_prompt"]
                    self.save()
                elif self.yes_button.is_clicked(event):
                    self.show_tutorial_popup = False
                    self.start_tutorial()
                elif self.no_button.is_clicked(event):
                    self.show_tutorial_popup = False
                    self.change_screen("map_select")
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.show_tutorial_popup = False
                continue

            # While the save slots pop-up is open, only it can be used (change 174)
            if self.slot_popup is not None:
                self.handle_slot_event(event)
                continue

            # While the quit pop-up is open, only Yes and No can be clicked
            if self.show_quit_popup:
                if self.yes_button.is_clicked(event):
                    if self.state == "playing":
                        # In a game, Yes leaves the game and goes to the Choose a Map screen (change 247)
                        self.show_quit_popup = False
                        self.change_screen("map_select")
                    else:
                        self.quit()
                elif self.no_button.is_clicked(event):
                    self.show_quit_popup = False
                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.can_save_here()
                        and self.quit_save_rect.collidepoint(event.pos)):
                    # Change 216: go to the save slots (the game isn't left)
                    self.show_quit_popup = False
                    self.open_slot_popup("save")
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.show_quit_popup = False    # Esc again = same as No
                continue

            # While the help panel is open, only its X button (or Esc) works
            if self.show_help:
                if self.help_close_button.is_clicked(event):
                    self.show_help = False
                elif event.type == pygame.KEYDOWN and event.key in [pygame.K_ESCAPE, pygame.K_c]:
                    self.show_help = False
                continue

            # While the settings panel is open, only its buttons can be used
            if self.show_settings:
                if self.close_settings_button.is_clicked(event):
                    self.show_settings = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.show_settings = False      # Esc = same as Close
                elif self.sound_on_button.is_clicked(event):
                    # Both sound buttons are in the same place, so clicking swaps on <-> off
                    if self.sound_on:
                        self.sound_on = False
                    else:
                        self.sound_on = True
                elif self.music_on_button.is_clicked(event):
                    # Same idea for music: clicking swaps on <-> off
                    if self.music_on:
                        self.music_on = False
                    else:
                        self.music_on = True
                elif self.help_button.is_clicked(event):
                    self.show_help = True
                elif self.settings_quit_button.is_clicked(event):
                    # the same "Are you sure?" pop-up as Esc
                    self.show_settings = False
                    self.dragging = None
                    self.show_quit_popup = True
                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                        and self.feedback_button.collidepoint(event.pos)):
                    self.feedback.open()
                continue

            # Esc opens the "are you sure" pop-up (on a menu Yes closes the game, in a game Yes goes to the
            # Choose a Map screen). It does nothing during the loading screen, the fade, or the night-falling transition.
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if (self.state != "loading" and self.state != "fading"
                        and self.state != "night_falling"):
                    self.dragging = None
                    self.show_quit_popup = True
                    continue

            if self.state == "menu":
                if self.play_button.is_clicked(event):
                    # Start the "night falls" transition into the main menu
                    self.transition_frame = 0
                    self.state = "night_falling"

            elif self.state == "main_menu":
                if self.battle_button.is_clicked(event):
                    # Play the tutorial first? (only asked until the tutorial has been completed once)
                    if "tutorial" in self.save_data["achievements"] or self.save_data["hide_tutorial_prompt"]:
                        self.change_screen("map_select")
                    else:
                        self.show_tutorial_popup = True
                elif self.towers_button.is_clicked(event):
                    self.change_screen("towers_info")
                elif self.store_button.is_clicked(event):
                    self.change_screen("store")
                elif self.quit_button.is_clicked(event):
                    self.show_quit_popup = True
                elif self.settings_button.is_clicked(event):
                    self.show_settings = True

            elif self.state == "history":
                if self.back_button.is_clicked(event):
                    self.change_screen(self.history_return)
            elif self.state == "towers_info" or self.state == "store":
                if self.back_button.is_clicked(event):
                    self.change_screen("main_menu")
                elif self.state == "store" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_store_click(event.pos)

            elif self.state == "map_select":
                for i, box in enumerate(self.map_boxes):
                    if event.type == pygame.MOUSEBUTTONDOWN and box.collidepoint(event.pos):
                        self.selected_map = i
                for button in self.difficulty_buttons:
                    if button.is_clicked(event):
                        self.selected_difficulty = button.text
                if self.offers_modes:
                    for button in self.mode_buttons:
                        if button.is_clicked(event):
                            self.selected_mode = button.text
                if self.back_button.is_clicked(event):
                    self.change_screen("main_menu")
                elif self.tutorial_button.is_clicked(event):
                    self.start_tutorial()
                elif self.start_button.is_clicked(event):
                    # Continue a saved game, or start a new one? (change 174 - only asked if this map has saves)
                    if self.selected_mode == "Solo" and self.count_saved_games(self.selected_map) > 0:
                        self.open_slot_popup("load")
                    else:
                        self.start_game()

            elif self.state == "playing":
                self.handle_game_event(event)

    def handle_game_event(self, event):
        """One click or key press on the game screen (the pop-ups and Esc are dealt with before this).
        In "vs AI", Tab watches the AI's side (and back) - while watching, only Tab, P and F work."""
        if self.rival is not None and not self.is_finished() and event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.dragging = None
            self.aiming = False
            self.watching_ai = not self.watching_ai
            return
        if self.is_finished():
            if self.tutorial is not None:
                if self.tutorial_quit_button.is_clicked(event):
                    self.change_screen("main_menu")
                return
            # Game over: only the Main Menu button works
            if self.game_over_button.is_clicked(event):
                self.change_screen("main_menu")
            elif self.history_button.is_clicked(event):
                self.history_return = "playing"
                self.change_screen("history")
            return
        if self.tutorial is not None and self.tutorial.handle_event(self, event):
            return                          # the tutorial used the click or key press (change 178)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
            self.paused = not self.paused
            return
        if self.paused:
            return                      # paused: nothing else works until P is pressed again
        if event.type == pygame.KEYDOWN and self.handle_key(event.key):
            return
        if self.watching_ai:
            return                      # watching the AI's side: you can't build or use powers on it
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            # Right click cancels whatever you were doing
            self.dragging = None
            self.aiming = False
            self.selected = None
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for number in range(len(self.abilities)):
                if self.dragging is None and self.abilities[number].rect.collidepoint(event.pos):
                    self.use_ability(number)
                    return
            if self.aiming:
                self.aim_meteor(event.pos)
                return
        if self.game_settings_button.is_clicked(event):
            self.dragging = None
            self.show_settings = True
        elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.save_hud_rect.collidepoint(event.pos)):
            self.try_to_save()
        elif self.can_start_wave() and self.wave_button.is_clicked(event):
            self.start_wave()
        elif self.speed_button.is_clicked(event):
            self.next_speed()                   # fast forward: 1x -> 2x -> 4x
        elif TEST_BUTTONS and self.click_spawn_buttons(event):
            pass                        # a monster was spawned, so the click isn't used for towers
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            # Change 212: a defence picked up with the mouse can be dragged and dropped (letting go over the menu
            # again - a plain click on the card - keeps it in hand, to click on the map). One picked with a
            # number key (1-8) is only placed by clicking on the map.
            if self.dragging is not None and self.picked_with_mouse:
                if not self.get_menu_rect().collidepoint(event.pos):
                    self.drop(event.pos)
            self.picked_with_mouse = False

    def handle_key(self, key):
        """A key press during the game. Returns True if the key did something.
        Space = start the wave, F = fast forward, C = controls, D = damage numbers on/off, T = what the chosen
        tower aims at, Q W E = hero powers, 1-8 = pick up a defence."""
        if key == pygame.K_f:
            self.next_speed()
            return True
        if key == pygame.K_c:
            self.show_help = True               # the controls screen (change 200) - the game waits
            self.help_timer = 0
            self.dragging = None
            return True
        if self.watching_ai:
            return False
        if key == pygame.K_SPACE:
            if self.can_start_wave():
                self.start_wave()
            return True
        if key == pygame.K_d:
            self.show_damage = not self.show_damage
            return True
        if key == pygame.K_t:
            self.change_target_mode()
            return True
        if TEST_BUTTONS and key == pygame.K_n:
            self.skip_to_next_wave()                # TEST KEY
            return True
        if TEST_BUTTONS and key == pygame.K_x:
            self.crystals = self.crystals + 500     # TEST KEY
            return True
        ability_keys = [pygame.K_q, pygame.K_w, pygame.K_e]
        for number in range(len(ability_keys)):
            if key == ability_keys[number]:
                self.use_ability(number)
                return True
        number_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8]
        for number in range(len(number_keys)):
            if key == number_keys[number]:
                self.pick_defence(self.get_menu_order()[number])
                return True
        return False

    def is_finished(self):
        """True when the game has ended - the player has no health left, or (in "vs AI") someone has won -
        so it stops and only the Main Menu button works. Also when every wave is beaten in Solo (VICTORY!)."""
        return self.game_over or self.winner is not None or self.victory

    def load_walk_animations(self, sheets, frame_count, still_image_path, height, up_down_scale=1.0):
        """Loads a monster's walking animations once, when the game starts.
        sheets: dictionary of sprite sheet files for "side", "up" and "down". frame_count: frames in each sheet.
        still_image_path: a single picture to use if the side walk is missing. height: how tall to draw it.
        Returns a dictionary of frame lists for "right", "left", "up_right", "up_left", "down_right" and "down_left".
        The back and front pictures have the head turned to the right, so the "_left" lists are mirror copies.
        The up/down lists are None if their sheet is missing."""
        right = load_animation(sheets["side"], frame_count, height)
        if len(right) == 0:
            # Side walk missing: use the still picture as a one-frame "animation" (or a grey box if that's missing too)
            right = [load_image_by_height(still_image_path, height)]
        animations = {"right": right, "left": mirror_frames(right),
                      "up_right": None, "up_left": None, "down_right": None, "down_left": None}
        for direction in ["up", "down"]:
            # Change 185: some monsters look smaller walking up or down than sideways, so those views are drawn a
            # bit bigger (up_down_scale, from VERTICAL_WALK_SCALE in settings.py)
            frames = load_animation(sheets[direction], frame_count, round(height * up_down_scale))
            if len(frames) > 0:
                animations[direction + "_right"] = frames
                animations[direction + "_left"] = mirror_frames(frames)
        return animations

    def get_map_path(self):
        """Returns the list of waypoints (x, y) for the selected map.
        Validation: if the map has no path, or a path with fewer than 2 points,
        a simple straight path is used instead so the game doesn't crash."""
        if self.selected_map in MAP_PATHS:
            path = MAP_PATHS[self.selected_map]
            if len(path) >= 2:
                return path
        return DEFAULT_PATH

    def start_tutorial(self):
        """Change 178: starts the tutorial - the tutorial map, Easy, Solo, its own 10 waves and a guide that tells
        you where to click (see the Tutorial class)."""
        self.selected_map = TUTORIAL_MAP
        self.selected_mode = "Solo"
        self.selected_difficulty = "Easy"
        self.start_game(tutorial=True)

    def start_game(self, tutorial=False):
        """Sets up a new game with the chosen map and difficulty (or the tutorial if tutorial is True)."""
        self.tutorial = None
        # A fresh side for the player: no monsters, no defences (health and crystals are set just below)
        self.player = Board(self)
        if self.selected_map < len(self.map_paths):
            self.game_map = load_image(self.map_paths[self.selected_map], (WIDTH, HEIGHT), solid=True, painted=True)
        else:
            self.game_map = load_image("", (WIDTH, HEIGHT))
        self.health = START_HEALTH
        self.crystals = DIFFICULTIES[self.selected_difficulty]["crystals"]
        # Monsters follow the fixed path for the chosen map (from the entrance portal to the exit portal)
        # (the corners are rounded off first so they turn smoothly). All the monsters on the map are kept
        # in one list, so more can be added (like the test Boss) and they are all updated and drawn the same way.
        self.path = smooth_path(self.get_map_path(), PATH_SMOOTHING)
        self.game_over = False
        self.monsters = []              # the monsters come in waves - the player starts the first one
        if tutorial:
            self.waves = WaveManager(DIFFICULTIES[self.selected_difficulty]["multiplier"], TUTORIAL_WAVES)
            self.crystals = TUTORIAL_START_CRYSTALS
        else:
            self.waves = WaveManager(DIFFICULTIES[self.selected_difficulty]["multiplier"],
                                     get_wave_list(self.selected_difficulty))     # (change 246: Easy 25, Medium 40, Hard 50)
        self.wave_was_running = False   # (so the wave income is paid at the moment a wave ends)
        self.last_paid_wave = 0         # the last wave whose income has been paid (each wave pays only once)
        self.income_message = ""        # e.g. "Wave 3 complete! +130 crystals"
        self.income_message_timer = 0
        self.speed_number = 0          # every new game starts at normal speed
        # Glowing, swirling effects on the entrance and exit portals
        self.portals = []
        if self.selected_map in PORTALS:
            small_glow = self.selected_map in PORTAL_SMALL_GLOW
            for (centre_x, centre_y, width, height, kind) in PORTALS[self.selected_map]:
                self.portals.append(PortalEffect(centre_x, centre_y, width, height, kind, small_glow))
        # Maps with a river or waterfall get flowing water
        self.flowing_water = []
        if self.selected_map in FLOWING_WATER:
            for (mask_file, speed_x, speed_y, direction) in FLOWING_WATER[self.selected_map]:
                self.flowing_water.append(FlowingWater(mask_file, speed_x, speed_y, direction))
        # Maps with a toxic pond get animated bubbles
        self.bubbles = []
        if self.selected_map in POND_SPOTS:
            for i in range(NUMBER_OF_BUBBLES):
                self.bubbles.append(Bubble(i * 40, POND_SPOTS[self.selected_map], self.bubbles))
        # Things that stand in front of the bubbles (like the palm tree on Map 2), if this map has any
        self.map_front = None
        front_path = os.path.join(FRONTS_DIR, "Map " + str(self.selected_map + 1) + " front.png")
        if os.path.exists(front_path):
            self.map_front = load_image(front_path, (WIDTH, HEIGHT), painted=True)
        # Building: nothing chosen or being dragged, the side menu open, and the "masks" (black-and-white
        # maps) of where towers and path defences can go on this map
        self.selected = None
        self.dragging = None
        self.menu_open = True
        self.move_test_buttons()
        self.make_masks()
        # "vs AI": the AI gets its own side, starting with the same health and crystals, and an AIRival to build
        # its towers and send monsters (how well it plays depends on the difficulty)
        self.rival = None
        self.ai = None
        self.watching_ai = False
        self.winner = None
        self.rival_view = None
        self.menu_page = "Build"
        if self.selected_mode == "vs AI":
            self.rival = Board(self)
            self.rival.crystals = self.player.crystals
            difficulty = DIFFICULTIES[self.selected_difficulty]
            self.ai = AIRival(self, self.rival, TOWER_TYPES, METRE, difficulty["ai_think_gap"],
                              difficulty["ai_choices"])
        # Game feel, hero powers and stats back to the start, and the weather for this map
        self.reset_extras()
        self.shown_crystals = self.crystals
        if tutorial:
            self.tutorial = Tutorial(self)
            self.help_timer = 0             # (the tutorial teaches the controls itself)
        kinds = ["fireflies", "sand", "snow", "fireflies"]       # (the tutorial map has fireflies, like Night Meadow)
        counts = [28, 70, 110, 28]
        if self.selected_map < len(kinds):
            for number in range(counts[self.selected_map]):
                self.ambient.append(AmbientParticle(kinds[self.selected_map]))
        self.change_screen("playing")

    def next_speed(self):
        """Testing only: goes to the next game speed (1x -> 2x -> 4x), then back to the start."""
        self.speed_number = self.speed_number + 1
        if self.speed_number >= len(GAME_SPEEDS):
            self.speed_number = 0

    def make_monster(self, name):
        """Makes a new monster of one type (e.g. "Tank") at the entrance portal, with that type's
        walking animations, stride, speed and health from MONSTER_TYPES. Returns the new monster."""
        if name not in MONSTER_TYPES:
            name = "Grunt"              # validation: unknown type -> Grunt, so it doesn't crash
        details = MONSTER_TYPES[name]
        stride = details["stride"] * get_monster_height(name)
        slam_animations = None
        if details["slams"]:
            slam_animations = self.slam_animations[name]
        health = int(details["health"] * self.get_health_multiplier())       # (tougher in later waves)
        return Monster(self.path, self.monster_animations[name], stride, details["speed"],
                             health, details["size"], details["fly_height"], name, slam_animations)

    def get_health_multiplier(self):
        """How much tougher monsters are in this wave: 1 in wave 1, then x the difficulty's "health_growth"
        every wave after that (e.g. 1.045 on Hard: wave 2 = 1.045x, wave 3 = 1.045 x 1.045 = 1.09x ...)."""
        growth = DIFFICULTIES[self.selected_difficulty]["health_growth"]
        multiplier = 1
        wave = 2
        while wave <= self.waves.wave_number:
            multiplier = multiplier * growth
            wave = wave + 1
        return multiplier

    # ----- The player's side (properties) -----
    # The player's monsters, health, crystals and defences are kept on the player's Board (self.player).
    # These "properties" pass them through: reading self.health gives self.player.health, and setting
    # self.health sets self.player.health - so the rest of the game can just say self.health.
    @property
    def monsters(self):
        return self.player.monsters

    @monsters.setter
    def monsters(self, value):
        self.player.monsters = value

    @property
    def health(self):
        return self.player.health

    @health.setter
    def health(self, value):
        self.player.health = value

    @property
    def crystals(self):
        return self.player.crystals

    @crystals.setter
    def crystals(self, value):
        self.player.crystals = value

    @property
    def game_over(self):
        return self.player.game_over

    @game_over.setter
    def game_over(self, value):
        self.player.game_over = value

    @property
    def towers(self):
        return self.player.towers

    @towers.setter
    def towers(self, value):
        self.player.towers = value

    @property
    def spikes(self):
        return self.player.spikes

    @spikes.setter
    def spikes(self, value):
        self.player.spikes = value

    @property
    def barriers(self):
        return self.player.barriers

    @barriers.setter
    def barriers(self, value):
        self.player.barriers = value

    @property
    def effects(self):
        return self.player.effects

    @property
    def removed_defeated(self):
        return self.player.defeated

    # ----- Building defences -----
    def load_tower_pictures(self):
        """Loads every defence's pictures once. All of them except the Sniper's are given the pixel-art look
        (see pixelate), so they match the Sniper tower."""
        for name in ["Standard", "Splash", "Slowing", "Poison"]:
            file_start = os.path.join(PARTS_DIR, name.lower())
            gun = pixelate(load_image(file_start + "_gun.png"))
            box = gun.get_bounding_rect()
            barrel_length = gun.get_height() // 2 - box.top
            gun_firing = pixelate(load_image(file_start + "_gun_firing.png"))
            # Change 192: the empty space round the guns is cut off (keeping their middle where it was), because
            # turning a gun every frame takes longer the bigger its picture is - and on a 1920 x 1080 screen the
            # pictures turned are 1.5 times bigger. They look exactly the same.
            self.tower_pictures[name] = {
                "base": pixelate(load_image(file_start + "_base.png")),
                "gun": trim_around_middle(gun),
                "gun_firing": trim_around_middle(gun_firing),
                "base_offset": 0,               # base is drawn centred on the tower
                "pivot_offset": -2,             # the gun turns just above the middle of the base
                "barrel_length": barrel_length,
            }
        # Sniper: the watchtower and the rifle are separate pictures, so only the rifle turns
        rifle = load_image(os.path.join(PARTS_DIR, "sniper_rifle.png"))
        shadow = pygame.Surface((70, 22), pygame.SRCALPHA)
        draw_ellipse(shadow, (0, 0, 0, 90), (0, 0, 70, 22))
        self.tower_pictures["Sniper"] = {
            "tower": load_image(os.path.join(PARTS_DIR, "sniper_tower.png")),
            "rifle_right": rifle,                                   # pointing right
            "rifle_left": flip_picture(rifle),                      # mirrored, pointing left
            "shadow": shadow,
            "pivot_offset": -SNIPER_RIFLE_HEIGHT,                   # the rifle turns high up on the tower
            "barrel_length": SNIPER_BARREL_LENGTH,
        }
        strip = pixelate(load_image(os.path.join(PARTS_DIR, "support_frames.png")))
        frame_width = strip.get_width() // 4
        frames = []
        for i in range(4):
            frames.append(strip.subsurface(pygame.Rect(i * frame_width, 0, frame_width, strip.get_height())))
        self.tower_pictures["Support"] = {"frames": frames}
        self.tower_pictures["Spikes"] = {"picture": pixelate(load_image(os.path.join(PARTS_DIR, "spikes.png")))}
        barrier_pictures = []
        for i in range(4):
            picture = pixelate(load_image(os.path.join(PARTS_DIR, "barrier_" + str(i) + ".png")))
            if i == 0:
                # Change 183: the flat barrier (used on up/down paths) is wider, so its poles stand on the grass at
                # both sides of the path (like the upright one does on sideways paths) instead of inside the path
                picture = resize_picture(picture, (round(picture.get_width() * BARRIER_FLAT_SCALE),
                                                   round(picture.get_height() * BARRIER_FLAT_SCALE)))
            barrier_pictures.append(picture)
        self.tower_pictures["Barrier"] = {"pictures": barrier_pictures}
        # The Crystal Mine is pixel art made from letters in settings.py (change 150) - no picture file needed
        self.tower_pictures["Mine"] = {"picture": get_art("crystal_mine", MINE_ART, 4)}

    def make_icons(self):
        """Small pictures for the menu and for dragging (guns pointing up)."""
        for name in ["Standard", "Splash", "Slowing", "Poison"]:
            pictures = self.tower_pictures[name]
            icon = pygame.Surface((100, 110), pygame.SRCALPHA)
            base = pictures["base"]
            icon.blit(base, base.get_rect(center=(50, 75 + pictures["base_offset"])))
            gun = pictures["gun"]
            icon.blit(gun, gun.get_rect(center=(50, 75 + pictures["pivot_offset"])))
            self.icons[name] = icon.subsurface(icon.get_bounding_rect()).copy()
        # Sniper icon: the watchtower with its rifle pointing right
        sniper = self.tower_pictures["Sniper"]
        icon = pygame.Surface((140, 160), pygame.SRCALPHA)
        icon.blit(sniper["tower"], (70 - SNIPER_GROUND_X, 140 - SNIPER_GROUND_Y))
        rifle = sniper["rifle_right"]
        icon.blit(rifle, rifle.get_rect(center=(70, 140 - SNIPER_RIFLE_HEIGHT)))
        self.icons["Sniper"] = icon.subsurface(icon.get_bounding_rect()).copy()
        self.icons["Support"] = self.tower_pictures["Support"]["frames"][0]
        self.icons["Spikes"] = self.tower_pictures["Spikes"]["picture"]
        self.icons["Barrier"] = self.tower_pictures["Barrier"]["pictures"][0]
        # Smaller copies for the menu cards, made once here instead of every frame
        self.icons["Mine"] = self.tower_pictures["Mine"]["picture"]
        self.card_icons = {}
        for name in TOWER_TYPES:
            self.card_icons[name] = fit_picture(self.icons[name], 70, 78)

    def get_star_row(self, count):
        """A picture of count small stars in a row, 16 pixels apart, for under an upgraded tower. Made the first time
        it is needed and then kept (change 192: one picture is quicker to draw than one for each star)."""
        if count not in self.star_rows:
            star = self.small_star
            row = pygame.Surface((16 * (count - 1) + star.get_width(), star.get_height()), pygame.SRCALPHA)
            sharp_star = get_sharp(star)
            sharp_row = pygame.Surface(get_sharp_size(row.get_size()), pygame.SRCALPHA)
            for number in range(count):
                row.blit(star, (number * 16, 0))
                sharp_row.blit(sharp_star, scale_point((number * 16, 0)))
            self.star_rows[count] = set_sharp(row, sharp_row)
        return self.star_rows[count]

    def make_stamp(self, radius):
        stamp = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        draw_circle(stamp, WHITE, (radius, radius), radius)
        return pygame.mask.from_surface(stamp)

    def move_test_buttons(self):
        """The speed button sits in the bottom right corner like in main.py (with the wave button just left
        of it), but they move left of the side menu while it is open, so they don't cover it.
        (The spawn buttons are bottom left, so they stay put.)"""
        if self.menu_open:
            right_edge = WIDTH - MENU_WIDTH - 14
        else:
            right_edge = WIDTH - 14
        self.speed_button.rect.right = right_edge
        self.wave_button.rect.right = self.speed_button.rect.left - 14

    def make_path_mask(self, width):
        """A mask of a line 'width' pixels wide along the monsters' path."""
        drawing = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(len(self.path) - 1):
            draw_line(drawing, WHITE, self.path[i], self.path[i + 1], width)
        for point in self.path:
            draw_circle(drawing, WHITE, point, width // 2)      # rounds off the corners
        return pygame.mask.from_surface(drawing)

    def make_masks(self):
        """Masks (black-and-white maps) of where towers can go (the ground) and where
        spikes and barriers can go (the path)."""
        # The path comes from the waypoints, so it is exactly where the monsters walk
        self.path_mask = self.make_path_mask(PATH_WIDTH)

        # The ground: blur the map first, so small details like grass tufts don't count,
        # then keep every pixel close to one of this map's ground colours
        small = pygame.transform.smoothscale(self.game_map, (WIDTH // 8, HEIGHT // 8))
        blurred = pygame.transform.smoothscale(small, (WIDTH, HEIGHT))
        if self.selected_map in GROUND_COLOURS:
            self.ground_mask = pygame.mask.Mask((WIDTH, HEIGHT))
            for (colour, tolerance) in GROUND_COLOURS[self.selected_map]:
                self.ground_mask.draw(pygame.mask.from_threshold(blurred, colour, tolerance), (0, 0))
        else:
            self.ground_mask = pygame.mask.Mask((WIDTH, HEIGHT), fill=True)    # unknown map: anywhere

        # Change 242: small patches that didn't match (a tuft, a pebble, a shadow) are ground too, so a spot that
        # looks clear doesn't show up red. Only patches too small to matter are filled: the big ones (rocks, trees,
        # cliffs) stay blocked.
        not_ground = self.ground_mask.copy()
        not_ground.invert()
        for patch in not_ground.connected_components():
            if patch.count() < SMALL_PATCH:
                self.ground_mask.draw(patch, (0, 0))

        # The strip of ground right next to the path is in the path's shadow (darker), so it doesn't match the
        # ground colours - it always counts as ground, so towers can be built right up against the path
        side_ring = self.make_path_mask(PATH_WIDTH + PATH_SIDE_RING * 2)
        self.ground_mask.draw(side_ring, (0, 0))
        # Change 195: small things on the ground (bones, gravestones, little rocks - anything smaller than a Standard
        # tower) don't stop a tower being built on top of them. Their colours aren't ground colours, so each map can
        # have a picture of where they are ("Map N small.png"), and that counts as ground too. (Big things are in
        # "Map N blocked.png" below. Both pictures are made by the scripts in the tools folder.)
        small_file = os.path.join(EFFECTS_DIR, "Map " + str(self.selected_map + 1) + " small.png")
        if os.path.exists(small_file):
            small_things = load_image(small_file, (WIDTH, HEIGHT), make_sharp=False)
            self.ground_mask.draw(pygame.mask.from_surface(small_things), (0, 0))
        # Towers can't go on (or right next to) the path...
        self.ground_mask.erase(self.make_path_mask(PATH_WIDTH + PATH_CLEARANCE * 2), (0, 0))
        # ...in the water (uses the same water shapes as the flowing water in main.py). The shape is
        # rubbed out a few times, moved slightly each time, so towers also keep back from the water's edge...
        for water in self.flowing_water:
            water_mask = pygame.mask.from_surface(water.mask)
            for dx in [-WATER_CLEARANCE, 0, WATER_CLEARANCE]:
                for dy in [-WATER_CLEARANCE, 0, WATER_CLEARANCE]:
                    self.ground_mask.erase(water_mask, (water.area.x + dx, water.area.y + dy))
        # Change 248: flat stones in the water that look like good spots are ground again (the path stays clear)
        if self.selected_map in STONE_SPOTS:
            for stone in STONE_SPOTS[self.selected_map]:
                stone_picture = pygame.Surface((STONE_SPOT_RADIUS * 2, STONE_SPOT_RADIUS * 2), pygame.SRCALPHA)
                pygame.draw.circle(stone_picture, (255, 255, 255, 255), (STONE_SPOT_RADIUS, STONE_SPOT_RADIUS),
                                   STONE_SPOT_RADIUS)
                stone_mask = pygame.mask.from_surface(stone_picture)
                self.ground_mask.draw(stone_mask, (stone[0] - STONE_SPOT_RADIUS, stone[1] - STONE_SPOT_RADIUS))
            self.ground_mask.erase(self.make_path_mask(PATH_WIDTH + PATH_CLEARANCE * 2), (0, 0))
        # ...or on the things that stand up on the map, like trees and gravestones (change 188: the tutorial map has a
        # picture of where they are - its dead trees are too thin to change the ground's colour, so GROUND_COLOURS
        # alone would let towers be built on them)...
        blocked_file = os.path.join(EFFECTS_DIR, "Map " + str(self.selected_map + 1) + " blocked.png")
        if os.path.exists(blocked_file):
            blocked = load_image(blocked_file, (WIDTH, HEIGHT), make_sharp=False)
            self.ground_mask.erase(pygame.mask.from_surface(blocked), (0, 0))
        # ...or in a portal
        if self.selected_map in PORTALS:
            for (centre_x, centre_y, width, height, kind) in PORTALS[self.selected_map]:
                area = pygame.Rect(0, 0, width + PORTAL_CLEARANCE * 2, height + PORTAL_CLEARANCE * 2)
                area.center = (centre_x, centre_y)
                self.ground_mask.erase(pygame.mask.Mask(area.size, fill=True), area.topleft)

    def get_tower_limit(self):
        """Change 238: the most towers one side may have on the map (depends on the difficulty)."""
        return DIFFICULTIES[self.selected_difficulty]["tower_limit"]

    def is_tower_limit_reached(self, name, board):
        """True if the defence is a tower and that side already has as many towers as it is allowed.
        Spikes and barriers go on the path, so they don't count."""
        if TOWER_TYPES[name]["placed_on"] == "path":
            return False
        return len(board.towers) >= self.get_tower_limit()

    def show_tower_limit_message(self):
        """Tells the player why a tower can't be built."""
        mouse = get_mouse_position()
        words = "Tower limit reached! (" + str(self.get_tower_limit()) + ")"
        self.messages.append(FloatingText(mouse[0], mouse[1] - 20, words, HEALTH_RED, 22, 60))

    def get_menu_rect(self):
        return pygame.Rect(WIDTH - MENU_WIDTH, HUD_HEIGHT, MENU_WIDTH, HEIGHT - HUD_HEIGHT)

    def get_tab_rect(self):
        """Change 166: the menu can't be hidden any more, so there is no tab. This is an empty rectangle off the
        screen (so the code that checks "is the mouse on the tab?" still works and always says no)."""
        return pygame.Rect(-100, -100, 0, 0)

    def get_card_rect(self, number):
        """The box for defence number 0-7 in the menu (2 columns, 4 rows)."""
        column = number % 2
        row = number // 2
        x = WIDTH - MENU_WIDTH + 8 + column * 86
        y = HUD_HEIGHT + 45 + row * 152
        return pygame.Rect(x, y, 80, 144)

    def can_place(self, name, x, y, board=None):
        """Checks if a defence is allowed with its middle at (x, y).
        board: whose side it's for - None means the player's (then the menu and buttons on the screen are in
        the way too). The AI rival passes its own Board: only the map and its own defences matter for it."""
        for_player = board is None
        if for_player and self.tutorial is not None and not self.tutorial.allows_place(self, name, x, y):
            return False                    # the tutorial only lets you build where it points (change 178)
        if for_player:
            board = self.player
        if self.is_tower_limit_reached(name, board):
            return False                    # change 238
        if TOWER_TYPES[name]["placed_on"] == "path":
            radius = PATH_RADIUS
        else:
            radius = BASE_RADIUS

        # Not on the top bar, not off the screen, not on the menu or its tab
        if y - 50 < HUD_HEIGHT:
            return False
        if name == "Sniper" and y - SNIPER_GROUND_Y < HUD_HEIGHT:
            return False                # the Sniper's watchtower is tall, keep it below the top bar
        if x - radius < 0 or x + radius > WIDTH or y + radius > HEIGHT:
            return False
        area = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
        if for_player and self.is_under_buttons(area):
            return False

        # Not touching anything already placed (on this side) - except that spikes can go on top of spikes
        # anywhere (change 156), and every spike a monster walks over hurts it
        for tower in board.towers:
            if distance_between(x, y, tower.x, tower.y) < BASE_RADIUS + radius:
                return False
        for thing in board.spikes + board.barriers:
            if name == "Spikes" and thing in board.spikes:
                continue
            if distance_between(x, y, thing.x, thing.y) < PATH_RADIUS + radius:
                return False

        # Towers go on the ground (not path, trees, water, rocks); spikes and barriers go ON the path
        if TOWER_TYPES[name]["placed_on"] == "path":
            on_path = self.path_mask.overlap_area(self.path_stamp, (x - radius, y - radius))
            return on_path >= self.path_stamp.count() * 0.85
        else:
            on_ground = self.ground_mask.overlap_area(self.base_mask, (x - radius, y - radius))
            return on_ground >= self.base_mask.count() * GROUND_NEEDED

    def is_under_buttons(self, area):
        """True if the area is under the side menu, its tab, a button or the view of the AI's side
        (the player can't build there)."""
        if self.rival is not None and area.colliderect(pygame.Rect(RIVAL_VIEW)):
            return True                 # not under the view of the AI's side
        if self.menu_open and area.colliderect(self.get_menu_rect()):
            return True
        if area.colliderect(self.get_tab_rect()):
            return True
        if area.colliderect(self.wave_button.rect):
            return True                 # not under the "Start Wave" button
        if area.colliderect(self.speed_button.rect):
            return True                 # or the fast forward button
        if TEST_BUTTONS:
            # Not under any of the testing buttons (dev_mode.py only)
            for monster_name in self.spawn_buttons:
                if area.colliderect(self.spawn_buttons[monster_name].rect):
                    return True
        # (Change 239: towers CAN be built where the hero power buttons are - the buttons hide while a defence
        # is being held, so the player can see the ground and click on it)
        # (Change 145: towers CAN go under the next-wave panel now - it fades away when you need to see them)
        return False

    def get_barrier_direction(self, x, y):
        """Which of the 4 barrier pictures fits across the path at (x, y) (change 157 - it used to be turned by
        hand with R). The barrier goes at right angles to the way the path goes there: a path going up and down
        gets a flat (horizontal) barrier, a path going left and right gets an upright (vertical) one, and on the
        bends a diagonal one.
        Pictures: 0 = horizontal, 1 = diagonal "/", 2 = vertical, 3 = diagonal "\"."""
        # 1. The point on the path nearest to (x, y) (a linear search through the path's points)
        nearest = 0
        nearest_distance = -1
        for i in range(len(self.path)):
            distance = distance_between(x, y, self.path[i][0], self.path[i][1])
            if nearest_distance < 0 or distance < nearest_distance:
                nearest = i
                nearest_distance = distance
        # 2. Which way the path goes there: from the point before it to the point after it
        before = self.path[max(nearest - 1, 0)]
        after = self.path[min(nearest + 1, len(self.path) - 1)]
        path_x = after[0] - before[0]
        path_y = after[1] - before[1]
        # 3. The barrier's angle is at right angles to that (0-180 degrees, 0 = flat, 90 = upright)
        angle = math.degrees(math.atan2(path_x, -path_y)) % 180
        # 4. The picture with the closest angle: 0 -> 0 degrees, 3 -> 45, 2 -> 90, 1 -> 135
        picture_angles = [(0, 0), (3, 45), (2, 90), (1, 135), (0, 180)]
        best = 0
        best_difference = 999
        for picture, picture_angle in picture_angles:
            if abs(angle - picture_angle) < best_difference:
                best = picture
                best_difference = abs(angle - picture_angle)
        return best

    def handle_build_click(self, pos):
        # 2. Pick up a defence from the menu (only if you can afford it)
        if self.menu_open:
            for number in range(len(self.get_menu_order())):
                name = self.get_menu_order()[number]
                if self.get_card_rect(number).collidepoint(pos):
                    if self.crystals >= TOWER_TYPES[name]["cost"]:
                        self.dragging = name
                        self.picked_with_mouse = True
                        self.selected = None
                    return
            if self.get_menu_rect().collidepoint(pos):
                return

        # Holding a defence (change 205: click a card, then click the map - no need to hold the button down)
        if self.dragging is not None:
            self.drop(pos)
            return

        # 3. Click something placed to show its range / info, click anywhere else to hide it
        self.selected = self.get_next_tower_at(pos)
        for thing in self.spikes + self.barriers:
            if distance_between(pos[0], pos[1], thing.x, thing.y) <= PATH_RADIUS + 10:
                self.selected = thing

    def get_towers_at(self, pos):
        """Every tower the mouse is on, nearest to the mouse first (change 169). A simple insertion sort."""
        found = []                      # (distance, tower) pairs
        for tower in self.towers:
            if tower.is_clicked(pos):
                middle = tower.get_click_middle()
                distance = distance_between(pos[0], pos[1], middle[0], middle[1])
                place = len(found)
                while place > 0 and found[place - 1][0] > distance:
                    place = place - 1
                found.insert(place, (distance, tower))
        towers = []
        for pair in found:
            towers.append(pair[1])
        return towers

    def get_next_tower_at(self, pos):
        """Change 169: clicking where towers overlap. The nearest tower is chosen first; clicking the same spot
        again chooses the next one under it, and so on round the list, so a tower hidden behind another can
        always be reached. None if the mouse isn't on a tower."""
        towers = self.get_towers_at(pos)
        if len(towers) == 0:
            return None
        if self.selected in towers:
            number = towers.index(self.selected)
            return towers[(number + 1) % len(towers)]
        return towers[0]

    def get_tower_at(self, pos):
        """The player's tower the mouse is on, or None. If it is on more than one (towers built very close
        together), the one whose middle is closest to the mouse is picked (change 149) - a linear search."""
        best = None
        best_distance = 0
        for tower in self.towers:
            if tower.is_clicked(pos):
                middle = tower.get_click_middle()
                distance = distance_between(pos[0], pos[1], middle[0], middle[1])
                if best is None or distance < best_distance:
                    best = tower
                    best_distance = distance
        return best

    def drop(self, pos):
        """Builds the defence being held at pos. If it can't go there it stays in the player's hand, so they can
        click somewhere else (or right click to put it away)."""
        name = self.dragging
        x = pos[0]
        y = pos[1]
        if not self.can_place(name, x, y):
            if self.is_tower_limit_reached(name, self.player):
                self.show_tower_limit_message()
            self.play_sound("nope")
            return
        self.dragging = None
        direction = 0
        if name == "Barrier":
            direction = self.get_barrier_direction(x, y)        # across the path (change 157)
        new_thing = self.player.place(name, x, y, direction)     # build it on the player's side
        x = new_thing.x
        y = new_thing.y
        # A thump, a puff of dust and a ring
        self.player.burst(x, y + 10, [(170, 150, 120), (120, 105, 85), (210, 200, 180)], 18, 4, 5, 25, 0.15)
        self.player.rings.append(Ring(x, y, 46, WHITE, 18))
        self.play_sound("place")

    def click_spawn_buttons(self, event):
        """Testing only: same as main.py, but in "vs AI" the monster is added to the AI's side as well."""
        for name in self.spawn_buttons:
            if self.spawn_buttons[name].is_clicked(event):
                self.player.monsters.append(self.make_monster(name))
                if self.rival is not None:
                    self.rival.monsters.append(self.make_monster(name))
                return True
        return False

    def change_screen(self, new_state):
        """Moves to another screen (e.g. "map_select") with a smooth fade instead of a sudden jump.
        It keeps a picture of the screen as it looks now, and draw() fades that picture out over the new screen."""
        self.old_screen = self.canvas.copy()
        self.state = new_state
        # Change 188: after the tutorial the tutorial map is still chosen, but it has no card on the map select
        # screen - so go back to the first map (otherwise START would start a normal game on the tutorial map)
        if new_state == "map_select" and self.selected_map >= CHOOSABLE_MAPS:
            self.selected_map = 0
        self.screen_fade_left = SCREEN_FADE_FRAMES

    def draw_screen_fade(self):
        """Draws the old screen on top of the new one, getting more see-through each frame.
        It starts and ends slowly, so the change feels smooth."""
        amount = self.screen_fade_left / SCREEN_FADE_FRAMES     # 1 = all old screen, 0 = all new screen
        amount = amount * amount * (3 - 2 * amount)              # starts slowly and ends slowly
        self.old_screen.set_alpha(int(255 * amount))
        self.canvas.blit(self.old_screen, (0, 0))

    def update(self):
        # Change 243: the intro is offered once, when the title screen first appears
        if not self.intro.done and not self.intro.showing and self.state == "menu":
            self.intro.start()
        if self.intro.showing:
            self.intro.update()
        if self.intro.has_just_finished():
            # (ended or skipped) its last picture fades out over the title screen
            self.old_screen = self.canvas.copy()
            self.screen_fade_left = SCREEN_FADE_FRAMES
        if (not self.announced and self.state == "menu"     # the loading screen has just finished,
                and self.intro.done and self.screen_fade_left == 0):     # (change 243: and the intro too)
            self.announced = True
            self.announcement.showing = True
        if self.announcement.showing:
            self.announcement.frames = self.announcement.frames + 1
        if self.screen_fade_left > 0:
            self.screen_fade_left = self.screen_fade_left - 1
        if self.state == "loading":
            # The bar fills based on how many frames have passed, so it matches the logo's timing
            self.loading_frame = self.loading_frame + 1
            self.loading_progress = int(self.loading_frame * 100 / LOADING_FRAMES)
            if self.loading_frame >= LOADING_FRAMES:
                self.loading_progress = 100
                self.state = "fading"
        elif self.state == "fading":
            self.fade_frame = self.fade_frame + 1
            if self.fade_frame >= FADE_FRAMES:
                self.state = "menu"
        elif self.state == "night_falling":
            self.transition_frame = self.transition_frame + 1
            if self.transition_frame >= NIGHT_FRAMES + MENU_APPEAR_FRAMES:
                self.state = "main_menu"
        elif self.state == "playing":
            # The game is paused while the settings panel or the "are you sure" pop-up is open (or P was
            # pressed), and stops when it is game over
            if self.paused and not self.is_finished():
                self.update_music()
                return
            frozen = self.tutorial is not None and self.tutorial.alert      # (change 196: explaining the health)
            if (not self.show_settings and not self.show_help and not self.show_quit_popup and self.slot_popup is None
                    and not frozen
                    and not self.is_finished()):
                # At 2x speed everything is updated twice each frame, at 4x four times, and so on
                # (so the game runs faster but everything still moves exactly the same way)
                for step in range(GAME_SPEEDS[self.speed_number]):
                    self.update_one_step()
                    self.check_wave_over()
            if self.income_message_timer > 0:
                self.income_message_timer = self.income_message_timer - 1
            self.update_extras()
        elif self.state == "towers_info":
            self.almanac_timer = self.almanac_timer + 1          # (the Almanac's monsters walk on the spot)
        self.update_music()

    def check_wave_over(self):
        """Pays the wave income at the moment a wave ends (it was running last frame and isn't now).
        It is checked after everything has moved, so in "vs AI" both sides have finished the wave."""
        running = self.wave_is_running()
        if self.wave_was_running and not running and not self.is_finished():
            # Only once for each real wave (not again if, say, sent monsters are cleared between waves)
            if self.waves.wave_number > self.last_paid_wave:
                self.last_paid_wave = self.waves.wave_number
                self.pay_wave_income()
        self.wave_was_running = running

    def get_wave_income(self, wave=None):
        """Crystals paid at the end of a wave (the current one if no wave is given): the difficulty's
        "income_base" + its "income_growth" x the wave number (change 143: different for each difficulty)."""
        if wave is None:
            wave = self.waves.wave_number
        difficulty = self.selected_difficulty
        if difficulty not in DIFFICULTIES:
            difficulty = "Easy"
        settings = DIFFICULTIES[difficulty]
        return settings["income_base"] + settings["income_growth"] * wave

    def get_boards(self):
        """Both sides in "vs AI" (so both get the wave income), just the player's in Solo."""
        if self.rival is not None:
            return [self.player, self.rival]
        return [self.player]

    def pay_wave_income(self):
        """Every side gets the wave income (plus any extra income it has earned - see Board.income - and what
        its Crystal Mines dig up, change 150, shown as "+40" over each mine)."""
        amount = self.get_wave_income()
        for board in self.get_boards():
            board.crystals = board.crystals + amount + board.income + board.get_mine_income()
            for mine in board.get_mines():
                mine.dug_up = mine.dug_up + mine.get_income()
                board.texts.append(FloatingText(mine.x, mine.y - 50, "+" + str(mine.get_income()),
                                                (150, 220, 255), 28, 70))
        self.income_message = ("Wave " + str(self.waves.wave_number) + " complete! +" +
                               str(amount + self.player.income + self.player.get_mine_income()) + " crystals")
        self.income_message_timer = INCOME_MESSAGE_FRAMES

    def update_one_step(self):
        """Moves the whole game on by one frame: map effects, waves, and the player's side
        (monsters, towers, spikes and barriers - see Board.update_one_step)."""
        self.update_map_effects()               # water, portals and bubbles
        self.update_waves()                     # the next monster of the wave comes out (on both sides)
        self.player.update_one_step()
        if self.rival is not None:
            self.rival.update_one_step()        # "vs AI": the AI's side plays out exactly the same way,
            self.ai.update()                    # the AI decides whether to build or send something,
            self.check_winner()                 # and the game checks if someone has won

    def choose_target(self, tower):
        """Which monster one of the player's towers should shoot (see Board.choose_target)."""
        return self.player.choose_target(tower)

    def update_waves(self):
        """The next monster of the wave comes out - on the player's side, and (in "vs AI") the same monster on
        the AI's side too, so both face exactly the same waves. """
        name = self.waves.update()
        if name is not None:
            self.player.monsters.append(self.make_monster(name))
            if self.rival is not None:
                self.rival.monsters.append(self.make_monster(name))

    def wave_is_running(self):
        """True while monsters of the current wave are still coming out, or still on the map.
        In "vs AI" a wave is only over when it has finished on BOTH sides (so the next one starts for both)."""
        if self.waves.is_spawning() or len(self.monsters) > 0:
            return True
        return self.rival is not None and len(self.rival.monsters) > 0

    def can_start_wave(self):
        """The next wave can only be started when the last one is over, there are waves left
        and the game isn't over."""
        return not self.wave_is_running() and self.waves.has_more_waves() and not self.game_over

    def start_wave(self):
        """Starts the next wave in WAVES (the Start Wave / Next Wave button, or Space). If the countdown was
        running, the player gets bonus crystals for every second that was left (calling the wave early)."""
        if self.next_wave_timer is not None and self.next_wave_timer > 0:
            seconds_left = math.ceil(self.next_wave_timer / FPS)
            bonus = seconds_left * EARLY_BONUS_PER_SECOND
            self.player.crystals = self.player.crystals + bonus
            self.stats["crystals_earned"] = self.stats["crystals_earned"] + bonus
            self.messages.append(FloatingText(self.wave_button.rect.centerx, self.wave_button.rect.y - 60,
                                              "Early bonus +" + str(bonus), YELLOW, 28, 80))
            self.unlock("early_bird")
        self.next_wave_timer = None
        self.waves.start_next_wave()
        self.wave_start_health = self.player.health
        self.banner_frame = 0
        self.play_sound("wave")

    def skip_to_next_wave(self):
        """Testing only (N key): clears the map and starts the next wave straight away.
        Validation: does nothing after the last wave."""
        if not self.waves.has_more_waves():
            return
        if self.rival is not None:
            self.rival.monsters = []
        self.monsters = []
        self.waves.queue = []
        self.start_wave()

    def remove_finished_monsters(self):
        """Monsters that walked into the exit portal are removed and hurt the player (see Board).
        Returns the list of monsters that got through."""
        return self.player.remove_finished_monsters()

    def update_map_effects(self):
        """Moves the flowing water, the portal sparks and the pond bubbles on by one frame.
        (Kept in its own method so it can be used on its own.)"""
        for water in self.flowing_water:
            water.update()
        for portal in self.portals:
            portal.update()
        for bubble in self.bubbles:
            bubble.update(self.bubbles)

    # ----- Drawing each screen -----
    def draw(self):
        global mouse_hidden, mouse_blocker
        mouse_hidden = self.announcement.showing or self.feedback.showing or self.intro.showing
        mouse_blocker = self.is_mouse_blocked
        if self.state == "loading":
            self.draw_loading()
        elif self.state == "fading":
            self.draw_fade()
        elif self.state == "menu":
            if not self.intro.covers_screen():        # (change 243: the intro's cutscene covers it)
                self.draw_menu()
        elif self.state == "night_falling":
            self.draw_night_falling()
        elif self.state == "main_menu":
            self.draw_main_menu()
        elif self.state == "towers_info":
            self.draw_coming_soon("Towers & Monsters")
        elif self.state == "store":
            self.draw_store()
        elif self.state == "history":
            self.draw_history()
        elif self.state == "map_select":
            self.draw_map_select()
        elif self.state == "playing":
            self.draw_game()

        # Just after changing screen, the old screen fades out over the new one
        if self.screen_fade_left > 0:
            self.draw_screen_fade()

        if self.show_settings:
            self.draw_settings()
        if self.show_help:
            self.draw_help()

        if self.slot_popup is not None:
            self.draw_slot_popup()
        if self.show_tutorial_popup:
            self.draw_tutorial_popup()

        # The pop-up is drawn last so it appears on top of everything
        if self.show_quit_popup:
            self.draw_quit_popup()

        # Change 207: the feedback box and the announcement go on top of everything else
        if self.feedback.showing:
            self.feedback.draw(self.canvas)
        if self.announcement.showing:
            self.announcement.draw(self.canvas)
        if self.intro.showing:
            self.intro.draw(self.canvas)      # change 243: on top of everything

    def get_title_x(self):
        """Works out where the logo is: slides in from the left, waits in the middle,
        then slides out to the right, finishing exactly when the bar reaches 100%."""
        off_left = 0 - self.title_img.get_width() // 2         # just off the left edge
        middle = WIDTH // 2
        off_right = WIDTH + self.title_img.get_width() // 2    # just off the right edge
        slide_out_start = LOADING_FRAMES - SLIDE_FRAMES

        if self.loading_frame < SLIDE_FRAMES:
            # Sliding in: t goes from 0 to 1
            t = self.loading_frame / SLIDE_FRAMES
            t = 1 - (1 - t) * (1 - t)         # slows down as it reaches the middle
            return off_left + (middle - off_left) * t
        elif self.loading_frame < slide_out_start:
            # Waiting in the middle
            return middle
        else:
            # Sliding out: t goes from 0 to 1
            t = (self.loading_frame - slide_out_start) / SLIDE_FRAMES
            t = t * t                         # speeds up as it leaves
            return middle + (off_right - middle) * t

    def draw_loading(self):
        """Black background with twinkling pixel stars, the sliding Monster Mayhem logo, pixel writing and a
        chunky pixel loading bar that fills up one block at a time (change 144: it used to be smooth writing
        and a plain white bar, which didn't match the pixel-art look of the rest of the game)."""
        self.canvas.fill(BLACK)
        self.draw_loading_stars()
        logo_x = self.get_title_x()
        self.canvas.blit(self.title_img, self.title_img.get_rect(center=(logo_x, 250)))
        # "LOADING" with 0 to 3 dots, adding one every quarter of a second
        dots = (self.loading_frame // 15) % 4
        draw_pixel_text(self.canvas, "LOADING" + "." * dots, 60, WHITE, (WIDTH // 2, 452))
        # The bar: a pixel panel with LOADING_BLOCKS blocks inside, lit up as the loading goes on
        frame = pygame.Rect(340, 496, 600, 48)
        draw_pixel_panel(self.canvas, frame, (30, 30, 45, 255))
        block_gap = 4
        block_width = (frame.width - 16 - block_gap * (LOADING_BLOCKS - 1)) // LOADING_BLOCKS
        lit = self.loading_progress * LOADING_BLOCKS // 100
        for number in range(LOADING_BLOCKS):
            block = pygame.Rect(frame.x + 8 + number * (block_width + block_gap), frame.y + 9, block_width, 30)
            if number < lit:
                draw_rect(self.canvas, LOADING_BLUE, block)
                # a lighter strip along the top of each block, so it looks shiny
                draw_rect(self.canvas, (170, 235, 255), (block.x, block.y, block.width, 6))
            else:
                draw_rect(self.canvas, (55, 55, 75), block)
        draw_pixel_text(self.canvas, str(self.loading_progress) + "%", 40, LOADING_BLUE, (WIDTH // 2, 585))

    def draw_loading_stars(self):
        """Small square stars on the loading screen. Their places are worked out from their number (not
        random), so they stay in the same places every frame, and each one twinkles on and off."""
        for number in range(LOADING_STARS):
            x = (number * 389 + 61) % WIDTH
            y = (number * number * 37 + number * 11 + 29) % HEIGHT     # (squared, so they don't line up)
            size = 2 + number % 3 * 2                   # 2, 4 or 6 pixels
            if (self.loading_frame // 20 + number) % 5 != 0:      # each star is off 1 time in 5
                draw_rect(self.canvas, (90, 90, 130), (x, y, size, size))

    def draw_fade(self):
        """Fades in two steps, using a black sheet over the screen (255 = solid black, 0 = invisible)."""
        if self.fade_frame < TEXT_FADE_FRAMES:
            # Step 1: the loading text and bar fade out, leaving just black
            self.draw_loading()
            darkness = int(255 * self.fade_frame / TEXT_FADE_FRAMES)
        else:
            # Step 2: the black fades away to show the title screen
            self.draw_menu()
            frames_into_step = self.fade_frame - TEXT_FADE_FRAMES
            darkness = 255 - int(255 * frames_into_step / (FADE_FRAMES - TEXT_FADE_FRAMES))

        fill_see_through(self.canvas, (0, 0, 0, darkness))       # a black sheet over the screen

    def draw_menu(self):
        """Title screen: Welcome to... / title / PLAY."""
        self.canvas.blit(self.background, (0, 0))
        # Welcome and title are close together so they read as one heading
        self.canvas.blit(self.welcome_img, self.welcome_img.get_rect(center=(WIDTH // 2, 159)))
        self.canvas.blit(self.title_img, self.title_img.get_rect(center=(WIDTH // 2, 294)))
        # PLAY only grows when the mouse is on it AND the quit pop-up isn't covering it
        self.play_button.draw(self.canvas, can_hover=not self.show_quit_popup)

    def draw_night_falling(self):
        """Transition after clicking PLAY. Both backgrounds are the same scene, so fading from one
        to the other looks like night falling over it: the sky darkens, the blood moon glows in,
        and the graves and fog appear. Then the main menu appears out of the dark."""
        if self.transition_frame < NIGHT_FRAMES:
            # Step 1: like a real sunset - first the day gets darker, then the moon and graves come out
            amount = self.transition_frame / NIGHT_FRAMES          # goes from 0 to 1
            amount = amount * amount * (3 - 2 * amount)             # starts slowly and ends slowly
            self.draw_menu()

            # The day scene gets darker (a black sheet that gets less see-through)
            fill_see_through(self.canvas, (0, 0, 0, int(170 * amount)))

            # The night scene appears over it - "amount * amount" makes it come in later than the darkness
            self.menu_background.set_alpha(int(255 * amount * amount))
            self.canvas.blit(self.menu_background, (0, 0))
            self.menu_background.set_alpha(255)                    # put it back to solid
        else:
            # Step 2: the main menu, with the night scene on top getting more see-through,
            # so the title and buttons appear out of the dark
            frames_into_step = self.transition_frame - NIGHT_FRAMES
            amount = frames_into_step / MENU_APPEAR_FRAMES         # goes from 0 to 1
            self.draw_main_menu()
            self.menu_background.set_alpha(255 - int(255 * amount))
            self.canvas.blit(self.menu_background, (0, 0))
            self.menu_background.set_alpha(255)

    def draw_main_menu(self):
        """Main menu: small title + 4 staggered buttons, on the blood moon background."""
        self.canvas.blit(self.menu_background, (0, 0))
        self.canvas.blit(self.small_title_img, self.small_title_img.get_rect(center=(WIDTH // 2, 160)))
        # Buttons only react to the mouse when a pop-up or the settings aren't covering them
        # (change 193: the tutorial question counts too)
        can_hover = (not self.show_quit_popup and not self.show_settings and self.slot_popup is None
                     and not self.show_tutorial_popup)
        self.battle_button.draw(self.canvas, can_hover=can_hover)
        self.towers_button.draw(self.canvas, can_hover=can_hover)
        self.store_button.draw(self.canvas, can_hover=can_hover)
        self.quit_button.draw(self.canvas, can_hover=can_hover)
        self.settings_button.draw(self.canvas, can_hover=can_hover)
        # How many achievements have been unlocked (saved between games)
        trophy = resize_picture(self.trophy_icon, (28, 28))
        self.canvas.blit(trophy, trophy.get_rect(center=(WIDTH - 200, HEIGHT - 30)))
        count = str(len(self.save_data["achievements"])) + "/" + str(len(ACHIEVEMENTS)) + " achievements"
        draw_pixel_text(self.canvas, count, 22, YELLOW, (WIDTH - 100, HEIGHT - 30))

    def draw_coming_soon(self, title):
        """Towers & Monsters opens the Almanac. The Store is still a "coming soon" screen."""
        if title == "Towers & Monsters":
            self.draw_almanac()
            return
        self.canvas.blit(self.menu_background, (0, 0))
        draw_text(self.canvas, title, 80, WHITE, (WIDTH // 2, 250))
        draw_text(self.canvas, "Coming soon", 50, YELLOW, (WIDTH // 2, 340))
        can_hover = not self.show_quit_popup
        self.back_button.draw(self.canvas, can_hover=can_hover)

    # ----- The Store and the loadout (change 150) -----
    def get_shop_card_rect(self):
        return pygame.Rect(70, 140, 330, 430)

    def get_buy_button_rect(self):
        card = self.get_shop_card_rect()
        return pygame.Rect(card.x + 35, card.bottom - 66, card.width - 70, 48)

    def get_loadout_slot_rect(self, number):
        """Slot 0-7 of the loadout: TOWER_SLOTS towers, then Spikes and the Barrier."""
        return pygame.Rect(450 + number * 95, 190, 85, 115)

    def get_owned_card_rect(self, number):
        """One of the towers in "Your towers" (every tower you can put in the loadout)."""
        return pygame.Rect(450 + number * 95, 420, 85, 115)

    def show_store_message(self, text):
        self.store_message = text
        self.store_message_timer = STORE_MESSAGE_FRAMES

    def handle_store_click(self, pos):
        """A click in the Store: Buy, pick one of "Your towers", or put the picked tower in a loadout slot."""
        if self.get_buy_button_rect().collidepoint(pos):
            self.buy_item("Mine")
            return
        owned = self.get_owned_towers()
        for number in range(len(owned)):
            if self.get_owned_card_rect(number).collidepoint(pos):
                if self.store_picked == owned[number]:
                    self.store_picked = None            # clicked again: put it down
                else:
                    self.store_picked = owned[number]
                    self.show_store_message("Now click a loadout slot to put the " + owned[number] + " there")
                self.play_sound("pick")
                return
        menu_order = self.get_menu_order()
        for number in range(len(menu_order)):
            if self.get_loadout_slot_rect(number).collidepoint(pos):
                if number >= TOWER_SLOTS:
                    self.show_store_message("Spikes and the Barrier are always in your loadout")
                    self.play_sound("nope")
                elif self.store_picked is None:
                    self.show_store_message("First click one of Your towers, then a slot")
                    self.play_sound("nope")
                else:
                    self.swap_into_loadout(self.store_picked, number)
                return

    def buy_item(self, name):
        """Buys something from the Store with coins. Validation: it must be a Store item, not already
        bought, and the player must have enough coins."""
        if name not in SHOP_ITEMS:
            return False
        item = SHOP_ITEMS[name]
        if name in self.save_data["owned"]:
            self.show_store_message("You already have the " + item["title"])
            self.play_sound("nope")
            return False
        if self.save_data["coins"] < item["price"]:
            self.show_store_message("Not enough coins - play more games to earn them!")
            self.play_sound("nope")
            return False
        self.save_data["coins"] = self.save_data["coins"] - item["price"]
        self.save_data["owned"].append(name)
        self.save()
        self.store_picked = name
        self.show_store_message(item["title"] + " bought! Click a loadout slot to put it in")
        self.play_sound("bounty")
        return True

    def swap_into_loadout(self, name, slot):
        """Puts a tower into loadout slot 0 to TOWER_SLOTS - 1. If it was already in the loadout, the two
        towers swap places (so the same tower is never in it twice). Validation: the slot must be a tower slot
        and the tower one the player has; the new loadout is checked before it is saved."""
        if slot < 0 or slot >= TOWER_SLOTS or name not in self.get_owned_towers():
            return False
        loadout = list(self.save_data["loadout"])
        if name in loadout:
            old_slot = loadout.index(name)
            loadout[old_slot] = loadout[slot]
        loadout[slot] = name
        if not self.is_valid_loadout(loadout, self.save_data["owned"]):
            return False
        self.save_data["loadout"] = loadout
        self.save()
        self.store_picked = None
        self.show_store_message(name + " is now in slot " + str(slot + 1))
        self.play_sound("pick")
        return True

    def draw_store_card(self, rect, name, fill):
        """One tower card in the Store: its picture and name."""
        draw_pixel_panel(self.canvas, rect, fill)
        icon = self.card_icons[name]
        self.canvas.blit(icon, icon.get_rect(center=(rect.centerx, rect.y + 48)))
        title = name
        if name == "Mine":
            title = "Mine"
        draw_pixel_text(self.canvas, title, 21, WHITE, (rect.centerx, rect.bottom - 18))

    def draw_store(self):
        """The Store (change 150): buy the Crystal Mine with coins, and choose your loadout - the 6 towers you
        take into a game, plus Spikes and the Barrier which are always in it."""
        self.canvas.blit(self.menu_background, (0, 0))
        fill_see_through(self.canvas, (0, 0, 0, 110))
        mouse = get_mouse_position()
        draw_pixel_text(self.canvas, "STORE", 64, YELLOW, (WIDTH // 2, 62))
        # Coins, top right
        coins = make_pixel_text(str(self.save_data["coins"]) + " coins", 30, YELLOW)
        self.canvas.blit(coins, coins.get_rect(midright=(WIDTH - 40, 62)), line_up="right")
        self.canvas.blit(self.coin_icon, self.coin_icon.get_rect(midright=(WIDTH - 50 - coins.get_width(), 62)))

        # The Crystal Mine for sale
        item = SHOP_ITEMS["Mine"]
        card = self.get_shop_card_rect()
        draw_pixel_panel(self.canvas, card, (28, 40, 60, 235))
        picture = fit_picture(self.icons["Mine"], 130, 110)
        self.canvas.blit(picture, picture.get_rect(center=(card.centerx, card.y + 75)))
        draw_pixel_text(self.canvas, item["title"], 32, WHITE, (card.centerx, card.y + 155))
        y = card.y + 192
        for line in item["lines"]:
            draw_pixel_text(self.canvas, line, 23, (210, 210, 230), (card.centerx, y))
            y = y + 26
        button = self.get_buy_button_rect()
        if "Mine" in self.save_data["owned"]:
            draw_pixel_panel(self.canvas, button, (40, 120, 50, 255))
            draw_pixel_text(self.canvas, "BOUGHT", 26, WHITE, button.center)
        elif self.save_data["coins"] >= item["price"]:
            if button.collidepoint(mouse):
                draw_pixel_panel(self.canvas, button, (200, 150, 40, 255))
            else:
                draw_pixel_panel(self.canvas, button, (170, 120, 30, 255))
            draw_pixel_text(self.canvas, "BUY - " + str(item["price"]) + " coins", 24, WHITE, button.center)
        else:
            draw_pixel_panel(self.canvas, button, (70, 70, 80, 255))
            draw_pixel_text(self.canvas, str(item["price"]) + " coins needed", 22, (190, 190, 190), button.center)

        # The loadout
        draw_pixel_text(self.canvas, "YOUR LOADOUT", 30, WHITE, (830, 160))
        menu_order = self.get_menu_order()
        for number in range(len(menu_order)):
            slot = self.get_loadout_slot_rect(number)
            if number >= TOWER_SLOTS:
                self.draw_store_card(slot, menu_order[number], (45, 45, 50, 235))      # fixed: darker
                draw_pixel_text(self.canvas, "FIXED", 18, (200, 200, 200), (slot.centerx, slot.y + 12))
            else:
                fill = (40, 50, 80, 235)
                if self.store_picked is not None and slot.collidepoint(mouse):
                    fill = (70, 90, 140, 235)                                       # can drop it here
                self.draw_store_card(slot, menu_order[number], fill)
            draw_pixel_text(self.canvas, str(number + 1), 20, YELLOW, (slot.right - 10, slot.y + 12))

        # Every tower the player has
        draw_pixel_text(self.canvas, "YOUR TOWERS", 30, WHITE, (830, 390))
        owned = self.get_owned_towers()
        for number in range(len(owned)):
            card = self.get_owned_card_rect(number)
            self.draw_store_card(card, owned[number], (40, 50, 80, 235))
            if owned[number] in self.save_data["loadout"]:
                draw_pixel_text(self.canvas, "IN", 20, GREEN, (card.x + 12, card.y + 12))
            if owned[number] == self.store_picked:
                draw_rect(self.canvas, YELLOW, card.inflate(6, 6), 3)
        draw_pixel_text(self.canvas, "Click a tower, then a loadout slot to swap it in", 24, (210, 210, 230),
                        (830, 560))
        if self.store_message_timer > 0:
            self.store_message_timer = self.store_message_timer - 1
            draw_pixel_text(self.canvas, self.store_message, 24, YELLOW, (830, 600))
        self.back_button.draw(self.canvas, can_hover=not self.show_quit_popup)

    # ----- Save slots (change 174): 3 for every map -----
    def get_slots(self, map_number):
        """The 3 save slots of a map: a list of 3, each a saved game (a dictionary) or None if it is empty."""
        slots = self.save_data["slots"].get(str(map_number))
        if slots is None:
            return [None] * SAVE_SLOTS
        return slots

    def count_saved_games(self, map_number):
        count = 0
        for slot in self.get_slots(map_number):
            if slot is not None:
                count = count + 1
        return count

    def is_valid_slot(self, data):
        """Validation for one saved game read from the save file: the right kinds of values and only real
        towers, upgrades, difficulties and numbers inside the allowed ranges. A bad one is thrown away."""
        if not isinstance(data, dict):
            return False
        for key in ["difficulty", "wave", "health", "crystals", "towers", "spikes", "barriers", "abilities", "stats"]:
            if key not in data:
                return False
        if data["difficulty"] not in DIFFICULTIES:
            return False
        for key in ["wave", "health", "crystals"]:
            if not isinstance(data[key], int) or data[key] < 0:
                return False
        if data["wave"] > get_wave_total(data["difficulty"]) or data["health"] > START_HEALTH:
            return False
        if not isinstance(data["towers"], list) or not isinstance(data["spikes"], list):
            return False
        if not isinstance(data["barriers"], list) or not isinstance(data["abilities"], list):
            return False
        for tower in data["towers"]:
            if not isinstance(tower, dict) or tower.get("kind") not in TOWER_TYPES:
                return False
            if tower["kind"] in ["Spikes", "Barrier"]:
                return False
            for key in ["x", "y", "spent", "defeated"]:
                if not isinstance(tower.get(key), int):
                    return False
            if not isinstance(tower.get("upgrades"), list):
                return False
            for name in tower["upgrades"]:
                if not isinstance(name, str):
                    return False
        for thing in data["spikes"] + data["barriers"]:
            if not isinstance(thing, dict) or not isinstance(thing.get("x"), int) or not isinstance(thing.get("y"), int):
                return False
        if not isinstance(data["stats"], dict):
            return False
        return True

    def make_slot_data(self):
        """Everything needed to carry on this game later (it is only saved between waves)."""
        towers = []
        for tower in self.player.towers:
            towers.append({"kind": tower.kind, "x": tower.x, "y": tower.y, "upgrades": list(tower.upgrades),
                           "spent": int(tower.spent), "defeated": tower.defeated, "target_mode": tower.target_mode,
                           "dug_up": getattr(tower, "dug_up", 0)})
        spikes = []
        for spike in self.player.spikes:
            spikes.append({"x": spike.x, "y": spike.y, "uses_left": spike.uses_left, "spent": int(spike.spent)})
        barriers = []
        for barrier in self.player.barriers:
            barriers.append({"x": barrier.x, "y": barrier.y, "health": int(barrier.health),
                             "direction": getattr(barrier, "direction", 0), "spent": int(barrier.spent)})
        abilities = []
        for ability in self.abilities:
            abilities.append(ability.uses_left)
        stats = {}
        for key in self.stats:
            stats[key] = int(self.stats[key])
        return {"difficulty": self.selected_difficulty, "wave": self.waves.wave_number,
                "health": int(self.player.health), "crystals": int(self.player.crystals), "towers": towers,
                "spikes": spikes, "barriers": barriers, "abilities": abilities, "stats": stats}

    def can_save_here(self):
        """Change 216: only a Solo game that isn't finished or the tutorial can be saved."""
        return (self.state == "playing" and self.selected_mode == "Solo" and not self.is_finished()
                and self.tutorial is None)

    def try_to_save(self):
        """The SAVE button in the top bar: opens the save slots, or says why saving isn't possible."""
        self.dragging = None
        if self.can_save_here():
            self.open_slot_popup("save")
        elif self.state == "playing" and self.selected_mode == "vs AI":
            self.messages.append(FloatingText(WIDTH // 2, 300, "Saving isn't available against the AI", YELLOW, 36, 150))
        elif self.state == "playing" and self.tutorial is not None:
            self.messages.append(FloatingText(WIDTH // 2, 300, "The tutorial can't be saved", YELLOW, 36, 150))

    def draw_save_button(self, can_hover):
        """Change 216: the SAVE button in the top bar - the same stone button as the others (a floppy disk), with
        the word SAVE next to it. (Change 217: it uses the picture assets/Titles/save.png.)"""
        self.save_hud_button.draw(self.canvas, can_hover=can_hover)
        over = can_hover and self.save_hud_rect.collidepoint(get_mouse_position())
        colour = WHITE
        if over:
            colour = YELLOW
        label = make_pixel_text("SAVE", 26, colour)
        self.canvas.blit(label, (self.save_hud_rect.x, self.save_hud_rect.centery - label.get_height() // 2),
                         line_up="left")

    def open_slot_popup(self, kind):
        self.slot_popup = kind
        self.slot_confirm = None
        self.slot_message = ""
        self.dragging = None
        self.aiming = False

    def get_slot_rect(self, number):
        return pygame.Rect(WIDTH // 2 - 330, 215 + number * 100, 660, 88)

    def get_slot_cancel_rect(self):
        return pygame.Rect(WIDTH // 2 - 100, 540, 200, 56)

    def get_slot_new_rect(self):
        return pygame.Rect(WIDTH // 2 - 330, 515, 660, 56)

    def describe_slot(self, data):
        """e.g. "Easy - Wave 12/50 - 340 crystals - 100 health" for a saved game."""
        return (data["difficulty"] + " - Wave " + str(data["wave"]) + "/" + str(get_wave_total(data["difficulty"])) + " - " +
                str(data["crystals"]) + " crystals - " + str(data["health"]) + " health")

    def handle_slot_event(self, event):
        """A click in the save slots pop-up. Save: an empty slot saves straight away, a used one needs a second
        click to overwrite (so a game isn't lost by accident). Load: a used slot continues that game, New game
        starts a fresh one."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.slot_popup = None
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if self.get_slot_cancel_rect().collidepoint(event.pos) and self.slot_popup == "save":
            self.slot_popup = None
            return
        slots = self.get_slots(self.selected_map)
        if self.slot_popup == "load":
            if self.get_slot_new_rect().collidepoint(event.pos):
                self.slot_popup = None
                self.start_game()
                return
            if self.get_slot_cancel_rect().move(0, 80).collidepoint(event.pos):
                self.slot_popup = None
                return
        for number in range(SAVE_SLOTS):
            if not self.get_slot_rect(number).collidepoint(event.pos):
                continue
            if self.slot_popup == "load":
                if slots[number] is not None:
                    self.slot_popup = None
                    self.load_slot(number)
                else:
                    self.play_sound("nope")
            else:
                if slots[number] is not None and self.slot_confirm != number:
                    self.slot_confirm = number              # used: ask again before overwriting
                    self.play_sound("pick")
                else:
                    self.save_to_slot(number)
            return

    def save_to_slot(self, number):
        """Saves this game in slot number (0-2) of this map. Validation: only a Solo game that is between waves
        (a wave in progress can't be saved - monsters would be lost) and only to a slot that exists."""
        if number < 0 or number >= SAVE_SLOTS:
            return False
        if self.wave_is_running():
            self.slot_message = "Wait until the wave is over to save!"
            self.slot_confirm = None
            self.play_sound("nope")
            return False
        key = str(self.selected_map)
        if key not in self.save_data["slots"]:
            self.save_data["slots"][key] = [None] * SAVE_SLOTS
        self.save_data["slots"][key][number] = self.make_slot_data()
        self.save()
        self.slot_popup = None
        self.messages.append(FloatingText(WIDTH // 2, 300, "Game saved in slot " + str(number + 1), YELLOW, 40, 90))
        self.play_sound("upgrade")
        return True

    def load_slot(self, number):
        """Continues the game saved in slot number of the chosen map."""
        data = self.get_slots(self.selected_map)[number]
        if data is None:
            return False
        self.selected_mode = "Solo"
        self.selected_difficulty = data["difficulty"]
        self.start_game()
        self.player.crystals = data["crystals"]
        self.player.health = data["health"]
        self.waves.wave_number = data["wave"]
        self.last_paid_wave = data["wave"]
        for tower_data in data["towers"]:
            tower = self.player.place(tower_data["kind"], tower_data["x"], tower_data["y"])
            tower.upgrades = list(tower_data["upgrades"])
            tower.spent = tower_data["spent"]
            tower.defeated = tower_data["defeated"]
            if tower_data.get("target_mode") in TARGET_MODES:
                tower.target_mode = tower_data["target_mode"]
            if tower.kind == "Mine":
                tower.dug_up = tower_data.get("dug_up", 0)
        for spike_data in data["spikes"]:
            spike = self.player.place("Spikes", spike_data["x"], spike_data["y"])
            spike.uses_left = spike_data.get("uses_left", SPIKE_USES)
            spike.spent = spike_data.get("spent", spike.spent)
        for barrier_data in data["barriers"]:
            direction = barrier_data.get("direction", 0)
            if direction not in [0, 1, 2, 3]:
                direction = 0
            barrier = self.player.place("Barrier", barrier_data["x"], barrier_data["y"], direction)
            barrier.health = barrier_data.get("health", BARRIER_HEALTH)
            barrier.spent = barrier_data.get("spent", barrier.spent)
        self.player.crystals = data["crystals"]             # (placing things paid for them - put it back)
        for number in range(min(len(self.abilities), len(data["abilities"]))):
            if isinstance(data["abilities"][number], int):
                self.abilities[number].uses_left = max(0, min(ABILITY_MAX_USES, data["abilities"][number]))
        for key in self.stats:
            if isinstance(data["stats"].get(key), int):
                self.stats[key] = data["stats"][key]
        self.shown_crystals = self.player.crystals
        self.help_timer = 0
        return True

    def draw_slot_popup(self):
        """The save slots: 3 rows, each showing the difficulty and how far that game got (or Empty)."""
        fill_see_through(self.canvas, (0, 0, 0, 170))       # darkens everything behind it
        mouse = get_mouse_position()
        panel = pygame.Rect(WIDTH // 2 - 370, 90, 740, 600)
        draw_pixel_panel(self.canvas, panel, (25, 18, 40, 250))
        if self.slot_popup == "save":
            title = "SAVE GAME"
            subtitle = "Pick a slot. Saving over a used slot replaces that game."
        else:
            title = "CONTINUE OR NEW GAME?"
            subtitle = "Pick a saved game to carry on with, or start a new one."
        draw_pixel_text(self.canvas, title, 48, YELLOW, (WIDTH // 2, 135))
        draw_pixel_text(self.canvas, subtitle, 20, (210, 210, 230), (WIDTH // 2, 178))
        slots = self.get_slots(self.selected_map)
        for number in range(SAVE_SLOTS):
            rect = self.get_slot_rect(number)
            if rect.collidepoint(mouse):
                draw_pixel_panel(self.canvas, rect, (60, 70, 120, 255))
            else:
                draw_pixel_panel(self.canvas, rect, (40, 50, 80, 255))
            draw_pixel_text(self.canvas, "Slot " + str(number + 1), 28, WHITE, (rect.x + 70, rect.centery))
            if slots[number] is None:
                draw_pixel_text(self.canvas, "Empty", 28, (150, 150, 170), (rect.x + 360, rect.centery))
            else:
                words = self.describe_slot(slots[number])
                if self.slot_confirm == number:
                    words = "Click again to REPLACE this game"
                    colour = (255, 120, 90)
                else:
                    colour = WHITE
                draw_pixel_text(self.canvas, words, 22, colour, (rect.x + 385, rect.centery))
        if self.slot_popup == "load":
            rect = self.get_slot_new_rect()
            if rect.collidepoint(mouse):
                draw_pixel_panel(self.canvas, rect, (60, 150, 70, 255))
            else:
                draw_pixel_panel(self.canvas, rect, (40, 120, 50, 255))
            draw_pixel_text(self.canvas, "START A NEW GAME", 28, WHITE, rect.center)
            cancel = self.get_slot_cancel_rect().move(0, 80)
            draw_pixel_panel(self.canvas, cancel, (110, 50, 50, 255))
            draw_pixel_text(self.canvas, "BACK", 26, WHITE, cancel.center)
        else:
            cancel = self.get_slot_cancel_rect()
            draw_pixel_panel(self.canvas, cancel, (110, 50, 50, 255))
            draw_pixel_text(self.canvas, "CANCEL", 26, WHITE, cancel.center)
        if self.slot_message != "":
            draw_pixel_text(self.canvas, self.slot_message, 24, (255, 120, 90), (WIDTH // 2, 512))

    def draw_tutorial_popup(self):
        """Change 178: "Do you want to play a tutorial first?" with Yes / No."""
        fill_see_through(self.canvas, (0, 0, 0, 150))       # darkens everything behind it
        # (change 190: taller than the quit pop-up, so the tick box is inside it)
        panel = pygame.Rect(self.popup_rect.x, self.popup_rect.y, self.popup_rect.width, TUTORIAL_POPUP_HEIGHT)
        draw_rect(self.canvas, DARK_GREY, panel, border_radius=16)
        draw_rect(self.canvas, WHITE, panel, 4, border_radius=16)
        draw_pixel_text(self.canvas, "Play the tutorial first?", 48, WHITE, (WIDTH // 2, HEIGHT // 2 - 60))
        draw_pixel_text(self.canvas, "10 easy waves that show you everything", 24, YELLOW, (WIDTH // 2, HEIGHT // 2 - 20))
        self.yes_button.draw(self.canvas)
        self.no_button.draw(self.canvas)
        # The tick box: "Don't show this again" (the tutorial is still on the map select screen)
        area = self.get_dont_show_rect()
        box = pygame.Rect(area.x, area.y + 4, 24, 24)
        draw_rect(self.canvas, (15, 15, 15), box)
        draw_rect(self.canvas, WHITE, box, 2)
        if self.save_data["hide_tutorial_prompt"]:
            draw_line(self.canvas, (120, 255, 130), (box.x + 4, box.centery), (box.x + 10, box.bottom - 5), 4)
            draw_line(self.canvas, (120, 255, 130), (box.x + 10, box.bottom - 5), (box.right - 4, box.y + 4), 4)
        words = make_pixel_text("Don't show this again", 24, WHITE)
        self.canvas.blit(words, words.get_rect(midleft=(box.right + 12, box.centery)), line_up="left")

    def get_dont_show_rect(self):
        """The tick box and its writing - clicking anywhere on it ticks or unticks it."""
        width = 24 + 12 + make_pixel_text("Don't show this again", 24, WHITE).get_width()     # (centred)
        return pygame.Rect(WIDTH // 2 - width // 2, HEIGHT // 2 + 92, width, 32)

    def finish_tutorial(self):
        """The tutorial was beaten: the achievement and a bonus of coins for the Store (the first time only).
        Nothing from the tutorial goes in the history, best waves or save slots."""
        self.play_sound("win")
        self.coins_earned = 0
        if "tutorial" not in self.save_data["achievements"]:
            self.coins_earned = TUTORIAL_COINS
            self.save_data["coins"] = self.save_data["coins"] + TUTORIAL_COINS
        self.unlock("tutorial")
        self.tutorial_quote = TUTORIAL_QUOTES[random.randrange(len(TUTORIAL_QUOTES))]
        self.save()

    def draw_tutorial_end(self):
        """The end of the tutorial: a motivational line, the coins won and a Quit button back to the menu."""
        fill_see_through(self.canvas, (0, 0, 0, 170))       # darkens everything behind it
        panel = pygame.Rect(WIDTH // 2 - 430, 150, 860, 440)
        draw_pixel_panel(self.canvas, panel, (30, 20, 50, 245))
        draw_pixel_text(self.canvas, "TUTORIAL COMPLETE!", 64, YELLOW, (WIDTH // 2, 210))
        for number in range(3):
            self.canvas.blit(self.star_picture, self.star_picture.get_rect(center=(WIDTH // 2 - 80 + number * 80, 300)))
        y = 380
        for line in wrap_text(self.tutorial_quote, 48):
            draw_pixel_text(self.canvas, line, 26, WHITE, (WIDTH // 2, y))
            y = y + 36
        if self.coins_earned > 0:
            draw_pixel_text(self.canvas, "+" + str(self.coins_earned) + " coins for the Store!", 28, YELLOW, (WIDTH // 2, 480))
        self.tutorial_quit_button.draw(self.canvas)

    def draw_quit_popup(self):
        """Darkens the screen and shows Are you sure? with Yes / No."""
        fill_see_through(self.canvas, (0, 0, 0, 150))       # darkens everything behind it
        popup = self.popup_rect
        if self.can_save_here():
            popup = popup.copy()
            popup.height = 310                      # (room for the "Save my game first" button, change 216)
        draw_rect(self.canvas, DARK_GREY, popup, border_radius=16)
        draw_rect(self.canvas, WHITE, popup, 4, border_radius=16)
        # (change 161: pixel writing, to match the pixel-art buttons - it was the normal smooth font)
        draw_pixel_text(self.canvas, "Are you sure you want to leave?", 48, WHITE, (WIDTH // 2, HEIGHT // 2 - 60))
        if self.state == "playing":
            draw_pixel_text(self.canvas, "You will lose this game's progress", 28, YELLOW,
                            (WIDTH // 2, HEIGHT // 2 - 20))
        self.yes_button.draw(self.canvas)
        self.no_button.draw(self.canvas)
        if self.can_save_here():
            # (change 222: the picture and the words are centred in the pop-up together)
            colour = WHITE
            if self.quit_save_rect.collidepoint(get_mouse_position()):
                colour = YELLOW
            label = make_pixel_text("Save my game first", 36, colour)
            total = self.quit_save_button.rect.width + 20 + label.get_width()
            left = WIDTH // 2 - total // 2
            self.quit_save_button.rect.x = left
            self.quit_save_rect = pygame.Rect(left - 10, self.quit_save_rect.y, total + 20, self.quit_save_rect.height)
            self.quit_save_button.draw(self.canvas)
            self.canvas.blit(label, (self.quit_save_button.rect.right + 20,
                                     self.quit_save_button.rect.centery - label.get_height() // 2), line_up="left")

    def draw_settings(self):
        """Darkens the screen and shows the settings panel with a label next to each option."""
        fill_see_through(self.canvas, (0, 0, 0, 150))       # darkens everything behind it
        draw_rect(self.canvas, DARK_GREY, self.settings_rect, border_radius=16)
        draw_rect(self.canvas, WHITE, self.settings_rect, 4, border_radius=16)
        draw_text(self.canvas, "Settings", 52, WHITE, (WIDTH // 2, self.settings_rect.y + 40))

        # Sound: show whichever button matches the current setting
        if self.sound_on:
            sound_button = self.sound_on_button
        else:
            sound_button = self.sound_off_button
        # Music: the same, the "off" picture has a line across it
        if self.music_on:
            music_button = self.music_on_button
        else:
            music_button = self.music_off_button

        if self.state == "playing":
            self.settings_quit_button.text = "Leave game"      # in a game, Yes goes to the Choose a Map screen (change 247)
        else:
            self.settings_quit_button.text = "Quit game"
        buttons_to_draw = [sound_button, music_button, self.help_button, self.settings_quit_button]

        # The settings buttons don't react to the mouse while the help panel covers them
        can_hover = not self.show_help

        # Each option: the icon, with its name written to the right of it
        for button in buttons_to_draw:
            button.draw(self.canvas, can_hover=can_hover)
            label = make_pixel_text(button.text, 40, WHITE)        # (pixel writing - change 163)
            self.canvas.blit(label, (button.rect.right + 20, button.rect.centery - label.get_height() // 2),
                             line_up="left")

        draw_feedback_button(self.canvas, self.feedback_button,
                             can_hover and self.feedback_button.collidepoint(get_mouse_position()))
        self.close_settings_button.draw(self.canvas, can_hover=can_hover)

        if self.state == "playing":
            draw_text(self.canvas, "Game paused", 32, YELLOW, (WIDTH // 2, self.settings_rect.bottom + 30))

    def draw_help(self):
        """The controls screen (change 200): a keyboard with a label on every control."""
        self.keyboard_help.draw(self.canvas)
        self.help_close_button.draw(self.canvas)

    def draw_map_select(self):
        self.tutorial_button.draw(self.canvas, can_hover=not self.show_quit_popup)
        # Same blood moon background as the main menu, made darker
        self.canvas.blit(self.menu_background, (0, 0))
        self.canvas.blit(self.dark_shade, (0, 0))
        self.canvas.blit(self.choose_map_heading, self.choose_map_heading.get_rect(center=(WIDTH // 2, 58)))
        can_hover = not self.show_quit_popup
        for i in range(len(self.map_boxes)):
            box = self.map_boxes[i]
            if i == self.selected_map:
                box = box.move(0, -6)                                     # the chosen card lifts up a little
                self.canvas.blit(self.card_glow, (box.x - 10, box.y - 10))
            # Map picture goes inside the frame's hole (or a grey box if there isn't a picture)
            picture_area = pygame.Rect(box.x + 12, box.y + 12, 336, 188)
            if i < len(self.map_previews):
                self.canvas.blit(self.map_previews[i], picture_area)
            else:
                draw_rect(self.canvas, GREY, picture_area)
            # Gold frame = chosen, lighter frame = mouse is over it, otherwise the normal frame
            if i == self.selected_map:
                self.canvas.blit(self.card_frame_selected, box)
                name = self.map_names_selected[i]
            elif can_hover and box.collidepoint(get_mouse_position()):
                self.canvas.blit(self.card_frame_hover, box)
                name = self.map_names[i]
            else:
                self.canvas.blit(self.card_frame, box)
                name = self.map_names[i]
            self.canvas.blit(name, name.get_rect(center=(box.centerx, box.y + 228)))     # on the name plate

        self.canvas.blit(self.difficulty_heading, self.difficulty_heading.get_rect(center=(WIDTH // 2, 404)))
        for button in self.difficulty_buttons:
            if button.text == self.selected_difficulty:
                button.draw(self.canvas, selected=True, can_hover=can_hover)
            else:
                button.draw(self.canvas, selected=False, can_hover=can_hover)
        draw_outlined_text(self.canvas, DIFFICULTY_DESCRIPTIONS[self.selected_difficulty], 32, WHITE, (WIDTH // 2, 538))
        if self.offers_modes:
            for button in self.mode_buttons:
                button.draw(self.canvas, selected=(button.text == self.selected_mode), can_hover=can_hover)
        self.back_button.draw(self.canvas, can_hover=can_hover)
        self.start_button.draw(self.canvas, can_hover=can_hover)

    def draw_map(self):
        """Draws the map with its moving parts: flowing water, portals, pond bubbles and the front layer.
        (Kept in its own method so it can be used on its own.)"""
        self.canvas.blit(self.game_map, (0, 0))
        for water in self.flowing_water:
            water.draw(self.canvas)
        for portal in self.portals:
            portal.draw(self.canvas)
        for bubble in self.bubbles:
            bubble.draw(self.canvas)
        if self.map_front is not None:
            self.canvas.blit(self.map_front, (0, 0))      # drawn after the bubbles, so it hides them
        self.draw_start_arrow()

    def draw_start_arrow(self):
        """Change 196: a bouncing pixel arrow ON the path just after the entrance portal, pointing the way the
        monsters walk, so it is clear where they start. It disappears after the first wave."""
        if self.waves.wave_number > 1:
            return
        if self.waves.wave_number == 1 and not self.wave_is_running():
            return
        bounce = 8 * math.sin(pygame.time.get_ticks() / 150)
        x, y, direction_x, direction_y = get_path_point(self.path, START_ARROW_ALONG + bounce)
        side_x = -direction_y
        side_y = direction_x
        # The arrow is made of squares: a column is one step along the path, a row one step across it
        shape = ["...X...",
                 "...XX..",
                 "XXXXXX.",
                 "XXXXXXX",
                 "XXXXXX.",
                 "...XX..",
                 "...X..."]
        size = ARROW_PIXEL
        for colour, grow in [(BLACK, 4), ((255, 90, 70), 0)]:       # a black outline first, then the red
            for row in range(len(shape)):
                for column in range(len(shape[row])):
                    if shape[row][column] == "X":
                        along = (column - 3) * size
                        across = (row - 3) * size
                        centre_x = x + direction_x * along + side_x * across
                        centre_y = y + direction_y * along + side_y * across
                        half = (size + grow) / 2 + 1
                        draw_rect(self.canvas, colour, (round(centre_x - half), round(centre_y - half),
                                                        round(half * 2), round(half * 2)))
        label_y = y - 36
        if label_y < HUD_HEIGHT + 16:
            label_y = y + 36
        draw_pixel_text(self.canvas, "START", 24, WHITE, (min(max(x, 45), WIDTH - 45), label_y))

    def check_winner(self):
        """In "vs AI": whoever's health reaches 0 first loses. If both last all the waves, the one with more
        health left wins (the same health = a draw)."""
        if self.player.game_over:
            self.winner = "ai"
        elif self.rival.game_over:
            self.winner = "player"
        elif not self.waves.has_more_waves() and not self.wave_is_running():
            if self.player.health > self.rival.health:
                self.winner = "player"
            elif self.player.health < self.rival.health:
                self.winner = "ai"
            else:
                self.winner = "draw"

    def get_sendable(self):
        """The monster types that can be sent now: the ones that have already appeared in the waves so far
        (Runners from wave 4, Tanks from wave 8 ...). Grunts can be sent from the start."""
        sendable = []
        for name in SEND_ORDER:
            if self.get_unlock_wave(name) <= max(self.waves.wave_number, 1):
                sendable.append(name)
        return sendable

    def get_unlock_wave(self, name):
        """The first wave in WAVES that has this type of monster in it."""
        column = WAVE_MONSTER_ORDER.index(name)
        for number in range(len(WAVES)):
            if WAVES[number][column] > 0:
                return number + 1
        return len(WAVES) + 1                   # (never appears)

    def send_monster(self, from_board, to_board, name):
        """Sends one monster from one side to the other: it pays the cost, gets the extra income for the rest of
        the game, and the monster comes out of the other side's entrance portal straight away.
        Validation: returns False (and sends nothing) if that type can't be sent yet or it can't be afforded."""
        if name not in self.get_sendable():
            return False
        cost = SEND_TYPES[name]["cost"]
        if from_board.crystals < cost:
            return False
        from_board.crystals = from_board.crystals - cost
        from_board.income = from_board.income + SEND_TYPES[name]["income"]
        to_board.monsters.append(self.make_monster(name))
        return True

    def get_tab_button(self, number):
        """The Build (0) and Send (1) tabs at the top of the side menu ("vs AI" only)."""
        panel = self.get_menu_rect()
        return pygame.Rect(panel.x + 8 + number * 86, panel.y + 6, 80, 32)

    def handle_click(self, pos):
        """Clicks on the box of the chosen defence (upgrades and Sell) are dealt with first.
        In "vs AI" the side menu has two tabs: Build (the defences) and Send (monsters to send at the AI).
        Clicking a Send card sends that monster. Everything else works as usual."""
        panel = self.get_panel_rect()
        if panel is not None and panel.collidepoint(pos):
            self.click_panel(panel, pos)
            return
        if self.rival is not None and self.menu_open:
            for number in range(2):
                if self.get_tab_button(number).collidepoint(pos):
                    self.menu_page = ["Build", "Send"][number]
                    self.dragging = None
                    return
            if self.menu_page == "Send":
                for number in range(len(SEND_ORDER)):
                    if self.get_card_rect(number).collidepoint(pos):
                        self.send_monster(self.player, self.rival, SEND_ORDER[number])
                        return
                if self.get_menu_rect().collidepoint(pos):
                    return
        self.handle_build_click(pos)

    def get_panel_rect(self):
        """Where the box for the chosen defence goes: next to it (to the right if there's room, otherwise to the
        left), kept on the screen. None if none of the player's defences is chosen (or the AI's side is showing)."""
        thing = self.selected
        if thing is None or self.watching_ai:
            return None
        if thing in self.player.towers:
            height = 300
        elif thing in self.player.spikes or thing in self.player.barriers:
            height = 100                            # (2 lines and no Sell button - change 204)
        else:
            return None
        width = 340                                 # (wider for change 142: room for the tier boxes)
        right_limit = WIDTH - 10
        if self.menu_open:
            right_limit = WIDTH - MENU_WIDTH - 40
        x = thing.x + 45
        if x + width > right_limit:
            x = thing.x - 45 - width
        y = thing.y - height // 2
        if y < HUD_HEIGHT + 5:
            y = HUD_HEIGHT + 5
        if y + height > HEIGHT - 60:
            y = HEIGHT - 60 - height                # (above the buttons along the bottom)
        return pygame.Rect(x, y, width, height)

    def get_upgrade_button(self, panel, number):
        """The button for upgrade path 0 or 1 in the box (the tier boxes go to its right)."""
        return pygame.Rect(panel.x + 10, panel.y + 92 + number * 72, panel.width - 60, 64)

    def get_tier_box(self, button, tier):
        """One of the small boxes to the right of an upgrade button, showing whether that tier is bought.
        Tier 0 (the first one bought) is the bottom box, so they fill up from the bottom like a bar."""
        return pygame.Rect(button.right + 9, button.bottom - 28 - tier * 36, 30, 28)

    def get_sell_button(self, panel):
        return pygame.Rect(panel.x + 10, panel.bottom - 52, panel.width - 20, 42)

    def click_panel(self, panel, pos):
        """A click inside a tower's box: buy an upgrade, or sell (which closes the box). Clicks anywhere else in the
        box do nothing (so the box doesn't close)."""
        thing = self.selected
        if thing in self.player.towers and thing.kind in TOWER_UPGRADES:
            for number in range(len(TOWER_UPGRADES[thing.kind])):
                if self.get_upgrade_button(panel, number).collidepoint(pos):
                    if self.player.buy_upgrade(thing, number):
                        # Sparkles, a ring and "UPGRADED!"
                        self.player.burst(thing.x, thing.y - 20, [YELLOW, WHITE, (255, 240, 160)], 30, 5, 5, 35, -0.05)
                        self.player.rings.append(Ring(thing.x, thing.y, 60, YELLOW, 22))
                        self.player.texts.append(FloatingText(thing.x, thing.y - 60, "UPGRADED!", YELLOW, 30, 60))
                        self.play_sound("upgrade")
                    else:
                        self.play_sound("nope")
                    return
        if thing in self.player.towers and self.get_sell_button(panel).collidepoint(pos):
            gained = self.player.sell(thing)
            self.selected = None
            self.player.burst(thing.x, thing.y, [(170, 150, 120), YELLOW], 20, 4, 5, 25, 0.15)
            self.player.texts.append(FloatingText(thing.x, thing.y - 40, "+" + str(gained), YELLOW, 30, 60))
            self.play_sound("sell")

    def get_tower_title(self, thing):
        if thing in self.player.spikes:
            return "Spikes"
        if thing in self.player.barriers:
            return "Barrier"
        if thing.kind == "Mine":
            return "Crystal Mine"
        return thing.kind + " Tower"

    def draw_selected_info(self):
        """A tower's box: its stats, upgrades and Sell. For spikes and barriers: just their uses / health."""
        panel = self.get_panel_rect()
        if panel is None:
            return
        thing = self.selected
        mouse = get_mouse_position()
        draw_rect(self.canvas, (25, 25, 25), panel, border_radius=10)
        draw_rect(self.canvas, WHITE, panel, 2, border_radius=10)
        draw_text(self.canvas, self.get_tower_title(thing), 32, WHITE, (panel.centerx, panel.y + 22))
        lines = []
        if thing in self.player.towers:
            if thing.kind == "Support":
                lines.append("Towers in range fire " + str(round(thing.get_boost(), 2)) + "x as fast")
                lines.append("Range " + str(thing.get_range()) + " px")
            elif thing.kind == "Mine":
                lines.append("Digs up " + str(thing.get_income()) + " crystals after every wave")
                lines.append("Dug up so far: " + str(thing.dug_up))
            else:
                shots = 60 / max(thing.get_fire_delay(), 1)
                lines.append("Damage " + str(round(thing.get_damage(), 1)) + "   Range " + str(thing.get_range()) +
                             " px   " + str(round(shots, 1)) + " shots/s")
                lines.append("Hits: " + thing.stats["targets"] + "     Defeated: " + str(thing.defeated))
        elif thing in self.player.spikes:
            # (change 163: this used to float above the spikes, where the box covered it)
            count = self.player.count_spikes_at(thing.x, thing.y)
            if count > 1:
                damage = count * TOWER_TYPES["Spikes"]["damage"]
                lines.append(str(count) + " spikes here = " + str(damage) + " damage")
                lines.append("This one: " + str(thing.uses_left) + " uses left")
            else:
                lines.append(str(thing.uses_left) + " uses left")
        else:
            lines.append("Health " + str(thing.health) + " / " + str(BARRIER_HEALTH))
        y = panel.y + 44
        for line in lines:
            text = make_pixel_text(line, 22, (220, 220, 220))          # (pixel writing - change 163)
            self.canvas.blit(text, text.get_rect(center=(panel.centerx, y + 10)))
            y = y + 22

        # The two upgrade paths (change 142): each button shows the NEXT tier to buy on that path - its name,
        # price and what it does - and the boxes to its right show the tiers bought (grey = not yet, green =
        # bought). When both tiers are bought the button turns green and says MAX.
        if thing in self.player.towers and thing.kind in TOWER_UPGRADES:
            for number in range(len(TOWER_UPGRADES[thing.kind])):
                path = TOWER_UPGRADES[thing.kind][number]
                tier = thing.get_tier(number)
                upgrade = thing.get_next_upgrade(number)
                maxed = upgrade is None
                if maxed:
                    upgrade = path[len(path) - 1]           # show the last one bought
                button = self.get_upgrade_button(panel, number)
                affordable = self.player.crystals >= upgrade["cost"]
                if maxed:
                    colour = (40, 110, 50)
                elif button.collidepoint(mouse) and affordable:
                    colour = (85, 85, 85)
                else:
                    colour = (55, 55, 55)
                draw_rect(self.canvas, colour, button, border_radius=8)
                if not maxed and affordable:
                    draw_rect(self.canvas, YELLOW, button, 2, border_radius=8)
                name_text = make_pixel_text(upgrade["name"], 24, WHITE)
                self.canvas.blit(name_text, (button.x + 10, button.y + 8), line_up="left")
                if maxed:
                    price_text = make_pixel_text("MAX", 22, (170, 255, 170))
                elif affordable:
                    price_text = make_pixel_text(str(upgrade["cost"]), 24, YELLOW)
                else:
                    price_text = make_pixel_text(str(upgrade["cost"]), 24, RED)
                self.canvas.blit(price_text, (button.right - 10 - price_text.get_width(), button.y + 8), line_up="right")
                description = make_pixel_text(upgrade["description"], 21, (225, 200, 200))
                if description.get_width() > button.width - 20:      # too long to fit: use smaller writing
                    description = make_pixel_text(upgrade["description"], 19, (225, 200, 200))
                self.canvas.blit(description, (button.x + 10, button.y + 38), line_up="left")
                # The tier boxes
                for box_tier in range(len(path)):
                    box = self.get_tier_box(button, box_tier)
                    if box_tier < tier:
                        draw_rect(self.canvas, (70, 190, 80), box, border_radius=4)
                        draw_rect(self.canvas, (170, 255, 170), box, 2, border_radius=4)
                    else:
                        draw_rect(self.canvas, (80, 80, 80), box, border_radius=4)
                        draw_rect(self.canvas, (130, 130, 130), box, 2, border_radius=4)

        # Sell (towers only): gives back SELL_RATE of everything spent on it
        if thing not in self.player.towers:
            return
        button = self.get_sell_button(panel)
        if button.collidepoint(mouse):
            draw_rect(self.canvas, (220, 70, 70), button, border_radius=8)
        else:
            draw_rect(self.canvas, RED, button, border_radius=8)
        draw_text(self.canvas, "Sell for " + str(self.player.get_sell_price(thing)), 28, WHITE, button.center)

    def draw_side_menu(self):
        """Solo: the Build menu. "vs AI": the Build / Send tabs on top - Build is the Build menu, Send has a card
        for each monster you can send at the AI (its cost, the income it adds, or the wave it unlocks on)."""
        if self.rival is None or not self.menu_open:
            self.draw_build_menu()
            return
        if self.menu_page == "Build":
            self.draw_build_menu()
        else:
            self.draw_send_menu()
        # The two tabs, drawn over the menu's heading
        panel = self.get_menu_rect()
        draw_rect(self.canvas, (30, 30, 30), (panel.x, panel.y, panel.width, 44))
        for number in range(2):
            name = ["Build", "Send"][number]
            tab = self.get_tab_button(number)
            if name == self.menu_page:
                draw_rect(self.canvas, (90, 90, 90), tab, border_radius=8)
                draw_rect(self.canvas, YELLOW, tab, 2, border_radius=8)
            else:
                draw_rect(self.canvas, (55, 55, 55), tab, border_radius=8)
            draw_text(self.canvas, name, 28, WHITE, tab.center)

    def draw_send_menu(self):
        """The Send tab: a card for each monster - its picture, name, cost and the income it adds.
        Cards for monsters that haven't appeared in the waves yet are greyed out with the wave they unlock on."""
        mouse = get_mouse_position()
        panel = self.get_menu_rect()
        fill_see_through(self.canvas, (30, 30, 30, 225), panel)
        sendable = self.get_sendable()
        for number in range(len(SEND_ORDER)):
            name = SEND_ORDER[number]
            card = self.get_card_rect(number)
            details = SEND_TYPES[name]
            unlocked = name in sendable
            affordable = unlocked and self.player.crystals >= details["cost"]
            if card.collidepoint(mouse) and unlocked:
                card_colour = (90, 90, 90)
            else:
                card_colour = (60, 60, 60)
            draw_rect(self.canvas, card_colour, card, border_radius=8)
            if affordable:
                draw_rect(self.canvas, YELLOW, card, 2, border_radius=8)
            else:
                draw_rect(self.canvas, (110, 110, 110), card, 2, border_radius=8)
            draw_rect(self.canvas, (135, 140, 145), (card.x + 6, card.y + 7, card.width - 12, 76),
                             border_radius=6)
            icon = self.send_icons[name]
            self.canvas.blit(icon, icon.get_rect(center=(card.centerx, card.y + 45)))
            draw_text(self.canvas, name, 24, WHITE, (card.centerx, card.y + 96))
            if not unlocked:
                draw_text(self.canvas, "Wave " + str(self.get_unlock_wave(name)), 24, (170, 170, 170),
                          (card.centerx, card.y + 120))
            else:
                if affordable:
                    cost_colour = YELLOW
                else:
                    cost_colour = RED
                draw_text(self.canvas, str(details["cost"]), 26, cost_colour, (card.centerx, card.y + 118))
                draw_text(self.canvas, "+" + str(details["income"]) + " a wave", 18, (140, 230, 140),
                          (card.centerx, card.y + 136))

    def draw_rival_view(self):
        """A small live picture of the AI's side in the top left corner, with its health and crystals.
        The picture is only remade every 3 frames (it's small, so nobody notices, and it saves time)."""
        x, y, width, height = RIVAL_VIEW
        self.rival_view_timer = self.rival_view_timer - 1
        if self.rival_view is None or self.rival_view_timer <= 0:
            self.rival_view_timer = 3
            full_size = self.game_map.copy()                # the map without the moving water (it's tiny anyway)
            self.rival.draw(full_size)
            self.rival_view = pygame.transform.smoothscale(full_size, (width, height))
            if get_render_scale() != 1:
                # its sharp copy is shrunk straight from the full-size picture, so it is as sharp as it can be
                set_sharp(self.rival_view, pygame.transform.smoothscale(full_size, get_sharp_size((width, height))))
        self.canvas.blit(self.rival_view, (x, y))
        draw_rect(self.canvas, BLACK, (x - 2, y - 2, width + 4, height + 4), 3)
        # The AI's health bar along the bottom of the picture, and a label
        filled = int(width * self.rival.health / START_HEALTH)
        draw_rect(self.canvas, HEALTH_EMPTY, (x, y + height - 10, width, 10))
        draw_rect(self.canvas, HEALTH_RED, (x, y + height - 10, filled, 10))
        label = "AI: " + str(self.rival.health) + " health, " + str(self.rival.crystals) + " crystals"
        draw_outlined_text(self.canvas, label, 22, WHITE, (x + width // 2, y + 14))
        if self.ai.last_sent != "":
            draw_outlined_text(self.canvas, "Last sent you: " + self.ai.last_sent, 18, YELLOW, (x + width // 2, y + 34))
        draw_outlined_text(self.canvas, "Tab = watch the AI", 18, (210, 210, 210), (x + width // 2, y + height - 24))

    def draw_game_over(self, can_hover):
        if self.tutorial is not None:
            if self.is_finished():
                self.draw_tutorial_end()
            return
        """The results screen: the result, stars that pop in one by one, stats that count up, the MVP tower."""
        if not self.is_finished():
            return
        self.canvas.blit(self.dark_shade, (0, 0))
        panel = pygame.Rect(WIDTH // 2 - 330, 70, 660, 600)
        draw_pixel_panel(self.canvas, panel, (30, 20, 50, 240))
        if self.rival is None:
            if self.victory:
                title = "VICTORY!"
                colour = YELLOW
            else:
                title = "GAME OVER"
                colour = HEALTH_RED
        elif self.winner == "player":
            title = "YOU WIN!"
            colour = YELLOW
        elif self.winner == "ai":
            title = "THE AI WINS"
            colour = HEALTH_RED
        else:
            title = "IT'S A DRAW"
            colour = WHITE
        draw_pixel_text(self.canvas, title, 80, colour, (WIDTH // 2, panel.y + 55))

        # Stars pop in one after another
        stars = self.get_stars()
        for number in range(3):
            appear_at = 20 + number * 15
            if self.end_timer < appear_at:
                continue
            if number < stars:
                picture = self.star_picture
            else:
                picture = self.empty_star_picture
            grow = 1
            age = self.end_timer - appear_at
            if age < 8:
                grow = 1 + 0.6 * (8 - age) / 8
            picture = resize_picture(picture, (int(picture.get_width() * grow), int(picture.get_height() * grow)))
            self.canvas.blit(picture, picture.get_rect(center=(WIDTH // 2 - 80 + number * 80, panel.y + 140)))

        # The stats count up from 0
        counting = min(1, max(0, (self.end_timer - 60) / 60))
        seconds = self.stats["frames"] // FPS
        time_text = str(seconds // 60) + ":" + str(seconds % 60).zfill(2)
        rows = [("Wave reached", str(int(self.waves.wave_number * counting))),
                ("Monsters defeated", str(int(self.stats["defeated"] * counting))),
                ("Crystals earned", str(int(self.stats["crystals_earned"] * counting))),
                ("Damage dealt", str(int(self.stats["damage"] * counting))),
                ("Best combo", "x" + str(int(self.stats["best_combo"] * counting))),
                ("Time played", time_text)]
        y = panel.y + 205
        for name, value in rows:
            words = make_pixel_text(name, 26, (210, 210, 230))
            self.canvas.blit(words, words.get_rect(midleft=(panel.x + 70, y)), line_up="left")
            number_picture = make_pixel_text(value, 26, WHITE)
            self.canvas.blit(number_picture, number_picture.get_rect(midright=(panel.x + 330, y)), line_up="right")
            y = y + 38

        # MVP tower on the right
        mvp = self.get_mvp()
        draw_pixel_text(self.canvas, "MVP", 30, YELLOW, (panel.x + 500, panel.y + 210))
        if mvp is not None:
            icon = fit_picture(self.icons[mvp.kind], 110, 120)
            self.canvas.blit(icon, icon.get_rect(center=(panel.x + 500, panel.y + 300)))
            draw_pixel_text(self.canvas, mvp.kind + " Tower", 24, WHITE, (panel.x + 500, panel.y + 380))
            draw_pixel_text(self.canvas, str(mvp.defeated) + " defeated", 22, (210, 210, 230),
                            (panel.x + 500, panel.y + 408))
        else:
            draw_pixel_text(self.canvas, "-", 30, WHITE, (panel.x + 500, panel.y + 300))
        if self.new_best and (self.end_timer // 20) % 2 == 0:
            draw_pixel_text(self.canvas, "NEW BEST!", 34, (255, 120, 220), (panel.x + 500, panel.y + 460))
        # Coins earned for the Store (change 150)
        draw_pixel_text(self.canvas, "+" + str(self.coins_earned) + " coins", 26, YELLOW, (WIDTH // 2, panel.y + 470))
        self.game_over_button.draw(self.canvas, can_hover=can_hover)
        self.history_button.draw(self.canvas, can_hover=can_hover)

    def is_mouse_blocked(self, position):
        """Change 211: True if the tutorial has greyed out this spot, so nothing there reacts to the mouse (no
        hover boxes, no growing buttons). Not while holding a defence or aiming - that follows the mouse."""
        if self.state != "playing" or self.tutorial is None or self.is_finished():
            return False
        if self.dragging is not None or self.aiming:
            return False
        if self.tutorial.last_box.collidepoint(position):
            return False
        return self.tutorial.is_greyed_at(self, position)

    def draw_game(self):
        """The game screen: the map, the side being shown (defences, monsters, effects), then everything on top.
        The map, monsters and towers shake (when something big happens) - the buttons and writing on top don't."""
        self.draw_map()
        board = self.get_shown_board()
        if board is self.player:
            self.draw_hover_range()
            self.player.draw(self.canvas, self.selected)
        else:
            board.draw(self.canvas)
        for meteor in self.meteors:
            meteor.draw(self.canvas)
        for particle in self.ambient:
            particle.draw(self.canvas, self.firefly_glow)
        if self.shake > 0:
            self.canvas.scroll(int(random.uniform(-self.shake, self.shake)),
                               int(random.uniform(-self.shake, self.shake)))
        self.draw_screen_edges()
        if board is self.player:
            self.draw_selected_info()
            self.draw_target_mode()

        can_hover = (not self.show_settings and not self.show_quit_popup and self.slot_popup is None
                     and self.dragging is None)
        self.draw_hud(can_hover)
        self.draw_boss_bar(board)
        self.draw_waves(can_hover)
        if board is self.player:
            self.draw_side_menu()
        self.draw_extras(can_hover)
        self.draw_speed_button(can_hover)
        if TEST_BUTTONS:
            self.draw_test_buttons(can_hover)   # spawn buttons (dev_mode.py only)
        self.draw_abilities()
        self.draw_wave_preview()
        self.draw_combo()
        if self.tutorial is not None and not self.is_finished():
            self.tutorial.draw(self)
        if self.dragging is not None:
            self.draw_dragged()
        if self.aiming:
            self.draw_meteor_aim()
        for message in self.messages:
            message.draw(self.canvas)
        toast_right = WIDTH - 10
        if self.menu_open:
            toast_right = WIDTH - MENU_WIDTH - 40
        for number in range(len(self.toasts)):
            self.toasts[number].draw(self.canvas, number, toast_right)
        self.draw_help_card()
        self.draw_cancel_hint()
        if self.paused and not self.is_finished():
            self.canvas.blit(self.dark_shade, (0, 0))
            draw_pixel_text(self.canvas, "PAUSED", 90, WHITE, (WIDTH // 2, HEIGHT // 2 - 30))
            draw_pixel_text(self.canvas, "Press P to carry on", 30, YELLOW, (WIDTH // 2, HEIGHT // 2 + 40))
        self.draw_game_over(can_hover)

    def get_shown_board(self):
        """While watching (Tab), the AI's side is drawn instead of the player's."""
        if self.watching_ai:
            return self.rival
        return self.player

    def draw_extras(self, can_hover):
        """The view of the AI's side (or, while watching it, a message saying how to go back),
        and the player's income under their crystals."""
        if self.rival is None:
            return
        # The income from the wave that's running now (or the next one, between waves)
        wave = self.waves.wave_number
        if not self.wave_is_running():
            wave = wave + 1
        income = self.get_wave_income(wave) + self.player.income
        draw_outlined_text(self.canvas, "Income: +" + str(income) + " a wave", 22, YELLOW, (400, 52))
        if self.watching_ai:
            draw_outlined_text(self.canvas, "Watching the AI's side - Tab to go back to yours", 34, YELLOW,
                               (WIDTH // 2, 230))
        else:
            self.draw_rival_view()

    def draw_hud(self, can_hover):
        """The top bar in pixel style: settings, a heart + health bar that slides down, a crystal + a rolling
        counter, the wave, the difficulty, achievements and the controls hint."""
        fill_see_through(self.canvas, (10, 6, 20, 150), (0, 0, WIDTH, HUD_HEIGHT))
        draw_line(self.canvas, (22, 14, 30), (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT), 3)
        self.game_settings_button.draw(self.canvas, can_hover=can_hover)
        self.draw_save_button(can_hover)

        # Health: the white part shows health just lost, then slides away
        bar = pygame.Rect(HEALTH_BAR)
        bar.x = bar.x + 26
        heart = self.heart_icon
        if self.player.health <= LOW_HEALTH:
            beat = 1 + 0.2 * max(0, math.sin(pygame.time.get_ticks() / 160))
            heart = resize_picture(heart, (int(heart.get_width() * beat), int(heart.get_height() * beat)))
        self.canvas.blit(heart, heart.get_rect(center=(bar.x - 14, bar.centery)))
        draw_rect(self.canvas, HEALTH_EMPTY, bar)
        shown_width = int(bar.width * self.shown_health / START_HEALTH)
        real_width = int(bar.width * self.player.health / START_HEALTH)
        draw_rect(self.canvas, WHITE, (bar.x, bar.y, shown_width, bar.height))
        draw_rect(self.canvas, HEALTH_RED, (bar.x, bar.y, real_width, bar.height))
        draw_rect(self.canvas, (255, 120, 120), (bar.x, bar.y, real_width, 5))     # shine along the top
        draw_rect(self.canvas, (22, 14, 30), bar, 3)
        draw_pixel_text(self.canvas, str(self.player.health) + " / " + str(START_HEALTH), 22, WHITE, bar.center)

        # Crystals: the number rolls up and glows when you gain some
        self.canvas.blit(self.crystal_icon, self.crystal_icon.get_rect(center=(345, 25)))
        if self.crystal_glow > 0:
            colour = (255, 255, 180)
        else:
            colour = YELLOW
        draw_pixel_text(self.canvas, str(int(self.shown_crystals)), 36, colour, (410, 25))
        if self.bounty_timer > 0:
            draw_pixel_text(self.canvas, "x2", 22, (255, 240, 120), (470, 14))

        draw_pixel_text(self.canvas, self.get_wave_text(), 32, WHITE, (575, 25))
        difficulty_words = self.selected_difficulty
        if self.tutorial is not None:
            difficulty_words = "Tutorial"           # (change 196: it used to say Easy)
        draw_pixel_text(self.canvas, difficulty_words, 28, (200, 200, 230), (715, 25))
        # Achievements unlocked
        trophy = resize_picture(self.trophy_icon, (24, 24))
        self.canvas.blit(trophy, trophy.get_rect(center=(810, 25)))
        count = str(len(self.save_data["achievements"])) + "/" + str(len(ACHIEVEMENTS))
        draw_pixel_text(self.canvas, count, 22, YELLOW, (850, 25))
        if TEST_BUTTONS:
            draw_pixel_text(self.canvas, "DEV: X +500  N next wave  H health", 18, (255, 140, 140), (1000, 25))
        else:
            draw_pixel_text(self.canvas, "C Controls   P Pause   Esc Menu", 20, (210, 210, 210), (985, 25))

    def draw_build_menu(self):
        """The side menu of defences. Change 192: it is drawn on its own layer, which is only drawn again when
        something on it changes (which cards can be afforded, the card the mouse is on, or the loadout) - most frames
        the finished layer is just put on the screen, which is much quicker on a 1920 x 1080 screen."""
        mouse = get_mouse_position()
        panel = self.get_menu_rect()
        hovered = None
        affordable_cards = []
        menu_order = self.get_menu_order()
        for number in range(len(menu_order)):
            name = menu_order[number]
            affordable_cards.append(self.crystals >= TOWER_TYPES[name]["cost"])
            if self.get_card_rect(number).collidepoint(mouse) and self.dragging is None:
                hovered = name
        what_it_shows = (list(menu_order), affordable_cards, hovered, len(self.player.towers))
        if self.build_menu_layer is None or what_it_shows != self.build_menu_shows:
            self.build_menu_layer = make_layer(self.canvas, (panel.width, panel.height))
            self.draw_build_menu_cards(self.build_menu_layer, panel, hovered)
            self.build_menu_shows = what_it_shows
        self.canvas.blit(self.build_menu_layer, panel.topleft)

        if hovered is not None:
            self.draw_info_box(hovered)

    def draw_build_menu_cards(self, layer, panel, hovered):
        """Draws the side menu (its background and a card for each defence) on its layer. The layer's top left corner
        is the menu's top left corner (panel), so everything is moved by -panel.x, -panel.y."""
        layer.fill((30, 30, 30, 225))
        # change 238: the heading shows how many towers are built, out of the most allowed
        count_colour = WHITE
        if len(self.player.towers) >= self.get_tower_limit():
            count_colour = (255, 90, 90)
        words = "Towers " + str(len(self.player.towers)) + "/" + str(self.get_tower_limit())
        draw_pixel_text(layer, words, 26, count_colour, (panel.width // 2, 22))
        menu_order = self.get_menu_order()
        for number in range(len(menu_order)):
            name = menu_order[number]
            card = self.get_card_rect(number).move(-panel.x, -panel.y)
            affordable = self.crystals >= TOWER_TYPES[name]["cost"]
            if name == hovered:
                card_colour = (90, 90, 90)
            else:
                card_colour = (60, 60, 60)
            draw_rect(layer, card_colour, card, border_radius=8)
            if affordable:
                draw_rect(layer, YELLOW, card, 2, border_radius=8)
            else:
                draw_rect(layer, (110, 110, 110), card, 2, border_radius=8)
            # lighter panel behind the picture, so dark ones (spikes, barrier) are easy to see
            draw_rect(layer, (135, 140, 145), (card.x + 6, card.y + 7, card.width - 12, 82), border_radius=6)
            icon = self.card_icons[name]
            layer.blit(icon, icon.get_rect(center=(card.centerx, card.y + 48)))
            # Change 141: the number key that picks this card (1 for the first card, 2 for the next...)
            # Change 164: bigger and easier to read, and red when you can't afford it (yellow when you can)
            badge = pygame.Rect(card.right - 27, card.y + 3, 24, 24)
            if affordable:
                badge_colour = YELLOW
            else:
                badge_colour = (255, 70, 70)
            draw_rect(layer, (15, 15, 15), badge, border_radius=5)
            draw_rect(layer, badge_colour, badge, 2, border_radius=5)
            draw_pixel_text(layer, str(number + 1), 24, badge_colour, (badge.centerx, badge.centery + 1))
            draw_text(layer, name, 24, WHITE, (card.centerx, card.y + 102))
            if affordable:
                draw_text(layer, str(TOWER_TYPES[name]["cost"]), 26, YELLOW, (card.centerx, card.y + 126))
            else:
                draw_text(layer, str(TOWER_TYPES[name]["cost"]), 26, RED, (card.centerx, card.y + 126))

    def draw_info_box(self, name):
        """Little info panel next to the menu: cost, range, what it targets and what it does."""
        stats = TOWER_TYPES[name]
        box = pygame.Rect(WIDTH - MENU_WIDTH - 310, HUD_HEIGHT + 110, 290, 200)
        draw_rect(self.canvas, (25, 25, 25), box, border_radius=10)
        draw_rect(self.canvas, WHITE, box, 2, border_radius=10)
        if name == "Spikes" or name == "Barrier":
            title = name
        elif name == "Mine":
            title = "Crystal Mine"
        else:
            title = name + " Tower"
        draw_text(self.canvas, title, 34, WHITE, (box.centerx, box.y + 22))
        lines = [f"Cost: {stats['cost']} crystals"]
        if name == "Mine":
            lines.append(f"+{MINE_INCOME} crystals after every wave")
        else:
            lines.append(f"Targets: {stats['targets']}")
        if stats["range"] > 0:
            lines.append(f"Range: {stats['range']} m")
        for line in wrap_text(stats["description"], 30):
            lines.append(line)
        y = box.y + 50
        for line in lines:
            self.canvas.blit(make_pixel_text(line, 24, WHITE), (box.x + 14, y), line_up="left")     # (pixel writing)
            y = y + 24
        if self.crystals < stats["cost"]:
            self.canvas.blit(make_pixel_text("Not enough crystals!", 24, RED), (box.x + 14, y + 4), line_up="left")

    def draw_dragged(self):
        """The defence following the mouse: grey = can place, red = can't."""
        mouse = get_mouse_position()
        x = mouse[0]
        y = mouse[1]
        name = self.dragging
        allowed = self.can_place(name, x, y)
        stats = TOWER_TYPES[name]

        if stats["placed_on"] == "path":
            message = "Place on the path"
            if name == "Spikes":
                count = self.player.count_spikes_at(x, y)
                if count > 0:
                    message = f"On top of {count} spikes = more damage"
            if allowed:
                draw_circle(self.canvas, RANGE_GREY, (x, y), PATH_RADIUS + 6, 3)
            else:
                draw_circle(self.canvas, RED, (x, y), PATH_RADIUS + 6, 3)
            draw_text(self.canvas, message, 24, WHITE, (x, y + 40))
        else:
            if name == "Support":
                circle_colour = YELLOW
            else:
                circle_colour = RANGE_GREY
            if not allowed:
                circle_colour = RED
            draw_range_circle(self.canvas, x, y, int(stats["range"] * METRE), circle_colour)
            if not allowed:
                draw_circle(self.canvas, RED, (x, y), BASE_RADIUS, 3)

        if name == "Barrier":
            # it turns by itself to go across the path under the mouse (change 157)
            picture = copy_picture(self.tower_pictures["Barrier"]["pictures"][self.get_barrier_direction(x, y)])
        else:
            picture = copy_picture(self.icons[name])
        picture.set_alpha(190)          # slightly see-through until it's placed
        if stats["placed_on"] == "path":
            self.canvas.blit(picture, picture.get_rect(center=(x, y)))
        else:
            self.canvas.blit(picture, picture.get_rect(midbottom=(x, y + 24)))

    def get_wave_text(self):
        """e.g. "Wave 4/50" for the top of the screen ("Wave 0/50" before the first wave)."""
        return "Wave " + str(self.waves.wave_number) + "/" + str(self.waves.total())

    def draw_waves(self, can_hover):
        """The wave button (with the countdown and early bonus), a big banner when a wave starts, and the
        "wave complete" message."""
        if self.can_start_wave() and not self.is_finished():
            if self.waves.wave_number == 0:
                self.wave_button.text = "Start Wave"
            else:
                self.wave_button.text = "Next Wave"
            self.wave_button.draw(self.canvas, can_hover=can_hover)
            if self.next_wave_timer is not None:
                seconds = math.ceil(self.next_wave_timer / FPS)
                above = (self.wave_button.rect.centerx, self.wave_button.rect.y - 32)
                draw_pixel_text(self.canvas, "Next wave in " + str(seconds), 20, WHITE, (above[0], above[1] - 12))
                draw_pixel_text(self.canvas, "Call early +" + str(seconds * EARLY_BONUS_PER_SECOND), 20, YELLOW,
                                (above[0], above[1] + 10))
                # A bar that empties as the countdown runs out
                left = self.next_wave_timer / WAVE_COUNTDOWN
                rect = self.wave_button.rect
                draw_rect(self.canvas, (22, 14, 30), (rect.x, rect.bottom + 2, rect.width, 6))
                draw_rect(self.canvas, YELLOW, (rect.x, rect.bottom + 2, int(rect.width * left), 6))
        if self.waves.banner_timer > 0:
            # A dark ribbon slides open across the screen, with the wave number on it
            opened = min(1, self.banner_frame / 12)
            if self.waves.banner_timer < 20:
                opened = self.waves.banner_timer / 20
            height = int(110 * opened)
            fill_see_through(self.canvas, (10, 5, 20, 190), (0, 150 - height // 2, WIDTH, max(height, 1)))
            draw_line(self.canvas, SHOCKWAVE_COLOUR, (0, 150 - height // 2), (WIDTH, 150 - height // 2), 3)
            draw_line(self.canvas, SHOCKWAVE_COLOUR, (0, 150 + height // 2), (WIDTH, 150 + height // 2), 3)
            if opened > 0.8:
                draw_pixel_text(self.canvas, "WAVE " + str(self.waves.wave_number), 72, WHITE, (WIDTH // 2, 135))
                special = self.waves.get_special()
                if special != "":
                    draw_pixel_text(self.canvas, special + "!", 32, YELLOW, (WIDTH // 2, 182))
        if self.income_message_timer > 0:
            draw_pixel_text(self.canvas, self.income_message, 36, YELLOW, (WIDTH // 2, 150))

    def draw_speed_button(self, can_hover):
        """The fast forward button, with the speed it's on above it (e.g. "x2")."""
        self.speed_button.draw(self.canvas, can_hover=can_hover)
        speed_text = "x" + str(GAME_SPEEDS[self.speed_number])
        text_x = self.speed_button.rect.centerx         # just above the speed button
        text_y = self.speed_button.rect.top - 14
        draw_outlined_text(self.canvas, speed_text, 30, WHITE, (text_x, text_y))

    def draw_test_buttons(self, can_hover):
        """Testing only (dev_mode.py): the row of spawn-a-monster buttons."""
        for name in self.spawn_buttons:
            self.spawn_buttons[name].draw(self.canvas, can_hover=can_hover)

    # ----- Saving and achievements -----
    def load_save(self):
        """Loads the achievements, best waves, coins, things bought in the Store and the loadout from SAVE_FILE.
        Validation: a missing, broken or edited file just gives a fresh save instead of crashing."""
        data = {"achievements": [], "best_waves": {}, "coins": 0, "owned": [], "loadout": list(DEFAULT_LOADOUT),
                "slots": {}, "history": [], "hide_tutorial_prompt": False, "map_layout": MAP_LAYOUT}
        try:
            with open(SAVE_FILE, "r") as file:
                loaded = json.load(file)
        except (OSError, ValueError):
            return data
        if not isinstance(loaded, dict):
            return data
        if "achievements" in loaded and isinstance(loaded["achievements"], list):
            for name in loaded["achievements"]:
                if isinstance(name, str):
                    data["achievements"].append(name)
        if "best_waves" in loaded and isinstance(loaded["best_waves"], dict):
            for key in loaded["best_waves"]:
                if isinstance(loaded["best_waves"][key], int):
                    data["best_waves"][key] = loaded["best_waves"][key]
        # Change 150: coins (a whole number, not negative), what has been bought (only real Store items) and
        # the loadout (checked by is_valid_loadout - if it isn't valid, the default one is used)
        if "coins" in loaded and isinstance(loaded["coins"], int) and loaded["coins"] >= 0:
            data["coins"] = loaded["coins"]
        if "owned" in loaded and isinstance(loaded["owned"], list):
            for name in loaded["owned"]:
                if name in SHOP_ITEMS and name not in data["owned"]:
                    data["owned"].append(name)
        if "loadout" in loaded and self.is_valid_loadout(loaded["loadout"], data["owned"]):
            data["loadout"] = loaded["loadout"]
        if loaded.get("hide_tutorial_prompt") is True:
            data["hide_tutorial_prompt"] = True
        if "history" in loaded and isinstance(loaded["history"], list):
            for entry in loaded["history"]:
                if self.is_valid_history_entry(entry) and len(data["history"]) < HISTORY_LENGTH:
                    data["history"].append(entry)
        # Change 174: the saved games - 3 slots for each map; any slot that isn't a valid saved game is emptied
        # (change 186: and games saved on an older version of the maps are thrown away - the maps moved, so the
        # towers in them would be in the wrong places)
        if loaded.get("map_layout") == MAP_LAYOUT and "slots" in loaded and isinstance(loaded["slots"], dict):
            for key in loaded["slots"]:
                slots = loaded["slots"][key]
                if key in ["0", "1", "2"] and isinstance(slots, list) and len(slots) == SAVE_SLOTS:
                    checked = []
                    for slot in slots:
                        if slot is not None and self.is_valid_slot(slot):
                            checked.append(slot)
                        else:
                            checked.append(None)
                    data["slots"][key] = checked
        return data

    def is_valid_loadout(self, loadout, owned):
        """Validation for a loadout: a list of exactly TOWER_SLOTS different towers, each one either a normal
        tower or something bought in the Store (owned). Spikes and the Barrier aren't in it - they are always
        added (FIXED_LOADOUT)."""
        if not isinstance(loadout, list) or len(loadout) != TOWER_SLOTS:
            return False
        for name in loadout:
            if not isinstance(name, str):
                return False
            if name not in DEFAULT_LOADOUT and name not in owned:
                return False
            if loadout.count(name) > 1:
                return False                # the same tower twice
        return True

    def get_owned_towers(self):
        """Every tower the player can put in their loadout: the normal ones and the ones bought in the Store."""
        towers = list(DEFAULT_LOADOUT)
        for name in self.save_data["owned"]:
            towers.append(name)
        return towers

    def get_menu_order(self):
        """The cards in the build menu, in order (keys 1-8): the loadout, then Spikes and the Barrier."""
        return self.save_data["loadout"] + FIXED_LOADOUT

    def record_history(self):
        """Change 175: remembers this game at the top of the list of the last HISTORY_LENGTH games."""
        if self.player_won():
            result = "Won"
        else:
            result = "Lost"
        entry = {"result": result, "map": self.selected_map, "difficulty": self.selected_difficulty,
                 "mode": self.selected_mode, "wave": self.waves.wave_number, "seconds": self.stats["frames"] // FPS,
                 "spent": int(self.stats["crystals_spent"]), "earned": int(self.stats["crystals_earned"]),
                 "defeated": int(self.stats["defeated"]), "stars": self.get_stars()}
        history = [entry]
        for old in self.save_data["history"]:
            if len(history) < HISTORY_LENGTH:
                history.append(old)
        self.save_data["history"] = history

    def is_valid_history_entry(self, entry):
        """Validation for one game read from the save file."""
        if not isinstance(entry, dict):
            return False
        if entry.get("result") not in ["Won", "Lost"] or entry.get("difficulty") not in DIFFICULTIES:
            return False
        if entry.get("mode") not in GAME_MODES or entry.get("map") not in [0, 1, 2]:
            return False
        for key in ["wave", "seconds", "spent", "earned", "defeated", "stars"]:
            if not isinstance(entry.get(key), int) or entry[key] < 0:
                return False
        return entry["stars"] <= 3

    def draw_history(self):
        """The last 10 games (change 175): result, map, difficulty, how far, time, crystals spent and earned,
        monsters defeated and stars. The newest is at the top."""
        self.canvas.blit(self.menu_background, (0, 0))
        fill_see_through(self.canvas, (0, 0, 0, 140))
        draw_pixel_text(self.canvas, "GAME HISTORY", 56, YELLOW, (WIDTH // 2, 50))
        names = ["Night Meadow", "Dusty Dunes", "Frozen Falls"]
        columns = [("Result", 90), ("Map", 215), ("Level", 345), ("Wave", 440), ("Time", 530), ("Spent", 630),
                   ("Earned", 740), ("Defeated", 850), ("Stars", 960)]
        panel = pygame.Rect(60, 95, 1160, 480)
        draw_pixel_panel(self.canvas, panel, (20, 14, 34, 235))
        for title, x in columns:
            draw_pixel_text(self.canvas, title, 20, (200, 200, 230), (x + 60, 122))
        history = self.save_data["history"]
        if len(history) == 0:
            draw_pixel_text(self.canvas, "No games yet - go and play one!", 28, WHITE, (WIDTH // 2, 330))
        for number in range(len(history)):
            entry = history[number]
            y = 160 + number * 40
            if number % 2 == 0:
                fill_see_through(self.canvas, (255, 255, 255, 18), (panel.x + 10, y - 18, panel.width - 20, 36))
            if entry["result"] == "Won":
                colour = (120, 255, 130)
            else:
                colour = (255, 110, 100)
            minutes = entry["seconds"] // 60
            time_text = str(minutes) + ":" + str(entry["seconds"] % 60).zfill(2)
            values = [entry["result"], names[entry["map"]], entry["difficulty"] + " " + entry["mode"].replace("vs AI", "AI"),
                      str(entry["wave"]) + "/" + str(get_wave_total(entry["difficulty"])), time_text, str(entry["spent"]),
                      str(entry["earned"]), str(entry["defeated"]), str(entry["stars"]) + "/3"]
            for column in range(len(columns)):
                if column == 0:
                    text_colour = colour
                else:
                    text_colour = WHITE
                draw_pixel_text(self.canvas, values[column], 20, text_colour, (columns[column][1] + 60, y))
        self.back_button.draw(self.canvas, can_hover=not self.show_quit_popup)

    def award_coins(self):
        """At the end of a game: COINS_PER_WAVE for every wave got through, plus COINS_WIN_BONUS for winning.
        Saved straight away, and shown on the results screen (coins_earned)."""
        waves_done = self.last_paid_wave
        self.coins_earned = waves_done * COINS_PER_WAVE
        if self.player_won():
            self.coins_earned = self.coins_earned + COINS_WIN_BONUS
        self.save_data["coins"] = self.save_data["coins"] + self.coins_earned
        self.record_history()
        self.save()

    def save(self):
        try:
            with open(SAVE_FILE, "w") as file:
                json.dump(self.save_data, file, indent=2)
        except OSError:
            pass                        # can't save (e.g. read-only folder) - the game carries on anyway

    def unlock(self, achievement_id):
        """Unlocks an achievement (once ever): saves it, shows a pop-up and plays a fanfare."""
        if achievement_id in self.save_data["achievements"]:
            return
        for achievement in ACHIEVEMENTS:
            if achievement[0] == achievement_id:
                self.save_data["achievements"].append(achievement_id)
                self.save()
                self.toasts.append(Toast("Achievement: " + achievement[1], achievement[2], self.trophy_icon))
                self.play_sound("achievement")

    # ----- Game feel -----
    def reset_extras(self):
        """Everything for the game feel, hero powers and stats, back to the start (a new game)."""
        self.stats = {"defeated": 0, "crystals_earned": 0, "damage": 0, "health_lost": 0, "frames": 0,
                      "crystals_spent": 0,
                      "best_combo": 0}
        self.next_wave_timer = None     # frames until the next wave starts by itself (None = not counting)
        self.wave_start_health = START_HEALTH
        self.shake = 0                  # how strong the screen shake is now
        self.red_flash = 0              # frames left of the red edges (lost health)
        self.blue_flash = 0             # frames left of the blue edges (Frost Nova)
        self.combo = 0
        self.combo_timer = 0
        self.combo_pop = 0
        self.preview_alpha = 255        # how solid the next-wave panel is (it fades when towers are under it)
        self.bounty_timer = 0
        self.aiming = False             # True while choosing where the meteor lands
        self.meteors = []
        self.messages = []              # floating writing drawn on top of everything (not on the map)
        self.ambient = []
        self.shown_health = START_HEALTH        # the health bar slides down to the real health
        self.shown_crystals = 0                 # the crystal counter rolls up/down to the real number
        self.crystal_glow = 0
        self.banner_frame = 0
        self.boss_warning = 0           # frames left of "A BOSS APPROACHES!"
        self.boss_defeated_timer = 0
        self.help_timer = 8 * FPS       # "Press H" shows for the first 8 seconds of a game
        self.heartbeat_timer = 0
        self.end_timer = 0              # frames since the game ended (for the results screen animation)
        self.result_saved = False
        self.coins_earned = 0           # coins earned in this game (shown on the results screen)
        self.new_best = False
        self.victory = False
        self.paused = False
        self.show_damage = True
        for ability in self.abilities:
            ability.reset()             # ready, with all its uses back

    def play_sound(self, name):
        if self.sound_on:
            self.sounds.play(name)

    def add_shake(self, amount):
        if amount > self.shake:
            self.shake = amount

    # ----- Things that happen in the battle (Board calls these) -----
    def monster_hit(self, board, monster, damage, tower):
        """A tower hit a monster: damage number and sparks (only on the side being shown)."""
        if board is self.player:
            self.stats["damage"] = self.stats["damage"] + damage
        if board is not self.get_shown_board():
            return
        centre = monster.get_body_centre()
        colour = tower.stats["shot_colour"]
        board.burst(centre[0], centre[1], [colour, WHITE], 4, 3, 4, 12)
        if self.show_damage and damage >= 1:
            size = 20 + int(min(damage, 60) / 3)
            if tower.kind == "Standard":
                colour = WHITE
            x = centre[0] + random.uniform(-10, 10)
            board.texts.append(FloatingText(x, centre[1] - 20, str(int(damage)), colour, size, 40))

    def tower_fired(self, board, tower):
        if board is self.player and not self.watching_ai:
            self.play_sound("shoot_" + tower.kind)

    def monster_defeated(self, board, monster):
        """A monster was defeated: goo, a fading ghost, "+crystals", a sound, and stats / achievements."""
        reward = get_reward(monster, self.selected_difficulty)
        if board is self.player:
            if self.bounty_timer > 0:
                board.crystals = board.crystals + reward     # Bounty: double crystals
                reward = reward * 2
            self.stats["defeated"] = self.stats["defeated"] + 1
            self.stats["crystals_earned"] = self.stats["crystals_earned"] + reward
            self.combo = self.combo + 1
            self.combo_timer = COMBO_TIME
            self.combo_pop = 10
            if self.combo > self.stats["best_combo"]:
                self.stats["best_combo"] = self.combo
            self.unlock("monster_mash")
            if self.stats["defeated"] >= 100:
                self.unlock("pest_control")
            if self.combo >= 10:
                self.unlock("mayhem")
            if monster.kind == "Boss":
                self.unlock("giant_slayer")
        if board is not self.get_shown_board():
            return
        feet_x = monster.x
        feet_y = monster.y + MONSTER_FEET_OFFSET - monster.fly_height
        centre = monster.get_body_centre()
        board.ghosts.append(DeathGhost(monster.get_shown_picture(), feet_x, feet_y))
        count = int(14 * monster.size)
        board.burst(centre[0], centre[1], get_monster_colours(monster), count, 5 * monster.size, 5, 30, 0.25)
        if board is self.player:
            if self.bounty_timer > 0:
                colour = (255, 240, 120)
            else:
                colour = YELLOW
            board.texts.append(FloatingText(centre[0], centre[1] - 30, "+" + str(reward), colour, 26, 60))
            self.play_sound("pop")
            self.play_sound("coin")
        if monster.kind == "Boss":
            board.burst(centre[0], centre[1], [WHITE, YELLOW, SHOCKWAVE_COLOUR], 80, 10, 7, 60, 0.15)
            board.rings.append(Ring(centre[0], centre[1], 200, WHITE, 30, 6))
            self.add_shake(16)
            self.boss_defeated_timer = 150
            self.play_sound("boom")

    def monster_escaped(self, board, monster):
        """A monster got through the exit portal: red flash, shake, a sound and "-10" by the portal."""
        if board is not self.player:
            return
        damage = get_exit_damage(monster)
        self.stats["health_lost"] = self.stats["health_lost"] + damage
        if self.watching_ai:
            return
        self.add_shake(6 + damage // 5)
        self.red_flash = 30
        self.play_sound("hurt")
        board.texts.append(FloatingText(monster.x, monster.y - 30, "-" + str(damage), HEALTH_RED, 34, 70))

    def boss_slammed(self, board, monster):
        if board is not self.get_shown_board():
            return
        x = monster.x
        y = monster.y + MONSTER_FEET_OFFSET
        board.burst(x, y, [(150, 130, 110), (110, 95, 80), SHOCKWAVE_COLOUR], 30, 6, 6, 30, 0.1)
        self.add_shake(10)
        self.play_sound("slam")

    def boss_arrived(self, board, monster):
        if board is self.player and not self.watching_ai:
            self.boss_warning = 180
            self.add_shake(5)
            self.play_sound("roar")

    # ----- Waves, updating and the end of the game -----
    def get_next_wave_counts(self):
        """How many of each monster are in the next wave (times the difficulty), as a list of (name, count).
        An empty list if there are no more waves."""
        counts = []
        if not self.waves.has_more_waves():
            return counts
        wave = self.waves.wave_list[self.waves.wave_number]
        multiplier = get_wave_multiplier(self.waves.wave_number + 1, self.waves.multiplier)
        for column in range(len(WAVE_MONSTER_ORDER)):
            name = WAVE_MONSTER_ORDER[column]
            count = wave[column]
            if name != "Boss":
                count = int(count * multiplier + 0.5)
            if count > 0:
                counts.append((name, count))
        return counts

    def update_music(self):
        """The music plays (on every screen after the loading screen) while Music is switched on."""
        playing = (self.music_on and self.state != "loading" and self.state != "fading"
                   and self.intro.done)        # change 243: the music starts after the intro
        self.sounds.set_music(playing)
        wave_layers = 0
        support_layers = 0
        if self.state == "playing":
            wave_layers = min(len(self.sounds.layer_parts), self.waves.wave_number // WAVES_PER_MUSIC_LEVEL)
            support_layers = self.get_support_music_level()
        self.sounds.set_music_layers(wave_layers, support_layers)
        self.sounds.fade_music_layers()

    def get_support_music_level(self):
        """Change 176: how many layers of the Support tower's own music play. 0 if the player has no Support
        tower; 1 with one (the chime), then one more layer for every upgrade on the most upgraded Support tower
        (so up to 5 layers - faster, fuller and more encouraging each time)."""
        best = -1
        for tower in self.player.towers:
            if tower.kind == "Support" and len(tower.upgrades) > best:
                best = len(tower.upgrades)
        if best < 0:
            return 0
        return min(5, best + 1)

    def update_extras(self):
        """The countdown between waves, hero powers recharging, the meteors, achievements, the effects that
        move in real time, and the end of the game (results screen, saving the best wave)."""
        running = (not self.show_settings and not self.show_quit_popup and self.slot_popup is None
                   and not self.is_finished())
        steps = 0
        if running:
            steps = GAME_SPEEDS[self.speed_number]
        self.stats["frames"] = self.stats["frames"] + steps

        # The countdown to the next wave (only between waves, after the first one)
        if running and self.can_start_wave() and self.waves.wave_number > 0 and self.tutorial is None:
            if self.next_wave_timer is None:
                # The wave has just ended
                self.next_wave_timer = WAVE_COUNTDOWN
                self.play_sound("wave_clear")
                if self.player.health == self.wave_start_health:
                    self.unlock("not_today")
            else:
                self.next_wave_timer = self.next_wave_timer - steps
                if self.next_wave_timer <= 0:
                    self.next_wave_timer = None
                    self.start_wave()

        for ability in self.abilities:
            ability.update(steps)
        if self.bounty_timer > 0:
            self.bounty_timer = max(0, self.bounty_timer - steps)
        if self.combo_timer > 0:
            self.combo_timer = self.combo_timer - steps
            if self.combo_timer <= 0:
                self.combo = 0

        # Meteors fall (in game time, so fast forward makes them fall faster too)
        for step in range(steps):
            still_falling = []
            for meteor in self.meteors:
                if meteor.update():
                    self.meteor_lands(meteor)
                else:
                    position = meteor.get_position()
                    self.player.add_particle(Particle(position[0], position[1], random.uniform(-1, 1),
                                                      random.uniform(-1, 1), random.choice([(255, 200, 60),
                                                      (255, 120, 40), (120, 110, 110)]), 6, 20))
                    still_falling.append(meteor)
            self.meteors = still_falling

        # The next-wave panel fades in or out (in real time, so it works when paused too)
        self.update_preview_fade()
        if self.tutorial is not None and running:
            self.tutorial.update(self)

        # Achievements that are just about how things are now
        if running:
            if self.player.crystals >= 1000:
                self.unlock("hoarder")
            if len(self.player.towers) >= 10:
                self.unlock("architect")
            for tower in self.player.towers:
                if tower.is_fully_upgraded():
                    self.unlock("fully_loaded")
            # Solo: every wave beaten = VICTORY!
            if (self.rival is None and not self.game_over and self.waves.wave_number > 0
                    and not self.waves.has_more_waves() and not self.wave_is_running()):
                self.victory = True

        # Things that move in real time (not faster on fast forward)
        if not self.paused:
            for particle in self.ambient:
                particle.update()
        self.shake = self.shake * SHAKE_FADE
        if self.shake < 0.5:
            self.shake = 0
        if self.red_flash > 0:
            self.red_flash = self.red_flash - 1
        if self.blue_flash > 0:
            self.blue_flash = self.blue_flash - 1
        if self.combo_pop > 0:
            self.combo_pop = self.combo_pop - 1
        if self.boss_warning > 0:
            self.boss_warning = self.boss_warning - 1
        if self.boss_defeated_timer > 0:
            self.boss_defeated_timer = self.boss_defeated_timer - 1
        if self.help_timer > 0:
            self.help_timer = self.help_timer - 1
        self.banner_frame = self.banner_frame + 1
        still_showing = []
        for toast in self.toasts:
            toast.update()
            if not toast.is_finished():
                still_showing.append(toast)
        self.toasts = still_showing
        still_showing = []
        for message in self.messages:
            message.update()
            if not message.is_finished():
                still_showing.append(message)
        self.messages = still_showing

        # The health bar and crystal counter slide towards the real numbers
        self.shown_health = self.shown_health + (self.player.health - self.shown_health) * 0.08
        if abs(self.shown_health - self.player.health) < 0.3:
            self.shown_health = self.player.health
        if self.player.crystals > self.shown_crystals:
            self.crystal_glow = 12
        difference = self.player.crystals - self.shown_crystals
        if abs(difference) <= 1:
            self.shown_crystals = self.player.crystals
        else:
            self.shown_crystals = self.shown_crystals + difference * 0.2
        if self.crystal_glow > 0:
            self.crystal_glow = self.crystal_glow - 1

        # Low health: a heartbeat every second
        if running and self.player.health <= LOW_HEALTH:
            self.heartbeat_timer = self.heartbeat_timer - 1
            if self.heartbeat_timer <= 0:
                self.heartbeat_timer = FPS
                self.play_sound("heartbeat")

        # The game has just ended: save the best wave, play a jingle
        if self.is_finished():
            if self.end_timer == 0:
                if self.tutorial is not None:
                    self.finish_tutorial()  # (the tutorial isn't saved as a game - change 178)
                else:
                    if self.player_won():
                        self.play_sound("win")
                    else:
                        self.play_sound("lose")
                    self.save_best_wave()
                    self.award_coins()          # coins for the Store (change 150)
            self.end_timer = self.end_timer + 1

    def player_won(self):
        return self.victory or self.winner == "player"

    def save_best_wave(self):
        """Remembers the furthest wave reached on this map and difficulty (and whether it is a new best)."""
        if self.result_saved:
            return
        self.result_saved = True
        key = str(self.selected_map) + " " + self.selected_difficulty
        reached = self.waves.wave_number
        if key not in self.save_data["best_waves"] or reached > self.save_data["best_waves"][key]:
            self.new_best = reached > 0
            self.save_data["best_waves"][key] = reached
            self.save()

    # ----- Hero powers and keys -----
    def use_ability(self, number):
        """Uses hero power 0 (Meteor Strike), 1 (Frost Nova) or 2 (Bounty).
        Validation: it must have uses left (change 148) and be ready, otherwise a "nope" sound and a message."""
        ability = self.abilities[number]
        mouse = get_mouse_position()
        if not ability.has_uses_left():
            self.messages.append(FloatingText(mouse[0], mouse[1] - 20, "No uses left this game!", HEALTH_RED, 22, 50))
            self.play_sound("nope")
            return
        if not ability.is_ready():
            self.messages.append(FloatingText(mouse[0], mouse[1] - 20, "Recharging...", (200, 200, 200), 22, 40))
            self.play_sound("nope")
            return
        if number == 0:
            self.aiming = not self.aiming       # now click where the meteor should land
            self.dragging = None
            self.play_sound("pick")
        elif number == 1:
            ability.use()
            for monster in self.player.monsters:
                monster.slow_timer = max(monster.slow_timer, FROST_TIME)
                centre = monster.get_body_centre()
                self.player.burst(centre[0], centre[1], [(150, 220, 255), WHITE, (90, 160, 255)], 10, 4, 5, 30)
            self.blue_flash = 40
            self.play_sound("frost")
        else:
            ability.use()
            self.bounty_timer = BOUNTY_TIME
            self.messages.append(FloatingText(WIDTH // 2, 260, "BOUNTY! Double crystals", YELLOW, 48, 90))
            self.play_sound("bounty")

    def meteor_lands(self, meteor):
        """The meteor explodes: METEOR_DAMAGE to every monster in METEOR_RADIUS (flying ones too)."""
        defeated = 0
        for monster in self.player.monsters:
            if distance_between(monster.x, monster.y, meteor.x, meteor.y) <= METEOR_RADIUS:
                if not monster.just_defeated:
                    monster.take_damage(METEOR_DAMAGE)
                    monster.flash_timer = HIT_FLASH_FRAMES
                    if monster.just_defeated:
                        defeated = defeated + 1
                    centre = monster.get_body_centre()
                    self.player.texts.append(FloatingText(centre[0], centre[1] - 20, str(METEOR_DAMAGE),
                                                          (255, 150, 50), 34, 50))
        self.player.burst(meteor.x, meteor.y, [(255, 220, 90), (255, 130, 40), (200, 60, 30), (90, 80, 80)],
                          90, 9, 7, 45, 0.2)
        self.player.rings.append(Ring(meteor.x, meteor.y, METEOR_RADIUS + 20, (255, 200, 80), 24, 8))
        self.player.rings.append(Ring(meteor.x, meteor.y, METEOR_RADIUS * 2, WHITE, 30, 3))
        self.add_shake(14)
        self.play_sound("boom")
        if defeated >= 5:
            self.unlock("big_bang")

    def get_ability_area(self):
        """The box round the hero power buttons (nothing can be built under it)."""
        first = self.abilities[0].rect
        last = self.abilities[len(self.abilities) - 1].rect
        return pygame.Rect(first.x, first.y, last.right - first.x, first.height)

    def pick_defence(self, name):
        """1-8: picks up that defence (the same as clicking its card) - then click on the map to build it.
        Validation: only defences in the loadout (change 150), and only if it can be afforded."""
        if name not in self.get_menu_order():
            return
        if self.is_tower_limit_reached(name, self.player):
            self.show_tower_limit_message()
            self.play_sound("nope")
            return
        if self.crystals >= TOWER_TYPES[name]["cost"]:
            self.dragging = name
            self.picked_with_mouse = False
            self.selected = None
            self.aiming = False
            self.play_sound("pick")
        else:
            mouse = get_mouse_position()
            self.messages.append(FloatingText(mouse[0], mouse[1] - 20, "Not enough crystals!", HEALTH_RED, 22, 50))
            self.play_sound("nope")

    def aim_meteor(self, pos):
        """A click while aiming the meteor: it falls there (not on the top bar, the menu or the buttons)."""
        area = pygame.Rect(pos[0] - 2, pos[1] - 2, 4, 4)
        if pos[1] < HUD_HEIGHT or self.is_under_buttons(area) or area.colliderect(self.get_ability_area()):
            self.play_sound("nope")
            return
        self.aiming = False
        self.abilities[0].use()
        self.meteors.append(MeteorStrike(pos[0], pos[1], self.meteor_picture))
        self.play_sound("whistle")

    def change_target_mode(self):
        """T: the chosen tower aims at the next kind of monster (First -> Last -> Strongest -> Closest)."""
        tower = self.selected
        if tower not in self.player.towers or tower.stats["damage"] == 0:
            return                          # (Support towers and Crystal Mines don't aim at anything)
        number = TARGET_MODES.index(tower.target_mode)
        tower.target_mode = TARGET_MODES[(number + 1) % len(TARGET_MODES)]
        self.player.texts.append(FloatingText(tower.x, tower.y - 60, "Target: " + tower.target_mode, WHITE, 22, 45))
        self.play_sound("pick")

    # ----- Drawing the extras -----
    def draw_hover_range(self):
        """Pointing at a tower shows its range faintly (without clicking it)."""
        if self.dragging is not None or self.aiming:
            return
        # Change 147: not while a defence is chosen - only the chosen one's range shows, so it's clear which
        # tower the upgrade box is for
        if self.selected is not None:
            return
        mouse = get_mouse_position()
        # Not when the mouse is on something drawn on top of the map (change 140): the chosen tower's box (with the
        # upgrades), the top bar, the side menu or a button - the tower underneath is hidden, so it isn't pointed at
        panel = self.get_panel_rect()
        if panel is not None and panel.collidepoint(mouse):
            return
        if mouse[1] < HUD_HEIGHT or self.is_under_buttons(pygame.Rect(mouse[0], mouse[1], 1, 1)):
            return
        tower = self.get_tower_at(mouse)        # (only the one tower the mouse is on - change 149)
        if tower is not None and tower.get_range() > 0:     # (a Crystal Mine has no range to show)
            if tower is not self.selected:
                radius = int(tower.get_range())
                circle = make_layer(self.canvas, (radius * 2, radius * 2))     # (sharp - change 192)
                draw_circle(circle, (255, 255, 255, 35), (radius, radius), radius)
                draw_circle(circle, (255, 255, 255, 120), (radius, radius), radius, 2)
                self.canvas.blit(circle, (tower.x - radius, tower.y - radius))

    def draw_screen_edges(self):
        """Red edges for a moment when you lose health, blue edges for Frost Nova.
        (Change 146: the red edges no longer stay on and pulse at low health - a tester found it distracting.
        The heartbeat sound still warns you.)"""
        strength = self.red_flash / 30
        if strength > 0:
            self.red_vignette.set_alpha(int(255 * min(strength, 1)))
            self.canvas.blit(self.red_vignette, (0, 0))
        if self.blue_flash > 0:
            self.blue_vignette.set_alpha(int(255 * self.blue_flash / 40))
            self.canvas.blit(self.blue_vignette, (0, 0))

    def draw_target_mode(self):
        """Under the chosen tower: what it aims at, and that T changes it."""
        tower = self.selected
        if tower in self.player.towers and tower.stats["damage"] > 0:
            draw_pixel_text(self.canvas, "Aims at: " + tower.target_mode + "  (T)", 22, WHITE, (tower.x, tower.y + 48))

    def draw_boss_bar(self, board):
        """While a Boss is on the map: a big health bar across the top, with a skull."""
        boss = None
        for monster in board.monsters:
            if monster.kind == "Boss":
                boss = monster
        if boss is None:
            if self.boss_warning > 0 and (self.boss_warning // 15) % 2 == 0:
                draw_pixel_text(self.canvas, "A BOSS APPROACHES!", 56, HEALTH_RED, (WIDTH // 2, 250))
            if self.boss_defeated_timer > 0:
                draw_pixel_text(self.canvas, "BOSS DEFEATED!", 64, YELLOW, (WIDTH // 2, 250))
            return
        if self.boss_warning > 0 and (self.boss_warning // 15) % 2 == 0:
            draw_pixel_text(self.canvas, "A BOSS APPROACHES!", 56, HEALTH_RED, (WIDTH // 2, 250))
        bar = pygame.Rect(WIDTH // 2 - 230, HUD_HEIGHT + 14, 460, 22)
        draw_pixel_panel(self.canvas, bar.inflate(12, 12), (40, 10, 50, 220))
        draw_rect(self.canvas, (60, 20, 70), bar)
        filled = int(bar.width * max(boss.health, 0) / boss.max_health)
        draw_rect(self.canvas, SHOCKWAVE_COLOUR, (bar.x, bar.y, filled, bar.height))
        draw_rect(self.canvas, (230, 190, 255), (bar.x, bar.y, filled, 5))
        self.canvas.blit(self.skull_icon, self.skull_icon.get_rect(center=(bar.x - 26, bar.centery)))
        draw_pixel_text(self.canvas, "BOSS", 22, WHITE, bar.center)

    def draw_abilities(self):
        if self.dragging is not None:
            return                          # change 239: hidden while a defence is being placed
        mouse = get_mouse_position()
        for number in range(len(self.abilities)):
            ability = self.abilities[number]
            selected = number == 0 and self.aiming
            ability.draw(self.canvas, ability.rect.collidepoint(mouse), selected)
            if ability.rect.collidepoint(mouse):
                self.draw_ability_tooltip(ability)

    def draw_ability_tooltip(self, ability):
        """Change 167: a little box above a hero power while the mouse is on it, saying what it does, how long it
        takes to recharge and how many uses are left."""
        lines = [ability.name + "  (" + ability.key_name + ")"] + ABILITY_INFO[ability.name]
        lines.append("Recharge: " + str(ability.cooldown // FPS) + "s   Uses left: " + str(ability.uses_left))
        width = 330
        box = pygame.Rect(ability.rect.x, ability.rect.y - 22 - len(lines) * 24, width, len(lines) * 24 + 12)
        draw_pixel_panel(self.canvas, box, (25, 18, 40, 240))
        y = box.y + 20
        for number in range(len(lines)):
            if number == 0:
                colour = YELLOW
            else:
                colour = WHITE
            draw_pixel_text(self.canvas, lines[number], 21, colour, (box.centerx, y))
            y = y + 24

    def draw_meteor_aim(self):
        """While aiming the meteor: a red target circle follows the mouse."""
        mouse = get_mouse_position()
        draw_range_circle(self.canvas, mouse[0], mouse[1], METEOR_RADIUS, (255, 70, 40))
        draw_line(self.canvas, (255, 70, 40), (mouse[0] - 12, mouse[1]), (mouse[0] + 12, mouse[1]), 2)
        draw_line(self.canvas, (255, 70, 40), (mouse[0], mouse[1] - 12), (mouse[0], mouse[1] + 12), 2)
        draw_pixel_text(self.canvas, "Click to drop the meteor - right click cancels", 20, WHITE,
                        (mouse[0], mouse[1] + METEOR_RADIUS + 16))

    def get_preview_rect(self):
        """Where the next-wave panel goes: just left of the wave button (None when there is no next wave)."""
        if not self.waves.has_more_waves() and not self.wave_is_running():
            return None
        right = self.wave_button.rect.x - 12
        y = HEIGHT - 80
        if TEST_BUTTONS:
            y = SPAWN_BUTTON_Y - 76         # (above the spawn buttons in dev_mode.py)
        return pygame.Rect(right - 400, y, 400, 66)

    def should_fade_preview(self):
        """Change 145: towers can go under the next-wave panel, so it fades to see-through when the player
        needs to see what's under it: the mouse is near it, a defence is being dragged or the meteor aimed,
        or the chosen defence (or its upgrade box) is under it."""
        rect = self.get_preview_rect()
        if rect is None:
            return False
        if self.dragging is not None or self.aiming:
            return True
        mouse = get_mouse_position()
        on_a_button = self.wave_button.rect.collidepoint(mouse) or self.speed_button.rect.collidepoint(mouse)
        if rect.inflate(PREVIEW_FADE_MARGIN * 2, PREVIEW_FADE_MARGIN * 2).collidepoint(mouse) and not on_a_button:
            return True             # (not when on Start Wave - you want to read what's coming before clicking)
        if self.selected is not None:
            spot = pygame.Rect(self.selected.x - BASE_RADIUS, self.selected.y - BASE_RADIUS,
                               BASE_RADIUS * 2, BASE_RADIUS * 2)
            if spot.colliderect(rect):
                return True
            panel = self.get_panel_rect()
            if panel is not None and panel.colliderect(rect):
                return True
        return False

    def update_preview_fade(self):
        """Moves preview_alpha a step towards see-through (PREVIEW_FADED_ALPHA) or solid (255)."""
        if self.should_fade_preview():
            self.preview_alpha = max(PREVIEW_FADED_ALPHA, self.preview_alpha - PREVIEW_FADE_SPEED)
        else:
            self.preview_alpha = min(255, self.preview_alpha + PREVIEW_FADE_SPEED)

    def draw_wave_preview(self):
        """Between waves: what is coming next (a picture and how many of each), with warnings.
        During a wave: how many monsters are left.
        Change 145: it is drawn on its own see-through layer first, so the whole panel can fade (see
        should_fade_preview) - box is where the panel goes on that layer, with room above it for the warning."""
        rect = self.get_preview_rect()
        if rect is None or self.is_finished():
            return
        layer = make_layer(self.canvas, (rect.width, rect.height + 30))     # (sharp - change 192)
        box = pygame.Rect(0, 30, rect.width, rect.height)
        self.draw_preview_contents(layer, box)
        layer.set_alpha(self.preview_alpha)
        self.canvas.blit(layer, (rect.x, rect.y - 30))

    def draw_preview_contents(self, layer, box):
        """The writing and pictures of the next-wave panel, drawn onto its layer."""
        draw_pixel_panel(layer, box, (25, 18, 40, 220))
        if self.wave_is_running():
            left = len(self.waves.queue) + len(self.player.monsters)
            if left == 1:
                words = " monster left"
            else:
                words = " monsters left"
            draw_pixel_text(layer, "Wave " + str(self.waves.wave_number) + ":  " + str(left) + words,
                            24, WHITE, box.center)
            return
        draw_pixel_text(layer, "NEXT", 22, (200, 200, 230), (box.x + 30, box.y + 20))
        draw_pixel_text(layer, str(self.waves.wave_number + 1), 30, WHITE, (box.x + 30, box.y + 44))
        x = box.x + 72
        counts = self.get_next_wave_counts()
        has_flyers = False
        has_boss = False
        for name, count in counts:
            icon = self.preview_icons[name]
            layer.blit(icon, icon.get_rect(midbottom=(x + 22, box.y + 44)))
            draw_pixel_text(layer, "x" + str(count), 22, WHITE, (x + 22, box.y + 54))
            x = x + 54
            if name == "Flyer":
                has_flyers = True
            if name == "Boss":
                has_boss = True
        # Warnings: a Boss next, or Flyers coming soon and not enough towers that can hit the air
        # (change 160: it warns FLYER_WARNING_WAVES waves early, so there's time to get ready)
        warning = ""
        waves_until_flyers = self.get_waves_until_flyers()
        if has_boss:
            warning = "BOSS WAVE!"
        elif waves_until_flyers == 1:
            warning = "Flyers! Build Splash towers"
        elif waves_until_flyers > 1:
            warning = "Flyers in " + str(waves_until_flyers) + " waves - build Splash!"
        if warning != "" and (pygame.time.get_ticks() // 400) % 2 == 0:
            draw_pixel_text(layer, warning, 20, HEALTH_RED, (box.centerx, box.y - 14))

    def get_waves_until_flyers(self):
        """Change 160: how many waves until a wave with more Flyers than the player has towers that can hit the
        air (1 = the next wave), looking FLYER_WARNING_WAVES waves ahead. 0 if there's nothing to worry about."""
        air_towers = 0
        for tower in self.player.towers:
            if "Air" in tower.stats["targets"]:
                air_towers = air_towers + 1
        for ahead in range(1, FLYER_WARNING_WAVES + 1):
            number = self.waves.wave_number + ahead
            if number > self.waves.total():
                break
            wave = self.waves.wave_list[number - 1]
            flyers = 0
            for column in range(len(WAVE_MONSTER_ORDER)):
                if WAVE_MONSTER_ORDER[column] == "Flyer":
                    flyers = wave[column] * get_wave_multiplier(number, self.waves.multiplier)
            if flyers > air_towers:
                return ahead
        return 0

    def draw_combo(self):
        """A combo counter when you defeat 3 or more monsters quickly one after another."""
        if self.combo < 3:
            return
        size = 34 + self.combo_pop * 2
        if self.combo >= 10:
            text = "x" + str(self.combo) + " MAYHEM!"
            colour = (255, 90, 200)
        else:
            text = "x" + str(self.combo) + " COMBO"
            colour = YELLOW
        draw_pixel_text(self.canvas, text, size, colour, (WIDTH // 2 - 90, HEIGHT - 120))

    def draw_cancel_hint(self):
        """Change 206: while a defence is being held, says that a right click cancels it.
        (Change 212: not for a chosen tower - clicking somewhere else closes its box, like before.)"""
        if self.is_finished() or self.watching_ai:
            return
        if self.dragging is not None:
            words = "Click to place  -  RIGHT CLICK to cancel"
        else:
            return                      # (the meteor writes its own "right click cancels" message)
        middle = WIDTH // 2
        if self.menu_open:
            middle = (WIDTH - MENU_WIDTH) // 2
        text = make_pixel_text(words, 30, YELLOW)
        box = pygame.Rect(0, 0, text.get_width() + 36, 40)
        box.center = (middle, HEIGHT - 120)         # just above the next-wave panel
        draw_pixel_panel(self.canvas, box, (22, 16, 40, 235))
        self.canvas.blit(text, text.get_rect(center=box.center))

    def draw_help_card(self):
        """A short reminder at the start of a game that C shows the controls (change 200)."""
        if self.help_timer <= 0:
            return
        alpha = 255
        if self.help_timer < 30:
            alpha = int(255 * self.help_timer / 30)
        draw_pixel_text(self.canvas, "Press C to see the controls", 32, YELLOW,
                        ((WIDTH - MENU_WIDTH) // 2, HUD_HEIGHT + 24), alpha)

    def get_stars(self):
        """0-3 stars: winning gets 1-3 depending on the health left; losing gets 0-2 depending on how far
        through the waves you got."""
        if self.player_won():
            if self.player.health >= 80:
                return 3
            if self.player.health >= 40:
                return 2
            return 1
        return min(2, self.waves.wave_number * 3 // self.waves.total())

    def get_mvp(self):
        """The tower that defeated the most monsters (None if no tower defeated any)."""
        best = None
        for tower in self.player.towers:
            if tower.defeated > 0 and (best is None or tower.defeated > best.defeated):
                best = tower
        return best

    def make_almanac_frames(self):
        """The walking pictures for the Almanac, made smaller once (not every frame)."""
        self.almanac_frames = {}
        for name in MONSTER_TYPES:
            frames = []
            for frame in self.monster_animations[name]["right"]:
                frames.append(fit_picture(frame, 130, 120))
            self.almanac_frames[name] = frames

    def draw_almanac(self):
        """A card for every monster (walking on the spot, with its health, speed and what it does) and every
        defence (with its cost, range, damage and what it hits)."""
        if self.almanac_frames is None:
            self.make_almanac_frames()
        self.canvas.blit(self.menu_background, (0, 0))
        self.canvas.blit(self.dark_shade, (0, 0))
        draw_pixel_text(self.canvas, "MONSTER ALMANAC", 52, YELLOW, (WIDTH // 2, 34))

        x = 22
        for name in MONSTER_TYPES:
            details = MONSTER_TYPES[name]
            card = pygame.Rect(x, 64, 196, 282)
            draw_pixel_panel(self.canvas, card, (40, 28, 60, 230))
            frames = self.almanac_frames[name]
            frame = frames[(self.almanac_timer // 4) % len(frames)]
            self.canvas.blit(frame, frame.get_rect(midbottom=(card.centerx, card.y + 140 - details["fly_height"] // 2)))
            draw_pixel_text(self.canvas, name, 28, WHITE, (card.centerx, card.y + 160))
            # Health and speed as bars (compared with the strongest / fastest monster)
            self.draw_stat_bar(card.x + 14, card.y + 184, "HP", details["health"], 2000, HEALTH_RED)
            self.draw_stat_bar(card.x + 14, card.y + 204, "SPD", details["speed"], 4, (120, 210, 255))
            y = card.y + 228
            for line in wrap_text(MONSTER_NOTES[name], 26):
                text = make_pixel_text(line, 20, (220, 220, 230))     # (pixel writing - change 163)
                self.canvas.blit(text, text.get_rect(center=(card.centerx, y)))
                y = y + 15
            x = x + 206

        x = 25
        for name in MENU_ORDER:
            stats = TOWER_TYPES[name]
            card = pygame.Rect(x, 356, 145, 228)
            draw_pixel_panel(self.canvas, card, (28, 40, 60, 230))
            icon = fit_picture(self.icons[name], 90, 90)
            self.canvas.blit(icon, icon.get_rect(center=(card.centerx, card.y + 55)))
            draw_pixel_text(self.canvas, name, 24, WHITE, (card.centerx, card.y + 112))
            lines = ["Cost " + str(stats["cost"])]
            if stats["range"] > 0:
                lines.append("Range " + str(stats["range"]) + " m")
            if stats["damage"] > 0:
                lines.append("Damage " + str(stats["damage"]))
            lines.append("Hits " + stats["targets"])
            y = card.y + 138
            for line in lines:
                text = make_pixel_text(line, 20, (220, 220, 230))
                self.canvas.blit(text, text.get_rect(center=(card.centerx, y)))
                y = y + 20
            x = x + 155
        self.back_button.draw(self.canvas, can_hover=not self.show_quit_popup)

    def draw_stat_bar(self, x, y, label, value, most, colour):
        """A small labelled bar showing value out of most (used in the Almanac)."""
        draw_pixel_text(self.canvas, label, 20, (200, 200, 220), (x + 16, y + 6))
        draw_rect(self.canvas, (22, 14, 30), (x + 36, y, 130, 12))
        width = int(126 * min(value / most, 1))
        draw_rect(self.canvas, colour, (x + 38, y + 2, width, 8))

    def quit(self):
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
