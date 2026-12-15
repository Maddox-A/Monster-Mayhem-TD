# tools/make_boss_sway.py - Change 213: gives the Boss's arms a swing while he walks.
# The original walk pictures hardly moved the arms, so he looked stiff. This cuts each arm out of every frame
# of assets/Originals/Boss/boss_walk_side (before the arm sway).png, swings it a few degrees about its shoulder
# (the two arms swing opposite ways, like a real walk) and saves the result as assets/Monsters/Boss/boss_walk_side.png.
# Run it from the project folder:  python tools/make_boss_sway.py

import math
import os

import pygame

pygame.init()

ORIGINAL = os.path.join("assets", "Originals", "Boss", "boss_walk_side (before the arm sway).png")
OUTPUT = os.path.join("assets", "Monsters", "Boss", "boss_walk_side.png")
FRAMES = 16             # frames in the walk (settings.py MONSTER_WALK_FRAMES)
SWING = 8               # the most degrees an arm swings either way

# The outline of each arm in one frame (points x, y), and the shoulder it swings about
FRONT_ARM = [(262, 172), (300, 166), (350, 180), (366, 212), (356, 256), (312, 266), (272, 252), (256, 214)]
FRONT_SHOULDER = (285, 175)
BACK_ARM = [(92, 160), (130, 150), (190, 165), (206, 210), (196, 262), (150, 276), (104, 262), (88, 205)]
BACK_SHOULDER = (150, 150)


def cut_out(frame, outline):
    """Returns a copy of the frame that only keeps the picture inside the outline (the rest is see-through)."""
    mask = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), outline)
    piece = frame.copy()
    piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return piece


def swing_arm(frame, result, outline, shoulder, degrees):
    """Draws the arm from frame onto result, turned by degrees about the shoulder."""
    piece = cut_out(frame, outline)
    width, height = piece.get_size()
    big = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
    big.blit(piece, (width - shoulder[0], height - shoulder[1]))      # the shoulder is now in the middle
    turned = pygame.transform.rotate(big, degrees)
    result.blit(turned, (shoulder[0] - turned.get_width() // 2, shoulder[1] - turned.get_height() // 2))


sheet = pygame.image.load(ORIGINAL)
frame_width = sheet.get_width() // FRAMES
new_sheet = pygame.Surface(sheet.get_size(), pygame.SRCALPHA)
for number in range(FRAMES):
    frame = pygame.Surface((frame_width, sheet.get_height()), pygame.SRCALPHA)
    frame.blit(sheet, (0, 0), pygame.Rect(number * frame_width, 0, frame_width, sheet.get_height()))
    result = frame.copy()
    angle = SWING * math.sin(2 * math.pi * number / FRAMES)
    swing_arm(frame, result, BACK_ARM, BACK_SHOULDER, angle)
    swing_arm(frame, result, FRONT_ARM, FRONT_SHOULDER, -angle)      # the other way
    new_sheet.blit(result, (number * frame_width, 0))
pygame.image.save(new_sheet, OUTPUT)
print("saved", OUTPUT)
