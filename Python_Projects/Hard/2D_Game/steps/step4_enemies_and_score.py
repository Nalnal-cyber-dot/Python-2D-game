"""
STEP 4 of 4 - Enemies, collisions, score and lives
==================================================

New ideas:
    * ENEMIES appear at random places at the top and fall down.
    * COLLISIONS: two rectangles "collide" when they overlap.
      pygame.Rect has a method for that: rect_a.colliderect(rect_b).
      IMPORTANT: a pygame.Rect stores WHOLE numbers only. Adding 0.7 to a
      Rect's y does nothing! So we keep the exact (decimal) position in our
      own variables, and make a Rect only for the collision test.
    * SCORE and LIVES, a GAME OVER state, and restarting with ENTER.
    * Writing text with a font.

Controls: Left/Right (or A/D) move, SPACE shoots, ENTER restarts after game over.

Run:   python step4_enemies_and_score.py
The complete game, space_defender.py (one folder up), builds on all of this.
"""

import random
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
BULLET_SPEED = 620
FIRE_COOLDOWN = 0.22
ENEMY_SIZE = 36
ENEMY_SPEED = 120
SPAWN_INTERVAL = 0.9             # seconds between new enemies
START_LIVES = 3


def draw_ship(screen, x, y):
    points = [(x + SHIP_WIDTH / 2, y), (x + SHIP_WIDTH, y + SHIP_HEIGHT),
              (x + SHIP_WIDTH * 0.65, y + SHIP_HEIGHT * 0.78),
              (x + SHIP_WIDTH * 0.35, y + SHIP_HEIGHT * 0.78), (x, y + SHIP_HEIGHT)]
    pygame.draw.polygon(screen, (90, 210, 255), points)


def make_rect(x, y, width, height):
    """A Rect for collision tests. int() because Rects only store whole numbers."""
    return pygame.Rect(int(x), int(y), width, height)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Step 4 - enemies and score")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 36)
    big_font = pygame.font.Font(None, 80)

    def new_game():
        """All the game data in one place, so restarting is easy."""
        return {"ship_x": (WIDTH - SHIP_WIDTH) / 2, "ship_y": HEIGHT - 70, "bullets": [],
                "enemies": [], "cooldown": 0.0, "spawn_timer": 0.5,
                "score": 0, "lives": START_LIVES, "game_over": False}

    game = new_game()

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)       # never more than 0.05 s (see below)
        # Why limit dt? If the window freezes for a second (for example while
        # you drag it), dt would be 1.0 and everything would jump a long way
        # in one frame, even through enemies. A limit prevents that.

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN and game["game_over"]:
                game = new_game()                      # start again

        keys = pygame.key.get_pressed()

        if not game["game_over"]:
            # --- player ---
            direction = (1 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0) \
                      - (1 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else 0)
            game["ship_x"] = max(0, min(WIDTH - SHIP_WIDTH, game["ship_x"] + direction * SHIP_SPEED * dt))
            game["cooldown"] = max(0.0, game["cooldown"] - dt)
            if keys[pygame.K_SPACE] and game["cooldown"] == 0:
                game["bullets"].append({"x": game["ship_x"] + (SHIP_WIDTH - BULLET_WIDTH) / 2,
                                        "y": game["ship_y"] - BULLET_HEIGHT})
                game["cooldown"] = FIRE_COOLDOWN

            # --- bullets ---
            for bullet in game["bullets"]:
                bullet["y"] -= BULLET_SPEED * dt
            game["bullets"] = [b for b in game["bullets"] if b["y"] + BULLET_HEIGHT > 0]

            # --- enemies: a new one now and then, at a random x ---
            game["spawn_timer"] -= dt
            if game["spawn_timer"] <= 0:
                game["spawn_timer"] = SPAWN_INTERVAL
                game["enemies"].append({"x": random.uniform(0, WIDTH - ENEMY_SIZE), "y": -ENEMY_SIZE})
            for enemy in game["enemies"]:
                enemy["y"] += ENEMY_SPEED * dt

            # --- collisions: bullets against enemies ---
            for bullet in list(game["bullets"]):               # list(...) = a copy, so we may remove while looping
                bullet_rect = make_rect(bullet["x"], bullet["y"], BULLET_WIDTH, BULLET_HEIGHT)
                for enemy in game["enemies"]:
                    if bullet_rect.colliderect(make_rect(enemy["x"], enemy["y"], ENEMY_SIZE, ENEMY_SIZE)):
                        game["bullets"].remove(bullet)
                        game["enemies"].remove(enemy)
                        game["score"] += 10
                        break                                  # this bullet is used up

            # --- collisions: enemies against the ship ---
            ship_rect = make_rect(game["ship_x"], game["ship_y"], SHIP_WIDTH, SHIP_HEIGHT)
            for enemy in list(game["enemies"]):
                if ship_rect.colliderect(make_rect(enemy["x"], enemy["y"], ENEMY_SIZE, ENEMY_SIZE)):
                    game["enemies"].remove(enemy)
                    game["lives"] -= 1

            # Enemies that fell below the screen are removed.
            game["enemies"] = [e for e in game["enemies"] if e["y"] < HEIGHT]

            if game["lives"] <= 0:
                game["game_over"] = True

        # --- DRAW ---
        screen.fill((10, 10, 40))
        for bullet in game["bullets"]:
            pygame.draw.rect(screen, (255, 225, 80), (int(bullet["x"]), int(bullet["y"]), BULLET_WIDTH, BULLET_HEIGHT))
        for enemy in game["enemies"]:
            x, y = int(enemy["x"]), int(enemy["y"])
            pygame.draw.polygon(screen, (235, 70, 70),
                                [(x, y), (x + ENEMY_SIZE, y), (x + ENEMY_SIZE // 2, y + ENEMY_SIZE)])
        if not game["game_over"]:
            draw_ship(screen, game["ship_x"], game["ship_y"])
        screen.blit(font.render(f"Score {game['score']}   Lives {game['lives']}", True, (240, 240, 245)), (14, 10))
        if game["game_over"]:
            over = big_font.render("GAME OVER", True, (235, 70, 70))
            screen.blit(over, ((WIDTH - over.get_width()) // 2, 230))
            hint = font.render("Press ENTER to play again", True, (240, 240, 245))
            screen.blit(hint, ((WIDTH - hint.get_width()) // 2, 310))
        pygame.display.flip()

    pygame.quit()
    return game["score"]                                # the score when you closed the window (also used by the automatic tests)


if __name__ == "__main__":
    main()
    print("CONGRATULATIONS! You know the building blocks of a 2D game.")
    print("Now open space_defender.py (one folder up): the complete game.")
