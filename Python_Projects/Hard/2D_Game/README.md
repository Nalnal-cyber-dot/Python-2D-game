# Space Defender - a 2D game (Hard Project 12)

Shoot the falling enemy ships and survive as long as you can. Built with pygame-ce.
Learn it in 4 small steps, then play and read the complete game.

## Install (pygame-ce, NOT the old pygame - install only one of them!)
    pip install pygame-ce
    (if you had the old one:  pip uninstall pygame   first)

## Learn step by step (read the comments!)
    python steps/step1_window.py
    python steps/step2_move_ship.py
    python steps/step3_shooting.py
    python steps/step4_enemies_and_score.py

## Play the complete game
    python space_defender.py            (macOS/Linux: python3)
    python space_defender.py --seed 7   (same enemies every time)
Controls: Left/Right or A/D move, SPACE shoot (hold), P or ESC pause, ENTER start/again.

## Test (about 30 seconds; needs no pygame, and Pillow for the drawing tests: pip install pillow)
    python test_game.py

No internet, no API key, no image or sound files. Best score: highscore.txt (delete it to reset).
NOTE: the author could not run real pygame-ce; see 2D_Game_Guide.docx ("What was and was not tested").
