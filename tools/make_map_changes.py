"""Change 186: makes the changed pictures for maps 1, 2 and 3 from the saved originals (assets/Originals/ ... (before the
change 186).png), so it can be run again and again. It writes assets/Maps/Map 1.png, Map 2.png, Map 3.png and the
water masks in assets/Maps/Effects. Coordinates in the CONSTANTS below are SCREEN coordinates (1280 x 720); the map
pictures are 1536 x 1024, so they are scaled by SCALE_X / SCALE_Y.
Map 1: the fog patches are taken out, then a strip of empty grass on the left is cut out (the picture stays the same
       size: the gap at the right, under the defences menu, is filled with a mirror of the right edge).
Map 2: the pond (with its water mask) and the middle-right cactus are moved left, so they
       aren't hidden by the defences menu. The oasis pond is rebuilt as a whole oval (its right half was under the palm).
Map 3: flipped left to right (so the exit isn't under the defences menu), and its water masks flipped too."""
import os
import sys
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from defog_map import defog, is_grass

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MAPS = os.path.join(ROOT, "assets", "Maps")
ORIGINALS = os.path.join(ROOT, "assets", "Originals")
SCALE_X = 1536 / 1280
SCALE_Y = 1024 / 720

# Map 1: the strip of the screen that is cut out (screen x from CUT_FROM to CUT_TO)
CUT_FROM = 52
CUT_TO = 162
# Map 2: where things are (screen coordinates)
POND_HALF = (1020, 558, 118, 108)       # the clean left half of the oasis pond (x, y, width, height)
POND_NEW = (722, 540)                   # where the new whole pond's top left goes
POND_CLONE_SHIFT = 110                  # the old pond is patched with sand copied from this far above it
CACTUS_BOX = (1185, 300, 95, 100)
CACTUS_NEW = (1010, 300)
PALM_BOX = (1150, 50, 130, 75)
PALM_NEW = (985, 52)


def load(path):
    return pygame.image.load(path).convert_alpha()


def original(name):
    return load(os.path.join(ORIGINALS, name + " (before the change 186).png"))


def src_rect(box):
    """A screen rectangle (x, y, w, h) as a rectangle of the 1536 x 1024 picture."""
    return pygame.Rect(round(box[0] * SCALE_X), round(box[1] * SCALE_Y), round(box[2] * SCALE_X), round(box[3] * SCALE_Y))


def cut_strip(picture):
    """Takes the strip CUT_FROM..CUT_TO (screen x) out of a picture and mirrors the right edge into the gap."""
    width, height = picture.get_size()
    a = round(CUT_FROM * SCALE_X)
    b = round(CUT_TO * SCALE_X)
    gap = b - a
    result = pygame.Surface((width, height), pygame.SRCALPHA)
    result.blit(picture, (0, 0), (0, 0, a, height))
    result.blit(picture, (a, 0), (b, 0, width - b, height))
    edge = picture.subsurface(pygame.Rect(width - gap, 0, gap, height)).copy()
    result.blit(pygame.transform.flip(edge, True, False), (width - gap, 0))
    return result


def feather_mask(size, soft, oval=False):
    """A white shape whose edges fade out over 'soft' pixels (a rectangle, or an oval)."""
    mask = pygame.Surface(size, pygame.SRCALPHA)
    for i in range(soft):
        alpha = int(255 * (i + 1) / soft)
        box = (i, i, size[0] - 2 * i, size[1] - 2 * i)
        if oval:
            pygame.draw.ellipse(mask, (255, 255, 255, alpha), box)
        else:
            pygame.draw.rect(mask, (255, 255, 255, alpha), box, 1)
    inner = (soft, soft, size[0] - 2 * soft, size[1] - 2 * soft)
    if oval:
        pygame.draw.ellipse(mask, (255, 255, 255, 255), inner)
    else:
        pygame.draw.rect(mask, (255, 255, 255, 255), inner)
    return mask


def paste_soft(destination, source, source_box, at, soft):
    """Copies a rectangle of 'source' onto 'destination' with soft edges (so no box shows)."""
    box = pygame.Rect(source_box)
    piece = source.subsurface(box).copy()
    piece.blit(feather_mask(box.size, soft), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    destination.blit(piece, at)


def make_map1():
    picture = original("Map 1").convert()
    fixed = defog(picture)
    result = cut_strip(fixed)
    pygame.image.save(result, os.path.join(MAPS, "Map 1.png"))
    pond = original("Map 1 pond")
    pygame.image.save(cut_strip(pond), os.path.join(MAPS, "Effects", "Map 1 pond.png"))


def make_map3():
    for name, target in [("Map 3", "Map 3.png"), ("Map 3 river", "Effects/Map 3 river.png"),
                         ("Map 3 waterfall", "Effects/Map 3 waterfall.png")]:
        flipped = pygame.transform.flip(original(name), True, False)
        pygame.image.save(flipped, os.path.join(MAPS, target))


def build_pond_piece(picture, half_box):
    """The whole oval pond: its clean left half, mirrored to make the right half (the real right half is under the palm)."""
    box = src_rect(half_box)
    left = picture.subsurface(box).copy()
    whole = pygame.Surface((box.width * 2, box.height), pygame.SRCALPHA)
    whole.blit(left, (0, 0))
    whole.blit(pygame.transform.flip(left, True, False), (box.width, 0))
    whole.blit(feather_mask(whole.get_size(), 5, oval=True), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return whole


def make_map2():
    picture = original("Map 2")
    mask = original("Map 2 pond")
    result = picture.copy()
    new_mask = pygame.Surface(mask.get_size(), pygame.SRCALPHA)
    # 1. the new whole pond, from the clean left half
    pond_piece = build_pond_piece(picture, POND_HALF)
    mask_piece = build_pond_piece(mask, POND_HALF)
    # 2. patch the whole old pond with sand copied from just above it (but never over the palm trunk or rocks)
    box = src_rect((950, 515, 330, 205))
    shift = round(POND_CLONE_SHIFT * SCALE_Y)
    dilated = pygame.Surface(picture.get_size(), pygame.SRCALPHA)
    for x in range(box.left, min(box.right, picture.get_width()), 3):
        for y in range(box.top, min(box.bottom, picture.get_height()), 3):
            colour = picture.get_at((x, y))
            if colour.g > colour.r + 38 and colour.g > 70:                    # pond green (it is darker under the palm)
                pygame.draw.circle(dilated, (255, 255, 255, 255), (x, y), 44)
    # a soft version of the patch area (blurred), so the sand blends in smoothly at its edges
    small = pygame.transform.smoothscale(dilated, (dilated.get_width() // 12, dilated.get_height() // 12))
    soft = pygame.transform.smoothscale(small, dilated.get_size())
    for x in range(box.left, min(box.right, picture.get_width())):
        for y in range(box.top, min(box.bottom, picture.get_height())):
            amount = soft.get_at((x, y)).a / 255
            if amount < 0.02:
                continue
            colour = picture.get_at((x, y))
            brightness = colour.r + colour.g + colour.b
            left_of_palm = x < round(1150 * SCALE_X)                  # the palm and rocks start further right
            if (not left_of_palm and brightness < 330 and not (colour.g > colour.r + 30 and colour.g > 70)):
                continue                                              # dark and right of 1150: palm, rocks - leave alone
            clone = picture.get_at((x, y - shift))
            result.set_at((x, y), (round(colour.r + (clone.r - colour.r) * amount),
                                   round(colour.g + (clone.g - colour.g) * amount),
                                   round(colour.b + (clone.b - colour.b) * amount), 255))
    # 3. the cactus and the palm tree: copy them to the new places, and cover the old places with sand
    sand = picture.subsurface(src_rect((1090, 170, 190, 150))).copy()
    paste_soft(result, picture, src_rect(CACTUS_BOX), (round(CACTUS_NEW[0] * SCALE_X), round(CACTUS_NEW[1] * SCALE_Y)), 14)
    cactus_old = src_rect(CACTUS_BOX)
    paste_soft(result, sand, pygame.Rect(0, 0, cactus_old.width, cactus_old.height), cactus_old.topleft, 14)
    # 4. put the new pond (picture and water mask) in its place
    at = (round(POND_NEW[0] * SCALE_X), round(POND_NEW[1] * SCALE_Y))
    result.blit(pond_piece, at)
    new_mask.blit(mask_piece, at)
    pygame.image.save(result, os.path.join(MAPS, "Map 2.png"))
    pygame.image.save(new_mask, os.path.join(MAPS, "Effects", "Map 2 pond.png"))


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((10, 10))
    which = sys.argv[1:] or ["1", "2", "3"]
    if "1" in which:
        make_map1()
        print("map 1 done")
    if "2" in which:
        make_map2()
        print("map 2 done")
    if "3" in which:
        make_map3()
        print("map 3 done")
