"""Change 231: gives Map 1 (Night Meadow) the paving of Map 4 (the tutorial map): long stone slabs with thin dark gaps,
light on the top-left edge and shaded on the bottom-right, with a dark outline and dark earth along the edge.
Everything else on the map stays as it is (the path's route and width, the pond, the grass, the portals).
How it works:
  1. make_styled_maps.StyledMap lays the paving for Map 1's path (the same code that made Map 4's look) on a small
     384 x 256 picture, with a spare colour wherever there is no paving.
  2. The old painted paving is rubbed out of the picture: anything along the path that is not grass is replaced by
     the average grass colour of the area round it (plus a little speckle).
  3. The new paving is made 4 times bigger and put on top, and the two portals are put back as they were.
Usage: python tools/map1_new_paving.py <input.png> <output.png>"""
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
import make_styled_maps as styled

KEY = (255, 0, 255)             # the colour that means "no paving here"
REACH = 46                      # the old paving is rubbed out this far (screen pixels) from the middle of the path
BLOCK = 8                       # the grass colour is measured in blocks this big (map pixels)
SCALE_X = 1536 / 1280
SCALE_Y = 1024 / 720


def is_grass(colour):
    """Grass colour: clearly green, and not as bright as the glowing pond or the portals' ring."""
    return colour.g > colour.r + 6 and colour.g > colour.b + 10 and 30 < colour.g < 150


def portal_pixels(picture):
    """The pixels of the two portals (their frames, rings and holes), as a dictionary {(x, y): colour}."""
    found = {}
    for x in range(0, 110):
        for y in range(690, 845):
            across_frame = ((x - 43) / 56) ** 2 + ((y - 769) / 69) ** 2
            colour = picture.get_at((x, y))
            if across_frame <= 1.0 and (colour.r > colour.g >= colour.b - 5 and colour.r - colour.b > 22 or
                                        colour.g - colour.r > 25 or max(colour.r, colour.g, colour.b) < 48):
                found[(x, y)] = colour
    for x in range(55, 255):
        for y in range(950, 1024):
            across = ((x - 155) / 92) ** 2 + ((y - 995) / 42) ** 2
            if across <= 1.0:
                found[(x, y)] = picture.get_at((x, y))
    return found


def path_mask(styled_map):
    """A mask (map size) of everything within REACH screen pixels of the middle of the path."""
    drawing = pygame.Surface((1536, 1024), pygame.SRCALPHA)
    radius_x = REACH * SCALE_X
    radius_y = REACH * SCALE_Y
    for (sx, sy) in styled_map.line:
        pygame.draw.ellipse(drawing, (255, 255, 255), (sx * SCALE_X - radius_x, sy * SCALE_Y - radius_y,
                                                       radius_x * 2, radius_y * 2))
    return pygame.mask.from_surface(drawing)


def rub_out_old_paving(picture, mask):
    """Replaces every not-grass pixel along the path with the grass colour of the area round it."""
    width, height = picture.get_size()
    blocks_x = width // BLOCK
    blocks_y = height // BLOCK
    totals = {}
    erase = set()
    for x in range(width):
        for y in range(height):
            colour = picture.get_at((x, y))
            if mask.get_at((x, y)) == 1 and not is_grass(colour):
                erase.add((x, y))
                continue
            if mask.get_at((x, y)) == 1:
                continue
            if is_grass(colour):
                key = (x // BLOCK, y // BLOCK)
                if key not in totals:
                    totals[key] = [0, 0, 0, 0]
                totals[key][0] += colour.r
                totals[key][1] += colour.g
                totals[key][2] += colour.b
                totals[key][3] += 1
    # the average grass colour of each block; blocks with no grass of their own take it from their neighbours
    average = {}
    for key in totals:
        if totals[key][3] >= 6:
            n = totals[key][3]
            average[key] = (totals[key][0] / n, totals[key][1] / n, totals[key][2] / n)
    missing = []
    for bx in range(blocks_x):
        for by in range(blocks_y):
            if (bx, by) not in average:
                missing.append((bx, by))
    rounds = 0
    while len(missing) > 0 and rounds < 60:
        rounds += 1
        filled = {}
        still = []
        for (bx, by) in missing:
            sums = [0, 0, 0]
            count = 0
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
                key = (bx + dx, by + dy)
                if key in average:
                    sums[0] += average[key][0]
                    sums[1] += average[key][1]
                    sums[2] += average[key][2]
                    count += 1
            if count > 0:
                filled[(bx, by)] = (sums[0] / count, sums[1] / count, sums[2] / count)
            else:
                still.append((bx, by))
        for key in filled:
            average[key] = filled[key]
        missing = still
    # smooth colour field: one pixel per block, made big with smooth scaling
    field = pygame.Surface((blocks_x, blocks_y))
    for (bx, by) in average:
        if bx < blocks_x and by < blocks_y:
            c = average[(bx, by)]
            field.set_at((bx, by), (int(c[0]), int(c[1]), int(c[2])))
    field = pygame.transform.smoothscale(field, (width, height))
    random.seed(231)
    for (x, y) in erase:
        c = field.get_at((x, y))
        speckle = random.randint(-3, 3)
        picture.set_at((x, y), (max(0, min(255, c.r + speckle)), max(0, min(255, c.g + speckle)),
                                max(0, min(255, c.b + speckle))))


def new_paving():
    """The paving for Map 1's path (small picture, KEY where there is none), made 4 times bigger."""
    styled_map = styled.StyledMap(1)
    styled_map.low.fill(KEY)
    styled_map.lay_path()
    layer = pygame.transform.scale(styled_map.low, (1536, 1024))
    layer.set_colorkey(KEY)
    return styled_map, layer


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((10, 10))
    picture = pygame.image.load(sys.argv[1]).convert()
    styled_map, layer = new_paving()
    portals = portal_pixels(picture)
    mask = path_mask(styled_map)
    rub_out_old_paving(picture, mask)
    picture.blit(layer, (0, 0))
    for position in portals:
        picture.set_at(position, portals[position])
    pygame.image.save(picture, sys.argv[2])
    print("saved", sys.argv[2])
