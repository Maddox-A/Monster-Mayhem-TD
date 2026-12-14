# canvas.py
# Monster Mayhem TD - the drawing layer (change 192): draws the game at the screen's full resolution.
#
# How it works (in short):
#   - All of the game still works in "game pixels": the screen is 1280 x 720 of them (WIDTH x HEIGHT), so the paths,
#     ranges, masks, buttons, settings, tests and save files all mean exactly what they did before.
#   - The real screen is usually bigger (e.g. 1920 x 1080). RENDER_SCALE is how many real pixels one game pixel is
#     (1920 / 1280 = 1.5). It is worked out once, when the window opens (see open_window).
#   - The game draws on a Canvas instead of straight on the screen. A Canvas takes game pixels and draws at
#     RENDER_SCALE on the real screen - so shapes and writing are drawn sharply at full size, not stretched.
#   - Every picture can have a "sharp copy": the same picture made RENDER_SCALE times bigger, straight from its
#     original (big) file or written at the bigger size. The game keeps using the normal picture for its sizes and
#     positions; only the Canvas uses the sharp copy, when it draws the picture.
#   - The mouse is turned back from real pixels into game pixels (screen_to_game).
# On a 1280 x 720 screen (or in a window) RENDER_SCALE is 1, and everything is drawn exactly as it was before.

import weakref
import pygame
from settings import *

render_scale = 1.0          # how many real screen pixels one game pixel is (set by open_window)
screen_offset = (0, 0)      # where the game's picture starts on the real screen (black bars on a non-16:9 screen)


def get_render_scale():
    """RENDER_SCALE: how many real pixels one game pixel is (1.5 on a 1920 x 1080 screen, 1 in a 1280 x 720 window).
    (A function, so other files always get the value it has now.)"""
    return render_scale


def open_window(fullscreen, test_size=None):
    """Opens the game window and works out RENDER_SCALE from the real size of the screen.
    fullscreen: True = fill the whole screen at its own resolution, False = a 1280 x 720 window.
    test_size: (width, height) to pretend the screen is that size (for testing), or None.
    Returns (screen, canvas): the real screen, and the Canvas the game draws on (game pixels)."""
    global render_scale, screen_offset
    if test_size is not None:
        screen = pygame.display.set_mode(test_size)
    elif fullscreen:
        desktop_size = pygame.display.get_desktop_sizes()[0]
        screen = pygame.display.set_mode(desktop_size, pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
    screen_width = screen.get_width()
    screen_height = screen.get_height()
    # The biggest scale that fits the whole game on the screen, keeping its 16:9 shape
    scale = min(screen_width / WIDTH, screen_height / HEIGHT)
    if scale <= 0:
        scale = 1.0                     # validation: a strange screen size - just draw at normal size
    canvas_width = min(round(WIDTH * scale), screen_width)
    canvas_height = min(round(HEIGHT * scale), screen_height)
    # A screen that isn't 16:9 gets black bars at the sides (or top and bottom), with the game in the middle
    left = (screen_width - canvas_width) // 2
    top = (screen_height - canvas_height) // 2
    render_scale = canvas_width / WIDTH
    screen_offset = (left, top)
    screen.fill(BLACK)
    if canvas_width == screen_width and canvas_height == screen_height:
        canvas = Canvas((WIDTH, HEIGHT), screen)        # a 16:9 screen: the game fills all of it
    else:
        # the part of the screen between the black bars (a "subsurface" - drawing on it draws on the screen)
        canvas = Canvas((WIDTH, HEIGHT), screen.subsurface(pygame.Rect(left, top, canvas_width, canvas_height)))
    return screen, canvas


# ---------- Turning game pixels into real pixels (and back) ----------

def scale_width(width):
    """A line thickness or corner roundness -> real pixels. 0 stays 0 (it means "filled" / "square corners"),
    anything else is at least 1 pixel."""
    if width <= 0:
        return 0
    return max(1, round(width * render_scale))


def scale_point(point):
    """A point (x, y) in game pixels -> real pixels."""
    return (round(point[0] * render_scale), round(point[1] * render_scale))


def scale_rect(rect):
    """A rectangle in game pixels -> real pixels. Its four edges are scaled (not its x and width separately), so
    boxes that touch in the game still touch exactly on the screen, with no gaps or overlaps."""
    rect = pygame.Rect(rect)
    left = round(rect.left * render_scale)
    top = round(rect.top * render_scale)
    right = round(rect.right * render_scale)
    bottom = round(rect.bottom * render_scale)
    return pygame.Rect(left, top, right - left, bottom - top)


def screen_to_game(x, y):
    """A position on the real screen (e.g. where the mouse is) -> game pixels (0-1280 across, 0-720 down).
    Takes off the black bar at the side or top, then divides by RENDER_SCALE."""
    game_x = int((x - screen_offset[0]) / render_scale)
    game_y = int((y - screen_offset[1]) / render_scale)
    return (game_x, game_y)


def convert_mouse_event(event):
    """A mouse click or movement from pygame has its position in real screen pixels: this gives back the same event
    with its position in game pixels, so all the click code keeps working in game pixels.
    Other events (keys and so on) are given back unchanged."""
    if render_scale == 1 and screen_offset == (0, 0):
        return event                    # a 1280 x 720 window: nothing to change
    if event.type != pygame.MOUSEBUTTONDOWN and event.type != pygame.MOUSEBUTTONUP and event.type != pygame.MOUSEMOTION:
        return event
    details = dict(event.dict)
    details["pos"] = screen_to_game(event.pos[0], event.pos[1])
    if "rel" in details:
        details["rel"] = (int(event.rel[0] / render_scale), int(event.rel[1] / render_scale))
    return pygame.event.Event(event.type, details)


# ---------- Sharp copies of pictures ----------
# A dictionary from each picture to its sharp copy. It is a "weak" dictionary: when the game has finished with a
# picture (nothing uses it any more), its sharp copy is forgotten automatically, so it can't fill up the memory.
sharp_pictures = weakref.WeakKeyDictionary()


def set_sharp(picture, sharp):
    """Remembers sharp (the picture made RENDER_SCALE times bigger, from the original file or drawn at the bigger
    size) as picture's sharp copy. Returns picture, so it can be used like: image = set_sharp(image, big_image)."""
    if render_scale != 1:
        sharp_pictures[picture] = sharp
    return picture


def get_sharp(picture):
    """The picture's sharp copy, for drawing it at RENDER_SCALE. If it hasn't got one, one is made by making each
    pixel bigger (no smoothing, so pixel art stays crisp) and kept, so it is only made once."""
    if render_scale == 1:
        return picture
    sharp = sharp_pictures.get(picture)
    if sharp is not None:
        return sharp
    sharp = make_bigger_copy(picture)
    sharp_pictures[picture] = sharp
    return sharp


def make_bigger_copy(picture):
    """A copy of a picture RENDER_SCALE times bigger, with hard-edged pixels (for pictures with no sharp copy)."""
    width = max(1, round(picture.get_width() * render_scale))
    height = max(1, round(picture.get_height() * render_scale))
    return pygame.transform.scale(picture, (width, height))


def get_sharp_size(size):
    """A picture size (width, height) in game pixels -> the size of its sharp copy."""
    return (max(1, round(size[0] * render_scale)), max(1, round(size[1] * render_scale)))


def make_sharp_from_file(image, size, smooth=False):
    """The sharp copy of a picture loaded from a file. image: the whole picture as loaded (full size).
    size: how big the game draws it (game pixels). Shrinking a big picture uses smoothscale (clean and sharp);
    making a small picture bigger keeps hard-edged pixels (so pixel art stays crisp, not blurry) - unless smooth is
    True (a painted picture like a map, which looks better made bigger smoothly than with uneven blocky pixels)."""
    sharp_size = get_sharp_size(size)
    if smooth or (image.get_width() >= sharp_size[0] and image.get_height() >= sharp_size[1]):
        return pygame.transform.smoothscale(image, sharp_size)
    return pygame.transform.scale(image, sharp_size)


def copy_see_through(picture, sharp):
    """Makes the sharp copy just as see-through as the picture (e.g. a picture that is fading out).
    A solid picture (no see-through pixels, like a map) is put back with set_alpha(None), not 255: pygame draws a
    solid picture with an alpha of 255 the slow way (working out every pixel's see-through-ness)."""
    alpha = picture.get_alpha()
    if alpha is None:
        alpha = 255
    current = sharp.get_alpha()
    if alpha < 255:
        if current != alpha:
            sharp.set_alpha(alpha)
    elif current is not None and current < 255:
        if sharp.get_masks()[3] != 0:
            sharp.set_alpha(255)        # it has see-through pixels of its own (an alpha channel)
        else:
            sharp.set_alpha(None)       # a solid picture


def copy_picture(picture):
    """A copy of a picture (and of its sharp copy), e.g. to make the copy see-through without changing the original."""
    copy = picture.copy()
    if render_scale != 1:
        set_sharp(copy, get_sharp(picture).copy())
    return copy


def flip_picture(picture):
    """A mirror image (flipped left to right) of a picture and its sharp copy."""
    flipped = pygame.transform.flip(picture, True, False)
    if render_scale != 1:
        set_sharp(flipped, pygame.transform.flip(get_sharp(picture), True, False))
    return flipped


def resize_picture(picture, size, smooth=False):
    """A picture (and its sharp copy) made a different size. smooth: True = smoothscale (photos and drawings),
    False = hard-edged pixels (pixel art)."""
    size = (max(1, int(size[0])), max(1, int(size[1])))
    if smooth:
        resized = pygame.transform.smoothscale(picture, size)
    else:
        resized = pygame.transform.scale(picture, size)
    if render_scale != 1:
        sharp = get_sharp(picture)
        if smooth:
            set_sharp(resized, pygame.transform.smoothscale(sharp, get_sharp_size(size)))
        else:
            set_sharp(resized, pygame.transform.scale(sharp, get_sharp_size(size)))
    return resized


def crop_picture(picture, area):
    """A copy of just one part (area, a Rect in game pixels) of a picture and its sharp copy."""
    cropped = picture.subsurface(area).copy()
    if render_scale != 1:
        sharp = get_sharp(picture)
        sharp_area = scale_rect(area).clip(sharp.get_rect())
        set_sharp(cropped, sharp.subsurface(sharp_area).copy())
    return cropped


class TurnedPicture:
    """Draws a picture turned round to any angle (like a tower's gun). Turning a picture is slow (and on a 1920 x 1080
    screen the picture turned is 1.5 times bigger), so for each picture it draws (e.g. the gun and the firing gun) it
    remembers the last turned picture, and only turns it again when the angle (to the nearest degree) has changed.
    Each tower has its own."""

    def __init__(self):
        self.remembered = {}        # picture -> (angle, drawn sharp?, the turned picture)

    def draw(self, surface, picture, angle, centre):
        """Draws picture turned by angle (degrees, anticlockwise) with its middle at centre (game pixels).
        On the Canvas only the sharp copy is turned."""
        whole_angle = round(angle) % 360
        sharp = isinstance(surface, Canvas) and render_scale != 1
        last = self.remembered.get(picture)
        if last is not None and last[0] == whole_angle and last[1] == sharp:
            turned = last[2]
        else:
            if sharp:
                turned = pygame.transform.rotate(get_sharp(picture), whole_angle)
            else:
                turned = pygame.transform.rotate(picture, whole_angle)
            self.remembered[picture] = (whole_angle, sharp, turned)
        if sharp:
            surface.sharp.blit(turned, turned.get_rect(center=scale_point(centre)))
        else:
            surface.blit(turned, turned.get_rect(center=(int(centre[0]), int(centre[1]))))


# ---------- The Canvas ----------

class Canvas:
    """Something to draw on, measured in game pixels, that really draws at RENDER_SCALE.
    The game screen is a Canvas 1280 x 720 game pixels big (on a 1920 x 1080 screen it is really 1920 x 1080).
    A smaller Canvas is used as a see-through "layer" that is drawn on first and then put on the screen in one go
    (e.g. the next-wave panel, which fades as a whole).
    It has the same methods as a pygame Surface that the game uses (blit, fill, get_rect, set_alpha...), so the
    drawing code works on it unchanged; pygame.draw is done with draw_rect, draw_line... below."""

    def __init__(self, size, surface=None):
        """size: (width, height) in game pixels. surface: the real surface to draw on (RENDER_SCALE times bigger),
        or None to make a new see-through one."""
        self.width = size[0]
        self.height = size[1]
        if surface is None:
            surface = pygame.Surface(get_sharp_size(size), pygame.SRCALPHA)
        self.sharp = surface            # the real pixels

    def get_width(self):
        return self.width

    def get_height(self):
        return self.height

    def get_size(self):
        return (self.width, self.height)

    def get_rect(self, **position):
        """A Rect the size of the canvas (game pixels), e.g. get_rect(center=(640, 360))."""
        rect = pygame.Rect(0, 0, self.width, self.height)
        for name in position:
            setattr(rect, name, position[name])
        return rect

    def blit(self, picture, position, area=None, special_flags=0, line_up="centre"):
        """Draws a picture with its top left corner at position (game pixels, or a Rect). The picture's sharp copy is
        drawn where the normal picture would be, and just as see-through as the normal picture.
        Writing drawn at a bigger size can be a pixel or two wider or narrower than exactly RENDER_SCALE times, so
        line_up says how to line it up across: "centre" (its middle where the normal picture's middle is), "left"
        (for writing lined up on its left edge, like a list) or "right" (lined up on its right edge)."""
        if isinstance(position, pygame.Rect):
            x = position.x
            y = position.y
        else:
            x = position[0]
            y = position[1]
        if render_scale == 1:
            if isinstance(picture, Canvas):
                picture = picture.sharp
            return self.sharp.blit(picture, (x, y), area, special_flags)
        if isinstance(picture, Canvas):
            sharp = picture.sharp
            width = picture.width
            height = picture.height
        else:
            sharp = get_sharp(picture)
            copy_see_through(picture, sharp)
            width = picture.get_width()
            height = picture.get_height()
        sharp_area = None
        if area is not None:
            sharp_area = scale_rect(area)
            width = pygame.Rect(area).width
            height = pygame.Rect(area).height
            left = round(x * render_scale)
            top = round(y * render_scale)
        else:
            if line_up == "left":
                left = round(x * render_scale)
            elif line_up == "right":
                left = round((x + width) * render_scale) - sharp.get_width()
            else:
                left = round((x + width / 2) * render_scale - sharp.get_width() / 2)
            top = round((y + height / 2) * render_scale - sharp.get_height() / 2)
        self.sharp.blit(sharp, (left, top), sharp_area, special_flags)
        return pygame.Rect(x, y, width, height)

    def fill(self, colour, rect=None):
        """Fills the canvas (or just rect, in game pixels) with one colour."""
        if rect is None:
            self.sharp.fill(colour)
        else:
            self.sharp.fill(colour, scale_rect(rect))

    def get_at(self, point):
        """The colour at a point (game pixels) - used by the tests."""
        return self.sharp.get_at(scale_point(point))

    def set_alpha(self, alpha):
        """How see-through the whole canvas is when it is drawn on something else (255 = solid, 0 = invisible)."""
        self.sharp.set_alpha(alpha)

    def get_alpha(self):
        return self.sharp.get_alpha()

    def copy(self):
        """A copy of what is on the canvas now (e.g. the old screen, which fades out when the screen changes)."""
        return Canvas((self.width, self.height), self.sharp.copy())

    def scroll(self, dx, dy):
        """Moves everything on the canvas by (dx, dy) game pixels (the screen shake)."""
        self.sharp.scroll(round(dx * render_scale), round(dy * render_scale))


def make_layer(surface, size):
    """A new see-through layer, size (width, height) game pixels, to draw on and then put on surface. It is a Canvas
    if surface is a Canvas (so it is drawn sharply too), otherwise a normal pygame Surface."""
    if isinstance(surface, Canvas):
        return Canvas(size)
    return pygame.Surface((max(1, int(size[0])), max(1, int(size[1]))), pygame.SRCALPHA)


# ---------- Drawing shapes (instead of pygame.draw) ----------
# Each one works on a normal pygame Surface exactly like pygame.draw does, and on a Canvas it turns the game pixels
# into real pixels first, so the shape is drawn sharply at full size.

def draw_rect(surface, colour, rect, width=0, border_radius=0):
    """Like pygame.draw.rect."""
    if isinstance(surface, Canvas):
        if render_scale == 1:
            return pygame.draw.rect(surface.sharp, colour, rect, width, border_radius)
        return pygame.draw.rect(surface.sharp, colour, scale_rect(rect), scale_width(width), scale_width(border_radius))
    return pygame.draw.rect(surface, colour, rect, width, border_radius)


def draw_line(surface, colour, start, end, width=1):
    """Like pygame.draw.line."""
    if isinstance(surface, Canvas):
        if render_scale == 1:
            return pygame.draw.line(surface.sharp, colour, start, end, width)
        return pygame.draw.line(surface.sharp, colour, scale_point(start), scale_point(end), scale_width(width))
    return pygame.draw.line(surface, colour, start, end, width)


def draw_circle(surface, colour, centre, radius, width=0):
    """Like pygame.draw.circle."""
    if isinstance(surface, Canvas):
        if render_scale == 1:
            return pygame.draw.circle(surface.sharp, colour, centre, radius, width)
        return pygame.draw.circle(surface.sharp, colour, scale_point(centre), round(radius * render_scale),
                                  scale_width(width))
    return pygame.draw.circle(surface, colour, centre, radius, width)


def draw_ellipse(surface, colour, rect, width=0):
    """Like pygame.draw.ellipse."""
    if isinstance(surface, Canvas):
        if render_scale == 1:
            return pygame.draw.ellipse(surface.sharp, colour, rect, width)
        return pygame.draw.ellipse(surface.sharp, colour, scale_rect(rect), scale_width(width))
    return pygame.draw.ellipse(surface, colour, rect, width)


see_through_boxes = {}     # (width, height) -> [the box, the colour it is filled with now]


def fill_see_through(surface, colour, rect=None):
    """Covers rect (or the whole surface) with a see-through colour, e.g. (0, 0, 0, 150) darkens what is under it.
    The see-through boxes are kept in a dictionary (one for each size), so a new one isn't made every frame - a box
    is only filled again when its colour changes (e.g. a fade, which is a little darker every frame)."""
    if rect is None:
        rect = surface.get_rect()
    if isinstance(surface, Canvas):
        target = surface.sharp
        area = scale_rect(rect)
    else:
        target = surface
        area = pygame.Rect(rect)
    if area.width <= 0 or area.height <= 0:
        return
    size = (area.width, area.height)
    if size not in see_through_boxes:
        if len(see_through_boxes) > 60:
            see_through_boxes.clear()       # (stops the dictionary growing forever, e.g. a ribbon that opens)
        see_through_boxes[size] = [pygame.Surface(size, pygame.SRCALPHA), None]
    box_and_colour = see_through_boxes[size]
    if box_and_colour[1] != colour:
        box_and_colour[0].fill(colour)
        box_and_colour[1] = colour
    target.blit(box_and_colour[0], area.topleft)
