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
PORTAL_BOTTOM = 880
COVER_BOTTOM = 940              # below this the picture is left alone (the bottom portal is there)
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
                width_here = 70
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
                    if 55 < pixel.g < 105 and pixel.r > 40 and pixel.b < 50 and 6 < pixel.g - pixel.r < 40:
                        down = 1.0
            colour = cover.get_at((x, y))
            cover.set_at((x, y), (colour.r, colour.g, colour.b, int(255 * across * down)))
    return cover


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((10, 10))
    source = pygame.image.load(sys.argv[1]).convert()
    result = defog_map.defog(defog_map.defog(source))     # twice, so the fog really is gone
    result.blit(make_cover(result), (0, 0))
    pygame.image.save(result, sys.argv[2])
    print("saved", sys.argv[2])
