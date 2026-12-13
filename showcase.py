# showcase.py
# SHOWCASE BUILD - a tester full of ideas to make Monster Mayhem TD feel like a game you could sell.
# It is NOT the real game (that is main.py, which is unchanged). Run this file to try the ideas, then
# pick the ones you want and they can be moved into main.py one change at a time.
#
# It runs the real game from main.py and adds on top of it (nothing in main.py is changed):
#   "Game feel" (juice):   damage numbers, hit flashes, sparks, monsters bursting into goo, "+crystals" pop-ups,
#                          screen shake (only for big moments), red flash when you lose health, low health heartbeat
#   Sound:                 8-bit sound effects and a spooky chiptune music loop, made by the code itself
#                          (no sound files needed) - the Sound and Music buttons in Settings switch them on/off
#   Hero powers:           Q Meteor Strike, W Frost Nova, E Bounty (with cooldowns, like Kingdom Rush)
#   Waves:                 next-wave preview with warnings, a countdown between waves, bonus crystals for
#                          calling a wave early, a big Boss health bar, "A BOSS APPROACHES!" warning
#   Controls:              1-8 pick a defence, right click cancels, Space starts the wave, F fast forward,
#                          P pause, T changes what a tower aims at (First / Last / Strongest / Closest), H help
#   Polish:                pixel-art HUD with a rolling crystal counter, pixel cursor, weather on each map
#                          (fireflies, blowing sand, snow), upgrade stars under towers, range shown on hover
#   Progress:              10 achievements with pop-up messages, saved to showcase_save.json with your best wave
#                          on each map, and a results screen with stars, stats and your MVP tower
#   Almanac:               the "Towers & Monsters" button on the main menu now opens a page about every monster
#                          (walking) and every defence
#
# Ideas came from looking at how other tower defence games do things (Kingdom Rush, Bloons TD, Defender's Quest)
# and from articles about "game juice" - but nothing is copied, it all uses Monster Mayhem's own monsters and art.

import os
import math
import random
import json
from array import array

import main
from main import *


# ---------- Showcase settings (kept here so settings.py isn't changed) ----------
SAVE_FILE = os.path.join(BASE_DIR, "showcase_save.json")
ART_PIXEL = 3                   # each "art pixel" of the little pixel-art icons is 3x3 screen pixels
MAX_PARTICLES = 700             # never more than this many particles on one side (so it can't slow down)
HIT_FLASH_FRAMES = 5            # a monster flashes white for this many frames when it is hit
SHAKE_FADE = 0.85               # screen shake gets this much smaller every frame
WAVE_COUNTDOWN = 20 * FPS       # after wave 1, the next wave starts by itself after 20 seconds...
EARLY_BONUS_PER_SECOND = 2      # ...or start it early for 2 crystals for every second left
LOW_HEALTH = 30                 # at or below this health the screen pulses red and a heartbeat plays
COMBO_TIME = 90                 # defeat another monster within 1.5 seconds to keep a combo going
METEOR_RADIUS = 90              # Meteor Strike: how big the explosion is...
METEOR_DAMAGE = 300             # ...how much damage it does to every monster in it...
METEOR_FALL_FRAMES = 40         # ...how long the meteor takes to fall...
METEOR_COOLDOWN = 45 * FPS      # ...and how long until it can be used again
FROST_TIME = 240                # Frost Nova: slows every monster on the map for 4 seconds
FROST_COOLDOWN = 60 * FPS
BOUNTY_TIME = 10 * FPS          # Bounty: double crystals for defeating monsters for 10 seconds
BOUNTY_COOLDOWN = 90 * FPS
TARGET_MODES = ["First", "Last", "Strongest", "Closest"]

# Colours of the letters used in the pixel-art pictures below ("." = see-through)
ART_COLOURS = {"k": (22, 14, 30), "w": (255, 255, 255), "r": (230, 50, 60), "R": (140, 20, 40),
               "y": (255, 214, 64), "Y": (214, 140, 30), "o": (255, 130, 40), "b": (150, 220, 255),
               "B": (60, 130, 230), "g": (120, 230, 80), "G": (40, 130, 50), "p": (190, 110, 255),
               "e": (150, 150, 160), "E": (80, 80, 92), "c": (255, 240, 200)}

HEART_ART = [".kk.kk.",
             "krrkrrk",
             "krwrrrk",
             "krrrrrk",
             ".krrRk.",
             "..kRk..",
             "...k..."]
SKULL_ART = ["..kkkkk..",
             ".kwwwwwk.",
             "kwwwwwwwk",
             "kwkkwkkwk",
             "kwkkwkkwk",
             "kwwwkwwwk",
             ".kwwwwwk.",
             "..kwkwk..",
             "..kkkkk.."]
STAR_ART = ["....k....",
            "...kyk...",
            "kkkkyykkk",
            "kyyyyyyyk",
            ".kyyyyyk.",
            ".kyyYyyk.",
            "kyyk.kyyk",
            "kkk...kkk"]
EMPTY_STAR_ART = ["....k....",
                  "...kEk...",
                  "kkkkEEkkk",
                  "kEEEEEEEk",
                  ".kEEEEEk.",
                  ".kEEEEEk.",
                  "kEEk.kEEk",
                  "kkk...kkk"]
METEOR_ART = ["y........",
              ".yo......",
              "..oo.....",
              "...orkk..",
              "....kEEk.",
              "...kEeEEk",
              "...kEEEek",
              "....kEEk.",
              ".....kk.."]
SNOWFLAKE_ART = ["....b....",
                 ".b..b..b.",
                 "..b.b.b..",
                 "...bbb...",
                 "bbbbwbbbb",
                 "...bbb...",
                 "..b.b.b..",
                 ".b..b..b.",
                 "....b...."]
BAG_ART = ["...kkk...",
           "....k....",
           "...kyk...",
           "..kyyyk..",
           ".kyyYyyk.",
           "kyyYyYyyk",
           "kyyyYyyyk",
           "kyyyyyyyk",
           ".kkkkkkk."]
TROPHY_ART = [".kkkkkkk.",
              "kkyyyyykk",
              "k.kyyyk.k",
              ".kkyyykk.",
              "...kyk...",
              "...kyk...",
              "...kyk...",
              "..kyyyk..",
              "..kkkkk.."]
CURSOR_ART = ["k..........",
              "kk.........",
              "kwk........",
              "kwwk.......",
              "kwwwk......",
              "kwwwwk.....",
              "kwwwwwk....",
              "kwwwwwwk...",
              "kwwwwwwwk..",
              "kwwwwwkkkk.",
              "kwwkwwk....",
              "kwk.kwwk...",
              "kk..kwwk...",
              "k....kwwk..",
              ".....kwwk..",
              "......kk..."]

# What the Almanac says about each monster (from Maddox's monster designs)
MONSTER_NOTES = {"Grunt": "The main horde. Comes in big numbers to swamp your defences.",
                 "Tank": "Huge health and slow. A meat shield for the monsters behind it.",
                 "Flyer": "Flies over spikes and barriers. Only towers that hit Air can reach it.",
                 "Splitter": "Splits into 3 quick Splitlings when it is beaten.",
                 "Runner": "Very weak but extremely fast. Slips past slow defences.",
                 "Boss": "Massive. Stamps the ground and stuns towers near it."}

# Achievements: (id, name, what you have to do)
ACHIEVEMENTS = [("monster_mash", "Monster Mash", "Defeat your first monster"),
                ("pest_control", "Pest Control", "Defeat 100 monsters in one game"),
                ("giant_slayer", "Giant Slayer", "Defeat a Boss"),
                ("not_today", "Not Today!", "Beat a wave without losing health"),
                ("fully_loaded", "Fully Loaded", "Buy both upgrades on one tower"),
                ("architect", "Architect", "Have 10 towers at once"),
                ("hoarder", "Crystal Hoarder", "Save up 1000 crystals"),
                ("early_bird", "Early Bird", "Call a wave early"),
                ("big_bang", "Big Bang", "Defeat 5 monsters with one Meteor"),
                ("mayhem", "MAYHEM!", "Get a 10 monster combo")]


# ---------- Pixel-art helpers ----------

def make_art(rows, pixel):
    """Turns a picture made of letters (see ART_COLOURS) into a Surface, each letter a pixel x pixel square."""
    width = len(rows[0]) * pixel
    height = len(rows) * pixel
    picture = pygame.Surface((width, height), pygame.SRCALPHA)
    for row in range(len(rows)):
        for column in range(len(rows[row])):
            letter = rows[row][column]
            if letter != ".":
                pygame.draw.rect(picture, ART_COLOURS[letter], (column * pixel, row * pixel, pixel, pixel))
    return picture


pixel_text_cache = {}


def make_pixel_text(text, size, colour):
    """Writing that looks like pixel art, with hard edges (no smoothing) and a black outline.
    Big writing (titles) is written at half size and then doubled, so its pixels are chunky 2x2 blocks.
    Small writing would be too hard to read that way, so it is written at full size (still hard-edged).
    The pictures are kept in a dictionary, so the same writing isn't made again every frame."""
    key = (text, size, colour)
    if key in pixel_text_cache:
        return pixel_text_cache[key]
    if len(pixel_text_cache) > 600:
        pixel_text_cache.clear()        # (stops the dictionary growing forever with damage numbers)
    if size >= 40:
        scale = 2
    else:
        scale = 1
    font = get_font(size // scale)
    letters = font.render(text, False, colour)
    outline = font.render(text, False, BLACK)
    thick = 2 // scale                  # outline thickness before scaling (2 pixels after)
    small = pygame.Surface((letters.get_width() + thick * 2, letters.get_height() + thick * 2), pygame.SRCALPHA)
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx != 0 or dy != 0:
                small.blit(outline, (thick + dx, thick + dy))
    small.blit(letters, (thick, thick))
    picture = pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))
    pixel_text_cache[key] = picture
    return picture


def draw_pixel_text(surface, text, size, colour, centre, alpha=255):
    """Draws pixel writing with its middle at centre (alpha: 255 = solid, 0 = invisible)."""
    picture = make_pixel_text(text, size, colour)
    if alpha < 255:
        picture = picture.copy()
        picture.set_alpha(alpha)
    surface.blit(picture, picture.get_rect(center=centre))


def draw_pixel_panel(surface, rect, fill, border=(22, 14, 30)):
    """A chunky pixel-style box: a dark border, a light line along the top and left, a dark line along the
    bottom and right (so it looks raised), and a see-through fill."""
    box = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    box.fill(fill)
    surface.blit(box, rect)
    pygame.draw.rect(surface, border, rect, 3)
    light = (min(fill[0] + 60, 255), min(fill[1] + 60, 255), min(fill[2] + 60, 255))
    dark = (fill[0] // 2, fill[1] // 2, fill[2] // 2)
    pygame.draw.line(surface, light, (rect.x + 3, rect.y + 3), (rect.right - 4, rect.y + 3), 2)
    pygame.draw.line(surface, light, (rect.x + 3, rect.y + 3), (rect.x + 3, rect.bottom - 4), 2)
    pygame.draw.line(surface, dark, (rect.x + 3, rect.bottom - 4), (rect.right - 4, rect.bottom - 4), 2)
    pygame.draw.line(surface, dark, (rect.right - 4, rect.y + 3), (rect.right - 4, rect.bottom - 4), 2)


def make_vignette(colour):
    """A see-through picture the size of the screen that is coloured round the edges and clear in the middle.
    Used for the red flash when you lose health (and the blue one for Frost Nova). Made once."""
    picture = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    steps = 45
    for step in range(steps):
        strength = 1 - step / steps
        alpha = int(170 * strength * strength)
        rect = pygame.Rect(step * 4, step * 4, WIDTH - step * 8, HEIGHT - step * 8)
        pygame.draw.rect(picture, (colour[0], colour[1], colour[2], alpha), rect, 4)
    return picture


white_pictures = {}


def get_white_picture(picture):
    """An all-white copy of a monster's picture (same shape), used for the flash when it is hit.
    Kept in a dictionary, so each picture is only turned white once."""
    key = id(picture)
    if key in white_pictures and white_pictures[key][0] is picture:
        return white_pictures[key][1]
    mask = pygame.mask.from_surface(picture)
    white = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    white_pictures[key] = (picture, white)
    return white


monster_colours = {}


def get_monster_colours(monster):
    """Three colours for a monster's goo when it is defeated: its average colour, a lighter one and a darker one.
    Worked out from its own picture, so a new monster gets the right colours automatically."""
    if monster.kind in monster_colours:
        return monster_colours[monster.kind]
    picture = monster.animations["right"][0]
    average = pygame.transform.average_color(picture, picture.get_rect(), True)
    red = average[0]
    green = average[1]
    blue = average[2]
    lighter = (min(red + 70, 255), min(green + 70, 255), min(blue + 70, 255))
    darker = (red // 2, green // 2, blue // 2)
    colours = [(red, green, blue), lighter, darker]
    monster_colours[monster.kind] = colours
    return colours


# ---------- Sound: 8-bit sound effects and music made by the code ----------

class SoundBank:
    """Makes every sound effect when the game starts, by working out the wave shape sample by sample
    (like an old games console's sound chip), so no sound files are needed. Also makes the music."""

    def __init__(self):
        self.sounds = {}
        self.last_played = {}           # when each sound was last played (so 20 towers firing isn't deafening)
        self.music_parts = []           # the bass, tune and drums loops - played together on 3 channels
        self.music_playing = False
        self.working = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2)
            settings = pygame.mixer.get_init()
            self.rate = settings[0]
            self.channels = settings[2]
            pygame.mixer.set_num_channels(32)
            pygame.mixer.set_reserved(3)        # channels 0-2 are kept for the music
        except pygame.error:
            self.working = False                # no sound card: the game still works, just silently
            return
        self.make_sound_effects()
        self.make_music()

    def make_samples(self, parts, wave, volume):
        """Works out the samples of one sound. parts: list of (start pitch, end pitch, seconds) - the pitch
        slides from start to end. wave: "square" (buzzy), "triangle" (soft) or "noise" (hiss/crash).
        It fades out over its length. Returns an array of 16-bit samples."""
        samples = array("h")
        total = 0
        for part in parts:
            total = total + int(part[2] * self.rate)
        done = 0
        phase = 0.0
        noise_value = 0.0
        for part in parts:
            start_pitch = part[0]
            end_pitch = part[1]
            count = int(part[2] * self.rate)
            for number in range(count):
                pitch = start_pitch + (end_pitch - start_pitch) * number / count
                phase = phase + pitch / self.rate
                if phase >= 1:
                    phase = phase - int(phase)
                    noise_value = random.uniform(-1, 1)     # noise picks a new random level every cycle
                if wave == "square":
                    if phase < 0.5:
                        value = 1
                    else:
                        value = -1
                elif wave == "triangle":
                    value = 4 * abs(phase - 0.5) - 1
                else:
                    value = noise_value
                fade = 1 - done / total
                if done < 200:
                    fade = fade * done / 200            # a tiny fade in, so it doesn't click
                sample = int(value * volume * fade * 32000)
                for channel in range(self.channels):
                    samples.append(sample)
                done = done + 1
        return samples

    def add(self, name, parts, wave, volume):
        self.sounds[name] = pygame.mixer.Sound(buffer=self.make_samples(parts, wave, volume).tobytes())

    def make_sound_effects(self):
        """Every sound effect: (start pitch, end pitch, seconds) parts."""
        self.add("shoot_Standard", [(900, 500, 0.05)], "square", 0.12)
        self.add("shoot_Splash", [(220, 50, 0.16)], "noise", 0.3)
        self.add("shoot_Slowing", [(1300, 1700, 0.07)], "triangle", 0.25)
        self.add("shoot_Poison", [(500, 260, 0.08)], "square", 0.1)
        self.add("shoot_Sniper", [(3000, 400, 0.12)], "noise", 0.35)
        self.add("pop", [(250, 900, 0.07)], "square", 0.14)
        self.add("coin", [(988, 988, 0.05), (1319, 1319, 0.1)], "square", 0.1)
        self.add("hurt", [(220, 60, 0.3)], "square", 0.25)
        self.add("slam", [(120, 30, 0.4)], "noise", 0.5)
        self.add("wave", [(262, 262, 0.1), (330, 330, 0.1), (392, 392, 0.1), (523, 523, 0.25)], "square", 0.16)
        self.add("wave_clear", [(523, 523, 0.08), (659, 659, 0.08), (784, 784, 0.2)], "triangle", 0.35)
        self.add("place", [(500, 150, 0.08)], "square", 0.18)
        self.add("pick", [(700, 1000, 0.04)], "triangle", 0.25)
        self.add("upgrade", [(523, 523, 0.06), (659, 659, 0.06), (784, 784, 0.06), (1047, 1047, 0.15)],
                 "square", 0.14)
        self.add("sell", [(1319, 1319, 0.06), (988, 988, 0.12)], "square", 0.12)
        self.add("boom", [(160, 25, 0.7)], "noise", 0.6)
        self.add("whistle", [(1800, 600, 0.6)], "triangle", 0.15)
        self.add("frost", [(2000, 3000, 0.1), (3000, 1500, 0.4)], "triangle", 0.25)
        self.add("bounty", [(784, 784, 0.06), (1047, 1047, 0.06), (1319, 1319, 0.06), (1568, 1568, 0.2)],
                 "triangle", 0.3)
        self.add("achievement", [(659, 659, 0.1), (784, 784, 0.1), (1047, 1047, 0.1), (1319, 1319, 0.3)],
                 "triangle", 0.35)
        self.add("roar", [(90, 60, 0.3), (60, 110, 0.3), (110, 40, 0.4)], "square", 0.22)
        self.add("heartbeat", [(60, 40, 0.08), (40, 40, 0.1), (60, 40, 0.1)], "triangle", 0.6)
        self.add("nope", [(160, 140, 0.15)], "square", 0.15)
        self.add("win", [(523, 523, 0.15), (659, 659, 0.15), (784, 784, 0.15), (1047, 1047, 0.5)], "square", 0.15)
        self.add("lose", [(392, 392, 0.25), (370, 370, 0.25), (349, 349, 0.25), (330, 260, 0.6)], "square", 0.15)
        # How long (milliseconds) before the same sound can play again
        self.gaps = {"shoot_Standard": 70, "shoot_Poison": 90, "shoot_Slowing": 90, "shoot_Splash": 90,
                     "shoot_Sniper": 60, "pop": 45, "coin": 60}

    def play(self, name):
        """Plays a sound effect (if it hasn't just been played)."""
        if not self.working or name not in self.sounds:
            return
        now = pygame.time.get_ticks()
        gap = 40
        if name in self.gaps:
            gap = self.gaps[name]
        if name in self.last_played and now - self.last_played[name] < gap:
            return
        self.last_played[name] = now
        self.sounds[name].play()

    def make_note(self, midi_number, seconds, wave, volume):
        """One note of the music. midi_number: which note (69 = the A above middle C, +12 = an octave up).
        0 = a rest (silence)."""
        if midi_number == 0:
            silence = array("h")
            count = int(seconds * self.rate) * self.channels
            for number in range(count):
                silence.append(0)
            return silence
        pitch = 440 * 2 ** ((midi_number - 69) / 12)
        return self.make_samples([(pitch, pitch, seconds)], wave, volume)

    def make_loop(self, notes, seconds, wave, volume):
        """A whole music part: each note in the list lasts the same time. Notes that come up again are only
        made once (kept in a dictionary) and copied, which is much quicker."""
        made = {}
        loop = array("h")
        for note in notes:
            if note not in made:
                made[note] = self.make_note(note, seconds, wave, volume)
            loop.extend(made[note])
        return pygame.mixer.Sound(buffer=loop.tobytes())

    def make_music(self):
        """A spooky 8 second chiptune loop in A minor: Am - F - Dm - E (the E chord has a G#, which makes it
        sound creepy). Three parts the same length, played together, so they always stay in time."""
        bass = []
        for root in [45, 41, 38, 40]:                   # A, F, D, E
            for step in [0, 12, 0, 12, 7, 12, 0, 12]:   # bouncing between the note, its octave and its fifth
                bass.append(root + step)
        tune = [69, 0, 72, 0, 76, 74, 72, 0,
                69, 0, 72, 0, 77, 76, 72, 0,
                74, 0, 77, 0, 81, 79, 77, 74,
                76, 0, 80, 0, 83, 0, 80, 76]
        drums = []
        for beat in range(32):
            if beat % 2 == 0:
                drums.append(1)
            else:
                drums.append(2)
        self.music_parts.append(self.make_loop(bass, 0.25, "triangle", 0.35))
        self.music_parts.append(self.make_loop(tune, 0.25, "square", 0.05))
        # Drums: a short hiss on every half beat (louder on the beat)
        hits = {1: self.make_samples([(9000, 6000, 0.05)], "noise", 0.12),
                2: self.make_samples([(9000, 6000, 0.03)], "noise", 0.05)}
        loop = array("h")
        quarter = int(0.25 * self.rate) * self.channels
        for drum in drums:
            hit = hits[drum]
            loop.extend(hit)
            for number in range(quarter - len(hit)):
                loop.append(0)
        self.music_parts.append(pygame.mixer.Sound(buffer=loop.tobytes()))

    def set_music(self, on):
        """Starts or stops the music loop (on = True / False)."""
        if not self.working:
            return
        if on and not self.music_playing:
            for number in range(len(self.music_parts)):
                pygame.mixer.Channel(number).play(self.music_parts[number], loops=-1)
            self.music_playing = True
        elif not on and self.music_playing:
            for number in range(len(self.music_parts)):
                pygame.mixer.Channel(number).stop()
            self.music_playing = False


# ---------- Effects ----------

class Particle:
    """One square "art pixel" flying through the air (sparks, goo, dust, ice). It shrinks as it fades out."""

    def __init__(self, x, y, speed_x, speed_y, colour, size, life, gravity=0.0):
        self.x = x
        self.y = y
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.colour = colour
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self):
        self.x = self.x + self.speed_x
        self.y = self.y + self.speed_y
        self.speed_y = self.speed_y + self.gravity
        self.speed_x = self.speed_x * 0.96          # air slows it down a little
        self.life = self.life - 1

    def is_finished(self):
        return self.life <= 0

    def draw(self, surface):
        size = math.ceil(self.size * self.life / self.max_life)
        pygame.draw.rect(surface, self.colour, (int(self.x) - size // 2, int(self.y) - size // 2, size, size))


class FloatingText:
    """Writing that pops up, floats upwards and fades away (damage numbers, "+5" crystals, "UPGRADED!")."""

    def __init__(self, x, y, text, colour, size, life=55):
        self.x = x
        self.y = y
        self.picture = make_pixel_text(text, size, colour)
        self.life = life
        self.max_life = life
        self.rise = 1.6                 # pixels it floats up each frame (slows down over time)

    def update(self):
        self.y = self.y - self.rise
        self.rise = self.rise * 0.94
        self.life = self.life - 1

    def is_finished(self):
        return self.life <= 0

    def draw(self, surface):
        age = self.max_life - self.life
        picture = self.picture
        if age < 6:
            # Pops in: starts 1.5x bigger and shrinks to normal size
            grow = 1 + 0.5 * (6 - age) / 6
            picture = pygame.transform.scale(picture, (int(picture.get_width() * grow),
                                                       int(picture.get_height() * grow)))
        if self.life < 20:
            picture = picture.copy()
            picture.set_alpha(int(255 * self.life / 20))
        surface.blit(picture, picture.get_rect(center=(int(self.x), int(self.y))))


class DeathGhost:
    """A defeated monster's last picture, squashing flat, stretching wide and fading in a moment (so it doesn't
    just vanish)."""

    def __init__(self, picture, x, y):
        self.picture = picture
        self.x = x
        self.y = y
        self.life = 16

    def update(self):
        self.life = self.life - 1

    def is_finished(self):
        return self.life <= 0

    def draw(self, surface):
        done = 1 - self.life / 16
        width = int(self.picture.get_width() * (1 + 0.4 * done))
        height = int(self.picture.get_height() * (1 - 0.8 * done))
        if height < 1:
            return
        picture = pygame.transform.scale(get_white_picture(self.picture), (width, height))
        picture.set_alpha(int(200 * (1 - done)))
        surface.blit(picture, picture.get_rect(midbottom=(int(self.x), int(self.y))))


class Ring:
    """A ring that grows and fades (placing a tower, an upgrade, a meteor landing)."""

    def __init__(self, x, y, size, colour, life=20, thickness=3):
        self.x = int(x)
        self.y = int(y)
        self.size = size
        self.colour = colour
        self.life = life
        self.max_life = life
        self.thickness = thickness

    def update(self):
        self.life = self.life - 1

    def is_finished(self):
        return self.life <= 0

    def draw(self, surface):
        done = 1 - self.life / self.max_life
        radius = int(self.size * (0.3 + 0.7 * done))
        width = max(1, int(self.thickness * (1 - done)) + 1)
        pygame.draw.circle(surface, self.colour, (self.x, self.y), radius, width)


class MeteorStrike:
    """A meteor falling from the sky onto (x, y). When it lands (see update) it explodes."""

    def __init__(self, x, y, picture):
        self.x = x
        self.y = y
        self.picture = picture
        self.timer = METEOR_FALL_FRAMES

    def get_position(self):
        """Where the meteor is now: it comes in from the top right and speeds up as it falls."""
        done = 1 - self.timer / METEOR_FALL_FRAMES
        done = done * done
        x = self.x + 300 * (1 - done)
        y = self.y - 560 * (1 - done)
        return (x, y)

    def update(self):
        """Moves it on by one frame. Returns True on the frame it lands."""
        self.timer = self.timer - 1
        return self.timer <= 0

    def draw(self, surface):
        # The target on the ground: a red circle that pulses
        pulse = 0.85 + 0.15 * math.sin(self.timer * 0.5)
        pygame.draw.circle(surface, (255, 60, 40), (int(self.x), int(self.y)), int(METEOR_RADIUS * pulse), 3)
        position = self.get_position()
        surface.blit(self.picture, self.picture.get_rect(center=(int(position[0]), int(position[1]))))


class Toast:
    """A message that slides in from the right (e.g. "Achievement unlocked!"), waits, then slides back out."""

    def __init__(self, title, text, icon):
        self.title = title
        self.text = text
        self.icon = icon
        self.timer = 0
        self.length = 260

    def update(self):
        self.timer = self.timer + 1

    def is_finished(self):
        return self.timer >= self.length

    def draw(self, surface, number, right_edge):
        """number: how many messages are above it. right_edge: where the right side of the screen space is."""
        if self.timer < 20:
            slide = 1 - self.timer / 20             # sliding in
        elif self.timer > self.length - 20:
            slide = (self.timer - (self.length - 20)) / 20      # sliding out
        else:
            slide = 0
        width = 330
        x = right_edge - width + int(slide * (WIDTH - right_edge + width + 10))
        y = HEIGHT - 190 - number * 84
        rect = pygame.Rect(x, y, width, 74)
        draw_pixel_panel(surface, rect, (60, 40, 90, 235))
        surface.blit(self.icon, self.icon.get_rect(center=(x + 38, y + 37)))
        draw_pixel_text(surface, self.title, 24, YELLOW, (x + 190, y + 22))
        draw_pixel_text(surface, self.text, 20, WHITE, (x + 190, y + 50))


class Ability:
    """A hero power with a button in the bottom left: press its key (or click it) to use it, then it has to
    recharge (cooldown) before it can be used again."""

    def __init__(self, name, key_name, icon, cooldown, x, y):
        self.name = name
        self.key_name = key_name        # the letter shown on the button, e.g. "Q"
        self.icon = icon
        self.cooldown = cooldown        # frames to recharge
        self.timer = 0                  # frames left until it is ready (0 = ready)
        self.rect = pygame.Rect(x, y, 66, 66)

    def is_ready(self):
        return self.timer <= 0

    def use(self):
        self.timer = self.cooldown

    def update(self, steps):
        """Recharges (steps = how many game frames passed - more on fast forward)."""
        if self.timer > 0:
            self.timer = self.timer - steps
            if self.timer < 0:
                self.timer = 0

    def draw(self, surface, mouse_over, selected):
        if self.is_ready():
            fill = (70, 50, 110, 235)
        else:
            fill = (35, 30, 45, 235)
        if mouse_over and self.is_ready():
            fill = (100, 75, 150, 235)
        draw_pixel_panel(surface, self.rect, fill)
        surface.blit(self.icon, self.icon.get_rect(center=self.rect.center))
        if not self.is_ready():
            # Dark cover that shrinks as it recharges, and the seconds left
            left = self.timer / self.cooldown
            cover = pygame.Surface((self.rect.width - 6, int((self.rect.height - 6) * left)), pygame.SRCALPHA)
            cover.fill((0, 0, 0, 150))
            surface.blit(cover, (self.rect.x + 3, self.rect.bottom - 3 - cover.get_height()))
            seconds = math.ceil(self.timer / FPS)
            draw_pixel_text(surface, str(seconds), 26, WHITE, self.rect.center)
        else:
            # Ready: a thin gold border that glows
            glow = int(155 + 100 * abs(math.sin(pygame.time.get_ticks() / 300)))
            pygame.draw.rect(surface, (glow, glow, 60), self.rect, 2)
        if selected:
            pygame.draw.rect(surface, (255, 80, 60), self.rect.inflate(6, 6), 3)
        draw_pixel_text(surface, self.key_name, 18, YELLOW, (self.rect.x + 10, self.rect.y + 10))


class AmbientParticle:
    """Weather for each map: fireflies on Night Meadow, blowing sand on Dusty Dunes, snow on Frozen Falls."""

    def __init__(self, kind):
        self.kind = kind
        self.x = random.uniform(0, WIDTH)
        self.y = random.uniform(HUD_HEIGHT, HEIGHT)
        self.timer = random.uniform(0, 100)
        if kind == "snow":
            self.speed_x = random.uniform(-0.4, 0.2)
            self.speed_y = random.uniform(0.6, 1.4)
            self.size = random.choice([2, 2, 3, 4])
        elif kind == "sand":
            self.speed_x = random.uniform(2.5, 5)
            self.speed_y = random.uniform(-0.2, 0.3)
            self.size = random.choice([2, 2, 3])
        else:
            self.speed_x = random.uniform(-0.3, 0.3)
            self.speed_y = random.uniform(-0.3, 0.3)
            self.size = 3

    def update(self):
        self.timer = self.timer + 1
        if self.kind == "snow":
            self.x = self.x + self.speed_x + math.sin(self.timer * 0.03) * 0.5
            self.y = self.y + self.speed_y
        elif self.kind == "sand":
            self.x = self.x + self.speed_x
            self.y = self.y + self.speed_y + math.sin(self.timer * 0.05) * 0.4
        else:
            # Fireflies wander about slowly
            self.speed_x = self.speed_x + random.uniform(-0.05, 0.05)
            self.speed_y = self.speed_y + random.uniform(-0.05, 0.05)
            self.speed_x = max(-0.6, min(0.6, self.speed_x))
            self.speed_y = max(-0.6, min(0.6, self.speed_y))
            self.x = self.x + self.speed_x
            self.y = self.y + self.speed_y
        # Off the screen: come back on the other side
        if self.x > WIDTH + 10:
            self.x = -10
        if self.x < -10:
            self.x = WIDTH + 10
        if self.y > HEIGHT + 10:
            self.y = HUD_HEIGHT - 10
        if self.y < HUD_HEIGHT - 10:
            self.y = HEIGHT + 10

    def draw(self, surface, glow):
        x = int(self.x)
        y = int(self.y)
        if self.kind == "snow":
            pygame.draw.rect(surface, (240, 248, 255), (x, y, self.size, self.size))
        elif self.kind == "sand":
            pygame.draw.rect(surface, (232, 196, 130), (x, y, self.size * 3, self.size - 1))
        else:
            # A firefly blinks on and off slowly
            brightness = math.sin(self.timer * 0.05)
            if brightness > 0:
                glow_copy = glow.copy()
                glow_copy.set_alpha(int(200 * brightness))
                surface.blit(glow_copy, glow_copy.get_rect(center=(x, y)))
                pygame.draw.rect(surface, (240, 255, 150), (x - 1, y - 1, 3, 3))


# ---------- A monster that flashes white when it is hit ----------

class JuicyMonster(Monster):
    """The game's Monster, plus a white flash when a tower hits it. (main.py is told to make these instead of
    Monsters - see the bottom of this file - so the waves, Splitlings and sent monsters are all JuicyMonsters.)"""

    def __init__(self, waypoints, animations, stride, speed, health, size, fly_height=0, kind="Grunt",
                 slam_animations=None):
        Monster.__init__(self, waypoints, animations, stride, speed, health, size, fly_height, kind, slam_animations)
        self.flash_timer = 0
        self.announced = False          # has its arrival been announced? (only the Boss is)

    def update(self, barriers=None):
        if self.flash_timer > 0:
            self.flash_timer = self.flash_timer - 1
        Monster.update(self, barriers)

    def get_shown_picture(self):
        """The picture TestMonster.draw shows this frame (the same choice it makes)."""
        if self.slam_frames_left > 0:
            return self.get_slam_frame(self.animation_name)
        return self.get_frame(self.animation_name)

    def get_feet(self):
        """Where the bottom middle of its picture is drawn."""
        return (int(self.x), int(self.y) + MONSTER_FEET_OFFSET - self.fly_height)

    def draw(self, surface):
        Monster.draw(self, surface)
        if self.flash_timer > 0:
            white = get_white_picture(self.get_shown_picture())
            white.set_alpha(int(230 * self.flash_timer / HIT_FLASH_FRAMES))
            surface.blit(white, white.get_rect(midbottom=self.get_feet()))


# ---------- One side of the battle, with effects ----------

class JuicyBoard(Board):
    """The game's Board, plus the effects (particles, floating writing, defeated monsters fading, rings) and
    telling the game when something happens, so it can play sounds, shake the screen and count stats.
    Also adds targeting modes: each tower can aim at the First, Last, Strongest or Closest monster."""

    def __init__(self, game):
        Board.__init__(self, game)
        self.particles = []
        self.texts = []
        self.ghosts = []
        self.rings = []

    def add_particle(self, particle):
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

    def place(self, name, x, y, barrier_direction=0):
        """Builds it as usual, and every new tower starts by aiming at the First monster."""
        new_thing = Board.place(self, name, x, y, barrier_direction)
        new_thing.target_mode = "First"
        return new_thing

    def update_one_step(self):
        """One frame of the battle as usual, then tells the game what happened, and moves the effects on."""
        before = []
        for monster in self.monsters:
            before.append(monster)
        Board.update_one_step(self)
        for monster in before:
            if monster.just_defeated:
                self.game.monster_defeated(self, monster)
        for monster in self.monsters:
            if monster.slam_landed:
                self.game.boss_slammed(self, monster)
            if monster.kind == "Boss" and not monster.announced:
                monster.announced = True
                self.game.boss_arrived(self, monster)
        self.update_effects()

    def update_effects(self):
        """Moves every effect on by one frame and removes the finished ones."""
        self.particles = self.update_list(self.particles)
        self.texts = self.update_list(self.texts)
        self.ghosts = self.update_list(self.ghosts)
        self.rings = self.update_list(self.rings)

    def update_list(self, effects):
        """Updates every effect in a list. Returns a new list of the ones that haven't finished."""
        still_here = []
        for effect in effects:
            effect.update()
            if not effect.is_finished():
                still_here.append(effect)
        return still_here

    def remove_finished_monsters(self):
        escaped = Board.remove_finished_monsters(self)
        for monster in escaped:
            self.game.monster_escaped(self, monster)
        return escaped

    def hurt(self, monster, damage, tower):
        """A tower's shot hurts a monster as usual - then it flashes white and the game shows the damage."""
        health_before = monster.health
        already_defeated = monster.just_defeated
        Board.hurt(self, monster, damage, tower)
        if not already_defeated:
            dealt = health_before - monster.health
            if monster.health < 0:
                dealt = health_before           # (only count the health it actually had)
            monster.flash_timer = HIT_FLASH_FRAMES
            self.game.monster_hit(self, monster, dealt, tower)

    def shot_hits(self, tower):
        Board.shot_hits(self, tower)
        self.game.tower_fired(self, tower)

    def choose_target(self, tower):
        """Which monster to shoot, using the tower's targeting mode (T changes it):
        First = furthest along the path (like main.py), Last = furthest back, Strongest = most health left,
        Closest = nearest to the tower."""
        mode = "First"
        if hasattr(tower, "target_mode"):
            mode = tower.target_mode
        if mode == "First":
            return Board.choose_target(self, tower)
        best = None
        best_score = 0
        for monster in self.monsters:
            if monster.is_flying() and "Air" not in tower.stats["targets"]:
                continue
            distance = distance_between(tower.x, tower.y, monster.x, monster.y)
            if distance > tower.get_range():
                continue
            if mode == "Last":
                score = -monster.target_index
            elif mode == "Strongest":
                score = monster.health
            else:
                score = -distance
            if best is None or score > best_score:
                best = monster
                best_score = score
        return best

    def draw(self, surface, selected=None):
        """Draws the side as usual, then stars under upgraded towers, then the effects on top."""
        Board.draw(self, surface, selected)
        for tower in self.towers:
            for number in range(len(tower.upgrades)):
                star_x = tower.x - 8 * (len(tower.upgrades) - 1) + number * 16
                surface.blit(self.game.small_star, self.game.small_star.get_rect(center=(star_x, tower.y + 30)))
        for ghost in self.ghosts:
            ghost.draw(surface)
        for ring in self.rings:
            ring.draw(surface)
        for particle in self.particles:
            particle.draw(surface)
        for text in self.texts:
            text.draw(surface)


# ---------- The showcase game ----------

class ShowcaseGame(Game):
    """The real game from main.py with every showcase idea added on top (see the top of this file)."""

    def __init__(self):
        Game.__init__(self)
        pygame.display.set_caption(TITLE + " - Showcase build")
        self.sounds = SoundBank()

        # Pixel-art pictures (made once)
        self.heart_icon = make_art(HEART_ART, ART_PIXEL)
        self.skull_icon = make_art(SKULL_ART, ART_PIXEL)
        self.star_picture = make_art(STAR_ART, 6)
        self.empty_star_picture = make_art(EMPTY_STAR_ART, 6)
        self.small_star = make_art(STAR_ART, 2)
        self.trophy_icon = make_art(TROPHY_ART, 4)
        self.meteor_picture = make_art(METEOR_ART, 6)
        self.crystal_icon = load_image_by_height(CRYSTAL_IMAGE, 32)
        self.red_vignette = make_vignette((220, 20, 30))
        self.blue_vignette = make_vignette((120, 200, 255))
        self.firefly_glow = pygame.Surface((24, 24), pygame.SRCALPHA)
        for radius in range(12, 0, -2):
            pygame.draw.circle(self.firefly_glow, (200, 255, 120, 14), (12, 12), radius)
        self.preview_icons = {}
        for name in MONSTER_TYPES:
            self.preview_icons[name] = fit_picture(self.monster_animations[name]["right"][0], 44, 40)
        self.almanac_frames = None      # the Almanac's walking pictures (made the first time it is opened)
        self.almanac_timer = 0

        # A pixel-art mouse pointer (if the computer allows it)
        try:
            pointer = make_art(CURSOR_ART, 2)
            pygame.mouse.set_cursor(pygame.cursors.Cursor((0, 0), pointer))
        except (pygame.error, TypeError):
            pass

        # Hero powers along the bottom left
        y = HEIGHT - 80
        self.abilities = [Ability("Meteor Strike", "Q", make_art(METEOR_ART, 5), METEOR_COOLDOWN, 14, y),
                          Ability("Frost Nova", "W", make_art(SNOWFLAKE_ART, 5), FROST_COOLDOWN, 88, y),
                          Ability("Bounty", "E", make_art(BAG_ART, 5), BOUNTY_COOLDOWN, 162, y)]
        self.game_over_button = Button(WIDTH // 2 - 130, 584, 260, 64, "Main Menu", BLUE)

        # Saved progress (achievements and best waves)
        self.save_data = self.load_save()
        self.toasts = []
        self.victory = False
        self.paused = False
        self.reset_showcase()

    # ----- Saving -----
    def load_save(self):
        """Loads the achievements and best waves from SAVE_FILE.
        Validation: a missing, broken or edited file just gives a fresh save instead of crashing."""
        data = {"achievements": [], "best_waves": {}}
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
        return data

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

    # ----- Starting a game -----
    def reset_showcase(self):
        """Everything the showcase keeps track of during one game, back to the start."""
        self.stats = {"defeated": 0, "crystals_earned": 0, "damage": 0, "health_lost": 0, "frames": 0,
                      "best_combo": 0}
        self.next_wave_timer = None     # frames until the next wave starts by itself (None = not counting)
        self.wave_start_health = START_HEALTH
        self.shake = 0                  # how strong the screen shake is now
        self.red_flash = 0              # frames left of the red edges (lost health)
        self.blue_flash = 0             # frames left of the blue edges (Frost Nova)
        self.combo = 0
        self.combo_timer = 0
        self.combo_pop = 0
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
        self.help_timer = 8 * FPS       # the controls card shows for the first 8 seconds of a game
        self.heartbeat_timer = 0
        self.end_timer = 0              # frames since the game ended (for the results screen animation)
        self.result_saved = False
        self.new_best = False
        self.victory = False
        self.paused = False
        self.show_damage = True
        for ability in self.abilities:
            ability.timer = 0

    def start_game(self):
        Game.start_game(self)
        self.reset_showcase()
        self.shown_crystals = self.crystals
        # Weather for this map
        kinds = ["fireflies", "sand", "snow"]
        counts = [28, 70, 110]
        if self.selected_map < len(kinds):
            for number in range(counts[self.selected_map]):
                self.ambient.append(AmbientParticle(kinds[self.selected_map]))

    def is_finished(self):
        """As main.py, and also when all 50 waves are beaten in Solo (VICTORY!)."""
        return Game.is_finished(self) or self.victory

    # ----- Sound and screen shake -----
    def play_sound(self, name):
        if self.sound_on:
            self.sounds.play(name)

    def add_shake(self, amount):
        if amount > self.shake:
            self.shake = amount

    # ----- Things that happen in the battle (called by JuicyBoard) -----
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
        reward = get_reward(monster)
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

    # ----- Waves -----
    def start_wave(self):
        """Starts the next wave as usual. If the countdown was running, you get bonus crystals for every
        second that was left (calling the wave early)."""
        if self.next_wave_timer is not None and self.next_wave_timer > 0:
            seconds_left = math.ceil(self.next_wave_timer / FPS)
            bonus = seconds_left * EARLY_BONUS_PER_SECOND
            self.player.crystals = self.player.crystals + bonus
            self.stats["crystals_earned"] = self.stats["crystals_earned"] + bonus
            self.messages.append(FloatingText(self.wave_button.rect.centerx, self.wave_button.rect.y - 60,
                                              "Early bonus +" + str(bonus), YELLOW, 28, 80))
            self.unlock("early_bird")
        self.next_wave_timer = None
        Game.start_wave(self)
        self.wave_start_health = self.player.health
        self.banner_frame = 0
        self.play_sound("wave")

    def get_next_wave_counts(self):
        """How many of each monster are in the next wave (times the difficulty), as a list of (name, count).
        An empty list if there are no more waves."""
        counts = []
        if not self.waves.has_more_waves():
            return counts
        wave = WAVES[self.waves.wave_number]
        for column in range(len(WAVE_MONSTER_ORDER)):
            name = WAVE_MONSTER_ORDER[column]
            count = wave[column]
            if name != "Boss":
                count = count * self.waves.multiplier
            if count > 0:
                counts.append((name, count))
        return counts

    # ----- Updating -----
    def update(self):
        if self.state == "playing" and self.paused and not self.is_finished():
            if self.screen_fade_left > 0:
                self.screen_fade_left = self.screen_fade_left - 1
            self.update_music()
            return                      # paused: nothing moves
        Game.update(self)
        self.update_music()
        if self.state == "playing":
            self.update_showcase()
        elif self.state == "towers_info":
            self.almanac_timer = self.almanac_timer + 1

    def update_music(self):
        """The music plays (on every screen after the loading screen) while Music is switched on."""
        playing = self.music_on and self.state != "loading" and self.state != "fading"
        self.sounds.set_music(playing)

    def update_showcase(self):
        running = not self.show_settings and not self.show_quit_popup and not self.is_finished()
        steps = 0
        if running:
            steps = GAME_SPEEDS[self.speed_number]
        self.stats["frames"] = self.stats["frames"] + steps

        # The countdown to the next wave (only between waves, after the first one)
        if running and self.can_start_wave() and self.waves.wave_number > 0:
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

        # Achievements that are just about how things are now
        if running:
            if self.player.crystals >= 1000:
                self.unlock("hoarder")
            if len(self.player.towers) >= 10:
                self.unlock("architect")
            for tower in self.player.towers:
                if len(tower.upgrades) >= 2:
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
                if self.player_won():
                    self.play_sound("win")
                else:
                    self.play_sound("lose")
                self.save_best_wave()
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

    # ----- Hero powers -----
    def use_ability(self, number):
        """Uses hero power 0 (Meteor Strike), 1 (Frost Nova) or 2 (Bounty).
        Validation: it must be ready, otherwise a "nope" sound and a message."""
        ability = self.abilities[number]
        mouse = get_mouse_position()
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

    # ----- Clicks and keys -----
    def handle_game_event(self, event):
        """The showcase keys and clicks first (see the top of this file), then everything from main.py."""
        if self.is_finished() or self.watching_ai:
            Game.handle_game_event(self, event)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                self.paused = not self.paused
                return
            if self.paused:
                return
            if event.key == pygame.K_SPACE:
                if self.can_start_wave():
                    self.start_wave()
                return
            if event.key == pygame.K_f:
                self.next_speed()
                return
            if event.key == pygame.K_h:
                if self.help_timer > 0:
                    self.help_timer = 0
                else:
                    self.help_timer = 60 * FPS
                return
            if event.key == pygame.K_d:
                self.show_damage = not self.show_damage
                return
            if event.key == pygame.K_t:
                self.change_target_mode()
                return
            ability_keys = [pygame.K_q, pygame.K_w, pygame.K_e]
            for number in range(len(ability_keys)):
                if event.key == ability_keys[number]:
                    self.use_ability(number)
                    return
            number_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7,
                           pygame.K_8]
            for number in range(len(number_keys)):
                if event.key == number_keys[number]:
                    self.pick_defence(MENU_ORDER[number])
                    return
        if self.paused:
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.MOUSEBUTTONUP:
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            # Right click cancels whatever you were doing
            self.dragging = None
            self.aiming = False
            self.selected = None
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for number in range(len(self.abilities)):
                if self.abilities[number].rect.collidepoint(event.pos):
                    self.use_ability(number)
                    return
            if self.aiming:
                self.aim_meteor(event.pos)
                return
        Game.handle_game_event(self, event)

    def pick_defence(self, name):
        """1-8: picks up that defence (as if dragged from the menu) - then click on the map to build it."""
        if self.crystals >= TOWER_TYPES[name]["cost"]:
            self.dragging = name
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
        if pos[1] < HUD_HEIGHT or Game.is_under_buttons(self, area) or area.colliderect(self.get_ability_area()):
            self.play_sound("nope")
            return
        self.aiming = False
        self.abilities[0].use()
        self.meteors.append(MeteorStrike(pos[0], pos[1], self.meteor_picture))
        self.play_sound("whistle")

    def change_target_mode(self):
        """T: the chosen tower aims at the next kind of monster (First -> Last -> Strongest -> Closest)."""
        tower = self.selected
        if tower not in self.player.towers or tower.kind == "Support":
            return
        number = TARGET_MODES.index(tower.target_mode)
        tower.target_mode = TARGET_MODES[(number + 1) % len(TARGET_MODES)]
        self.player.texts.append(FloatingText(tower.x, tower.y - 60, "Target: " + tower.target_mode, WHITE, 22, 45))
        self.play_sound("pick")

    def drop(self, pos):
        """Builds the defence as usual - with a thump, dust and a ring if it worked, a "nope" if it didn't."""
        before = len(self.player.towers) + len(self.player.spikes) + len(self.player.barriers)
        name = self.dragging
        Game.drop(self, pos)
        after = len(self.player.towers) + len(self.player.spikes) + len(self.player.barriers)
        if after > before:
            self.player.burst(pos[0], pos[1] + 10, [(170, 150, 120), (120, 105, 85), (210, 200, 180)],
                              18, 4, 5, 25, 0.15)
            self.player.rings.append(Ring(pos[0], pos[1], 46, WHITE, 18))
            self.play_sound("place")
        elif name is not None and not self.get_menu_rect().collidepoint(pos):
            self.play_sound("nope")

    def click_panel(self, panel, pos):
        """Upgrades and Sell as usual, with effects: sparkles + "UPGRADED!", or "+crystals" when sold."""
        thing = self.selected
        crystals_before = self.player.crystals
        Game.click_panel(self, panel, pos)
        if self.player.crystals < crystals_before:
            self.player.burst(thing.x, thing.y - 20, [YELLOW, WHITE, (255, 240, 160)], 30, 5, 5, 35, -0.05)
            self.player.rings.append(Ring(thing.x, thing.y, 60, YELLOW, 22))
            self.player.texts.append(FloatingText(thing.x, thing.y - 60, "UPGRADED!", YELLOW, 30, 60))
            self.play_sound("upgrade")
        elif self.player.crystals > crystals_before:
            gained = self.player.crystals - crystals_before
            self.player.burst(thing.x, thing.y, [(170, 150, 120), YELLOW], 20, 4, 5, 25, 0.15)
            self.player.texts.append(FloatingText(thing.x, thing.y - 40, "+" + str(gained), YELLOW, 30, 60))
            self.play_sound("sell")

    def is_under_buttons(self, area):
        """As main.py, plus the hero power buttons and the next-wave panel."""
        if Game.is_under_buttons(self, area):
            return True
        if area.colliderect(self.get_ability_area()):
            return True
        preview = self.get_preview_rect()
        if preview is not None and area.colliderect(preview):
            return True
        return False

    # ----- Drawing the game -----
    def draw_game(self):
        """Same order as main.py's draw_game, with the showcase extras slotted in. The map, monsters and
        towers shake (when something big happens) - the buttons and writing on top don't."""
        self.draw_map()
        board = self.get_shown_board()
        if board is self.player:
            self.draw_hover_range()
            self.player.draw(self.screen, self.selected)
        else:
            board.draw(self.screen)
        for meteor in self.meteors:
            meteor.draw(self.screen)
        for particle in self.ambient:
            particle.draw(self.screen, self.firefly_glow)
        if self.shake > 0:
            self.screen.scroll(int(random.uniform(-self.shake, self.shake)),
                               int(random.uniform(-self.shake, self.shake)))
        self.draw_screen_edges()
        if board is self.player:
            self.draw_selected_info()
            self.draw_target_mode()

        can_hover = not self.show_settings and not self.show_quit_popup and self.dragging is None
        self.draw_hud(can_hover)
        self.draw_boss_bar(board)
        self.draw_waves(can_hover)
        if board is self.player:
            self.draw_side_menu()
        self.draw_extras(can_hover)
        self.draw_speed_button(can_hover)
        self.draw_abilities()
        self.draw_wave_preview()
        self.draw_combo()
        if self.dragging is not None:
            self.draw_dragged()
        if self.aiming:
            self.draw_meteor_aim()
        for message in self.messages:
            message.draw(self.screen)
        toast_right = WIDTH - 10
        if self.menu_open:
            toast_right = WIDTH - MENU_WIDTH - 40
        for number in range(len(self.toasts)):
            self.toasts[number].draw(self.screen, number, toast_right)
        self.draw_help_card()
        if self.paused and not self.is_finished():
            self.screen.blit(self.dark_shade, (0, 0))
            draw_pixel_text(self.screen, "PAUSED", 90, WHITE, (WIDTH // 2, HEIGHT // 2 - 30))
            draw_pixel_text(self.screen, "Press P to carry on", 30, YELLOW, (WIDTH // 2, HEIGHT // 2 + 40))
        self.draw_game_over(can_hover)

    def draw_hover_range(self):
        """Pointing at a tower shows its range faintly (without clicking it)."""
        if self.dragging is not None or self.aiming:
            return
        mouse = get_mouse_position()
        for tower in self.player.towers:
            if tower is not self.selected and tower.is_clicked(mouse):
                radius = int(tower.get_range())
                circle = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(circle, (255, 255, 255, 35), (radius, radius), radius)
                pygame.draw.circle(circle, (255, 255, 255, 120), (radius, radius), radius, 2)
                self.screen.blit(circle, (tower.x - radius, tower.y - radius))

    def draw_screen_edges(self):
        """Red edges when you lose health (and pulsing at low health), blue edges for Frost Nova."""
        strength = self.red_flash / 30
        if self.player.health <= LOW_HEALTH and not self.is_finished():
            pulse = 0.35 + 0.25 * math.sin(pygame.time.get_ticks() / 160)
            strength = max(strength, pulse)
        if strength > 0:
            self.red_vignette.set_alpha(int(255 * min(strength, 1)))
            self.screen.blit(self.red_vignette, (0, 0))
        if self.blue_flash > 0:
            self.blue_vignette.set_alpha(int(255 * self.blue_flash / 40))
            self.screen.blit(self.blue_vignette, (0, 0))

    def draw_target_mode(self):
        """Under the chosen tower: what it aims at, and that T changes it."""
        tower = self.selected
        if tower in self.player.towers and tower.kind != "Support":
            draw_pixel_text(self.screen, "Aims at: " + tower.target_mode + "  (T)", 18, WHITE, (tower.x, tower.y + 48))

    def draw_hud(self, can_hover):
        """The top bar in pixel style: settings, a heart + health bar that slides down, a crystal + a rolling
        counter, the wave, the difficulty, achievements and the controls hint."""
        bar_background = pygame.Surface((WIDTH, HUD_HEIGHT), pygame.SRCALPHA)
        bar_background.fill((10, 6, 20, 150))
        self.screen.blit(bar_background, (0, 0))
        pygame.draw.line(self.screen, (22, 14, 30), (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT), 3)
        self.game_settings_button.draw(self.screen, can_hover=can_hover)

        # Health: the white part shows health just lost, then slides away
        bar = pygame.Rect(HEALTH_BAR)
        bar.x = bar.x + 26
        heart = self.heart_icon
        if self.player.health <= LOW_HEALTH:
            beat = 1 + 0.2 * max(0, math.sin(pygame.time.get_ticks() / 160))
            heart = pygame.transform.scale(heart, (int(heart.get_width() * beat), int(heart.get_height() * beat)))
        self.screen.blit(heart, heart.get_rect(center=(bar.x - 14, bar.centery)))
        pygame.draw.rect(self.screen, HEALTH_EMPTY, bar)
        shown_width = int(bar.width * self.shown_health / START_HEALTH)
        real_width = int(bar.width * self.player.health / START_HEALTH)
        pygame.draw.rect(self.screen, WHITE, (bar.x, bar.y, shown_width, bar.height))
        pygame.draw.rect(self.screen, HEALTH_RED, (bar.x, bar.y, real_width, bar.height))
        pygame.draw.rect(self.screen, (255, 120, 120), (bar.x, bar.y, real_width, 5))     # shine along the top
        pygame.draw.rect(self.screen, (22, 14, 30), bar, 3)
        draw_pixel_text(self.screen, str(self.player.health) + " / " + str(START_HEALTH), 22, WHITE, bar.center)

        # Crystals: the number rolls up and glows when you gain some
        self.screen.blit(self.crystal_icon, self.crystal_icon.get_rect(center=(345, 25)))
        if self.crystal_glow > 0:
            colour = (255, 255, 180)
        else:
            colour = YELLOW
        draw_pixel_text(self.screen, str(int(self.shown_crystals)), 36, colour, (410, 25))
        if self.bounty_timer > 0:
            draw_pixel_text(self.screen, "x2", 22, (255, 240, 120), (470, 14))

        draw_pixel_text(self.screen, self.get_wave_text(), 32, WHITE, (575, 25))
        draw_pixel_text(self.screen, self.selected_difficulty, 28, (200, 200, 230), (715, 25))
        # Achievements unlocked
        trophy = pygame.transform.scale(self.trophy_icon, (24, 24))
        self.screen.blit(trophy, trophy.get_rect(center=(810, 25)))
        count = str(len(self.save_data["achievements"])) + "/" + str(len(ACHIEVEMENTS))
        draw_pixel_text(self.screen, count, 22, YELLOW, (850, 25))
        draw_pixel_text(self.screen, "H Help   P Pause   Esc Menu", 20, (210, 210, 210), (1120, 25))

    def draw_boss_bar(self, board):
        """While a Boss is on the map: a big health bar across the top, with a skull."""
        boss = None
        for monster in board.monsters:
            if monster.kind == "Boss":
                boss = monster
        if boss is None:
            if self.boss_warning > 0 and (self.boss_warning // 15) % 2 == 0:
                draw_pixel_text(self.screen, "A BOSS APPROACHES!", 56, HEALTH_RED, (WIDTH // 2, 250))
            if self.boss_defeated_timer > 0:
                draw_pixel_text(self.screen, "BOSS DEFEATED!", 64, YELLOW, (WIDTH // 2, 250))
            return
        if self.boss_warning > 0 and (self.boss_warning // 15) % 2 == 0:
            draw_pixel_text(self.screen, "A BOSS APPROACHES!", 56, HEALTH_RED, (WIDTH // 2, 250))
        bar = pygame.Rect(WIDTH // 2 - 230, HUD_HEIGHT + 14, 460, 22)
        draw_pixel_panel(self.screen, bar.inflate(12, 12), (40, 10, 50, 220))
        pygame.draw.rect(self.screen, (60, 20, 70), bar)
        filled = int(bar.width * max(boss.health, 0) / boss.max_health)
        pygame.draw.rect(self.screen, SHOCKWAVE_COLOUR, (bar.x, bar.y, filled, bar.height))
        pygame.draw.rect(self.screen, (230, 190, 255), (bar.x, bar.y, filled, 5))
        self.screen.blit(self.skull_icon, self.skull_icon.get_rect(center=(bar.x - 26, bar.centery)))
        draw_pixel_text(self.screen, "BOSS", 22, WHITE, bar.center)

    def draw_waves(self, can_hover):
        """The wave button (with the countdown and early bonus), a big banner when a wave starts, and the
        "wave complete" message."""
        if self.can_start_wave() and not self.is_finished():
            if self.waves.wave_number == 0:
                self.wave_button.text = "Start Wave"
            else:
                self.wave_button.text = "Next Wave"
            self.wave_button.draw(self.screen, can_hover=can_hover)
            if self.next_wave_timer is not None:
                seconds = math.ceil(self.next_wave_timer / FPS)
                above = (self.wave_button.rect.centerx, self.wave_button.rect.y - 32)
                draw_pixel_text(self.screen, "Next wave in " + str(seconds), 20, WHITE, (above[0], above[1] - 12))
                draw_pixel_text(self.screen, "Call early +" + str(seconds * EARLY_BONUS_PER_SECOND), 20, YELLOW,
                                (above[0], above[1] + 10))
                # A bar that empties as the countdown runs out
                left = self.next_wave_timer / WAVE_COUNTDOWN
                rect = self.wave_button.rect
                pygame.draw.rect(self.screen, (22, 14, 30), (rect.x, rect.bottom + 2, rect.width, 6))
                pygame.draw.rect(self.screen, YELLOW, (rect.x, rect.bottom + 2, int(rect.width * left), 6))
        if self.waves.banner_timer > 0:
            # A dark ribbon slides open across the screen, with the wave number on it
            opened = min(1, self.banner_frame / 12)
            if self.waves.banner_timer < 20:
                opened = self.waves.banner_timer / 20
            height = int(110 * opened)
            ribbon = pygame.Surface((WIDTH, max(height, 1)), pygame.SRCALPHA)
            ribbon.fill((10, 5, 20, 190))
            self.screen.blit(ribbon, (0, 150 - height // 2))
            pygame.draw.line(self.screen, SHOCKWAVE_COLOUR, (0, 150 - height // 2), (WIDTH, 150 - height // 2), 3)
            pygame.draw.line(self.screen, SHOCKWAVE_COLOUR, (0, 150 + height // 2), (WIDTH, 150 + height // 2), 3)
            if opened > 0.8:
                draw_pixel_text(self.screen, "WAVE " + str(self.waves.wave_number), 72, WHITE, (WIDTH // 2, 135))
                special = self.waves.get_special()
                if special != "":
                    draw_pixel_text(self.screen, special + "!", 32, YELLOW, (WIDTH // 2, 182))
        if self.income_message_timer > 0:
            draw_pixel_text(self.screen, self.income_message, 36, YELLOW, (WIDTH // 2, 150))

    def draw_abilities(self):
        mouse = get_mouse_position()
        for number in range(len(self.abilities)):
            ability = self.abilities[number]
            selected = number == 0 and self.aiming
            ability.draw(self.screen, ability.rect.collidepoint(mouse), selected)
            if ability.rect.collidepoint(mouse):
                draw_pixel_text(self.screen, ability.name, 20, WHITE, (ability.rect.centerx + 40, ability.rect.y - 16))

    def draw_meteor_aim(self):
        """While aiming the meteor: a red target circle follows the mouse."""
        mouse = get_mouse_position()
        draw_range_circle(self.screen, mouse[0], mouse[1], METEOR_RADIUS, (255, 70, 40))
        pygame.draw.line(self.screen, (255, 70, 40), (mouse[0] - 12, mouse[1]), (mouse[0] + 12, mouse[1]), 2)
        pygame.draw.line(self.screen, (255, 70, 40), (mouse[0], mouse[1] - 12), (mouse[0], mouse[1] + 12), 2)
        draw_pixel_text(self.screen, "Click to drop the meteor - right click cancels", 20, WHITE,
                        (mouse[0], mouse[1] + METEOR_RADIUS + 16))

    def get_preview_rect(self):
        """Where the next-wave panel goes: just left of the wave button (None when there is no next wave)."""
        if not self.waves.has_more_waves() and not self.wave_is_running():
            return None
        right = self.wave_button.rect.x - 12
        return pygame.Rect(right - 400, HEIGHT - 80, 400, 66)

    def draw_wave_preview(self):
        """Between waves: what is coming next (a picture and how many of each), with warnings.
        During a wave: how many monsters are left."""
        rect = self.get_preview_rect()
        if rect is None or self.is_finished():
            return
        draw_pixel_panel(self.screen, rect, (25, 18, 40, 220))
        if self.wave_is_running():
            left = len(self.waves.queue) + len(self.player.monsters)
            if left == 1:
                words = " monster left"
            else:
                words = " monsters left"
            draw_pixel_text(self.screen, "Wave " + str(self.waves.wave_number) + ":  " + str(left) + words,
                            24, WHITE, rect.center)
            return
        draw_pixel_text(self.screen, "NEXT", 18, (200, 200, 230), (rect.x + 30, rect.y + 20))
        draw_pixel_text(self.screen, str(self.waves.wave_number + 1), 30, WHITE, (rect.x + 30, rect.y + 44))
        x = rect.x + 72
        counts = self.get_next_wave_counts()
        has_flyers = False
        has_boss = False
        for name, count in counts:
            icon = self.preview_icons[name]
            self.screen.blit(icon, icon.get_rect(midbottom=(x + 22, rect.y + 44)))
            draw_pixel_text(self.screen, "x" + str(count), 18, WHITE, (x + 22, rect.y + 54))
            x = x + 54
            if name == "Flyer":
                has_flyers = True
            if name == "Boss":
                has_boss = True
        # Warnings: Flyers but none of your towers can hit the air
        can_hit_air = False
        for tower in self.player.towers:
            if "Air" in tower.stats["targets"]:
                can_hit_air = True
        warning = ""
        if has_boss:
            warning = "BOSS WAVE!"
        elif has_flyers and not can_hit_air:
            warning = "Flyers! Build an Air tower"
        if warning != "" and (pygame.time.get_ticks() // 400) % 2 == 0:
            draw_pixel_text(self.screen, warning, 20, HEALTH_RED, (rect.centerx, rect.y - 14))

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
        draw_pixel_text(self.screen, text, size, colour, (WIDTH // 2 - 90, HEIGHT - 120))

    def draw_help_card(self):
        """The controls, shown at the start of a game (and when H is pressed)."""
        if self.help_timer <= 0:
            return
        rect = pygame.Rect(WIDTH // 2 - 290, 220, 580, 290)
        alpha = 255
        if self.help_timer < 30:
            alpha = int(255 * self.help_timer / 30)
        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        draw_pixel_panel(panel, pygame.Rect(0, 0, rect.width, rect.height), (18, 12, 30, 250))
        draw_pixel_text(panel, "CONTROLS", 36, YELLOW, (rect.width // 2, 28))
        lines = [("1 - 8", "Pick a defence, click to build"), ("Right click", "Cancel"),
                 ("Space", "Start wave / call it early"), ("F", "Fast forward"),
                 ("Q  W  E", "Meteor, Frost Nova, Bounty"), ("T", "Change what a tower aims at"),
                 ("P", "Pause"), ("D", "Damage numbers on/off"), ("H", "Show / hide this")]
        y = 66
        for keys, meaning in lines:
            draw_pixel_text(panel, keys, 20, YELLOW, (110, y))
            words = make_pixel_text(meaning, 20, WHITE)
            panel.blit(words, words.get_rect(midleft=(200, y)))
            y = y + 25
        panel.set_alpha(alpha)
        self.screen.blit(panel, rect)

    # ----- The results screen -----
    def get_stars(self):
        """0-3 stars: winning gets 1-3 depending on the health left; losing gets 0-2 depending on how far
        through the waves you got."""
        if self.player_won():
            if self.player.health >= 80:
                return 3
            if self.player.health >= 40:
                return 2
            return 1
        return min(2, self.waves.wave_number * 3 // len(WAVES))

    def get_mvp(self):
        """The tower that defeated the most monsters (None if no tower defeated any)."""
        best = None
        for tower in self.player.towers:
            if tower.defeated > 0 and (best is None or tower.defeated > best.defeated):
                best = tower
        return best

    def draw_game_over(self, can_hover):
        """The results screen: the result, stars that pop in one by one, stats that count up, the MVP tower."""
        if not self.is_finished():
            return
        self.screen.blit(self.dark_shade, (0, 0))
        panel = pygame.Rect(WIDTH // 2 - 330, 70, 660, 600)
        draw_pixel_panel(self.screen, panel, (30, 20, 50, 240))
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
        draw_pixel_text(self.screen, title, 80, colour, (WIDTH // 2, panel.y + 55))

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
            picture = pygame.transform.scale(picture, (int(picture.get_width() * grow),
                                                       int(picture.get_height() * grow)))
            self.screen.blit(picture, picture.get_rect(center=(WIDTH // 2 - 80 + number * 80, panel.y + 140)))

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
            self.screen.blit(words, words.get_rect(midleft=(panel.x + 70, y)))
            number_picture = make_pixel_text(value, 26, WHITE)
            self.screen.blit(number_picture, number_picture.get_rect(midright=(panel.x + 330, y)))
            y = y + 38

        # MVP tower on the right
        mvp = self.get_mvp()
        draw_pixel_text(self.screen, "MVP", 30, YELLOW, (panel.x + 500, panel.y + 210))
        if mvp is not None:
            icon = fit_picture(self.icons[mvp.kind], 110, 120)
            self.screen.blit(icon, icon.get_rect(center=(panel.x + 500, panel.y + 300)))
            draw_pixel_text(self.screen, mvp.kind + " Tower", 24, WHITE, (panel.x + 500, panel.y + 380))
            draw_pixel_text(self.screen, str(mvp.defeated) + " defeated", 22, (210, 210, 230),
                            (panel.x + 500, panel.y + 408))
        else:
            draw_pixel_text(self.screen, "-", 30, WHITE, (panel.x + 500, panel.y + 300))
        if self.new_best and (self.end_timer // 20) % 2 == 0:
            draw_pixel_text(self.screen, "NEW BEST!", 34, (255, 120, 220), (panel.x + 500, panel.y + 460))
        self.game_over_button.draw(self.screen, can_hover=can_hover)

    # ----- Main menu and the Almanac -----
    def draw_main_menu(self):
        Game.draw_main_menu(self)
        draw_pixel_text(self.screen, "SHOWCASE BUILD", 26, YELLOW, (WIDTH - 130, HEIGHT - 50))
        count = str(len(self.save_data["achievements"])) + "/" + str(len(ACHIEVEMENTS)) + " achievements"
        draw_pixel_text(self.screen, count, 20, WHITE, (WIDTH - 130, HEIGHT - 24))

    def draw_coming_soon(self, title):
        """The Towers & Monsters page is now the Almanac (the Store is still "coming soon")."""
        if title == "Towers & Monsters":
            self.draw_almanac()
        else:
            Game.draw_coming_soon(self, title)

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
        self.screen.blit(self.menu_background, (0, 0))
        self.screen.blit(self.dark_shade, (0, 0))
        draw_pixel_text(self.screen, "MONSTER ALMANAC", 52, YELLOW, (WIDTH // 2, 34))

        x = 22
        for name in MONSTER_TYPES:
            details = MONSTER_TYPES[name]
            card = pygame.Rect(x, 64, 196, 282)
            draw_pixel_panel(self.screen, card, (40, 28, 60, 230))
            frames = self.almanac_frames[name]
            frame = frames[(self.almanac_timer // 4) % len(frames)]
            self.screen.blit(frame, frame.get_rect(midbottom=(card.centerx, card.y + 140 - details["fly_height"] // 2)))
            draw_pixel_text(self.screen, name, 28, WHITE, (card.centerx, card.y + 160))
            # Health and speed as bars (compared with the strongest / fastest monster)
            self.draw_stat_bar(card.x + 14, card.y + 184, "HP", details["health"], 2000, HEALTH_RED)
            self.draw_stat_bar(card.x + 14, card.y + 204, "SPD", details["speed"], 4, (120, 210, 255))
            y = card.y + 228
            for line in wrap_text(MONSTER_NOTES[name], 26):
                text = get_font(18).render(line, True, (220, 220, 230))
                self.screen.blit(text, text.get_rect(center=(card.centerx, y)))
                y = y + 15
            x = x + 206

        x = 25
        for name in MENU_ORDER:
            stats = TOWER_TYPES[name]
            card = pygame.Rect(x, 356, 145, 228)
            draw_pixel_panel(self.screen, card, (28, 40, 60, 230))
            icon = fit_picture(self.icons[name], 90, 90)
            self.screen.blit(icon, icon.get_rect(center=(card.centerx, card.y + 55)))
            draw_pixel_text(self.screen, name, 24, WHITE, (card.centerx, card.y + 112))
            lines = ["Cost " + str(stats["cost"])]
            if stats["range"] > 0:
                lines.append("Range " + str(stats["range"]) + " m")
            if stats["damage"] > 0:
                lines.append("Damage " + str(stats["damage"]))
            lines.append("Hits " + stats["targets"])
            y = card.y + 138
            for line in lines:
                text = get_font(20).render(line, True, (220, 220, 230))
                self.screen.blit(text, text.get_rect(center=(card.centerx, y)))
                y = y + 20
            x = x + 155
        self.back_button.draw(self.screen, can_hover=not self.show_quit_popup)

    def draw_stat_bar(self, x, y, label, value, most, colour):
        """A small labelled bar showing value out of most (used in the Almanac)."""
        draw_pixel_text(self.screen, label, 16, (200, 200, 220), (x + 16, y + 6))
        pygame.draw.rect(self.screen, (22, 14, 30), (x + 36, y, 130, 12))
        width = int(126 * min(value / most, 1))
        pygame.draw.rect(self.screen, colour, (x + 38, y + 2, width, 8))


# main.py makes Boards and Monsters by name - these lines make it use the showcase versions instead
# (the same trick dev_mode.py uses to switch on TEST_BUTTONS)
main.Board = JuicyBoard
main.Monster = JuicyMonster

if __name__ == "__main__":
    ShowcaseGame().run()
