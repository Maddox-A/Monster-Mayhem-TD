"""Change 226: tidies the original Map 1 picture.
1. Takes out the soft light-green 'fog' patches that were left (tools/defog_map.py, with stronger settings).
2. Hides the hard vertical line on the left, where the strip was cut out in change 186: the leftmost strip is
   covered with plain grass copied from just to the right of the line, faded in softly so no edge shows. The
   portal and its bit of path are left alone.
Usage: python tools/fix_map1_edges.py <input.png> <output.png>"""
import os
import sys
import pygame

sys.path.insert(0, os.path.dirname(__file__))
import defog_map

defog_map.THRESHOLD = 0.8       # change 226: stronger than before (was 3), so the last faint patches go too
defog_map.LOWEST = 0.5



def is_grass_or_teal(colour):
    """Like defog_map.is_grass, but the blue-green smears count as well (they are the last bits of fog)."""
    return colour.g > colour.r + 4 and colour.g > colour.b + 3 and 35 < colour.g < 135


defog_map.is_grass = is_grass_or_teal

SEAM = 62                       # the x of the hard line (the strip was cut at screen x 52 = picture x 62)
COVER_WIDTH = 114               # the grass covers picture x 0 to 114 (the last bit fades out)
FADE = 14                       # how many pixels the grass fades in over
PORTAL_TOP = 690                # the portal and its path stub (picture y) are not covered
PORTAL_BOTTOM = 860
COVER_BOTTOM = 940              # below this the picture is left alone (the bottom portal is there)
PORTAL_X = 30                   # the middle of the portal (picture x, y) and how far its frame reaches
PORTAL_Y = 770
PORTAL_RX = 34
PORTAL_RY = 92
NEW_PORTAL_BOX = (0, 490, 110, 150)   # where the round portal is in Map 3's picture (x, y, width, height)
NEW_PORTAL_AT = (0, 692)        # where its top left goes in Map 1's picture
FRAME_X = 22                    # the left portal's frame is an oval with this middle and size (picture pixels)
FRAME_Y = 769
FRAME_RX = 40
FRAME_RY = 73
GRASS_FROM = 70                 # the grass is copied from picture x 70 to 112
GRASS_TO = 112


def make_cover(picture):
    """A see-through strip of grass, solid on the left and fading out on the right and around the portal."""
    height = picture.get_height()
    grass = picture.subsurface(pygame.Rect(GRASS_FROM, 0, GRASS_TO - GRASS_FROM, height)).copy()
    # Each row's average colour is smoothed over a long stretch, so the green smears (which are rows that are
    # brighter than their neighbours) and any steps between rows disappear. The grass's own speckle is kept.
    row_average = pygame.transform.smoothscale(grass, (1, height))
    smooth = pygame.transform.smoothscale(row_average, (1, height // 6))
    smooth = pygame.transform.smoothscale(smooth, (1, height))
    stretched = pygame.transform.smoothscale(grass, (COVER_WIDTH, height))
    cover = pygame.Surface((COVER_WIDTH, height), pygame.SRCALPHA)
    for y in range(height):
        average = row_average.get_at((0, y))
        base = smooth.get_at((0, y))
        for x in range(COVER_WIDTH):
            colour = stretched.get_at((x, y))
            red = max(0, min(255, base.r + colour.r - average.r))
            green = max(0, min(255, base.g + colour.g - average.g))
            blue = max(0, min(255, base.b + colour.b - average.b))
            cover.set_at((x, y), (red, green, blue, 255))
    for x in range(COVER_WIDTH):
        for y in range(height):
            # beside the bottom portal (picture y below COVER_BOTTOM) the grass is only a thin strip
            width_here = COVER_WIDTH
            if y > COVER_BOTTOM:
                width_here = 76
            across = 1.0
            if x > width_here - FADE:
                across = max(0.0, (width_here - x) / FADE)
            down = 1.0
            if y > PORTAL_TOP - FADE and y < PORTAL_BOTTOM + FADE:
                if y < PORTAL_TOP:
                    down = (PORTAL_TOP - y) / FADE
                elif y > PORTAL_BOTTOM:
                    down = (y - PORTAL_BOTTOM) / FADE
                else:
                    # beside the portal only the grass is covered (its frame, ring and path are left alone)
                    pixel = picture.get_at((x, y))
                    down = 0.0
                    if 40 < pixel.g < 105 and pixel.r > 30 and pixel.b < 50 and 4 < pixel.g - pixel.r < 40:
                        down = 1.0
                    # keep well away from the portal itself, so its dark frame is never painted over
                    distance = ((x - PORTAL_X) / PORTAL_RX) ** 2 + ((y - PORTAL_Y) / PORTAL_RY) ** 2
                    if distance < 1.2:
                        down = down * max(0.0, (distance - 1.0) / 0.2)
            colour = cover.get_at((x, y))
            cover.set_at((x, y), (colour.r, colour.g, colour.b, int(255 * across * down)))
    # below COVER_BOTTOM the picture has a leftover brown piece of the bottom portal's frame, so the grass is the
    # last clean row (picture y COVER_BOTTOM) copied downwards
    for y in range(COVER_BOTTOM + 1, height):
        for x in range(COVER_WIDTH):
            clean = cover.get_at((x, COVER_BOTTOM))
            cover.set_at((x, y), (clean.r, clean.g, clean.b, cover.get_at((x, y)).a))
    return cover


def is_portal_colour(colour):
    """True for the colours of the portal picture: the green ring, the black hole and the brown frame."""
    if colour.g - colour.r > 25 and colour.g > colour.b + 25:
        return True
    if max(colour.r, colour.g, colour.b) < 48:
        return True
    if colour.r > colour.g >= colour.b - 5 and colour.r - colour.b > 22 and colour.r < 150:
        return True
    return False


def swap_left_portal(result, map_3):
    """Change 230: takes the start portal out of Map 1 completely (the old one was cut off and had a straight edge)
    and puts in the round one from Map 3 (Maddox's choice). The old one is covered with the grass (and path) just
    to its right; the new one is cut out of Map 3's picture (inside an oval, so none of the snow comes with it)."""
    for x in range(0, 72):
        for y in range(684, 870):
            result.set_at((x, y), result.get_at((76, y)))
    for x in range(NEW_PORTAL_BOX[2]):
        for y in range(NEW_PORTAL_BOX[3]):
            across_frame = ((x - 43) / 56) ** 2 + ((y - 77) / 69) ** 2
            across_ring = ((x - 43) / 44) ** 2 + ((y - 77) / 58) ** 2
            colour = map_3.get_at((NEW_PORTAL_BOX[0] + x, NEW_PORTAL_BOX[1] + y))
            if across_ring <= 1.0 or (across_frame <= 1.0 and is_portal_colour(colour)):
                result.set_at((x, NEW_PORTAL_AT[1] + y), colour)


def restore_portals(result, source):
    """The fog removal can darken a portal's green ring, so each portal is put back exactly as it was in the
    original picture (fading out over the last bit, so there is no edge)."""
    for (centre_x, centre_y, radius_x, radius_y) in [(155, 985, 100, 55)]:
        for x in range(max(0, centre_x - radius_x), centre_x + radius_x):
            for y in range(max(0, centre_y - radius_y), min(result.get_height(), centre_y + radius_y)):
                distance = ((x - centre_x) / radius_x) ** 2 + ((y - centre_y) / radius_y) ** 2
                if distance >= 1.0:
                    continue
                keep = min(1.0, (1.0 - distance) / 0.15)        # 1 in the middle, fading to 0 at the edge
                new = result.get_at((x, y))
                old = source.get_at((x, y))
                result.set_at((x, y), (int(old.r * keep + new.r * (1 - keep)), int(old.g * keep + new.g * (1 - keep)),
                                       int(old.b * keep + new.b * (1 - keep))))


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((10, 10))
    source = pygame.image.load(sys.argv[1]).convert()
    result = defog_map.defog(defog_map.defog(source))     # twice, so the fog really is gone
    restore_portals(result, source)
    result.blit(make_cover(result), (0, 0))
    swap_left_portal(result, pygame.image.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "Maps", "Map 3.png")).convert())
    pygame.image.save(result, sys.argv[2])
    print("saved", sys.argv[2])
