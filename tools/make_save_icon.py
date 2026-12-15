# tools/make_save_icon.py - Change 217: makes assets/Titles/save.png, a floppy disk in the same style as the other
# 32 x 32 button pictures (settings.png, help.png ...). It starts from settings.png (so the stone tile matches),
# wipes the picture off the tile and draws the floppy disk on it, pixel by pixel.
# Run it from the project folder:  python tools/make_save_icon.py

import os

import pygame

pygame.init()

TITLES = os.path.join("assets", "Titles")
TILE_COLOUR = (86, 112, 132, 255)           # the middle of the tile (the 'c' of settings.png)
COLOURS = {"b": (24, 32, 48, 255), "e": (170, 196, 210, 255), "d": (86, 112, 132, 255)}

# The floppy disk: b = dark body, e = light (shutter and label), d = the lines on the label, . = leave the tile
FLOPPY = [
    "bbbbbbbbbbbbb...",
    "bbeeeeeeeebbbb..",
    "bbeeeeebbebbbbb.",
    "bbeeeeebbebbbbbb",
    "bbeeeeeeeebbbbbb",
    "bbbbbbbbbbbbbbbb",
    "bbbbbbbbbbbbbbbb",
    "bbeeeeeeeeeeeebb",
    "bbeddddddddddebb",
    "bbeeeeeeeeeeeebb",
    "bbeddddddddddebb",
    "bbeeeeeeeeeeeebb",
    "bbeeeeeeeeeeeebb",
    "bbbbbbbbbbbbbbbb",
    "bbbbbbbbbbbbbbbb",
]

tile = pygame.image.load(os.path.join(TITLES, "settings.png"))
for y in range(6, 23):                      # wipe the lines picture off the middle of the tile
    for x in range(5, 27):
        tile.set_at((x, y), TILE_COLOUR)
left = 8
top = 7
for row in range(len(FLOPPY)):
    for column in range(len(FLOPPY[row])):
        letter = FLOPPY[row][column]
        if letter != ".":
            tile.set_at((left + column, top + row), COLOURS[letter])
pygame.image.save(tile, os.path.join(TITLES, "save.png"))
print("saved", os.path.join(TITLES, "save.png"))
