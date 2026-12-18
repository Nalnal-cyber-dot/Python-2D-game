"""
STEP 3 of 4 - Shooting
======================

New ideas:
    * A LIST holds all the bullets. Each bullet is a small dictionary with its
      position. Every frame we move every bullet and draw every bullet.
    * A COOLDOWN timer: without it, holding SPACE would create a bullet in
      every frame (60 per second!). The timer counts down, and we may only
      shoot when it reaches zero.
    * REMOVING bullets that left the screen. If we never removed them, the
      list would grow forever and the game would slow down.

Controls: Left/Right (or A/D) to move, SPACE (hold) to shoot.

Run:   python step3_shooting.py
"""

import sys

try:
    import pygame
except ImportError:
    sys.exit("This needs the pygame-ce library.  Install it with:  pip install pygame-ce")

WIDTH, HEIGHT = 800, 600
FPS = 60
SHIP_WIDTH, SHIP_HEIGHT = 44, 36
SHIP_SPEED = 380
BULLET_WIDTH, BULLET_HEIGHT = 6, 16
BULLET_SPEED = 620               # pixels per second, upwards
FIRE_COOLDOWN = 0.22             # seconds between two shots


def draw_ship(screen, x, y):
    points = [(x + SHIP_WIDTH / 2, y), (x + SHIP_WIDTH, y + SHIP_HEIGHT),
              (x + SHIP_WIDTH * 0.65, y + SHIP_HEIGHT * 0.78),
              (x + SHIP_WIDTH * 0.35, y + SHIP_HEIGHT * 0.78), (x, y + SHIP_HEIGHT)]
    pygame.draw.polygon(screen, (90, 210, 255), points)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Step 3 - shooting")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 30)          # pygame's built-in font, size 30

    ship_x, ship_y = (WIDTH - SHIP_WIDTH) / 2, HEIGHT - 70
    bullets = []                               # the list of bullets in flight
    cooldown = 0.0                             # seconds until we may shoot again
    shots_fired = 0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # --- UPDATE ---
        keys = pygame.key.get_pressed()
        direction = (1 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0) \
                  - (1 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else 0)
        ship_x = max(0, min(WIDTH - SHIP_WIDTH, ship_x + direction * SHIP_SPEED * dt))

        cooldown = max(0.0, cooldown - dt)     # the timer counts down to zero
        if keys[pygame.K_SPACE] and cooldown == 0:
            # A new bullet starts at the nose of the ship.
            bullets.append({"x": ship_x + (SHIP_WIDTH - BULLET_WIDTH) / 2,
                            "y": ship_y - BULLET_HEIGHT})
            cooldown = FIRE_COOLDOWN
            shots_fired += 1

        for bullet in bullets:
            bullet["y"] -= BULLET_SPEED * dt   # up the screen = smaller y

        # Keep only the bullets that are still (partly) on the screen.
        # This is a "list comprehension": a short way to filter a list.
        bullets = [b for b in bullets if b["y"] + BULLET_HEIGHT > 0]

        # --- DRAW ---
        screen.fill((10, 10, 40))
        for bullet in bullets:
            pygame.draw.rect(screen, (255, 225, 80), (int(bullet["x"]), int(bullet["y"]),
                                                      BULLET_WIDTH, BULLET_HEIGHT))
        draw_ship(screen, ship_x, ship_y)
        text = font.render(f"Bullets on screen: {len(bullets)}   Shots fired: {shots_fired}",
                           True, (240, 240, 245))
        screen.blit(text, (14, 10))
        pygame.display.flip()

    pygame.quit()
    return shots_fired                         # (only so the automatic tests can check it)


if __name__ == "__main__":
    main()
    print("NEXT STEP: step4_enemies_and_score.py - enemies, collisions and score.")
