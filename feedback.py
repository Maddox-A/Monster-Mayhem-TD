# feedback.py
# Monster Mayhem TD - two extras for people who try the game (change 207), used by main.py:
#   an announcement after the loading screen, asking for bugs and ideas, and
#   a Feedback box (opened from Settings) which sends what is typed to the developer's email.
# The email goes through a form service (Formspree), so there is no password or email address in the game.

import json
import os
import sys
import threading
import urllib.request

import pygame

from canvas import *
from effects import *
from settings import *

PANEL = (30, 22, 52, 255)
ANNOUNCEMENT = ["Thanks for trying my game!",
                "Found a BUG? Want a new FEATURE, or something FIXED?",
                "Please tell me! Open SETTINGS, press FEEDBACK,",
                "type your message and press SEND."]


def get_feedback_address():
    """Where feedback is sent: the first line of FEEDBACK_ADDRESS_FILE that isn't empty or a comment.
    Validation: if there is no file (or no address in it) "" is returned."""
    try:
        with open(FEEDBACK_ADDRESS_FILE, encoding="utf-8-sig") as file:
            for line in file:
                line = line.strip()
                if line != "" and not line.startswith("#"):
                    return line
    except OSError:
        pass
    return ""


def draw_feedback_button(canvas, rect, mouse_over):
    """The Feedback option in Settings: a blue button with an envelope on it, and its name."""
    box = rect
    if mouse_over:
        box = rect.inflate(6, 6)
    draw_rect(canvas, BLUE, box, border_radius=10)
    draw_rect(canvas, WHITE, box, 3, border_radius=10)
    envelope = pygame.Rect(0, 0, 34, 24)
    envelope.center = box.center
    draw_rect(canvas, WHITE, envelope, 3)
    draw_line(canvas, WHITE, envelope.topleft, envelope.center, 3)
    draw_line(canvas, WHITE, envelope.center, (envelope.right - 2, envelope.y), 3)
    label = make_pixel_text("Feedback", 40, WHITE)
    canvas.blit(label, (rect.right + 20, rect.centery - label.get_height() // 2), line_up="left")


class Announcement:
    """The message shown once, after the loading screen: the screen goes grey and a monster says it."""

    def __init__(self, monster_picture):
        self.picture = monster_picture
        self.wait = ANNOUNCEMENT_WAIT_SECONDS * FPS      # frames before it can be skipped
        self.frames = 0
        self.showing = False

    def can_skip(self):
        return self.frames >= self.wait

    def use_event(self, event):
        """Uses up every click and key press while it is showing."""
        if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
            if self.can_skip():
                self.showing = False

    def draw(self, canvas):
        fill_see_through(canvas, (60, 60, 66, 205))         # everything behind goes grey
        bubble = pygame.Rect(260, 200, 760, 320)
        draw_pixel_panel(canvas, bubble, PANEL)
        # the point of the speech bubble, going left to the monster who is talking
        for column in range(50):
            x = bubble.x - column
            half = (50 - column) // 2
            draw_line(canvas, PANEL[:3], (x + 2, 360 - half), (x + 2, 360 + half), 2)
        canvas.blit(self.picture, self.picture.get_rect(center=(125, 370)))
        draw_pixel_text(canvas, "ANNOUNCEMENT", 56, YELLOW, (bubble.centerx, bubble.y + 52))
        y = bubble.y + 122
        for line in ANNOUNCEMENT:
            draw_pixel_text(canvas, line, 30, WHITE, (bubble.centerx, y))
            y = y + 46
        if self.can_skip():
            words = "Click anywhere to carry on"
        else:
            seconds_left = (self.wait - self.frames) // FPS + 1
            words = "You can carry on in " + str(seconds_left) + "..."
        draw_pixel_text(canvas, words, 30, YELLOW, (bubble.centerx, bubble.bottom + 40))


class FeedbackBox:
    """The box a player types their feedback into."""

    def __init__(self):
        self.showing = False
        self.text = ""
        self.status = ""            # "", "sending", "sent" or "failed"
        self.box = pygame.Rect(240, 100, 800, 520)
        self.typing_area = pygame.Rect(270, 210, 740, 300)
        self.send_button = pygame.Rect(420, 540, 190, 56)
        self.cancel_button = pygame.Rect(670, 540, 190, 56)

    def open(self):
        self.showing = True
        if self.status != "sending":
            self.status = ""
        pygame.key.start_text_input()
        pygame.key.set_repeat(400, 40)          # holding Backspace keeps deleting

    def close(self):
        self.showing = False
        pygame.key.set_repeat()                 # back to normal for the game's keys

    def add_text(self, words):
        self.text = (self.text + words)[:LONGEST_MESSAGE]

    def use_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
        elif self.status == "sent" or self.status == "sending":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.cancel_button.collidepoint(event.pos):
                    self.close()
        elif event.type == pygame.TEXTINPUT:
            self.add_text(event.text)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.add_text("\n")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.cancel_button.collidepoint(event.pos):
                self.close()
            elif self.send_button.collidepoint(event.pos):
                self.send()

    def send(self):
        """Sends in the background (a "thread"), so the game doesn't freeze while the internet is slow."""
        if self.text.strip() == "" or self.status == "sending":
            return                              # validation: there is nothing to send
        self.status = "sending"
        thread = threading.Thread(target=self.deliver, args=(self.text.strip(),), daemon=True)
        thread.start()

    def deliver(self, message):
        try:
            address = get_feedback_address()
            if not address.startswith("https://"):
                raise ValueError("no address to send to has been set up")
            details = json.dumps({"message": message, "_subject": "Monster Mayhem feedback"}).encode()
            request = urllib.request.Request(address, data=details,
                                             headers={"Content-Type": "application/json",
                                                      "Accept": "application/json",
                                                      "User-Agent": "MonsterMayhemTD"})
            urllib.request.urlopen(request, timeout=15).close()     # an error code raises an exception
            self.text = ""
            self.status = "sent"
        except Exception:                       # no internet, blocked, service down... the message is kept
            self.keep(message)
            self.status = "failed"

    def keep(self, message):
        """Writes a message that couldn't be sent to a file next to the game."""
        if getattr(sys, "frozen", False):
            folder = os.path.dirname(sys.executable)
        else:
            folder = BASE_DIR
        try:
            with open(os.path.join(folder, UNSENT_NAME), "a", encoding="utf-8") as file:
                file.write(message + "\n----------\n")
        except OSError:
            pass

    def get_lines(self):
        """The typed words split into lines that fit in the typing area."""
        font = get_pixel_font(28)
        widest = self.typing_area.width - 30
        lines = []
        for paragraph in self.text.split("\n"):
            line = ""
            for letter in paragraph:
                if font.size(line + letter)[0] > widest:
                    space = line.rfind(" ")
                    if space > 0:                       # move the unfinished word down
                        lines.append(line[:space])
                        line = line[space + 1:]
                    else:
                        lines.append(line)
                        line = ""
                line = line + letter
            lines.append(line)
        return lines

    def draw(self, canvas):
        fill_see_through(canvas, (20, 18, 30, 215))
        draw_pixel_panel(canvas, self.box, PANEL)
        draw_pixel_text(canvas, "FEEDBACK", 56, YELLOW, (640, self.box.y + 44))
        draw_pixel_text(canvas, "Bugs, ideas, things to fix - write anything", 28, WHITE, (640, self.box.y + 86))
        draw_rect(canvas, (12, 10, 22), self.typing_area)
        draw_rect(canvas, (150, 140, 200), self.typing_area, 3)
        lines = self.get_lines()[-9:]                   # the last 9 lines fit
        if (pygame.time.get_ticks() // 500) % 2 == 0 and self.status == "":
            lines[-1] = lines[-1] + "_"                 # a blinking cursor
        y = self.typing_area.y + 12
        for line in lines:
            if line != "":
                picture = make_pixel_text(line, 28, WHITE)
                canvas.blit(picture, (self.typing_area.x + 14, y), line_up="left")
            y = y + 31
        notes = {"": str(len(self.text)) + " / " + str(LONGEST_MESSAGE),
                 "sending": "Sending...",
                 "sent": "Sent - thank you!",
                 "failed": "Couldn't send it. It's saved in " + UNSENT_NAME + " - please send me that file."}
        draw_pixel_text(canvas, notes[self.status], 24, YELLOW, (640, self.typing_area.bottom + 16))
        if self.status != "sent" and self.status != "sending":
            self.draw_button(canvas, self.send_button, "SEND", (50, 150, 70))
        self.draw_button(canvas, self.cancel_button, "CLOSE", (180, 60, 60))

    def draw_button(self, canvas, rect, words, colour):
        draw_pixel_panel(canvas, rect, colour + (255,))
        draw_pixel_text(canvas, words, 34, WHITE, rect.center)
