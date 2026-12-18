"""
STEP 2 of 4 - Move a ship with the keyboard
===========================================

New ideas:
    * Held keys: pygame.key.get_pressed() tells which keys are down RIGHT NOW.
    * Delta time (dt): the seconds since the last frame. We move by
          speed * dt
      so the ship moves at the same speed on a slow and on a fast computer.
      (Without dt, a computer running 120 frames per second would be twice
      as fast as one running 60.)
    * Keeping the ship inside the window.
    * Drawing a shape with pygame.draw.polygon (straight lines between points).

Controls: Left/Right arrows (or A / D).

Run:   python step2_move_ship.py
"""

import sys

try:
    import pygame
except ImportError:
    sys.exit("This needs the pygame-ce library.  Install it with:  pip install pygame-ce")

WIDTH, HEIGHT = 800, 600
FPS = 60
SHIP_WIDTH, SHIP_HEIGHT = 44, 36
SHIP_SPEED = 380                 # pixels per SECOND


def draw_ship(screen, x, y):
    """A ship is a polygon: a list of corner points joined by lines."""
    points = [(x + SHIP_WIDTH / 2, y),                                 # the nose
              (x + SHIP_WIDTH, y + SHIP_HEIGHT),                       # right wing
              (x + SHIP_WIDTH * 0.65, y + SHIP_HEIGHT * 0.78),
              (x + SHIP_WIDTH * 0.35, y + SHIP_HEIGHT * 0.78),
              (x, y + SHIP_HEIGHT)]                                    # left wing
    pygame.draw.polygon(screen, (90, 210, 255), points)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Step 2 - move the ship")
    clock = pygame.time.Clock()

    ship_x = (WIDTH - SHIP_WIDTH) / 2          # start in the middle ...
    ship_y = HEIGHT - 70                       # ... near the bottom

    running = True
    while running:
        # clock.tick() returns the milliseconds since the last frame.
        # Dividing by 1000 gives seconds.
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # --- UPDATE ---
        keys = pygame.key.get_pressed()
        direction = 0                          # -1 = left, 0 = stay, +1 = right
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction += 1                     # both keys together cancel each other out
        ship_x += direction * SHIP_SPEED * dt

        # Keep the ship inside the window: never less than 0, never more than
        # WIDTH - SHIP_WIDTH. min() and max() do the "clamping".
        ship_x = max(0, min(WIDTH - SHIP_WIDTH, ship_x))

        # --- DRAW ---
        screen.fill((10, 10, 40))
        draw_ship(screen, ship_x, ship_y)
        pygame.display.flip()

    pygame.quit()
    return ship_x                              # (only so the automatic tests can check it)


if __name__ == "__main__":
    main()
    print("NEXT STEP: step3_shooting.py - fire bullets.")
