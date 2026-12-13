# Monster Mayhem TD - the AI rival for "vs AI" mode
# The AI defends its own copy of the map (its own Board) against exactly the same waves as the player.
# Like a player, it starts with crystals, earns more by defeating monsters and at the end of each wave,
# and spends them on towers - and on sending extra monsters at the player.
# Every so often it "thinks": it scores every tower it could build in every free spot on the map and
# builds the best one (on Easy it picks more randomly among its best ideas, and thinks less often).
# Then, if it has crystals to spare, it sends the monster the player's towers are worst against.

import math
import random
from settings import *


class AIRival:
    """The computer player that builds towers on its own side of the game in "vs AI" mode."""

    def __init__(self, game, board, tower_types, metre, think_gap, choices, seed=None):
        """game: the TowerTesterGame (for the path, the map's building rules and the waves).
        board: the AI's own Board (its monsters, towers, health and crystals).
        tower_types / metre: the towers' stats and how many pixels a metre is (from tower_tester.py).
        think_gap: frames between its decisions. choices: how many of its best ideas it picks from (1 = the best).
        seed: makes its random choices the same every time (for testing), or None for different every game."""
        self.game = game
        self.board = board
        self.tower_types = tower_types
        self.metre = metre
        self.think_gap = think_gap
        self.choices = choices
        self.random = random.Random(seed)
        self.timer = think_gap
        self.last_choice = ""           # what it built last, e.g. "Sniper" (shown to the player)
        self.last_sent = ""             # what it sent at the player last, e.g. "Flyer"
        self.saving_for = None          # a tower it is saving up for (change 159), or None
        self.air_towers = 0             # how many of its towers can hit flying monsters...
        self.air_towers_needed = 0      # ...and how many it wants (more when more Flyers are coming)
        self.spots = []                 # (x, y) places on the map where a tower could go
        self.coverage = {}              # (x, y, range) -> how many pixels of path are inside that range
        self.find_spots()

    # ----- Looking at the map (once, at the start) -----
    def find_spots(self):
        """Finds the places on the map where towers can go (every AI_SPOT_GAP pixels), and for each one works
        out how much of the monsters' path each tower's range would cover from there. Done once at the start,
        because the map never changes (the towers do, so free spots are checked again when it thinks)."""
        ranges = []
        for name in AI_TOWERS:
            tower_range = self.tower_types[name]["range"] * self.metre
            if tower_range not in ranges:
                ranges.append(tower_range)
        # Every 2nd point of the path is close enough, and twice as quick
        path = self.game.path
        pieces = []
        for i in range(0, len(path) - 2, 2):
            middle_x = (path[i][0] + path[i + 2][0]) / 2
            middle_y = (path[i][1] + path[i + 2][1]) / 2
            length = math.hypot(path[i + 2][0] - path[i][0], path[i + 2][1] - path[i][1])
            pieces.append((middle_x, middle_y, length))
        self.path_pieces = pieces           # kept, to look at the player's towers later (for sending)
        self.range_cache = {}               # (x, y, range) -> path covered, for the player's towers
        for y in range(AI_SPOT_GAP, HEIGHT, AI_SPOT_GAP):
            for x in range(AI_SPOT_GAP, WIDTH, AI_SPOT_GAP):
                if not self.game.can_place("Standard", x, y, self.board):
                    continue
                self.spots.append((x, y))
                for tower_range in ranges:
                    covered = 0
                    for middle_x, middle_y, length in pieces:
                        if math.hypot(middle_x - x, middle_y - y) <= tower_range:
                            covered = covered + length
                    self.coverage[(x, y, tower_range)] = covered

    # ----- Scoring -----
    def get_air_share(self):
        """How much of the next wave (by health) can fly - so it knows if it needs towers that hit the air.
        It looks at the wave that is coming next (or the current one if a wave is running)."""
        number = self.game.waves.wave_number
        if not self.game.wave_is_running():
            number = number + 1                 # between waves: get ready for the next one
        if number < 1:
            number = 1
        if number > len(WAVES):
            number = len(WAVES)
        wave = WAVES[number - 1]
        total = 0
        flying = 0
        for column in range(len(WAVE_MONSTER_ORDER)):
            name = WAVE_MONSTER_ORDER[column]
            health = wave[column] * MONSTER_TYPES[name]["health"]
            total = total + health
            if MONSTER_TYPES[name]["fly_height"] > 0:
                flying = flying + health
        if total == 0:
            return 0
        return flying / total

    def get_air_towers_needed(self):
        """Change 159: how many towers that hit the air it wants - AI_MIN_AIR_TOWERS, plus one for every Flyer in
        the next AI_AIR_LOOKAHEAD waves (it looks ahead so it has time to get ready - simulations showed that
        waiting until the Flyers' wave is next is too late). 0 if no Flyers are coming."""
        number = self.game.waves.wave_number
        if not self.game.wave_is_running():
            number = number + 1
        flyers = 0
        for look_ahead in range(AI_AIR_LOOKAHEAD):
            wave_number = number + look_ahead
            if wave_number < 1 or wave_number > len(WAVES):
                continue
            wave = WAVES[wave_number - 1]
            in_this_wave = 0
            for column in range(len(WAVE_MONSTER_ORDER)):
                if MONSTER_TYPES[WAVE_MONSTER_ORDER[column]]["fly_height"] > 0:
                    in_this_wave = in_this_wave + wave[column] * self.game.waves.multiplier
            flyers = max(flyers, in_this_wave)
        if flyers == 0:
            return 0
        return min(AI_MIN_AIR_TOWERS + flyers, AI_MAX_AIR_TOWERS)

    def get_damage_value(self, name, air_share):
        """How much damage a second this type of tower is worth against the next wave.
        Splash hits groups (x AI_SPLASH_BONUS), Poison keeps hurting after each hit, a Slowing tower's slow is
        worth AI_SLOWING_VALUE. Towers that can't hit the air only count for the part of the wave on the ground."""
        stats = self.tower_types[name]
        if name == "Slowing":
            per_second = AI_SLOWING_VALUE
        else:
            damage = stats["damage"]
            if name == "Poison":
                damage = damage + AI_POISON_EXTRA
            per_second = damage * 60 / stats["fire_delay"]
            if name == "Splash":
                per_second = per_second * AI_SPLASH_BONUS
                # (and its explosions do SPLASH_AIR_BONUS times the damage to the flying part of the wave)
                per_second = per_second * (1 + air_share * (SPLASH_AIR_BONUS - 1))
        if "Air" in stats["targets"]:
            # Change 159: Flyers are coming and it has (almost) nothing that can hit them - one Flyer getting
            # through costs about 30 health, so a tower that hits the air is worth a lot more right now
            if self.air_towers < self.air_towers_needed:
                return per_second * AI_AIR_URGENCY
            return per_second                       # useful against the whole wave
        return per_second * (1 - air_share)         # only against the monsters on the ground

    def get_score(self, name, x, y, air_share):
        """How good it would be to build this tower here: the damage a second it adds x how much of the path it
        covers, per crystal. A Support tower is scored by how much it would boost the AI's own towers near it."""
        cost = self.tower_types[name]["cost"]
        tower_range = self.tower_types[name]["range"] * self.metre
        if name != "Support":
            return self.get_damage_value(name, air_share) * self.coverage[(x, y, tower_range)] / cost
        boost = 0
        for tower in self.board.towers:
            if tower.kind != "Support" and math.hypot(tower.x - x, tower.y - y) <= tower_range:
                tower_reach = self.tower_types[tower.kind]["range"] * self.metre
                boost = boost + self.get_damage_value(tower.kind, air_share) * self.coverage.get(
                    (tower.x, tower.y, tower_reach), 0)
        return AI_SUPPORT_SHARE * boost / cost

    # ----- Looking at the player's side (for sending) -----
    def get_path_in_range(self, x, y, tower_range):
        """How many pixels of the path are within tower_range of (x, y). Worked out once for each of the
        player's towers and then remembered (a "cache"), because towers don't move."""
        key = (x, y, tower_range)
        if key not in self.range_cache:
            covered = 0
            for middle_x, middle_y, length in self.path_pieces:
                if math.hypot(middle_x - x, middle_y - y) <= tower_range:
                    covered = covered + length
            self.range_cache[key] = covered
        return self.range_cache[key]

    def predict_damage(self, name, player_board):
        """Predicts how much damage ONE monster of this type would take walking past the player's towers:
        for each tower that can hit it, its damage a second x the seconds the monster spends in its range
        (path length in range / the monster's speed). Spikes hurt walking monsters once each."""
        details = MONSTER_TYPES[name]
        flying = details["fly_height"] > 0
        total = 0
        for tower in player_board.towers:
            if tower.kind == "Support":
                continue
            if flying and "Air" not in tower.stats["targets"]:
                continue                            # this tower can't hit monsters in the air
            delay = tower.get_fire_delay()
            if delay <= 0:
                continue
            damage = tower.get_damage()                 # (includes any damage upgrades)
            if tower.kind == "Poison":
                damage = damage + AI_POISON_EXTRA * tower.get_multiplier("damage")
            seconds = self.get_path_in_range(tower.x, tower.y, tower.get_range()) / (details["speed"] * 60)
            total = total + damage * 60 / delay * seconds
        if not flying:
            for spike in player_board.spikes:
                total = total + self.tower_types["Spikes"]["damage"]
        return total

    def get_send_value(self, name, player_board):
        """How good it is to send this monster: the damage it is expected to do to the player (its health left
        after the player's towers, divided like the real exit damage) plus the income it adds, per crystal."""
        health_left = MONSTER_TYPES[name]["health"] - self.predict_damage(name, player_board)
        if health_left < 0:
            health_left = 0
        hurt = health_left / EXIT_DAMAGE_DIVIDER
        value = hurt + AI_INCOME_WEIGHT * SEND_TYPES[name]["income"]
        return value / SEND_TYPES[name]["cost"]

    def think_send(self):
        """Sends a monster at the player if it has crystals to spare (it always keeps a reserve for its own
        defence, which grows with the waves). Picks the best value (on Easy, a random one of its best few).
        Only during a wave, so the monster arrives while the player is busy. Returns the name sent, or None."""
        if not self.game.wave_is_running():
            return None
        reserve = AI_SEND_RESERVE + AI_SEND_RESERVE_GROWTH * self.game.waves.wave_number
        ideas = []
        for name in self.game.get_sendable():
            if self.board.crystals - SEND_TYPES[name]["cost"] >= reserve:
                ideas.append((self.get_send_value(name, self.game.player), name))
        if len(ideas) == 0:
            return None
        ideas.sort(reverse=True)
        top = ideas[:self.choices]
        value, name = top[self.random.randrange(len(top))]
        self.game.send_monster(self.board, self.game.player, name)
        self.last_sent = name
        return name

    # ----- Deciding -----
    def update(self):
        """Called every frame. Every think_gap frames the AI decides whether to build something, and then
        whether it has crystals to spare to send a monster at the player."""
        self.timer = self.timer - 1
        if self.timer > 0:
            return
        self.timer = self.think_gap
        self.think()
        self.think_send()

    def think(self):
        """Scores every tower it can afford in every free spot, then builds one of its best ideas
        (the very best on Hard; on Easy a random one of its best few, so it makes worse choices).
        Change 159: it also scores towers it can't afford yet, if it will have enough after one more wave's
        income - and if one of those is its best idea, it saves up for it (saving_for) instead of building
        something worse straight away. Otherwise it would never build the expensive towers (change 155).
        Returns what it built as (name, x, y), or None if it built nothing."""
        air_share = self.get_air_share()
        self.air_towers = 0
        self.air_towers_needed = self.get_air_towers_needed()
        for tower in self.board.towers:
            if "Air" in tower.stats["targets"]:
                self.air_towers = self.air_towers + 1
        save_limit = self.board.crystals + self.game.get_wave_income()     # what it could have after a wave
        self.saving_for = None
        ideas = []
        for name in AI_TOWERS:
            if self.tower_types[name]["cost"] > save_limit:
                continue                            # too expensive even after saving up for a wave
            for (x, y) in self.spots:
                if not self.game.can_place(name, x, y, self.board):
                    continue                        # something is already built here (or too close)
                score = self.get_score(name, x, y, air_share)
                if score > 0:
                    ideas.append((score, name, x, y))
        if len(ideas) == 0:
            return None
        ideas.sort(reverse=True)                    # best score first
        top = ideas[:self.choices]
        score, name, x, y = top[self.random.randrange(len(top))]
        if self.tower_types[name]["cost"] > self.board.crystals:
            self.saving_for = name                  # its best idea costs more than it has: wait and save up
            return None
        self.board.place(name, x, y)
        self.last_choice = name
        return (name, x, y)
