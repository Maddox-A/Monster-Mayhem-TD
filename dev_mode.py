# dev_mode.py
# DEVELOPER MODE - for testing only (not part of the game players get).
# Runs the real game from main.py with the testing tools switched on:
#   - a row of spawn buttons along the bottom (Grunt, Tank, Flyer, Splitter, Runner, Boss)
#   - X = +500 crystals, N = skip to the next wave, H = full health
#   - the frames per second (FPS) in the top left corner, to check the game runs smoothly
# Run this file instead of main.py.

import main
main.TEST_BUTTONS = True        # switch on main.py's testing tools (spawn buttons, C and N keys)
from main import *


class DevGame(Game):
    """The real game (Game in main.py) with extra testing tools."""

    def handle_game_event(self, event):
        """H = full health (so a test can keep going). Everything else works like main.py."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_h and not self.is_finished():
            self.player.health = START_HEALTH
        else:
            Game.handle_game_event(self, event)

    def draw_game(self):
        """main.py's game screen, plus the frames per second in the corner."""
        Game.draw_game(self)
        fps = int(self.clock.get_fps())
        draw_outlined_text(self.canvas, "FPS " + str(fps), 22, (255, 140, 140), (40, 60))


if __name__ == "__main__":
    DevGame().run()
