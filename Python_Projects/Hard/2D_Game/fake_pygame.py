"""
fake_pygame.py - a STAND-IN for pygame, used ONLY by the automatic tests
=========================================================================

WHY DOES THIS FILE EXIST?
    The tests must run on computers without pygame-ce, and without a screen
    or keyboard. This file creates a fake "pygame" module that:
      - draws into a picture (using the Pillow library) instead of a window
      - gets its "keyboard" from a script that the test provides
      - never waits: a frame takes no real time
    The REAL game code (the game loop, the drawing functions, the key
    handling) runs on top of it, so the tests can check that the code works,
    and can even save pictures of the game.

IMPORTANT LIMIT
    This is a simplified imitation of the few pygame functions that this
    project uses. It does NOT prove that the real pygame-ce behaves exactly
    the same. It is for testing only: do not use it to play.

    Needs:  pip install pillow     (only for the tests, not for the game)
"""

import sys
import types

from PIL import Image, ImageDraw, ImageFont

# The same numbers as in the real pygame.
QUIT, KEYDOWN, KEYUP = 256, 768, 769
K_RETURN, K_KP_ENTER, K_ESCAPE, K_SPACE = 13, 1073741912, 27, 32
K_a, K_d, K_p = 97, 100, 112
K_LEFT, K_RIGHT, K_UP, K_DOWN = 1073741904, 1073741903, 1073741906, 1073741905


class Event:
    def __init__(self, type, key=None):
        self.type = type
        self.key = key


class Rect:
    """The small part of pygame.Rect that the step scripts use."""

    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    @property
    def centerx(self):
        return self.x + self.width // 2

    @property
    def centery(self):
        return self.y + self.height // 2

    def colliderect(self, other):
        return (self.x < other.right and other.x < self.right and
                self.y < other.bottom and other.y < self.bottom)


def _box(rect):
    if isinstance(rect, Rect):
        return rect.x, rect.y, rect.width, rect.height
    return tuple(rect)


class Surface:
    def __init__(self, size, rgba=False):
        self.image = Image.new("RGBA" if rgba else "RGB", (int(size[0]), int(size[1])),
                               (0, 0, 0, 0) if rgba else (0, 0, 0))
        self.pen = ImageDraw.Draw(self.image)

    def fill(self, color):
        self.pen.rectangle([0, 0, self.image.width, self.image.height], fill=tuple(color))

    def blit(self, source, position):
        if source.image.mode == "RGBA":
            self.image.paste(source.image, (int(position[0]), int(position[1])), source.image)
        else:
            self.image.paste(source.image, (int(position[0]), int(position[1])))

    def get_width(self):
        return self.image.width

    def get_height(self):
        return self.image.height

    def get_size(self):
        return self.image.size


class Font:
    def __init__(self, name, size):
        assert name is None, "this fake only supports Font(None, size)"
        # pygame's default font looks bigger than the same number in Pillow.
        self.font = ImageFont.load_default(size=max(8, int(size * 0.62)))

    def render(self, text, antialias, color):
        left, top, right, bottom = self.font.getbbox(text)
        surface = Surface((max(1, right), max(1, bottom)), rgba=True)
        surface.pen.text((0, 0), text, font=self.font, fill=tuple(color) + (255,))
        return surface


class Keys:
    """What key.get_pressed() returns: keys[K_LEFT] is True while the key is held."""

    def __init__(self, held):
        self.held = held

    def __getitem__(self, key):
        return key in self.held


class Script:
    """
    The pretend keyboard.
      events: {frame_number: [Event, ...]}      single happenings (key presses, quit)
      held:   a function frame_number -> set of held keys (or a dict {frame: set})
    """

    def __init__(self, events=None, held=None):
        self.events = events or {}
        self.held = held or (lambda frame: set())

    def keys_at(self, frame):
        if callable(self.held):
            return set(self.held(frame))
        return set(self.held.get(frame, set()))


def install(script=None, frame_ms=16, capture=()):
    """
    Create a fake pygame and put it in sys.modules, so that "import pygame"
    finds it. Returns the fake module. Useful attributes:
      pygame.frame      number of frames shown so far
      pygame.calls      list of important calls ("init", "quit", ...)
      pygame.captured   {frame: PIL image} for the frames listed in `capture`
      pygame.screen     the Surface of the "window"
      pygame.on_flip    optional function(frame, screen), called at every flip
    """
    script = script or Script()
    pg = types.ModuleType("pygame")
    pg.frame = 0
    pg.calls = []
    pg.captured = {}
    pg.screen = None
    pg.caption = None
    pg.fps_requested = []
    pg.on_flip = None
    pg.error = type("error", (Exception,), {})
    pg.Rect, pg.Surface = Rect, Surface
    for name, value in dict(QUIT=QUIT, KEYDOWN=KEYDOWN, KEYUP=KEYUP, K_RETURN=K_RETURN, K_KP_ENTER=K_KP_ENTER,
                            K_ESCAPE=K_ESCAPE, K_SPACE=K_SPACE, K_a=K_a, K_d=K_d, K_p=K_p, K_LEFT=K_LEFT,
                            K_RIGHT=K_RIGHT, K_UP=K_UP, K_DOWN=K_DOWN).items():
        setattr(pg, name, value)

    def init():
        pg.calls.append("init")
        return (6, 0)

    def quit_():
        pg.calls.append("quit")

    pg.init, pg.quit = init, quit_

    def set_mode(size, *args, **kwargs):
        pg.screen = Surface(size)
        pg.calls.append("set_mode")
        return pg.screen

    def set_caption(text):
        pg.caption = text

    def flip():
        if pg.frame in capture:
            pg.captured[pg.frame] = pg.screen.image.copy()
        if pg.on_flip:
            pg.on_flip(pg.frame, pg.screen)
        pg.frame += 1

    pg.display = types.SimpleNamespace(set_mode=set_mode, set_caption=set_caption, flip=flip)

    class Clock:
        def tick(self, fps=0):
            pg.fps_requested.append(fps)
            return frame_ms(pg.frame) if callable(frame_ms) else frame_ms

    pg.time = types.SimpleNamespace(Clock=Clock)
    pg.event = types.SimpleNamespace(get=lambda: list(script.events.get(pg.frame, [])))
    pg.key = types.SimpleNamespace(get_pressed=lambda: Keys(script.keys_at(pg.frame)))
    pg.font = types.SimpleNamespace(init=lambda: None, Font=Font)

    def color(surface, c, *shape_args, **kw):
        return tuple(c)

    def rect(surface, c, area, width=0):
        x, y, w, h = _box(area)
        box = [x, y, x + w - 1, y + h - 1]
        if width:
            surface.pen.rectangle(box, outline=tuple(c), width=width)
        else:
            surface.pen.rectangle(box, fill=tuple(c))

    def circle(surface, c, center, radius, width=0):
        cx, cy = center
        box = [cx - radius, cy - radius, cx + radius, cy + radius]
        if width:
            surface.pen.ellipse(box, outline=tuple(c), width=min(width, radius))
        else:
            surface.pen.ellipse(box, fill=tuple(c))

    def polygon(surface, c, points, width=0):
        if width:
            surface.pen.polygon([tuple(p) for p in points], outline=tuple(c), width=width)
        else:
            surface.pen.polygon([tuple(p) for p in points], fill=tuple(c))

    def line(surface, c, start, end, width=1):
        surface.pen.line([tuple(start), tuple(end)], fill=tuple(c), width=width)

    pg.draw = types.SimpleNamespace(rect=rect, circle=circle, polygon=polygon, line=line)
    sys.modules["pygame"] = pg
    return pg


def uninstall():
    sys.modules.pop("pygame", None)
