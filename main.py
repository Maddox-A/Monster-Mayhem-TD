# main.py
# Monster Mayhem TD - main game file.
# Prototype 1: loading screen, main menu, map selection and a test game screen.

import os
import sys
import pygame
from settings import *


# ---------- Helper functions ----------

def load_image(path, size=None):
    """Loads an image. If it's missing, returns a grey box so the game doesn't crash."""
    try:
        image = pygame.image.load(path).convert_alpha()
        if size:
            image = pygame.transform.scale(image, size)
        return image
    except (FileNotFoundError, pygame.error):
        box = pygame.Surface(size if size else (100, 100))
        box.fill(GREY)
        return box


def get_map_files():
    """Returns the paths of up to 3 map images from assets/Maps, sorted by name."""
    if not os.path.isdir(MAPS_DIR):
        return []
    files = [f for f in os.listdir(MAPS_DIR) if f.lower().endswith(".png")]
    files.sort()
    return [os.path.join(MAPS_DIR, f) for f in files[:3]]


def draw_text(surface, text, size, colour, centre):
    font = pygame.font.Font(None, size)
    text_surface = font.render(text, True, colour)
    surface.blit(text_surface, text_surface.get_rect(center=centre))


# ---------- Button class ----------

class Button:
    """A clickable button. Can be rectangular or round."""

    def __init__(self, x, y, width, height, text, colour, round_shape=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.colour = colour
        self.round_shape = round_shape

    def draw(self, surface, selected=False):
        mouse_over = self.rect.collidepoint(pygame.mouse.get_pos())
        colour = tuple(min(c + 40, 255) for c in self.colour) if mouse_over else self.colour
        if self.round_shape:
            pygame.draw.ellipse(surface, colour, self.rect)
            if selected:
                pygame.draw.ellipse(surface, YELLOW, self.rect, 4)
        else:
            pygame.draw.rect(surface, colour, self.rect, border_radius=12)
            if selected:
                pygame.draw.rect(surface, YELLOW, self.rect, 4, border_radius=12)
        draw_text(surface, self.text, 36, WHITE, self.rect.center)

    def is_clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


# ---------- Test monster (placeholder for the real Monster class) ----------

class TestMonster:
    """Moves along a fixed list of waypoints (no pathfinding, as in the Analysis)."""

    def __init__(self, waypoints, speed=2):
        self.waypoints = waypoints
        self.x, self.y = waypoints[0]
        self.target_index = 1
        self.speed = speed

    def update(self):
        if self.target_index >= len(self.waypoints):
            # Reached the exit: start again (later this will damage the player)
            self.x, self.y = self.waypoints[0]
            self.target_index = 1
            return
        target_x, target_y = self.waypoints[self.target_index]
        dx, dy = target_x - self.x, target_y - self.y
        distance = (dx ** 2 + dy ** 2) ** 0.5
        if distance <= self.speed:
            self.x, self.y = target_x, target_y
            self.target_index += 1
        else:
            self.x += dx / distance * self.speed
            self.y += dy / distance * self.speed

    def draw(self, surface):
        pygame.draw.circle(surface, RED, (int(self.x), int(self.y)), 15)


# ---------- Main game class ----------

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.state = "loading"          # which screen is showing
        self.loading_progress = 0       # 0 to 100

        # Load map images
        self.map_paths = get_map_files()
        self.map_previews = [load_image(p, (340, 200)) for p in self.map_paths]
        self.selected_map = 0
        self.selected_difficulty = "Easy"

        # Main menu buttons
        self.play_button = Button(WIDTH // 2 - 120, 350, 240, 70, "Play", GREEN)
        self.quit_button = Button(WIDTH // 2 - 120, 450, 240, 70, "Quit", RED)

        # Map selection buttons
        self.map_boxes = [pygame.Rect(70 + i * 400, 150, 340, 200) for i in range(3)]
        self.difficulty_buttons = [
            Button(330 + i * 230, 420, 160, 90, name, BLUE, round_shape=True)
            for i, name in enumerate(["Easy", "Medium", "Hard"])
        ]
        self.start_button = Button(WIDTH - 280, 600, 220, 70, "Play", GREEN)
        self.back_button = Button(60, 600, 220, 70, "Back", GREY)

    # ----- Main loop -----
    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()

            if self.state == "menu":
                if self.play_button.is_clicked(event):
                    self.state = "map_select"
                elif self.quit_button.is_clicked(event):
                    self.quit()

            elif self.state == "map_select":
                for i, box in enumerate(self.map_boxes):
                    if event.type == pygame.MOUSEBUTTONDOWN and box.collidepoint(event.pos):
                        self.selected_map = i
                for button in self.difficulty_buttons:
                    if button.is_clicked(event):
                        self.selected_difficulty = button.text
                if self.back_button.is_clicked(event):
                    self.state = "menu"
                elif self.start_button.is_clicked(event):
                    self.start_game()

            elif self.state == "playing":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.state = "menu"

    def start_game(self):
        """Sets up a new game with the chosen map and difficulty."""
        if self.selected_map < len(self.map_paths):
            self.game_map = load_image(self.map_paths[self.selected_map], (WIDTH, HEIGHT))
        else:
            self.game_map = load_image("", (WIDTH, HEIGHT))
        self.health = START_HEALTH
        self.crystals = DIFFICULTIES[self.selected_difficulty]["crystals"]
        # Test waypoints - replace with the real path for each map later
        waypoints = [(0, 360), (400, 360), (400, 150), (900, 150), (900, 550), (1280, 550)]
        self.monster = TestMonster(waypoints)
        self.state = "playing"

    def update(self):
        if self.state == "loading":
            self.loading_progress += 1
            if self.loading_progress >= 100:
                self.state = "menu"
        elif self.state == "playing":
            self.monster.update()

    # ----- Drawing each screen -----
    def draw(self):
        if self.state == "loading":
            self.draw_loading()
        elif self.state == "menu":
            self.draw_menu()
        elif self.state == "map_select":
            self.draw_map_select()
        elif self.state == "playing":
            self.draw_game()

    def draw_loading(self):
        self.screen.fill(DARK_GREEN)
        draw_text(self.screen, "Loading...", 60, WHITE, (WIDTH // 2, 300))
        pygame.draw.rect(self.screen, WHITE, (340, 360, 600, 40), 3)
        pygame.draw.rect(self.screen, GREEN, (343, 363, int(594 * self.loading_progress / 100), 34))
        draw_text(self.screen, f"{self.loading_progress}%", 40, WHITE, (WIDTH // 2, 440))

    def draw_menu(self):
        self.screen.fill(DARK_GREEN)
        draw_text(self.screen, "Welcome to...", 50, WHITE, (WIDTH // 2, 150))
        draw_text(self.screen, "Monster Mayhem TD", 100, YELLOW, (WIDTH // 2, 230))
        self.play_button.draw(self.screen)
        self.quit_button.draw(self.screen)

    def draw_map_select(self):
        self.screen.fill(DARK_GREY)
        draw_text(self.screen, "Choose a map and difficulty", 60, WHITE, (WIDTH // 2, 80))
        for i, box in enumerate(self.map_boxes):
            if i < len(self.map_previews):
                self.screen.blit(self.map_previews[i], box)
            else:
                pygame.draw.rect(self.screen, GREY, box)
                draw_text(self.screen, f"Map {i + 1}", 40, WHITE, box.center)
            border = YELLOW if i == self.selected_map else WHITE
            pygame.draw.rect(self.screen, border, box, 5 if i == self.selected_map else 2)
        for button in self.difficulty_buttons:
            button.draw(self.screen, selected=(button.text == self.selected_difficulty))
        self.back_button.draw(self.screen)
        self.start_button.draw(self.screen)

    def draw_game(self):
        self.screen.blit(self.game_map, (0, 0))
        self.monster.draw(self.screen)
        # Test HUD - will be designed properly later (max 20% of screen)
        pygame.draw.rect(self.screen, BLACK, (0, 0, WIDTH, 50))
        draw_text(self.screen, f"Health: {self.health}", 36, WHITE, (120, 25))
        draw_text(self.screen, f"Crystals: {self.crystals}", 36, YELLOW, (380, 25))
        draw_text(self.screen, f"Difficulty: {self.selected_difficulty}", 36, WHITE, (680, 25))
        draw_text(self.screen, "Esc = Menu", 36, GREY, (1150, 25))

    def quit(self):
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()

bg_path = os.path.join(BASE_DIR, "assets", "Backgrounds", "background.png")