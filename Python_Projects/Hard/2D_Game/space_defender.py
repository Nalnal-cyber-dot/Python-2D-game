"""
Space Defender - a 2D game - Python Project 12 (Hard)
=====================================================

THE GAME
    You fly a small spaceship at the bottom of the screen. Enemy ships fall
    from the top. Shoot them for points, and avoid crashing into them.
    You have 3 lives. Every 15 enemies you destroy, the LEVEL goes up and
    everything gets faster. Your best score is saved in a file.

    Three kinds of enemies:
      red triangle   "drifter"  falls straight down            10 points
      purple diamond "zigzag"   swings left and right          20 points  (from level 2)
      orange block   "tank"     needs 2 hits, falls slowly     40 points  (from level 3)

CONTROLS
    Left / Right arrows   (or A / D)   move
    SPACE (hold)                       shoot
    P or ESC                           pause / resume
    ENTER                              start, play again (and "back to menu" from the pause screen)
    ESC in the menu                    quit

WHAT YOU NEED
    - Python 3.8 or newer
    - The pygame-ce library:   pip install pygame-ce
      pygame-ce ("Community Edition") is the actively developed version of
      pygame and works with new Python versions. You still write
      "import pygame". IMPORTANT: install only ONE of pygame / pygame-ce.
      If you had the old one:  pip uninstall pygame   and then
      pip install pygame-ce
    - NO internet while playing, NO API key, NO image or sound files:
      all the graphics are drawn with code.

HOW TO RUN
    python space_defender.py
    python space_defender.py --seed 7     (the same enemies every time: good for practice)

HOW THE CODE IS ORGANIZED (read in this order)
    PART 1  Settings                  numbers you can change to tune the game
    PART 2  Game objects              Box, Player, Bullet, Enemy, Explosion
    PART 3  World                     ALL the rules of the game (no pygame here!)
    PART 4  High score file
    PART 5  GameController            menu / playing / paused / game over
    PART 6  Drawing                   the only code that draws (uses pygame)
    PART 7  The game loop and main()  reads the keyboard, calls the parts above

    WHY IS THE RULES CODE SEPARATE FROM PYGAME?
    Rules in plain Python (Parts 2-5) can be tested automatically, without a
    window, and can be reused with any graphics library. Only Parts 6-7 know
    about pygame. This is how real games are organized.

THE GAME LOOP (the heart of every game)
    Every frame (60 times per second) the program repeats:
        1) read input (keyboard)
        2) update the world by "dt" seconds
        3) draw the world
    dt ("delta time") is the time since the last frame. Everything moves by
    speed * dt, so the game runs at the same speed on slow and fast computers.
"""

import math
import os
import random
import sys

# Hide the pygame "welcome" message. Must be set before pygame is imported.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


# ---------------------------------------------------------------
# PART 1: Settings (constants)
# ---------------------------------------------------------------

TITLE = "Space Defender"
WIDTH, HEIGHT = 800, 600
FPS = 60
MAX_DT = 0.05                 # never simulate more than 0.05 s at once (see World.update)

# --- player ---
PLAYER_WIDTH, PLAYER_HEIGHT = 44, 36
PLAYER_SPEED = 380            # pixels per second
PLAYER_Y = HEIGHT - 70
START_LIVES = 3
INVULNERABLE_TIME = 1.6       # seconds of safety after being hit
FIRE_COOLDOWN = 0.22          # seconds between shots

# --- bullets ---
BULLET_WIDTH, BULLET_HEIGHT = 6, 16
BULLET_SPEED = 620

# --- enemies ---
# Each kind: size, hit points, speed (pixels per second), points for destroying it.
ENEMY_KINDS = {
    "drifter": {"width": 38, "height": 34, "hp": 1, "speed": 110, "points": 10, "weight": 3},
    "zigzag":  {"width": 34, "height": 34, "hp": 1, "speed": 100, "points": 20, "weight": 2},
    "tank":    {"width": 52, "height": 46, "hp": 2, "speed": 70,  "points": 40, "weight": 1},
}
FIRST_LEVEL_OF = {"drifter": 1, "zigzag": 2, "tank": 3}    # the level where a kind first appears
SWAY = 60                     # how far a zigzag enemy swings left and right (pixels)
SWAY_RATE = 2.5               # how fast it swings (radians per second)
MAX_ENEMIES = 25              # safety limit

# --- difficulty ---
KILLS_PER_LEVEL = 15
SPEED_PER_LEVEL = 0.08        # enemies get 8 % faster every level ...
MAX_SPEED_FACTOR = 3.0        # ... but never more than 3 times as fast
START_SPAWN_INTERVAL = 1.1    # seconds between new enemies at level 1
SPAWN_DECREASE = 0.05         # ... and it shrinks by this much every level
MIN_SPAWN_INTERVAL = 0.40

# --- other ---
EXPLOSION_TIME = 0.45
GAME_OVER_LOCK = 0.6          # ignore ENTER for this long after the game ends (avoids accidents)
MAX_SCORE = 999_999_999
HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.txt")

# --- colours (red, green, blue: each 0-255) ---
BACKGROUND = (8, 10, 30)
WHITE = (240, 240, 245)
GREY = (150, 155, 175)
CYAN = (90, 210, 255)
YELLOW = (255, 225, 80)
RED = (235, 70, 70)
PURPLE = (175, 100, 235)
ORANGE = (240, 150, 50)
GREEN = (110, 230, 130)


# ---------------------------------------------------------------
# PART 2: Game objects (plain Python, no pygame)
# ---------------------------------------------------------------

def clamp(value, low, high):
    """Keep value between low and high."""
    return max(low, min(high, value))


class Box:
    """
    A rectangle: top-left corner (x, y), width and height.
    Used to check whether two objects touch. (pygame has pygame.Rect for the
    same purpose; we use our own so this code works without pygame.)
    """

    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    def overlaps(self, other):
        """True if the two boxes share some area. Touching edges do not count."""
        return (self.x < other.right and other.x < self.right and
                self.y < other.bottom and other.y < self.bottom)


class Player:
    def __init__(self):
        self.x = (WIDTH - PLAYER_WIDTH) / 2
        self.y = PLAYER_Y
        self.cooldown = 0.0          # time until the next shot is allowed
        self.invulnerable = 0.0      # time left of the safety period

    @property
    def box(self):
        return Box(self.x, self.y, PLAYER_WIDTH, PLAYER_HEIGHT)


class Bullet:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.previous_y = y

    def update(self, dt):
        self.previous_y = self.y
        self.y -= BULLET_SPEED * dt          # up the screen = smaller y

    @property
    def box(self):
        return Box(self.x, self.y, BULLET_WIDTH, BULLET_HEIGHT)

    @property
    def path(self):
        """
        Everything the bullet touched during the last move. A fast bullet can
        jump over a thin enemy in one frame ("tunnelling"), so we check the
        whole path between the old and the new position.
        """
        top = min(self.y, self.previous_y)
        return Box(self.x, top, BULLET_WIDTH, BULLET_HEIGHT + abs(self.previous_y - self.y))


class Enemy:
    def __init__(self, kind, x):
        spec = ENEMY_KINDS[kind]
        self.kind = kind
        self.width, self.height = spec["width"], spec["height"]
        self.max_hp = self.hp = spec["hp"]
        self.points = spec["points"]
        self.base_speed = spec["speed"]
        self.base_x = x                      # the middle of a zigzag swing
        self.x = x
        self.y = -self.height                # starts just above the screen
        self.age = 0.0

    def update(self, dt, speed_factor):
        self.age += dt
        self.y += self.base_speed * speed_factor * dt
        if self.kind == "zigzag":
            # sin() goes smoothly between -1 and +1: a perfect swing.
            self.x = clamp(self.base_x + SWAY * math.sin(self.age * SWAY_RATE), 0, WIDTH - self.width)

    @property
    def box(self):
        return Box(self.x, self.y, self.width, self.height)


class Explosion:
    """A short visual effect. It only exists to be drawn."""

    def __init__(self, x, y, size):
        self.x, self.y, self.size = x, y, size
        self.age = 0.0

    @property
    def progress(self):
        """0.0 at the start, 1.0 at the end."""
        return min(1.0, self.age / EXPLOSION_TIME)


# ---------------------------------------------------------------
# PART 3: The World - all the rules of the game
# ---------------------------------------------------------------

class World:
    """
    Everything that happens in a game, without any drawing.
    update() moves the world forward and returns a list of EVENTS (strings
    like "shoot" or "enemy_destroyed"). A game could play a sound for each
    event; our tests check them.
    """

    def __init__(self, seed=None):
        # A "seed" makes the random numbers repeatable: the same seed always
        # gives the same game. Great for testing and for practising.
        self.rng = random.Random(seed)
        self.star_rng = random.Random(None if seed is None else seed + 1)   # stars use their own stream
        self.player = Player()
        self.bullets = []
        self.enemies = []
        self.effects = []
        self.score = 0
        self.lives = START_LIVES
        self.kills = 0
        self.escaped = 0               # enemies that flew past you
        self.time = 0.0
        self.spawn_timer = 0.6         # the first enemy comes quickly
        self.game_over = False
        # Background stars: [x, y, speed, size]
        self.stars = [[self.star_rng.uniform(0, WIDTH), self.star_rng.uniform(0, HEIGHT),
                       self.star_rng.uniform(20, 90), self.star_rng.choice((1, 1, 2))]
                      for _ in range(70)]

    # ----- difficulty (calculated from the number of kills) -----

    @property
    def level(self):
        return 1 + self.kills // KILLS_PER_LEVEL

    @property
    def speed_factor(self):
        return min(MAX_SPEED_FACTOR, 1 + SPEED_PER_LEVEL * (self.level - 1))

    @property
    def spawn_interval(self):
        return max(MIN_SPAWN_INTERVAL, START_SPAWN_INTERVAL - SPAWN_DECREASE * (self.level - 1))

    def available_kinds(self):
        return [kind for kind, first in FIRST_LEVEL_OF.items() if self.level >= first]

    # ----- one step of the game -----

    def update(self, dt, left=False, right=False, fire=False):
        """Advance the game by dt seconds. Returns a list of event names."""
        # Defence: a pause or a window drag can produce a huge dt. Without a
        # limit, objects would jump through each other. max(0, ...) also turns
        # a negative or "nan" (not a number) dt into 0.
        dt = max(0.0, min(dt, MAX_DT))
        events = []
        self._update_effects_and_stars(dt)
        if self.game_over:
            return events

        self.time += dt
        self.player.invulnerable = max(0.0, self.player.invulnerable - dt)
        self._move_player(dt, left, right)
        self._fire(dt, fire, events)
        for bullet in self.bullets:
            bullet.update(dt)
        self.bullets = [b for b in self.bullets if b.y + BULLET_HEIGHT > 0]     # off the top: remove
        self._spawn_enemies(dt)
        for enemy in self.enemies:
            enemy.update(dt, self.speed_factor)
        self._bullets_hit_enemies(events)
        self._enemies_hit_player(events)
        # Enemies that left the bottom of the screen.
        remaining = [e for e in self.enemies if e.y < HEIGHT]
        self.escaped += len(self.enemies) - len(remaining)
        self.enemies = remaining

        if self.lives <= 0:
            self.game_over = True
            events.append("game_over")
        return events

    def _update_effects_and_stars(self, dt):
        for effect in self.effects:
            effect.age += dt
        self.effects = [e for e in self.effects if e.age < EXPLOSION_TIME]
        for star in self.stars:
            star[1] += star[2] * dt
            if star[1] > HEIGHT:                       # fell off the bottom: reappear at the top
                star[0] = self.star_rng.uniform(0, WIDTH)
                star[1] = -2

    def _move_player(self, dt, left, right):
        direction = (1 if right else 0) - (1 if left else 0)     # both keys cancel out
        self.player.x = clamp(self.player.x + direction * PLAYER_SPEED * dt,
                              0, WIDTH - PLAYER_WIDTH)

    def _fire(self, dt, fire, events):
        self.player.cooldown = max(0.0, self.player.cooldown - dt)
        if fire and self.player.cooldown <= 0:
            bullet_x = self.player.x + (PLAYER_WIDTH - BULLET_WIDTH) / 2    # from the nose
            self.bullets.append(Bullet(bullet_x, self.player.y - BULLET_HEIGHT))
            self.player.cooldown = FIRE_COOLDOWN
            events.append("shoot")

    def _spawn_enemies(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        self.spawn_timer += self.spawn_interval
        if len(self.enemies) >= MAX_ENEMIES:
            return
        kinds = self.available_kinds()
        kind = self.rng.choices(kinds, weights=[ENEMY_KINDS[k]["weight"] for k in kinds])[0]
        width = ENEMY_KINDS[kind]["width"]
        margin = SWAY if kind == "zigzag" else 0         # keep room for the swing
        x = self.rng.uniform(margin, WIDTH - width - margin)
        self.enemies.append(Enemy(kind, x))

    def _bullets_hit_enemies(self, events):
        # Check the lowest enemies first: a bullet hits the one it reaches first.
        for bullet in list(self.bullets):
            for enemy in sorted(self.enemies, key=lambda e: e.y, reverse=True):
                if bullet.path.overlaps(enemy.box):
                    self.bullets.remove(bullet)           # one bullet hits one enemy
                    enemy.hp -= 1
                    if enemy.hp > 0:
                        events.append("enemy_hit")
                    else:
                        self._destroy(enemy, events, points=True)
                    break

    def _destroy(self, enemy, events, points):
        self.enemies.remove(enemy)
        self.effects.append(Explosion(enemy.x + enemy.width / 2, enemy.y + enemy.height / 2,
                                      max(enemy.width, enemy.height)))
        if points:
            old_level = self.level
            self.score += enemy.points
            self.kills += 1
            events.append("enemy_destroyed")
            if self.level > old_level:
                events.append("level_up")

    def _enemies_hit_player(self, events):
        player_box = self.player.box
        for enemy in list(self.enemies):
            if enemy.box.overlaps(player_box):
                self._destroy(enemy, events, points=False)     # ramming gives no points
                if self.player.invulnerable <= 0:
                    self.lives -= 1
                    self.player.invulnerable = INVULNERABLE_TIME
                    self.effects.append(Explosion(self.player.x + PLAYER_WIDTH / 2,
                                                  self.player.y + PLAYER_HEIGHT / 2, 70))
                    events.append("player_hit")


# ---------------------------------------------------------------
# PART 4: The high score file
# ---------------------------------------------------------------

def load_high_score(path):
    """Read the best score from a text file. Any problem simply gives 0."""
    try:
        with open(path, "r", encoding="ascii") as file:
            value = int(file.read().strip())
    except (OSError, ValueError):          # missing file, no permission, or not a number
        return 0
    return clamp(value, 0, MAX_SCORE)


def save_high_score(path, score):
    """
    Save the best score. Returns True if it worked. We first write a temporary
    file and then rename it, so a crash in the middle can never leave a
    half-written score file.
    """
    temporary = path + ".tmp"
    try:
        with open(temporary, "w", encoding="ascii") as file:
            file.write(str(int(score)))
        os.replace(temporary, path)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------
# PART 5: The GameController - menu, playing, paused, game over
# ---------------------------------------------------------------

class GameController:
    """
    A "state machine": the game is always in exactly ONE state.

        menu --ENTER--> playing --P/ESC--> paused --P/ESC--> playing
                           |                  |
                      (no lives left)       ENTER
                           v                  v
                       game_over --ESC--> menu
                           |
                         ENTER --> playing (new game)
    """

    def __init__(self, high_score_path=HIGH_SCORE_FILE, seed=None):
        self.high_score_path = high_score_path
        self.seed = seed
        self.games_played = 0
        self.state = "menu"
        self.state_time = 0.0
        self.should_quit = False
        self.high_score = load_high_score(high_score_path)
        self.new_record = False
        self.save_failed = False
        self.world = World(seed)         # in the menu it only animates the stars

    def _set_state(self, state):
        self.state = state
        self.state_time = 0.0

    def handle_action(self, action):
        """action is "confirm" (ENTER), "pause" (P) or "escape" (ESC)."""
        if self.state == "menu":
            if action == "confirm":
                self._start_game()
            elif action == "escape":
                self.should_quit = True
        elif self.state == "playing":
            if action in ("pause", "escape"):
                self._set_state("paused")
        elif self.state == "paused":
            if action in ("pause", "escape"):
                self._set_state("playing")
            elif action == "confirm":
                self._go_to_menu()
        elif self.state == "game_over":
            if self.state_time < GAME_OVER_LOCK:
                return                                  # too early: probably an accident
            if action == "confirm":
                self._start_game()
            elif action == "escape":
                self._go_to_menu()

    def _start_game(self):
        self.games_played += 1
        seed = None if self.seed is None else self.seed + self.games_played
        self.world = World(seed)
        self.new_record = False
        self.save_failed = False
        self._set_state("playing")

    def _go_to_menu(self):
        self.world = World(self.seed)
        self._set_state("menu")

    def update(self, dt, left=False, right=False, fire=False):
        """Called once per frame. Returns the list of world events."""
        dt = max(0.0, min(dt, MAX_DT))
        self.state_time += dt
        events = []
        if self.state == "playing":
            events = self.world.update(dt, left, right, fire)
            if self.world.game_over:
                self._finish_game()
        elif self.state == "menu":
            self.world.update(dt)                       # only the stars move
        elif self.state == "game_over":
            self.world.update(dt)                       # let the explosions finish
        return events

    def _finish_game(self):
        self._set_state("game_over")
        if self.world.score > self.high_score:
            self.high_score = self.world.score
            self.new_record = True
            self.save_failed = not save_high_score(self.high_score_path, self.high_score)


# ---------------------------------------------------------------
# PART 6: Drawing (the only code that uses pygame to draw)
# ---------------------------------------------------------------
# "pg" is the pygame module. We pass it in as a parameter so that the tests
# can give these functions a stand-in.

def mix(color_a, color_b, amount):
    """Blend two colours. amount 0 = all A, 1 = all B."""
    return tuple(int(a + (b - a) * amount) for a, b in zip(color_a, color_b))


def make_fonts(pg):
    # Font(None, size) uses the font that comes with pygame: no font file needed.
    return {"big": pg.font.Font(None, 84), "medium": pg.font.Font(None, 40),
            "small": pg.font.Font(None, 28)}


def draw_text(pg, screen, font, text, color, center=None, topleft=None, topright=None):
    surface = font.render(text, True, color)
    width, height = surface.get_width(), surface.get_height()
    if center is not None:
        position = (int(center[0] - width / 2), int(center[1] - height / 2))
    elif topright is not None:
        position = (int(topright[0] - width), int(topright[1]))
    else:
        position = (int(topleft[0]), int(topleft[1]))
    screen.blit(surface, position)


def draw_ship(pg, screen, x, y, width, height, color):
    """The player's ship: a polygon (a shape with straight edges) and a window."""
    points = [(x + width / 2, y), (x + width, y + height), (x + width * 0.65, y + height * 0.78),
              (x + width * 0.35, y + height * 0.78), (x, y + height)]
    pg.draw.polygon(screen, color, [(int(px), int(py)) for px, py in points])
    pg.draw.circle(screen, BACKGROUND, (int(x + width / 2), int(y + height * 0.55)), 5)


def draw_enemy(pg, screen, enemy):
    x, y, w, h = int(enemy.x), int(enemy.y), enemy.width, enemy.height
    if enemy.kind == "drifter":
        pg.draw.polygon(screen, RED, [(x, y), (x + w, y), (x + w // 2, y + h)])
        pg.draw.circle(screen, WHITE, (x + w // 2, y + h // 3), 4)
    elif enemy.kind == "zigzag":
        pg.draw.polygon(screen, PURPLE, [(x + w // 2, y), (x + w, y + h // 2),
                                         (x + w // 2, y + h), (x, y + h // 2)])
        pg.draw.circle(screen, WHITE, (x + w // 2, y + h // 2), 4)
    else:                                              # tank: gets darker when damaged
        body = ORANGE if enemy.hp == enemy.max_hp else mix(ORANGE, BACKGROUND, 0.45)
        pg.draw.rect(screen, body, (x, y, w, h))
        pg.draw.rect(screen, mix(body, BACKGROUND, 0.5), (x + 8, y + 8, w - 16, h - 16))
        pg.draw.line(screen, WHITE, (x + 4, y + h - 4), (x + w - 4, y + h - 4), 2)


def draw_explosion(pg, screen, effect):
    progress = effect.progress
    radius = max(2, int(effect.size * (0.25 + 0.75 * progress)))
    color = mix(YELLOW, BACKGROUND, progress)         # fades into the background colour
    pg.draw.circle(screen, color, (int(effect.x), int(effect.y)), radius, max(1, int(radius * (1 - progress))))


def draw_world(pg, screen, fonts, controller):
    world = controller.world
    screen.fill(BACKGROUND)
    for x, y, speed, size in world.stars:
        shade = GREY if speed > 55 else mix(GREY, BACKGROUND, 0.5)
        pg.draw.rect(screen, shade, (int(x), int(y), size, size))
    if controller.state == "menu":
        return
    for bullet in world.bullets:
        pg.draw.rect(screen, YELLOW, (int(bullet.x), int(bullet.y), BULLET_WIDTH, BULLET_HEIGHT))
    for enemy in world.enemies:
        draw_enemy(pg, screen, enemy)
    player = world.player
    blink_hidden = player.invulnerable > 0 and int(world.time * 10) % 2 == 1
    if world.lives > 0 and not blink_hidden:
        draw_ship(pg, screen, player.x, player.y, PLAYER_WIDTH, PLAYER_HEIGHT, CYAN)
    for effect in world.effects:
        draw_explosion(pg, screen, effect)
    # --- HUD: the information bar at the top ---
    draw_text(pg, screen, fonts["medium"], f"Score {world.score}", WHITE, topleft=(14, 10))
    draw_text(pg, screen, fonts["small"], f"Best {max(controller.high_score, world.score)}", GREY, topleft=(14, 40))
    draw_text(pg, screen, fonts["medium"], f"Level {world.level}", YELLOW, center=(WIDTH // 2, 24))
    for number in range(world.lives):                  # one small ship per life
        draw_ship(pg, screen, WIDTH - 40 - number * 34, 12, 24, 20, GREEN)


def draw_panel(pg, screen):
    """A box in the middle of the screen for the menu and message screens."""
    pg.draw.rect(screen, (20, 24, 56), (150, 140, WIDTH - 300, 330))
    pg.draw.rect(screen, CYAN, (150, 140, WIDTH - 300, 330), 3)


def draw_frame(pg, screen, fonts, controller):
    """Draw one complete frame, whatever the state."""
    draw_world(pg, screen, fonts, controller)
    middle = WIDTH // 2
    if controller.state == "menu":
        draw_panel(pg, screen)
        draw_text(pg, screen, fonts["big"], "SPACE DEFENDER", CYAN, center=(middle, 205))
        draw_text(pg, screen, fonts["small"], "Arrows or A/D: move      SPACE: shoot      P: pause", GREY, center=(middle, 280))
        draw_text(pg, screen, fonts["small"], "Destroy the enemies. Do not crash into them!", GREY, center=(middle, 315))
        draw_text(pg, screen, fonts["medium"], "Press ENTER to start", YELLOW, center=(middle, 385))
        draw_text(pg, screen, fonts["small"], f"Best score: {controller.high_score}      ESC: quit", WHITE, center=(middle, 435))
    elif controller.state == "paused":
        draw_panel(pg, screen)
        draw_text(pg, screen, fonts["big"], "PAUSED", YELLOW, center=(middle, 230))
        draw_text(pg, screen, fonts["medium"], "P or ESC: resume", WHITE, center=(middle, 330))
        draw_text(pg, screen, fonts["medium"], "ENTER: back to menu", GREY, center=(middle, 385))
    elif controller.state == "game_over":
        draw_panel(pg, screen)
        draw_text(pg, screen, fonts["big"], "GAME OVER", RED, center=(middle, 205))
        draw_text(pg, screen, fonts["medium"], f"Score: {controller.world.score}   Level: {controller.world.level}", WHITE, center=(middle, 290))
        if controller.new_record:
            draw_text(pg, screen, fonts["medium"], "NEW RECORD!", YELLOW, center=(middle, 335))
        else:
            draw_text(pg, screen, fonts["medium"], f"Best: {controller.high_score}", GREY, center=(middle, 335))
        if controller.save_failed:
            draw_text(pg, screen, fonts["small"], "(the best score could not be saved)", RED, center=(middle, 370))
        draw_text(pg, screen, fonts["small"], "ENTER: play again      ESC: menu", WHITE, center=(middle, 430))


# ---------------------------------------------------------------
# PART 7: The game loop and main()
# ---------------------------------------------------------------

def key_actions(pg):
    """Which keys mean which action. (Built here because it needs pygame's key names.)"""
    return {pg.K_RETURN: "confirm", pg.K_KP_ENTER: "confirm",
            pg.K_p: "pause", pg.K_ESCAPE: "escape"}


def run(pg, controller, max_frames=None):
    """
    The game loop. Runs until the window is closed or the controller wants to quit.
    max_frames: stop after this many frames (used by the automatic tests).
    """
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    pg.display.set_caption(TITLE)
    clock = pg.time.Clock()
    fonts = make_fonts(pg)
    actions = key_actions(pg)
    frames = 0

    while not controller.should_quit:
        # clock.tick(FPS) waits so that we do not run faster than 60 frames
        # per second, and returns the milliseconds since the last frame.
        dt = clock.tick(FPS) / 1000.0

        # 1) INPUT. Events are single happenings: a key press, closing the window.
        for event in pg.event.get():
            if event.type == pg.QUIT:
                controller.should_quit = True
            elif event.type == pg.KEYDOWN and event.key in actions:
                controller.handle_action(actions[event.key])
        # Held-down keys are read separately, every frame.
        keys = pg.key.get_pressed()
        left = keys[pg.K_LEFT] or keys[pg.K_a]
        right = keys[pg.K_RIGHT] or keys[pg.K_d]
        fire = keys[pg.K_SPACE]

        # 2) UPDATE the world.
        controller.update(dt, left, right, fire)

        # 3) DRAW, then show the finished picture (flip).
        draw_frame(pg, screen, fonts, controller)
        pg.display.flip()

        frames += 1
        if max_frames is not None and frames >= max_frames:
            break


def main(argv=None):
    """Returns 0 normally, 1 if the game could not start."""
    args = sys.argv[1:] if argv is None else list(argv)
    seed, max_frames = None, None
    try:
        while args:
            option = args.pop(0)
            if option == "--seed":
                seed = int(args.pop(0))
            elif option == "--frames":                  # for the automatic tests
                max_frames = int(args.pop(0))
            else:
                raise ValueError(f"unknown option {option}")
    except (ValueError, IndexError):
        print("Usage: python space_defender.py [--seed NUMBER]")
        return 1

    try:
        import pygame                                   # imported here so we can explain a missing install
    except ImportError:
        print("The game needs the pygame-ce library.\n"
              "  Install it with:   pip install pygame-ce\n"
              "  (If you installed the old 'pygame' before, first run: pip uninstall pygame)")
        return 1

    pygame.init()
    try:
        controller = GameController(seed=seed)
        run(pygame, controller, max_frames)
    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()                                   # always close the window cleanly
    return 0


if __name__ == "__main__":
    sys.exit(main())
