# effects.py
# Monster Mayhem TD - the "game feel" pieces used by main.py (change 131):
#   pixel-art pictures and writing, particles, floating writing (damage numbers, "+5" crystals), defeated monsters
#   fading away, rings, the falling meteor, achievement pop-ups, the hero power buttons, weather on each map,
#   and SoundBank, which makes every sound effect and the music in code (no sound files needed).
#   (Change 138: the sounds are saved in assets/Sounds the first time, so later starts are much quicker.)
# They are kept in their own file (like ai_rival.py) so main.py doesn't get even longer.

import os
import math
import random
import wave as wav_file          # (for saving .wav files - "wave" is already used for a sound's wave shape)
import zlib
from array import array
import pygame
from settings import *
from canvas import *            # change 192: drawing at the screen's full resolution (Canvas, draw_rect...)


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
                draw_rect(picture, ART_COLOURS[letter], (column * pixel, row * pixel, pixel, pixel))
    return picture

def get_art(name, rows, pixel):
    """Change 191: a picture made of letters, kept as a .png file in assets/Art so it can be seen (and edited) with
    the other pictures. Loaded from there if the file is there; otherwise it is made from the letters and saved.
    (Delete a file in assets/Art to have it made again, e.g. after changing its letters in settings.py.)"""
    path = os.path.join(ART_DIR, name + ".png")
    if os.path.exists(path):
        try:
            return pygame.image.load(path).convert_alpha()
        except pygame.error:
            pass                        # a broken file: make the picture from the letters instead
    picture = make_art(rows, pixel)
    try:
        os.makedirs(ART_DIR, exist_ok=True)
        pygame.image.save(picture, path)
    except (OSError, pygame.error):
        pass                            # couldn't save (e.g. read-only folder) - the game carries on anyway
    return picture


font_cache = {}


def get_pixel_font(size):
    """The font at one size (each size is loaded once and kept)."""
    if size not in font_cache:
        font_cache[size] = pygame.font.Font(None, size)
    return font_cache[size]


pixel_text_cache = {}


def make_pixel_text(text, size, colour):
    """Writing that looks like pixel art, with hard edges (no smoothing) and a black outline (see write_pixel_text).
    Change 192: its sharp copy is the same writing written RENDER_SCALE times bigger (not stretched), so on a
    1920 x 1080 screen the writing is drawn at full resolution.
    The pictures are kept in a dictionary, so the same writing isn't made again every frame."""
    key = (text, size, colour)
    if key in pixel_text_cache:
        return pixel_text_cache[key]
    if len(pixel_text_cache) > 600:
        pixel_text_cache.clear()        # (stops the dictionary growing forever with damage numbers)
    # Big writing (titles) is written at half size and then doubled, so its pixels are chunky 2x2 blocks.
    # Small writing would be too hard to read that way, so it is written at full size (still hard-edged).
    chunky = size >= 40
    picture = write_pixel_text(text, size, colour, chunky)
    if get_render_scale() != 1:
        # (chunky or not is decided by the normal size, so writing looks the same style on every screen)
        sharp_size = round(size * get_render_scale())
        sharp = write_pixel_text(text, sharp_size, colour, chunky)
        # The font's letters aren't exactly in proportion at every size, so bigger writing can come out a little
        # wider than RENDER_SCALE times. It is written a size smaller until it fits in the same space, so long
        # lines never spill out of their boxes.
        widest = round(picture.get_width() * get_render_scale()) + 2
        while sharp.get_width() > widest and sharp_size > size:
            sharp_size = sharp_size - 1
            sharp = write_pixel_text(text, sharp_size, colour, chunky)
        set_sharp(picture, sharp)
    pixel_text_cache[key] = picture
    return picture


def write_pixel_text(text, size, colour, chunky):
    """Writes the pixel writing at one size. chunky: True = written at half size and then doubled (2x2 blocks)."""
    if chunky:
        scale = 2
    else:
        scale = 1
    font = get_pixel_font(size // scale)
    # Change 196: small writing has smoothed edges so it is easier to read; big titles stay blocky
    smooth = not chunky
    letters = font.render(text, smooth, colour)
    outline = font.render(text, smooth, BLACK)
    thick = 2 // scale                  # outline thickness before scaling (2 pixels after)
    small = pygame.Surface((letters.get_width() + thick * 2, letters.get_height() + thick * 2), pygame.SRCALPHA)
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx != 0 or dy != 0:
                small.blit(outline, (thick + dx, thick + dy))
    small.blit(letters, (thick, thick))
    return pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))


def draw_pixel_text(surface, text, size, colour, centre, alpha=255):
    """Draws pixel writing with its middle at centre (alpha: 255 = solid, 0 = invisible)."""
    picture = make_pixel_text(text, size, colour)
    if alpha < 255:
        picture = copy_picture(picture)
        picture.set_alpha(alpha)
    surface.blit(picture, picture.get_rect(center=centre))


def draw_pixel_panel(surface, rect, fill, border=(22, 14, 30)):
    """A chunky pixel-style box: a dark border, a light line along the top and left, a dark line along the
    bottom and right (so it looks raised), and a see-through fill."""
    fill_see_through(surface, fill, rect)
    draw_rect(surface, border, rect, 3)
    light = (min(fill[0] + 60, 255), min(fill[1] + 60, 255), min(fill[2] + 60, 255))
    dark = (fill[0] // 2, fill[1] // 2, fill[2] // 2)
    draw_line(surface, light, (rect.x + 3, rect.y + 3), (rect.right - 4, rect.y + 3), 2)
    draw_line(surface, light, (rect.x + 3, rect.y + 3), (rect.x + 3, rect.bottom - 4), 2)
    draw_line(surface, dark, (rect.x + 3, rect.bottom - 4), (rect.right - 4, rect.bottom - 4), 2)
    draw_line(surface, dark, (rect.right - 4, rect.y + 3), (rect.right - 4, rect.bottom - 4), 2)


def make_vignette(colour):
    """A see-through picture the size of the screen that is coloured round the edges and clear in the middle.
    Used for the red flash when you lose health (and the blue one for Frost Nova). Made once."""
    picture = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    steps = 45
    for step in range(steps):
        strength = 1 - step / steps
        alpha = int(170 * strength * strength)
        rect = pygame.Rect(step * 4, step * 4, WIDTH - step * 8, HEIGHT - step * 8)
        draw_rect(picture, (colour[0], colour[1], colour[2], alpha), rect, 4)
    return picture


white_pictures = {}


def get_white_picture(picture):
    """An all-white copy of a monster's picture (same shape), used for the flash when it is hit.
    Kept in a dictionary, so each picture is only turned white once."""
    key = id(picture)
    if key in white_pictures and white_pictures[key][0] is picture:
        return white_pictures[key][1]
    white = make_one_colour(picture, (255, 255, 255))
    white_pictures[key] = (picture, white)
    return white


def make_one_colour(picture, colour):
    """A copy of a picture (same shape) all in one colour, with a sharp copy made the same way from the picture's
    sharp copy (change 192)."""
    mask = pygame.mask.from_surface(picture)
    coloured = mask.to_surface(setcolor=(colour[0], colour[1], colour[2], 255), unsetcolor=(0, 0, 0, 0))
    if get_render_scale() != 1:
        sharp_mask = pygame.mask.from_surface(get_sharp(picture))
        set_sharp(coloured, sharp_mask.to_surface(setcolor=(colour[0], colour[1], colour[2], 255),
                                                  unsetcolor=(0, 0, 0, 0)))
    return coloured


tinted_pictures = {}


def get_tinted_picture(picture, colour):
    """A copy of a monster's picture (same shape) all in one colour - used to tint a slowed monster icy blue and
    a poisoned one toxic green (change 135). Kept in a dictionary, so each picture is only coloured once."""
    key = (id(picture), colour)
    if key in tinted_pictures and tinted_pictures[key][0] is picture:
        return tinted_pictures[key][1]
    tinted = make_one_colour(picture, colour)
    tinted_pictures[key] = (picture, tinted)
    return tinted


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


# ---------- The controls screen: a keyboard with a label for every control (change 200) ----------

KEY_SIZE = 54                   # one key, in game pixels
KEY_STEP = 68                   # from one key to the next (the gap between keys leaves room for the lines)
KEYBOARD_LEFT = 273
KEYBOARD_TOP = 222
# The rows of keys: the letters on them, and how far in from the left the row starts (like a real keyboard)
KEY_ROWS = [(["Esc", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0"], 0),
            (["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"], 102),
            (["A", "S", "D", "F", "G", "H", "J", "K", "L"], 119),
            (["Z", "X", "C", "V", "B", "N", "M"], 153)]

# One for every control: the keys it uses (the first and last), the text box, the words in it, and the corners
# of the line that joins them. The lines run through the gaps between the keys, so they don't cross any letters
CONTROL_NOTES = [
    ("Esc", "Esc", (30, 100, 240, 68), ["Esc", "Menu / go back"], [(300, 222), (300, 134), (270, 134)]),
    ("1", "8", (461, 100, 290, 68), ["1 to 8", "Pick a defence"], [(606, 216), (606, 168)]),
    ("Q", "Q", (20, 284, 230, 68), ["Q", "Meteor Strike"], [(375, 317), (250, 317)]),
    ("W", "W", (20, 204, 230, 68), ["W", "Frost Nova"], [(470, 290), (470, 283), (262, 283), (262, 238), (250, 238)]),
    ("E", "E", (20, 364, 230, 68), ["E", "Bounty"], [(538, 344), (538, 351), (262, 351), (262, 398), (250, 398)]),
    ("T", "T", (1058, 360, 204, 68), ["T", "Tower's target"], [(674, 344), (674, 351), (1044, 351), (1044, 394),
                                                             (1058, 394)]),
    ("P", "P", (1058, 282, 204, 68), ["P", "Pause"], [(1041, 317), (1058, 317)]),
    ("D", "D", (20, 444, 230, 68), ["D", "Damage numbers"], [(555, 412), (555, 419), (262, 419), (262, 478),
                                                           (250, 478)]),
    ("F", "F", (230, 588, 250, 68), ["F", "Fast forward"], [(623, 412), (623, 487), (355, 487), (355, 588)]),
    ("C", "C", (1058, 440, 204, 68), ["C", "This screen"], [(589, 426), (589, 419), (1044, 419), (1044, 474),
                                                          (1058, 474)]),
    ("Space", "Space", (505, 588, 280, 68), ["Space", "Start the next wave"], [(645, 548), (645, 588)])]


class KeyboardHelp:
    """The controls screen: a picture of a keyboard and a mouse. Every key that does something has a yellow box
    round it, with a line to a text box that says what it does."""

    def __init__(self):
        # Where every key is, worked out once: self.keys["Q"] is the Rect of the Q key
        self.keys = {}
        for row in range(len(KEY_ROWS)):
            letters, start = KEY_ROWS[row]
            for number in range(len(letters)):
                x = KEYBOARD_LEFT + start + number * KEY_STEP
                y = KEYBOARD_TOP + row * KEY_STEP
                self.keys[letters[number]] = pygame.Rect(x, y, KEY_SIZE, KEY_SIZE)
        self.keys["Space"] = pygame.Rect(491, KEYBOARD_TOP + len(KEY_ROWS) * KEY_STEP, 340, KEY_SIZE)
        # The keys that have a yellow box round them
        self.used = []
        for note in CONTROL_NOTES:
            self.used.append(note[0])
        for number in range(2, 9):
            self.used.append(str(number))

    def draw(self, surface):
        fill_see_through(surface, (8, 5, 18, 235))
        draw_pixel_text(surface, "CONTROLS", 64, YELLOW, (WIDTH // 2, 46))
        for name in self.keys:
            self.draw_key(surface, name, self.keys[name], name in self.used)
        for first, last, box, words, corners in CONTROL_NOTES:
            # One yellow box round the key (or round all the keys from the first to the last)
            outline = self.keys[first].union(self.keys[last]).inflate(8, 8)
            draw_rect(surface, YELLOW, outline, 3, border_radius=8)
            self.draw_line_to_box(surface, corners)
            self.draw_note(surface, pygame.Rect(box), words)
        self.draw_mouse(surface)
        draw_pixel_text(surface, "Press C or Esc to go back", 28, (190, 190, 225), (WIDTH // 2, 694))

    def draw_key(self, surface, name, rect, used):
        if used:
            face = (92, 84, 130)
            colour = WHITE
        else:
            face = (48, 44, 66)
            colour = (130, 126, 150)
        draw_rect(surface, (20, 16, 32), rect.move(0, 4), border_radius=8)     # the key's shadow
        draw_rect(surface, face, rect, border_radius=8)
        draw_pixel_text(surface, name, 30, colour, rect.center)

    def draw_line_to_box(self, surface, corners):
        for number in range(len(corners) - 1):
            draw_line(surface, YELLOW, corners[number], corners[number + 1], 3)
        draw_circle(surface, YELLOW, corners[0], 5)

    def draw_note(self, surface, box, words):
        """A text box: the key's name in yellow, with what it does underneath."""
        draw_pixel_panel(surface, box, (28, 20, 48, 255))
        draw_pixel_text(surface, words[0], 28, YELLOW, (box.centerx, box.y + 21))
        draw_pixel_text(surface, words[1], 28, WHITE, (box.centerx, box.y + 47))

    def draw_mouse(self, surface):
        """A picture of a mouse, with a text box for each of its two buttons."""
        body = pygame.Rect(958, 578, 64, 92)
        draw_rect(surface, (92, 84, 130), body, border_radius=28)
        draw_rect(surface, YELLOW, body, 3, border_radius=28)
        draw_line(surface, YELLOW, (body.centerx, body.y), (body.centerx, body.y + 38), 3)
        draw_line(surface, YELLOW, (body.x, body.y + 38), (body.right - 1, body.y + 38), 3)
        left = pygame.Rect(806, 588, 130, 68)
        right = pygame.Rect(1044, 588, 220, 68)
        self.draw_line_to_box(surface, [(body.x + 16, 597), (left.right, 597)])
        self.draw_line_to_box(surface, [(body.right - 16, 597), (right.x, 597)])
        self.draw_note(surface, left, ["Left click", "Pick / place"])
        self.draw_note(surface, right, ["Right click", "Cancel"])


# ---------- Sound: 8-bit sound effects and music made by the code ----------

class SoundBank:
    """Makes every sound effect when the game starts, by working out the wave shape sample by sample
    (like an old games console's sound chip), so no sound files are needed. Also makes the music.
    Working the samples out is slow in Python (about a million of them), so each sound is saved in
    SOUND_DIR as a .wav file the first time, and loaded from there the next time the game starts (change 138)."""

    def __init__(self):
        self.sounds = {}
        self.last_played = {}           # when each sound was last played (so 20 towers firing isn't deafening)
        self.music_parts = []           # the bass, tune and drums loops - played together on 3 channels
        self.layer_parts = []           # change 176: 4 more loops that fade in as the waves go on (channels 3-6)...
        self.support_parts = []         # ...and 5 for the Support tower's own music (channels 7-11)
        self.layer_volume = []          # how loud each layer is now (0 = silent) and where it is heading
        self.layer_target = []
        self.music_playing = False
        self.working = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2)
            settings = pygame.mixer.get_init()
            self.rate = settings[0]
            self.channels = settings[2]
            pygame.mixer.set_num_channels(32)
            pygame.mixer.set_reserved(MUSIC_CHANNELS)   # channels 0-11 are kept for the music (change 176)
        except pygame.error:
            self.working = False                # no sound card: the game still works, just silently
            return
        self.make_sound_effects()
        self.make_music()
        self.make_music_layers()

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

    def get_file_name(self, name, recipe):
        """The file a sound is saved in, e.g. "coin_2481035569.wav". The number is worked out from the sound's
        recipe (its pitches, wave and volume, and the sound card's settings), so if the recipe is ever changed
        in the code the old file isn't used - a new one is made instead."""
        number = zlib.crc32((str(recipe) + str(self.rate) + str(self.channels)).encode())
        return os.path.join(SOUND_DIR, name + "_" + str(number) + ".wav")

    def load_saved(self, file_name):
        """Loads a sound saved by an earlier run of the game. Returns None if it isn't there (or is broken),
        so the sound is made again."""
        if not os.path.exists(file_name):
            return None
        try:
            with wav_file.open(file_name, "rb") as file:
                # validation: it must be 16-bit with the same rate and channels as the sound card
                if (file.getsampwidth() != 2 or file.getframerate() != self.rate
                        or file.getnchannels() != self.channels):
                    return None
                samples = file.readframes(file.getnframes())
            return pygame.mixer.Sound(buffer=samples)
        except (OSError, EOFError, wav_file.Error, pygame.error):
            return None                         # validation: a broken file is just made again

    def save(self, file_name, samples):
        """Saves samples as a .wav file (16-bit, the same rate and channels as the sound card).
        If it can't be saved (e.g. the folder is read-only) the game carries on - it is just slower next time."""
        try:
            if not os.path.isdir(SOUND_DIR):
                os.makedirs(SOUND_DIR)
            with wav_file.open(file_name, "wb") as file:
                file.setnchannels(self.channels)
                file.setsampwidth(2)            # 2 bytes = 16-bit samples
                file.setframerate(self.rate)
                file.writeframes(samples.tobytes())
        except OSError:
            pass

    def add(self, name, parts, wave, volume):
        """Adds one sound effect: loaded from its saved file if there is one, otherwise made (and saved)."""
        file_name = self.get_file_name(name, [parts, wave, volume])
        sound = self.load_saved(file_name)
        if sound is None:
            samples = self.make_samples(parts, wave, volume)
            self.save(file_name, samples)
            sound = pygame.mixer.Sound(buffer=samples.tobytes())
        self.sounds[name] = sound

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
        made once (kept in a dictionary) and copied, which is much quicker. Returns the samples."""
        made = {}
        loop = array("h")
        for note in notes:
            if note not in made:
                made[note] = self.make_note(note, seconds, wave, volume)
            loop.extend(made[note])
        return loop

    def add_music_part(self, name, recipe, samples):
        """Saves a finished music part and adds it to the music."""
        self.save(self.get_file_name(name, recipe), samples)
        self.music_parts.append(pygame.mixer.Sound(buffer=samples.tobytes()))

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
        recipes = {"music_bass": [bass, "triangle", 0.35], "music_tune": [tune, "square", 0.05],
                   "music_drums": [drums, "noise", 0.12, 0.05]}

        # If all three parts were saved last time, just load them
        saved = []
        for name in ["music_bass", "music_tune", "music_drums"]:
            sound = self.load_saved(self.get_file_name(name, recipes[name]))
            if sound is not None:
                saved.append(sound)
        if len(saved) == 3:
            self.music_parts = saved
            return

        self.add_music_part("music_bass", recipes["music_bass"], self.make_loop(bass, 0.25, "triangle", 0.35))
        self.add_music_part("music_tune", recipes["music_tune"], self.make_loop(tune, 0.25, "square", 0.05))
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
        self.add_music_part("music_drums", recipes["music_drums"], loop)

    def make_layer(self, name, notes, seconds, wave, volume):
        """One extra music loop (change 176). Loaded from SOUND_DIR if it was saved last time, otherwise worked out
        and saved. Every layer is exactly 8 seconds long (the same as the main loops) so it always stays in time."""
        recipe = [notes, wave, volume, seconds]
        sound = self.load_saved(self.get_file_name(name, recipe))
        if sound is None:
            samples = self.make_loop(notes, seconds, wave, volume)
            self.save(self.get_file_name(name, recipe), samples)
            sound = pygame.mixer.Sound(buffer=samples.tobytes())
        return sound

    def make_drum_layer(self, name, hits, seconds, pitch_from, pitch_to, length, volume):
        """An extra drum loop: hits is a list with 1 = a hit and 0 = nothing, each step lasts 'seconds'."""
        recipe = [hits, seconds, pitch_from, pitch_to, length, volume]
        sound = self.load_saved(self.get_file_name(name, recipe))
        if sound is None:
            hit = self.make_samples([(pitch_from, pitch_to, length)], "noise", volume)
            step = int(seconds * self.rate) * self.channels
            loop = array("h")
            for beat in hits:
                if beat == 1:
                    loop.extend(hit)
                    for number in range(step - len(hit)):
                        loop.append(0)
                else:
                    for number in range(step):
                        loop.append(0)
            self.save(self.get_file_name(name, recipe), loop)
            sound = pygame.mixer.Sound(buffer=loop.tobytes())
        return sound

    def make_music_layers(self):
        """Change 176: the extra music. All of it is in A minor at the same speed as the main loop, built from the
        notes of the same chords (Am - F - Dm - E), so it can never clash with it.
        Wave layers (fade in at waves 10, 20, 30, 40): a kick drum, a quick arpeggio, a driving bass and a high
        tune. Support tower layers (the Support tower's own happy music - it gets fuller with every upgrade):
        a chime, bouncy notes, a clap beat, an encouraging tune and sparkles."""
        chords = [[69, 72, 76], [65, 69, 72], [62, 65, 69], [64, 68, 71]]       # Am, F, Dm, E (E has a G#)
        roots = [45, 41, 38, 40]
        tune = [69, 0, 72, 0, 76, 74, 72, 0, 69, 0, 72, 0, 77, 76, 72, 0,
                74, 0, 77, 0, 81, 79, 77, 74, 76, 0, 80, 0, 83, 0, 80, 76]
        # ----- wave layers -----
        kick = []
        for beat in range(16):                                  # a kick drum every half second (16 x 0.5 s)
            kick.append(1)
            kick.append(0)
        self.layer_parts = [self.make_drum_layer("layer_kick", kick, 0.25, 2500, 400, 0.09, 0.30)]
        arp = []
        for chord in chords:
            for step in range(16):
                arp.append(chord[[0, 1, 2, 1][step % 4]] + 12)
        self.layer_parts.append(self.make_layer("layer_arp", arp, 0.125, "square", 0.03))
        drive = []
        for root in roots:
            for step in range(16):
                drive.append(root + 12 * (step % 2))
        self.layer_parts.append(self.make_layer("layer_drive", drive, 0.125, "triangle", 0.30))
        high = []
        for note in tune:
            if note == 0:
                high.append(0)
            else:
                high.append(note + 12)
        self.layer_parts.append(self.make_layer("layer_high", high, 0.25, "square", 0.03))
        # ----- Support tower layers -----
        chime = []
        for chord in chords:
            chime.extend([0, chord[0] + 12, 0, chord[1] + 12, 0, chord[0] + 12, 0, chord[2] + 12])
        self.support_parts = [self.make_layer("support_chime", chime, 0.25, "triangle", 0.18)]
        bounce = []
        for chord in chords:
            for step in range(16):
                bounce.append(chord[[0, 2, 1, 2][step % 4]] + 24 if step % 2 == 0 else 0)
        self.support_parts.append(self.make_layer("support_bounce", bounce, 0.125, "square", 0.025))
        clap = []
        for beat in range(32):
            clap.append(0)
            clap.append(1)
        self.support_parts.append(self.make_drum_layer("support_clap", [x for x in clap[:64]], 0.125, 7000, 3500, 0.04, 0.10))
        lead = []
        for chord in chords:
            lead.extend([chord[0] + 12, 0, chord[1] + 12, chord[2] + 12, chord[2] + 12, 0, chord[1] + 12, chord[0] + 12])
        self.support_parts.append(self.make_layer("support_lead", lead, 0.25, "square", 0.035))
        sparkle = []
        for chord in chords:
            for step in range(32):
                sparkle.append(chord[step % 3] + 24 + 12 * (step % 2))
        self.support_parts.append(self.make_layer("support_sparkle", sparkle, 0.0625, "triangle", 0.10))
        self.layer_volume = [0.0] * (len(self.layer_parts) + len(self.support_parts))
        self.layer_target = [0.0] * len(self.layer_volume)

    def set_music_layers(self, wave_layers, support_layers):
        """How many wave layers (0-4) and Support tower layers (0-5) should be playing. They fade in and out
        (see fade_music_layers), so nothing changes suddenly."""
        for number in range(len(self.layer_target)):
            if number < len(self.layer_parts):
                wanted = number < wave_layers
            else:
                wanted = (number - len(self.layer_parts)) < support_layers
            if wanted:
                self.layer_target[number] = 1.0
            else:
                self.layer_target[number] = 0.0

    def fade_music_layers(self):
        """Called every frame: moves each layer's volume a little towards where it should be (about 1.5 seconds)."""
        if not self.working or not self.music_playing:
            return
        for number in range(len(self.layer_volume)):
            if self.layer_volume[number] < self.layer_target[number]:
                self.layer_volume[number] = min(self.layer_target[number], self.layer_volume[number] + 0.011)
            elif self.layer_volume[number] > self.layer_target[number]:
                self.layer_volume[number] = max(self.layer_target[number], self.layer_volume[number] - 0.011)
            pygame.mixer.Channel(len(self.music_parts) + number).set_volume(self.layer_volume[number])

    def set_music(self, on):
        """Starts or stops the music loop (on = True / False). Every layer is started together (silent ones are
        just at volume 0), which is what keeps them all exactly in time."""
        if not self.working:
            return
        if on and not self.music_playing:
            for number in range(len(self.music_parts)):
                pygame.mixer.Channel(number).play(self.music_parts[number], loops=-1)
            for number in range(len(self.layer_parts) + len(self.support_parts)):
                if number < len(self.layer_parts):
                    sound = self.layer_parts[number]
                else:
                    sound = self.support_parts[number - len(self.layer_parts)]
                channel = pygame.mixer.Channel(len(self.music_parts) + number)
                channel.set_volume(self.layer_volume[number])
                channel.play(sound, loops=-1)
            self.music_playing = True
        elif not on and self.music_playing:
            for number in range(len(self.music_parts) + len(self.layer_volume)):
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
        draw_rect(surface, self.colour, (int(self.x) - size // 2, int(self.y) - size // 2, size, size))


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
            picture = resize_picture(picture, (picture.get_width() * grow, picture.get_height() * grow))
        if self.life < 20:
            picture = copy_picture(picture)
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
        picture = resize_picture(get_white_picture(self.picture), (width, height))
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
        draw_circle(surface, self.colour, (self.x, self.y), radius, width)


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
        draw_circle(surface, (255, 60, 40), (int(self.x), int(self.y)), int(METEOR_RADIUS * pulse), 3)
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
    recharge (cooldown) before it can be used again. Change 148: each one can only be used ABILITY_MAX_USES
    times in a game (the dots along the bottom of the button show how many uses are left)."""

    def __init__(self, name, key_name, icon, cooldown, x, y):
        self.name = name
        self.key_name = key_name        # the letter shown on the button, e.g. "Q"
        self.icon = icon
        self.cooldown = cooldown        # frames to recharge
        self.timer = 0                  # frames left until it is ready (0 = ready)
        self.uses_left = ABILITY_MAX_USES
        self.rect = pygame.Rect(x, y, 66, 66)

    def reset(self):
        """Ready, with every use back (a new game)."""
        self.timer = 0
        self.uses_left = ABILITY_MAX_USES

    def has_uses_left(self):
        return self.uses_left > 0

    def is_ready(self):
        return self.timer <= 0 and self.has_uses_left()

    def use(self):
        self.timer = self.cooldown
        self.uses_left = self.uses_left - 1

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
        if not self.has_uses_left():
            # All used up: greyed out with a red cross
            fill_see_through(surface, (0, 0, 0, 170), (self.rect.x + 3, self.rect.y + 3, self.rect.width - 6,
                                                       self.rect.height - 6))
            draw_line(surface, (220, 60, 60), (self.rect.x + 14, self.rect.y + 14),
                             (self.rect.right - 14, self.rect.bottom - 14), 5)
            draw_line(surface, (220, 60, 60), (self.rect.right - 14, self.rect.y + 14),
                             (self.rect.x + 14, self.rect.bottom - 14), 5)
        elif not self.is_ready():
            # Dark cover that shrinks as it recharges, and the seconds left
            left = self.timer / self.cooldown
            cover_height = int((self.rect.height - 6) * left)
            fill_see_through(surface, (0, 0, 0, 150), (self.rect.x + 3, self.rect.bottom - 3 - cover_height,
                                                       self.rect.width - 6, cover_height))
            seconds = math.ceil(self.timer / FPS)
            draw_pixel_text(surface, str(seconds), 26, WHITE, self.rect.center)
        else:
            # Ready: a thin gold border that glows
            glow = int(155 + 100 * abs(math.sin(pygame.time.get_ticks() / 300)))
            draw_rect(surface, (glow, glow, 60), self.rect, 2)
        if selected:
            draw_rect(surface, (255, 80, 60), self.rect.inflate(6, 6), 3)
        draw_pixel_text(surface, self.key_name, 22, YELLOW, (self.rect.x + 10, self.rect.y + 10))
        # One small square for each use: gold = still to use, dark = used
        dot_gap = 12
        first_x = self.rect.centerx - dot_gap * (ABILITY_MAX_USES - 1) // 2
        for number in range(ABILITY_MAX_USES):
            dot = pygame.Rect(0, 0, 8, 8)
            dot.center = (first_x + number * dot_gap, self.rect.bottom - 9)
            if number < self.uses_left:
                draw_rect(surface, YELLOW, dot)
            else:
                draw_rect(surface, (60, 55, 70), dot)
            draw_rect(surface, BLACK, dot, 1)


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
            draw_rect(surface, (240, 248, 255), (x, y, self.size, self.size))
        elif self.kind == "sand":
            draw_rect(surface, (232, 196, 130), (x, y, self.size * 3, self.size - 1))
        else:
            # A firefly blinks on and off slowly
            brightness = math.sin(self.timer * 0.05)
            if brightness > 0:
                glow_copy = copy_picture(glow)
                glow_copy.set_alpha(int(200 * brightness))
                surface.blit(glow_copy, glow_copy.get_rect(center=(x, y)))
                draw_rect(surface, (240, 255, 150), (x - 1, y - 1, 3, 3))
