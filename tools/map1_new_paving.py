"""Change 232 (redoes change 231): gives Map 1 (Night Meadow) the paving of Map 4 (the tutorial map) - long stone slabs
laid across the path with thin dark gaps, light on the top-left edge of each slab and shaded on the bottom-right, a dark
line round the outside and dark earth along the edge - but ONLY inside the shape the old painted path already had.
Change 231 laid a new path of a fixed width instead, which filled in the strips of grass beside the loops. This version
keeps every bit of grass where it was: the old path's exact shape (its "footprint") is read from the old picture.
How it works:
  1. The old stones are found in the old picture: pale grey/pink pixels that are joined to the middle of the path (a
     "flood fill" that starts on the path's middle line, so rocks and other grey things near the path are left alone).
     Small holes in them (grass blades and dirty marks lying on the stones) are filled in.
  2. The old brown edge round the stones is found the same way (not-grass pixels touching the stones, at most 16
     pixels out), plus the faded grey-green strip where the path goes into the bottom portal.
  3. Both are turned into "art pixels" of 4 x 4 map pixels (the map is drawn as 384 x 256 art pixels, like Map 4).
  4. The art pixels are tidied: little notches bitten into the edge of the stones (by the old slabs' dark corners or
     grass tufts) are filled, spikes of dark earth sticking out into the grass are taken away, and grass blades
     caught in the dark edge are filled. Grass between two DIFFERENT parts of the path is never filled, so the strips
     of grass beside the loops stay.
  5. Each art pixel of stone gets the number of the slab it belongs to, from the nearest bit of the path's middle
     line (so slabs go across the path and fan out round the loops), with a square slab where the path crosses itself.
  6. The slabs are drawn with the same colours and rules as Map 4's (make_styled_maps.py). The dark outline goes on
     the earth next to the stones (where the old brown edge was), so the stones stay as wide as the old ones; the
     rest of the old brown edge becomes dark earth. Any bits of the old path left over outside the new art pixels are
     covered with the nearest grass.
  7. Nothing else in the picture changes (the grass, pond, trees and the two portals stay exactly as they were).
Usage: python tools/map1_new_paving.py <input.png> <output.png>
(The input should be the picture from before change 231: assets/Originals/Map 1 (before the change 231).png)"""
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
import make_styled_maps as styled

KEY = (255, 0, 255)             # the colour that means "no paving here" in the small drawing
ART = 4                         # each art pixel is 4 x 4 map pixels
CORRIDOR = 55                   # the old path is only looked for this far (screen pixels) from the path's middle line
HOLE_LIMIT = 1500               # holes in the stones smaller than this (map pixels) are filled in
BAND_REACH = 16                 # the brown edge is only looked for this far (map pixels) from the stones
STONE_SHARE = 9                 # an art pixel is stone if at least 9 of its 16 map pixels are stone
EDGE_SHARE = 8                  # ...or dark earth if at least 8 of them are stone or brown edge
SCALE_X = 1536 / 1280           # screen pixels -> map pixels
SCALE_Y = 1024 / 720
# The two portals, as ellipses (middle x, middle y, half the width, half the height) in map pixels
PORTAL_AREAS = [(43, 769, 56, 69), (155, 995, 92, 42)]
HALF_WIDTH = 27                 # change 233: every stretch of path is made this wide on each side of its middle line
                                # (screen pixels), so the lanes, the loops and the joins are all the same width
GROW = 2                        # ...but it may only grow this many art pixels past where the old paving was, so the
                                # grass gaps beside the loops stay
SMOOTH_RADIUS = 2               # the edges are smoothed over this many art pixels (a "majority vote" of the pixels round)
PORTAL_KEEP = []                # change 236: no part keeps its old shape now (it was thin beside the portals)
OUTLINE = 5                     # change 234: how thick the smooth dark outline is (map pixels)
LOOPS = [(302, 274, 110, 64), (803, 460, 109, 62)]  # change 235: each loop's middle (x, y) and half size (screen pixels)
LOOP_INSIDE = 22                # how far the paving reaches from the middle line on the inside of a loop...
LOOP_OUTSIDE = 31               # ...and on the outside
SMALLEST_HOLE = 150             # change 235: grass patches shut in by stones smaller than this (art pixels) are filled
NOTHING = 0                     # the kinds of pixel found in the old picture
STONE_LIKE = 1
BROWN_LIKE = 2


def is_grass(colour):
    """Grass colour: clearly green (the same test the game's tools use)."""
    return colour[1] > colour[0] + 6 and colour[1] > colour[2] + 10


def in_portal_area(x, y):
    """True if a map pixel is inside one of the two portals' ellipses."""
    for (middle_x, middle_y, half_w, half_h) in PORTAL_AREAS:
        if ((x - middle_x) / half_w) ** 2 + ((y - middle_y) / half_h) ** 2 <= 1.0:
            return True
    return False


def kind_of_colour(colour, in_portal):
    """Sorts one pixel of the old picture: STONE_LIKE (pale grey/pink stone, including the slightly darker lines
    between the old slabs), BROWN_LIKE (anything else that isn't grass: the dark brown edge round the path) or NOTHING
    (grass, and the portals)."""
    r = colour[0]
    g = colour[1]
    b = colour[2]
    if is_grass(colour):
        return NOTHING
    brightness = (r + g + b) / 3
    if brightness >= 70 and r >= g - 3 and r > b:
        if in_portal and r - g > 16:
            return NOTHING                      # the portal's brown frame is redder than the stones
        return STONE_LIKE
    if not in_portal:
        return BROWN_LIKE                       # (dark brown, and the dull grey-green smudges along the old edge)
    return NOTHING


def corridor_mask(styled_map, width, height):
    """A mask (map size) of everything within CORRIDOR screen pixels of the middle of the path."""
    drawing = pygame.Surface((width, height), pygame.SRCALPHA)
    radius_x = CORRIDOR * SCALE_X
    radius_y = CORRIDOR * SCALE_Y
    for (sx, sy) in styled_map.line:
        pygame.draw.ellipse(drawing, (255, 255, 255), (sx * SCALE_X - radius_x, sy * SCALE_Y - radius_y,
                                                       radius_x * 2, radius_y * 2))
    return pygame.mask.from_surface(drawing)


def sort_pixels(picture, corridor):
    """Sorts every pixel near the path (see kind_of_colour). Returns a list of rows: kinds[y][x]."""
    width, height = picture.get_size()
    kinds = []
    for y in range(height):
        row = []
        for x in range(width):
            kind = NOTHING
            if corridor.get_at((x, y)) == 1:
                kind = kind_of_colour(picture.get_at((x, y)), in_portal_area(x, y))
            row.append(kind)
        kinds.append(row)
    return kinds


def find_stones(styled_map, kinds, width, height):
    """The old stones: every STONE_LIKE pixel that can be reached from the middle of the path without crossing
    anything else (a flood fill). Returns a set of (x, y)."""
    stones = set()
    queue = []
    for (sx, sy) in styled_map.line:
        x = int(sx * SCALE_X)
        y = int(sy * SCALE_Y)
        if 0 <= x < width and 0 <= y < height and kinds[y][x] == STONE_LIKE and (x, y) not in stones:
            stones.add((x, y))
            queue.append((x, y))
    position = 0
    while position < len(queue):
        x, y = queue[position]
        position = position + 1
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx = x + dx
            ny = y + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in stones and kinds[ny][nx] == STONE_LIKE:
                stones.add((nx, ny))
                queue.append((nx, ny))
    return stones


def fill_small_holes(stones, width, height):
    """Fills in small holes in the stones (grass blades or marks lying on them). A hole is a group of not-stone
    pixels with stone all round it, smaller than HOLE_LIMIT. Big areas (like the middles of the loops, or the grass
    beside them, which joins on to the rest of the grass) are left alone. Prints each hole that is filled."""
    checked = set()
    filled = 0
    for (x, y) in list(stones):
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            start = (x + dx, y + dy)
            if start in stones or start in checked:
                continue
            # flood the not-stone area from here, giving up when it gets too big or reaches the picture's edge
            group = [start]
            seen = {start: True}
            position = 0
            too_big = False
            while position < len(group) and not too_big:
                px, py = group[position]
                position = position + 1
                if px <= 0 or py <= 0 or px >= width - 1 or py >= height - 1:
                    too_big = True
                for (ex, ey) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    neighbour = (px + ex, py + ey)
                    if neighbour not in stones and neighbour not in seen:
                        seen[neighbour] = True
                        group.append(neighbour)
                if len(group) > HOLE_LIMIT:
                    too_big = True
            for pixel in group:
                checked.add(pixel)
            if not too_big:
                left = width
                top = height
                for (px, py) in group:
                    left = min(left, px)
                    top = min(top, py)
                print("   filled a hole of", len(group), "pixels at", (left, top))
                for pixel in group:
                    stones.add(pixel)
                filled = filled + 1
    print("   holes filled:", filled)


def find_brown_edge(picture, stones, kinds, width, height):
    """The old dark brown edge: the not-grass pixels (BROWN_LIKE, or pale smudges that aren't part of the stones)
    joined on to the stones, at most BAND_REACH pixels away from them, plus the faded strip where the path goes into
    the bottom portal (see faded_portal_entry). Never inside a portal. Returns a set of (x, y)."""
    edge = set()
    distance = {}
    queue = []
    for (x, y) in stones:
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx = x + dx
            ny = y + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in stones and (nx, ny) not in distance:
                if kinds[ny][nx] != NOTHING and not in_portal_area(nx, ny):
                    distance[(nx, ny)] = 1
                    edge.add((nx, ny))
                    queue.append((nx, ny))
    position = 0
    while position < len(queue):
        x, y = queue[position]
        position = position + 1
        if distance[(x, y)] >= BAND_REACH:
            continue
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx = x + dx
            ny = y + dy
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in stones and (nx, ny) not in distance:
                if kinds[ny][nx] != NOTHING and not in_portal_area(nx, ny):
                    distance[(nx, ny)] = distance[(x, y)] + 1
                    edge.add((nx, ny))
                    queue.append((nx, ny))
    for pixel in faded_portal_entry(picture, stones, height):
        edge.add(pixel)
    return edge


def is_portal_frame(colour):
    """The portals' frames are a reddish brown (much redder than the path's dark edge)."""
    return colour[0] - colour[1] > 16 and max(colour[0], colour[1], colour[2]) < 110


def faded_portal_entry(picture, stones, height):
    """Where the path goes into the bottom portal, the old picture has a faded grey-green strip (about 8 pixels)
    between the last stone and the portal's frame. It is green enough to look like grass, so it is found here
    instead: straight below the stones near the bottom portal, everything down to the frame (at most 12 pixels)."""
    found = []
    for (x, y) in stones:
        if not (100 <= x <= 210 and y >= 900):
            continue
        if (x, y + 1) in stones:
            continue
        for step in range(1, 13):
            if y + step >= height:
                break
            if is_portal_frame(picture.get_at((x, y + step))):
                for between in range(1, step):
                    found.append((x, y + between))
                break
    return found


def portal_pixel(x, y, stones):
    """True if a map pixel belongs to a portal (inside a portal's ellipse and not one of the path's stones).
    These pixels are never changed."""
    return in_portal_area(x, y) and (x, y) not in stones


def make_art_grid(stones, edge, width, height):
    """Turns the stones and the brown edge into art pixels (4 x 4 map pixels each). Returns a list of columns:
    grid[ax][ay] = "stone", "earth" or None."""
    columns = width // ART
    rows = height // ART
    grid = []
    for ax in range(columns):
        column = []
        for ay in range(rows):
            stone_count = 0
            edge_count = 0
            usable = 0
            for dx in range(ART):
                for dy in range(ART):
                    x = ax * ART + dx
                    y = ay * ART + dy
                    if portal_pixel(x, y, stones):
                        continue
                    usable = usable + 1
                    if (x, y) in stones:
                        stone_count = stone_count + 1
                    elif (x, y) in edge:
                        edge_count = edge_count + 1
            kind = None
            if usable > 0 and stone_count > 0 and stone_count * 16 >= STONE_SHARE * usable:
                kind = "stone"
            elif usable > 0 and stone_count + edge_count > 0 and (stone_count + edge_count) * 16 >= EDGE_SHARE * usable:
                kind = "earth"
            column.append(kind)
        grid.append(column)
    return grid


def make_buckets(styled_map):
    """The points of the path's middle line sorted into 16 x 16 screen-pixel squares (so the nearest one is quick
    to find)."""
    buckets = {}
    for i in range(len(styled_map.line)):
        key = (int(styled_map.line[i][0] // 16), int(styled_map.line[i][1] // 16))
        if key not in buckets:
            buckets[key] = []
        buckets[key].append(i)
    return buckets


def counts_as_solid(kind, layer):
    """For fill_notches: is an art pixel of this kind part of the layer being smoothed? ("stone": just the stones;
    "edge": the stones and the dark earth round them)"""
    if layer == "stone":
        return kind == "stone"
    return kind is not None


def fill_notches(styled_map, buckets, grid, layer):
    """Fills in the little notches in the edge of a layer ("stone" or "edge", see counts_as_solid): where the old
    slabs' dark corners or a tuft of grass bit into the edge. An art pixel is filled if the layer is close by on both
    sides of it (left and right, or above and below) and both of those art pixels are the SAME part of the path (close
    together along it). So the grass between two different parts of the path (like beside the loops) is never filled
    in. The stones' notches can be up to 4 art pixels wide; the dark edge's only up to 2 (just grass blades)."""
    columns = len(grid)
    rows = len(grid[0])
    places = {}                                 # art pixel -> how far along the path its nearest point is
    if layer == "stone":
        fill_kind = "stone"
        widest = 5
    else:
        fill_kind = "earth"
        widest = 3

    def length_at(ax, ay):
        if (ax, ay) not in places:
            sx, sy = styled.to_screen(ax, ay)
            places[(ax, ay)] = styled_map.lengths[nearest_line_point(styled_map, buckets, sx, sy)]
        return places[(ax, ay)]

    total = 0
    for repeat in range(3):
        to_fill = []
        for ax in range(columns):
            for ay in range(rows):
                if counts_as_solid(grid[ax][ay], layer):
                    continue
                for (dx, dy) in [(1, 0), (0, 1)]:
                    before = None
                    after = None
                    for step in range(1, widest + 1):
                        bx = ax - dx * step
                        by = ay - dy * step
                        if before is None and 0 <= bx < columns and 0 <= by < rows:
                            if counts_as_solid(grid[bx][by], layer):
                                before = (bx, by, step)
                        nx = ax + dx * step
                        ny = ay + dy * step
                        if after is None and 0 <= nx < columns and 0 <= ny < rows:
                            if counts_as_solid(grid[nx][ny], layer):
                                after = (nx, ny, step)
                    if before is None or after is None or before[2] + after[2] > widest:
                        continue
                    if abs(length_at(before[0], before[1]) - length_at(after[0], after[1])) < 60:
                        to_fill.append((ax, ay))
                        break
        for (ax, ay) in to_fill:
            grid[ax][ay] = fill_kind
        total = total + len(to_fill)
        if len(to_fill) == 0:
            break
    print("   notches filled in the", layer, "layer:", total, "art pixels")


def centre_the_line(styled_map, stones):
    """Change 233: the path's middle line (from settings.py) is a few pixels off the middle of the painted lanes in
    places, which made the new, evenly wide paving jog sideways. Here every point of the line is moved sideways to
    the middle of the old stones across it (not at the wide joins), and the sideways moves are averaged along the
    line so it stays smooth."""
    count = len(styled_map.line)
    offsets = []
    for i in range(count):
        px, py = styled_map.line[i]
        ux, uy = styled_map.directions[i]
        nx = -uy
        ny = ux
        offset = None
        if (int(px * SCALE_X), int(py * SCALE_Y)) in stones:
            low = 0
            while low > -45 and (int((px + nx * (low - 1)) * SCALE_X), int((py + ny * (low - 1)) * SCALE_Y)) in stones:
                low = low - 1
            high = 0
            while high < 45 and (int((px + nx * (high + 1)) * SCALE_X), int((py + ny * (high + 1)) * SCALE_Y)) in stones:
                high = high + 1
            if high - low <= 66 and low > -45 and high < 45:
                offset = (low + high) / 2
        offsets.append(offset)
    moved = []
    for i in range(count):
        total = 0.0
        number = 0
        for j in range(max(0, i - 20), min(count, i + 21)):
            if offsets[j] is not None:
                total = total + offsets[j]
                number = number + 1
        average = 0.0
        if number >= 8:
            average = total / number
        moved.append(average)
    for i in range(count):
        px, py = styled_map.line[i]
        ux, uy = styled_map.directions[i]
        styled_map.line[i] = (px - uy * moved[i], py + ux * moved[i])
    biggest = 0.0
    for value in moved:
        biggest = max(biggest, abs(value))
    print("   middle line centred on the old paving (biggest move", round(biggest, 1), "screen pixels)")


def straighten_the_straights(styled_map):
    """Change 234: on every long straight stretch of the path the middle line is made perfectly straight (level or
    upright), so the paving's edges there are straight lines with no wobbles. It eases back into the curves at each end.
    Returns the set of line points that are on a straight stretch."""
    straight = set()
    count = len(styled_map.line)
    for axis in [0, 1]:                                 # 0: level stretches, 1: upright stretches
        start = 0
        for i in range(count + 1):
            going_straight = i < count and abs(styled_map.directions[i][axis]) > 0.99
            if going_straight:
                continue
            if i - start >= 40:                         # at least 80 screen pixels long
                across = 1 - axis
                values = []
                for j in range(start, i):
                    values.append(styled_map.line[j][across])
                values.sort()
                middle = values[len(values) // 2]
                for j in range(start, i):
                    blend = min(1.0, min(j - start, i - 1 - j) / 12)
                    point = [styled_map.line[j][0], styled_map.line[j][1]]
                    point[across] = point[across] * (1 - blend) + middle * blend
                    styled_map.line[j] = (point[0], point[1])
                    if blend >= 0.5:
                        straight.add(j)
            start = i + 1
    print("   straight stretches: ", len(straight), "line points made perfectly straight")
    return straight


def reach_from_line(point, sx, sy):
    """How far (screen pixels) the paving may reach from the path's middle line at (sx, sy), where point is the
    nearest bit of the middle line. Normally HALF_WIDTH. Round the two loops (change 235) it reaches less far on the
    inside and further on the outside, so the grass in the middle of each loop is bigger and the paving stays the
    same width. (The monsters walk in the middle 44 pixels, so they are still on the stones.)"""
    for (middle_x, middle_y, half_w, half_h) in LOOPS:
        ring = ((point[0] - middle_x) / half_w) ** 2 + ((point[1] - middle_y) / half_h) ** 2
        if ring <= 1.3:
            here = ((sx - middle_x) / half_w) ** 2 + ((sy - middle_y) / half_h) ** 2
            if here < ring:
                return LOOP_INSIDE
            return LOOP_OUTSIDE
    return HALF_WIDTH


def fill_little_islands(stone):
    """Change 235: a tiny patch of grass completely shut in by stones (what is left of a thin gap) is filled with
    stone, because it looks like a mistake. The big grass middles of the loops are far bigger than SMALLEST_HOLE."""
    columns = len(stone)
    rows = len(stone[0])
    seen = set()
    for ax in range(columns):
        for ay in range(rows):
            if stone[ax][ay] or (ax, ay) in seen:
                continue
            patch = [(ax, ay)]
            seen.add((ax, ay))
            position = 0
            while position < len(patch):
                px, py = patch[position]
                position = position + 1
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx = px + dx
                    ny = py + dy
                    if 0 <= nx < columns and 0 <= ny < rows and not stone[nx][ny] and (nx, ny) not in seen:
                        seen.add((nx, ny))
                        patch.append((nx, ny))
            if len(patch) < SMALLEST_HOLE:
                for (px, py) in patch:
                    stone[px][py] = True


def near_a_portal(sx, sy):
    """True if a screen position is close to one of the portals (the old shape is kept there)."""
    for (px, py, reach) in PORTAL_KEEP:
        if math.hypot(sx - px, sy - py) < reach:
            return True
    return False


def regularise_footprint(styled_map, buckets, grid, straight):
    """Change 233: makes the paving the same width everywhere and smooths its edges.
    1. A stone art pixel is kept (or added) if it is within HALF_WIDTH screen pixels of the path's middle line AND
       within GROW art pixels of where the old paving was - so the lanes and loops all get the same width, the
       wide blobs at the joins are trimmed, and the grass gaps beside the loops stay.
    2. The edge is smoothed: each art pixel becomes stone if most of the art pixels round it are stone.
    3. The dark earth is drawn again, one art pixel round the outside of the stones.
    Near the portals the old shape is left alone."""
    columns = len(grid)
    rows = len(grid[0])
    old_stone = []
    for ax in range(columns):
        column = []
        for ay in range(rows):
            column.append(grid[ax][ay] == "stone")
        old_stone.append(column)
    keep = []
    for ax in range(columns):
        column = []
        for ay in range(rows):
            sx, sy = styled.to_screen(ax + 0.5, ay + 0.5)
            column.append(near_a_portal(sx, sy))
        keep.append(column)
    # 1. the right width
    stone = []
    for ax in range(columns):
        column = []
        for ay in range(rows):
            result = False
            if not keep[ax][ay]:
                near_old = False
                for dx in range(-GROW, GROW + 1):
                    for dy in range(-GROW, GROW + 1):
                        nx = ax + dx
                        ny = ay + dy
                        if dx * dx + dy * dy <= GROW * GROW + 1 and 0 <= nx < columns and 0 <= ny < rows:
                            if old_stone[nx][ny]:
                                near_old = True
                sx, sy = styled.to_screen(ax + 0.5, ay + 0.5)
                i = nearest_line_point(styled_map, buckets, sx, sy)
                distance = math.hypot(sx - styled_map.line[i][0], sy - styled_map.line[i][1])
                if sx < styled_map.line[0][0] + 30 and abs(sy - styled_map.line[0][1]) <= HALF_WIDTH:
                    distance = abs(sy - styled_map.line[0][1])      # the path runs off the left edge at the start, not rounded
                    i = 0
                    near_old = True                                 # (most of the old stones are hidden by the portal there)
                if distance <= reach_from_line(styled_map.line[i], sx, sy):
                    if near_old or i in straight:       # on a straight stretch the width alone decides
                        result = True
            else:
                result = old_stone[ax][ay]
            column.append(result)
        stone.append(column)
    # 2. smooth the edges
    for repeat in range(2):
        smoothed = []
        for ax in range(columns):
            column = []
            for ay in range(rows):
                if keep[ax][ay]:
                    column.append(stone[ax][ay])
                    continue
                inside = 0
                total = 0
                for dx in range(-SMOOTH_RADIUS, SMOOTH_RADIUS + 1):
                    for dy in range(-SMOOTH_RADIUS, SMOOTH_RADIUS + 1):
                        nx = ax + dx
                        ny = ay + dy
                        if dx * dx + dy * dy <= SMOOTH_RADIUS * SMOOTH_RADIUS + 1:
                            total = total + 1
                            if 0 <= nx < columns and 0 <= ny < rows and stone[nx][ny]:
                                inside = inside + 1
                column.append(inside * 2 > total)
            smoothed.append(column)
        stone = smoothed
    fill_little_islands(stone)
    # 3. write it back, with the dark earth one art pixel round the stones
    changed = 0
    for ax in range(columns):
        for ay in range(rows):
            if keep[ax][ay]:
                continue
            before = grid[ax][ay]
            if stone[ax][ay]:
                grid[ax][ay] = "stone"
            else:
                beside_stone = False
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx = ax + dx
                    ny = ay + dy
                    if 0 <= nx < columns and 0 <= ny < rows and stone[nx][ny]:
                        beside_stone = True
                if beside_stone:
                    grid[ax][ay] = "earth"
                else:
                    grid[ax][ay] = None
            if grid[ax][ay] != before:
                changed = changed + 1
    print("   width and edges tidied (change 233):", changed, "art pixels changed")


def tidy_earth(grid):
    """Takes away little spikes of dark earth sticking out into the grass (earth art pixels with fewer than 4 stone
    or earth art pixels round them), then fills single grass art pixels caught in the edge."""
    columns = len(grid)
    rows = len(grid[0])
    removed = 0
    for repeat in range(2):
        to_remove = []
        for ax in range(columns):
            for ay in range(rows):
                if grid[ax][ay] != "earth":
                    continue
                count = 0
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        nx = ax + dx
                        ny = ay + dy
                        if (dx != 0 or dy != 0) and 0 <= nx < columns and 0 <= ny < rows and grid[nx][ny] is not None:
                            count = count + 1
                if count < 4:
                    to_remove.append((ax, ay))
        for (ax, ay) in to_remove:
            grid[ax][ay] = None
        removed = removed + len(to_remove)
    print("   earth spikes taken away:", removed, "art pixels")
    # a single art pixel of grass with path on 3 or 4 sides of it (a grass blade poking into the dark edge) is made
    # dark earth, so there are no green bits in the outline
    to_fill = []
    for ax in range(1, columns - 1):
        for ay in range(1, rows - 1):
            if grid[ax][ay] is not None:
                continue
            count = 0
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                if grid[ax + dx][ay + dy] is not None:
                    count = count + 1
            if count >= 3:
                to_fill.append((ax, ay))
    for (ax, ay) in to_fill:
        grid[ax][ay] = "earth"
    print("   grass bits in the edge filled:", len(to_fill), "art pixels")


def slab_edges(styled_map, crossings):
    """Where the slabs start and end along the path (the same as make_styled_maps.lay_path): the edges of each
    crossing's square slab, and slabs as close to SLAB_LENGTH long as possible in between."""
    anchors = [0.0, styled_map.lengths[-1]]
    for (cx, cy, direction) in crossings:
        for i in range(len(styled_map.line)):
            if math.hypot(styled_map.line[i][0] - cx, styled_map.line[i][1] - cy) < 2.5:
                for edge in [styled_map.lengths[i] - styled.PATH_STONES / 2,
                             styled_map.lengths[i] + styled.PATH_STONES / 2]:
                    if 0 < edge < styled_map.lengths[-1]:
                        anchors.append(edge)
    anchors.sort()
    kept_anchors = []
    for anchor in anchors:
        if len(kept_anchors) == 0 or anchor - kept_anchors[-1] > 12:
            kept_anchors.append(anchor)
    edges = [0.0]
    for k in range(len(kept_anchors) - 1):
        gap = kept_anchors[k + 1] - kept_anchors[k]
        pieces = max(1, int(round(gap / styled.SLAB_LENGTH)))
        for piece in range(1, pieces + 1):
            edges.append(kept_anchors[k] + gap * piece / pieces)
    return edges


def slab_number_at(edges, length_along):
    """The number of the slab that is this far along the path."""
    number = 1
    while number < len(edges) and edges[number] < length_along:
        number = number + 1
    return number


def nearest_line_point(styled_map, buckets, sx, sy):
    """The index of the point on the path's middle line nearest to (sx, sy) (screen pixels)."""
    best = None
    best_distance = 0
    bx = int(sx // 16)
    by = int(sy // 16)
    for kx in range(bx - 4, bx + 5):
        for ky in range(by - 4, by + 5):
            if (kx, ky) not in buckets:
                continue
            for i in buckets[(kx, ky)]:
                distance = math.hypot(sx - styled_map.line[i][0], sy - styled_map.line[i][1])
                if best is None or distance < best_distance:
                    best = i
                    best_distance = distance
    if best is None:
        # (very far from the path - look at every point)
        for i in range(len(styled_map.line)):
            distance = math.hypot(sx - styled_map.line[i][0], sy - styled_map.line[i][1])
            if best is None or distance < best_distance:
                best = i
                best_distance = distance
    return best


def number_the_slabs(styled_map, grid):
    """Gives every stone art pixel the number of its slab (0 = not stone). Returns a list of columns."""
    crossings, joins = styled_map.find_joins()
    print("   crossings:", len(crossings))
    edges = slab_edges(styled_map, crossings)
    buckets = make_buckets(styled_map)
    columns = len(grid)
    rows = len(grid[0])
    numbers = []
    for ax in range(columns):
        column = []
        for ay in range(rows):
            number = 0
            if grid[ax][ay] == "stone":
                sx, sy = styled.to_screen(ax, ay)
                for (cx, cy, (ux, uy)) in crossings:
                    along = (sx - cx) * ux + (sy - cy) * uy
                    across = -(sx - cx) * uy + (sy - cy) * ux
                    if abs(along) <= styled.PATH_STONES / 2 and abs(across) <= styled.PATH_STONES / 2:
                        number = 100000 + int(cx)       # the square slab where the path crosses itself
                if number == 0:
                    best = nearest_line_point(styled_map, buckets, sx, sy)
                    number = slab_number_at(edges, styled_map.lengths[best])
            column.append(number)
        numbers.append(column)
    join_up_tiny_bits(numbers)
    return numbers


def join_up_tiny_bits(numbers):
    """Tiny bits of a slab (less than 45 art pixels, cut off from the rest of it) are joined on to the slab next to
    them that they touch the most (the same tidy-up as make_styled_maps.lay_path)."""
    columns = len(numbers)
    rows = len(numbers[0])
    seen = {}
    for x in range(columns):
        for y in range(rows):
            number = numbers[x][y]
            if number == 0 or (x, y) in seen:
                continue
            bit = [(x, y)]
            seen[(x, y)] = True
            position = 0
            while position < len(bit):
                px, py = bit[position]
                position = position + 1
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx = px + dx
                    ny = py + dy
                    if 0 <= nx < columns and 0 <= ny < rows and (nx, ny) not in seen and numbers[nx][ny] == number:
                        seen[(nx, ny)] = True
                        bit.append((nx, ny))
            if len(bit) >= 45:
                continue
            touching = {}
            for (px, py) in bit:
                for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx = px + dx
                    ny = py + dy
                    if 0 <= nx < columns and 0 <= ny < rows:
                        other = numbers[nx][ny]
                        if other != 0 and other != number:
                            touching[other] = touching.get(other, 0) + 1
            best = None
            for other in touching:
                if best is None or touching[other] > touching[best]:
                    best = other
            if best is not None:
                for (px, py) in bit:
                    numbers[px][py] = best


def slab_at(numbers, x, y):
    """The slab number of an art pixel (0 = not stone). Off the picture, the art pixel at the picture's edge is used,
    so a slab that runs off the edge (where the path comes in at the left) has no dark line along the edge."""
    x = max(0, min(len(numbers) - 1, x))
    y = max(0, min(len(numbers[0]) - 1, y))
    return numbers[x][y]


def neighbour_slab(numbers, grid, x, y, number):
    """The slab number of a neighbouring art pixel, used when drawing a stone. Dark earth counts as the same slab, so
    the stones keep their full width: the dark outline goes on the earth (where the old brown edge was), not on the
    edge of the stones."""
    cx = max(0, min(len(grid) - 1, x))
    cy = max(0, min(len(grid[0]) - 1, y))
    if grid[cx][cy] == "earth":
        return number
    return slab_at(numbers, x, y)


def draw_paving(styled_map, grid, numbers):
    """Draws the new paving on a small picture (one pixel per art pixel), with KEY wherever there is none. The stone
    colours and rules are the same as make_styled_maps.lay_path's (Map 4's look). The dark outline is drawn on the
    earth art pixels next to the stones (and on a stone's own edge only where it touches grass directly)."""
    style = styled_map.style
    columns = len(grid)
    rows = len(grid[0])
    small = pygame.Surface((columns, rows))
    small.fill(KEY)
    random.seed(232)
    slab_colours = {}
    edge_on_stone = 0
    for x in range(columns):
        for y in range(rows):
            if grid[x][y] == "earth":
                next_to_stone = False
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        nx = x + dx
                        ny = y + dy
                        if 0 <= nx < columns and 0 <= ny < rows and grid[nx][ny] == "stone":
                            next_to_stone = True
                if next_to_stone:
                    small.set_at((x, y), style["stone_edge"])   # the dark line round the outside of the stones
                else:
                    small.set_at((x, y), style["soil"])         # dark earth where the old brown edge was
                continue
            number = slab_at(numbers, x, y)
            if number == 0:
                continue
            if number not in slab_colours:
                slab_colours[number] = styled_map.tinted(styled.STONE[random.randint(0, len(styled.STONE) - 1)])
            left = neighbour_slab(numbers, grid, x - 1, y, number)
            right = neighbour_slab(numbers, grid, x + 1, y, number)
            up = neighbour_slab(numbers, grid, x, y - 1, number)
            down = neighbour_slab(numbers, grid, x, y + 1, number)
            if left == 0 or right == 0 or up == 0 or down == 0:
                colour = style["stone_edge"]                # touching grass: the dark line goes on the stone
                edge_on_stone = edge_on_stone + 1
            elif right != number or down != number:
                colour = style.get("stone_line", styled.STONE_LINE)     # the gap between two slabs
            elif (up != number and left != number) or (neighbour_slab(numbers, grid, x + 1, y - 1, number) != number
                                                        and up != number and
                                                        neighbour_slab(numbers, grid, x + 2, y, number) != number):
                colour = style.get("stone_line", styled.STONE_LINE)     # rounded corners
            elif up != number or left != number:
                colour = styled_map.tinted(styled.STONE_LIGHT)          # light on the top-left edge of each slab
            elif (neighbour_slab(numbers, grid, x + 1, y + 1, number) != number or
                  neighbour_slab(numbers, grid, x, y + 2, number) != number):
                colour = styled_map.tinted(styled.STONE_SHADE)          # and shade on the bottom-right edge
            else:
                colour = slab_colours[number]
                if random.random() < 0.05:
                    colour = styled_map.tinted(styled.STONE_SHADE)      # little marks in the stone
            small.set_at((x, y), colour)
    print("   stone art pixels touching grass directly (dark line on the stone):", edge_on_stone)
    return small


def nearest_grass(picture, x, y, untouchable):
    """The colour of the nearest grass pixel that is staying as it is (searching outwards in squares)."""
    width, height = picture.get_size()
    for reach in range(1, 40):
        for dx in range(-reach, reach + 1):
            for dy in [-reach, reach]:
                for (nx, ny) in [(x + dx, y + dy), (x + dy, y + dx)]:
                    if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in untouchable:
                        colour = picture.get_at((nx, ny))
                        # (ordinary grass only - not the bright green glow of a portal)
                        if is_grass(colour) and colour[1] < 130 and not in_portal_area(nx, ny):
                            return colour
    return picture.get_at((x, y))


def smooth_stone_mask(grid):
    """Change 234: the shape of the stones at twice the map's size, with smooth curved edges instead of 4 pixel
    steps. Each art pixel gets the average of the art pixels round it (the middle one counting most), that is
    stretched up smoothly, and everything more than half stone is stone."""
    columns = len(grid)
    rows = len(grid[0])
    field = pygame.Surface((columns, rows))
    for ax in range(columns):
        for ay in range(rows):
            total = 0
            for (dx, weight_x) in [(-3, 1), (-2, 3), (-1, 6), (0, 8), (1, 6), (2, 3), (3, 1)]:
                for (dy, weight_y) in [(-3, 1), (-2, 3), (-1, 6), (0, 8), (1, 6), (2, 3), (3, 1)]:
                    nx = ax + dx
                    ny = ay + dy
                    if 0 <= nx < columns and 0 <= ny < rows and grid[nx][ny] == "stone":
                        total = total + weight_x * weight_y
            value = total * 255 // 784
            field.set_at((ax, ay), (value, value, value))
    big = pygame.transform.smoothscale(field, (columns * ART * 2, rows * ART * 2))
    return pygame.mask.from_threshold(big, (255, 255, 255), (128, 128, 128, 255))


def fill_colours_outwards(small, grid, edge_colour):
    """A copy of the paving drawing where every stone colour is spread 2 art pixels outwards (and over the dark line
    drawn on a stone's own edge), so the smooth shape always has stone colour to show right up to its edge."""
    columns = len(grid)
    rows = len(grid[0])
    colours = {}
    for ax in range(columns):
        for ay in range(rows):
            if grid[ax][ay] == "stone":
                colour = small.get_at((ax, ay))
                if (colour.r, colour.g, colour.b) != edge_colour:
                    colours[(ax, ay)] = colour
    for repeat in range(3):
        added = {}
        for (ax, ay) in colours:
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                spot = (ax + dx, ay + dy)
                if spot not in colours and 0 <= spot[0] < columns and 0 <= spot[1] < rows:
                    added[spot] = colours[(ax, ay)]
        for spot in added:
            colours[spot] = added[spot]
    filled = pygame.Surface((columns, rows))
    filled.fill(edge_colour)
    for spot in colours:
        filled.set_at(spot, colours[spot])
    return filled


def on_a_portal(x, y, picture):
    """True if a map pixel is really part of a portal's picture (its frame, ring or hole), so the paving must go
    behind it. (Change 236: before, the whole oval round each portal was left alone, which made the path look thin
    where it meets the portals.)"""
    colour = picture.get_at((x, y))
    portal_colour = (colour.r > colour.g >= colour.b - 5 and colour.r - colour.b > 22 or
                     colour.g - colour.r > 25 or max(colour.r, colour.g, colour.b) < 48)
    # the start portal (on the left)
    if ((x - 43) / 44) ** 2 + ((y - 769) / 58) ** 2 <= 1.0:
        return True
    if ((x - 43) / 56) ** 2 + ((y - 769) / 69) ** 2 <= 1.0 and portal_colour:
        return True
    # the exit portal (at the bottom)
    if ((x - 155) / 92) ** 2 + ((y - 995) / 42) ** 2 <= 1.0:
        return y >= 975 or portal_colour
    return False


def put_it_together(picture, small, grid, stones, edge):
    """The final picture: the new paving with a smooth dark outline round it (never on a portal), and any pixels of
    the old path left outside it covered with the nearest grass. Everything else is left exactly as it was.
    Returns the new picture."""
    width, height = picture.get_size()
    edge_colour = styled.STYLES[1]["stone_edge"]
    stone_mask = smooth_stone_mask(grid)
    # the outline: the stone shape made OUTLINE pixels fatter (worked out at twice the size)
    reach = OUTLINE * 2
    disc_surface = pygame.Surface((reach * 2 + 1, reach * 2 + 1), pygame.SRCALPHA)
    pygame.draw.circle(disc_surface, (255, 255, 255, 255), (reach, reach), reach)
    disc = pygame.mask.from_surface(disc_surface)
    fat_mask = pygame.mask.Mask((width * 2, height * 2))
    stone_mask.convolve(disc, fat_mask, (-reach, -reach))
    # draw it at twice the size, then shrink it smoothly: that softens the edges (anti-aliasing)
    colours = pygame.transform.scale(fill_colours_outwards(small, grid, edge_colour), (width * 2, height * 2))
    colours = colours.convert_alpha()
    layer = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
    layer.fill((edge_colour[0], edge_colour[1], edge_colour[2], 0))
    fat_mask.to_surface(layer, setcolor=(edge_colour[0], edge_colour[1], edge_colour[2], 255), unsetcolor=None)
    stone_mask.to_surface(layer, setsurface=colours, unsetcolor=None)
    layer = pygame.transform.smoothscale(layer, (width, height))
    result = picture.copy()
    # first put grass wherever the old path was (or the new edge is see-through), then lay the new paving on top
    paved = set()
    leftovers = []
    for y in range(height):
        for x in range(width):
            if on_a_portal(x, y, picture):
                continue
            alpha = layer.get_at((x, y)).a
            if alpha > 0:
                paved.add((x, y))
            if alpha < 255 and ((x, y) in stones or (x, y) in edge):
                leftovers.append((x, y))
    untouchable = set(paved)
    for pixel in stones:
        untouchable.add(pixel)
    for pixel in edge:
        untouchable.add(pixel)
    for (x, y) in leftovers:
        result.set_at((x, y), nearest_grass(picture, x, y, untouchable))
    for (x, y) in paved:
        new = layer.get_at((x, y))
        old = result.get_at((x, y))
        share = new.a / 255
        result.set_at((x, y), (int(new.r * share + old.r * (1 - share)), int(new.g * share + old.g * (1 - share)),
                               int(new.b * share + old.b * (1 - share))))
    print("   paved", len(paved), "pixels, covered", len(leftovers), "left-over pixels with grass")
    return result


def new_picture(picture):
    """Does every step (see the top of this file) and returns the new picture and the masks it used."""
    width, height = picture.get_size()
    styled_map = styled.StyledMap(1)
    corridor = corridor_mask(styled_map, width, height)
    kinds = sort_pixels(picture, corridor)
    stones = find_stones(styled_map, kinds, width, height)
    print("   stone pixels found:", len(stones))
    fill_small_holes(stones, width, height)
    centre_the_line(styled_map, stones)
    straight = straighten_the_straights(styled_map)
    edge = find_brown_edge(picture, stones, kinds, width, height)
    print("   brown edge pixels found:", len(edge))
    grid = make_art_grid(stones, edge, width, height)
    buckets = make_buckets(styled_map)
    fill_notches(styled_map, buckets, grid, "stone")
    regularise_footprint(styled_map, buckets, grid, straight)
    tidy_earth(grid)
    fill_notches(styled_map, buckets, grid, "edge")
    numbers = number_the_slabs(styled_map, grid)
    small = draw_paving(styled_map, grid, numbers)
    result = put_it_together(picture, small, grid, stones, edge)
    return result, stones, edge, grid


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((10, 10))
    old_picture = pygame.image.load(sys.argv[1]).convert()
    made, stone_pixels, edge_pixels, art_grid = new_picture(old_picture)
    pygame.image.save(made, sys.argv[2])
    print("saved", sys.argv[2])
