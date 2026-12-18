"""
STEP 1 of 4 - Open a window and run the game loop
=================================================

Every game, from a tiny one to the biggest, has the same heart: the GAME LOOP.
A loop that repeats about 60 times per second. In each round it:
    1) reads the input (keyboard, mouse, the close button)
    2) updates the game
    3) draws a new picture on the screen

You need the pygame-ce library:   pip install pygame-ce
(You still write "import pygame". Install only ONE of pygame / pygame-ce.)

Run:   python step1_window.py
Close the window to stop.
"""

import sys

try:
    import pygame
except ImportError:
    sys.exit("This needs the pygame-ce library.  Install it with:  pip install pygame-ce")

WIDTH, HEIGHT = 800, 600
FPS = 60


def main():
    pygame.init()                                    # start pygame
    screen = pygame.display.set_mode((WIDTH, HEIGHT))   # open the window
    pygame.display.set_caption("Step 1 - my first game window")
    clock = pygame.time.Clock()                      # used to keep 60 frames per second

    frames = 0
    running = True
    while running:                                   # <-- THE GAME LOOP
        # 1) INPUT: pygame.event.get() gives all events since the last frame.
        for event in pygame.event.get():
            if event.type == pygame.QUIT:            # the close button of the window
                running = False

        # 2) UPDATE: nothing moves yet in this step.

        # 3) DRAW. Colours are (red, green, blue), each from 0 to 255.
        #    The screen starts at the top-left corner: x grows to the RIGHT,
        #    y grows DOWNWARDS. (0, 0) is the top-left corner!
        screen.fill((10, 10, 40))                    # paint everything dark blue
        pygame.draw.circle(screen, (255, 220, 0), (WIDTH // 2, HEIGHT // 2), 60)   # a yellow "sun"
        pygame.draw.rect(screen, (90, 210, 255), (50, 50, 120, 30))                # x, y, width, height
        pygame.display.flip()                        # show the finished picture

        clock.tick(FPS)                              # wait, so we run at most 60 times per second
        frames += 1

    pygame.quit()                                    # close pygame cleanly
    return frames                                    # (only so the automatic tests can check it)


if __name__ == "__main__":
    main()
    print("NEXT STEP: step2_move_ship.py - make something move.")
