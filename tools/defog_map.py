"""Removes the soft light-green 'fog' patches from a map picture (change 186).
How: the picture is blurred a little (small) and a lot (large). On grass, where the small blur is greener and
lighter than the large one, that is a fog patch, so the grass there is darkened back to what the area around it
looks like. Path stones, the pond, portals and anything that isn't grass-coloured are left alone.
Usage: python tools/defog_map.py <input.png> <output.png>"""
import os
import sys
import pygame

SMALL = 12          # the small blur is the picture shrunk 12 times
LARGE = 40          # the large blur is the picture shrunk 40 times
THRESHOLD = 3       # how much greener the small blur must be than the large one to count as fog
LOWEST = 0.72       # fog is never darkened by more than this (keeps it looking natural)


def is_grass(colour):
    """Grass colour: clearly green, and not as bright as the glowing pond or portals."""
    return colour.g > colour.r + 4 and colour.g > colour.b + 12 and 35 < colour.g < 135


def defog(picture):
    """Returns a new picture with the fog patches taken out."""
    width, height = picture.get_size()
    small = pygame.transform.smoothscale(picture, (width // SMALL, height // SMALL))
    large = pygame.transform.smoothscale(picture, (width // LARGE, height // LARGE))
    large = pygame.transform.smoothscale(large, small.get_size())
    factors = pygame.Surface(small.get_size())
    for x in range(small.get_width()):
        for y in range(small.get_height()):
            near = small.get_at((x, y))
            far = large.get_at((x, y))
            ratio = 1.0
            # fog = greener AND lighter than the surroundings, on grass
            if is_grass(near) and near.g - far.g > THRESHOLD:
                ratio = max(LOWEST, far.g / max(1, near.g))
            value = int(255 * ratio)
            factors.set_at((x, y), (value, value, value))
    factors = pygame.transform.smoothscale(factors, (width, height))        # smooth, so there are no hard edges
    result = picture.copy()
    for x in range(width):
        for y in range(height):
            colour = picture.get_at((x, y))
            if not is_grass(colour):
                continue
            ratio = factors.get_at((x, y)).r / 255
            if ratio < 0.995:
                result.set_at((x, y), (int(colour.r * ratio), int(colour.g * ratio), int(colour.b * ratio)))
    return result


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((10, 10))
    source = pygame.image.load(sys.argv[1]).convert()
    pygame.image.save(defog(source), sys.argv[2])
    print("saved", sys.argv[2])
