"""
Automatic tests for Space Defender and the four step scripts.
Run with:  python test_game.py        (takes about 20-40 seconds)

These tests need NO pygame, NO window and NO keyboard:
  * Parts A-F test the game RULES (plain Python).
  * Parts G-I run the REAL game loop and the REAL drawing code on a stand-in
    for pygame (fake_pygame.py) that draws into pictures.
Only the Pillow library is needed for G-I:   pip install pillow
If Pillow is missing, those parts are skipped and the tests say so.

What these tests CANNOT prove: that the real pygame-ce behaves exactly like
the stand-in, that the game FEELS good, or what it looks like on your screen.
"""
import importlib.util
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

import space_defender as sd

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
DT = 1 / 60


def put_enemy(world, kind, x, y):
    enemy = sd.Enemy(kind, x)
    enemy.y = y
    world.enemies.append(enemy)
    return enemy


def quiet_world(seed=1):
    """A world where no enemy spawns by itself, so we can set up exact situations."""
    world = sd.World(seed)
    world.spawn_timer = 1e9
    return world


# =========================================================
# A. Boxes and small helpers
# =========================================================
assert sd.clamp(5, 0, 10) == 5 and sd.clamp(-3, 0, 10) == 0 and sd.clamp(99, 0, 10) == 10
a = sd.Box(0, 0, 10, 10)
assert a.overlaps(sd.Box(5, 5, 10, 10)) and sd.Box(5, 5, 10, 10).overlaps(a)
assert a.overlaps(sd.Box(2, 2, 3, 3))                          # one inside the other
assert not a.overlaps(sd.Box(10, 0, 5, 5))                     # touching edges do NOT overlap
assert not a.overlaps(sd.Box(0, 10, 5, 5)) and not a.overlaps(sd.Box(20, 20, 5, 5))
assert a.overlaps(sd.Box(9.999, 9.999, 5, 5))
assert (a.right, a.bottom) == (10, 10)
assert sd.mix((0, 0, 0), (100, 200, 50), 0.5) == (50, 100, 25)
assert sd.mix((10, 20, 30), (90, 90, 90), 0) == (10, 20, 30) and sd.mix((10, 20, 30), (90, 90, 90), 1) == (90, 90, 90)

# =========================================================
# B. The rules of the world
# =========================================================
w = sd.World(1)
assert (w.score, w.lives, w.kills, w.level, w.game_over) == (0, sd.START_LIVES, 0, 1, False)
assert w.player.x == (sd.WIDTH - sd.PLAYER_WIDTH) / 2 and w.enemies == [] and w.bullets == []

# --- player movement ---
w = quiet_world(); x0 = w.player.x
w.update(DT, right=True); assert abs(w.player.x - (x0 + sd.PLAYER_SPEED * DT)) < 1e-9
w = quiet_world(); w.update(DT, left=True); assert abs(w.player.x - (x0 - sd.PLAYER_SPEED * DT)) < 1e-9
w = quiet_world(); w.update(DT, left=True, right=True); assert w.player.x == x0       # both keys cancel
w = quiet_world()
for _ in range(600): w.update(DT, left=True)
assert w.player.x == 0                                                               # stops at the wall
for _ in range(600): w.update(DT, right=True)
assert w.player.x == sd.WIDTH - sd.PLAYER_WIDTH
# the speed does not depend on the frame rate (this is the point of dt)
slow, fast = quiet_world(), quiet_world()
for _ in range(30): slow.update(1 / 30, right=True)
for _ in range(120): fast.update(1 / 120, right=True)
assert abs(slow.player.x - fast.player.x) < 1e-6

# --- shooting ---
w = quiet_world()
events = w.update(DT, fire=True)
assert events == ["shoot"] and len(w.bullets) == 1
bullet = w.bullets[0]
assert abs((bullet.x + sd.BULLET_WIDTH / 2) - (w.player.x + sd.PLAYER_WIDTH / 2)) < 1e-9   # from the nose
assert w.update(DT, fire=True) == [] and len(w.bullets) == 1                               # cooldown
shots = 0
w = quiet_world()
for _ in range(600): shots += w.update(DT, fire=True).count("shoot")                      # hold fire for 10 s
assert 40 <= shots <= 48, shots                                                           # about 1 per 0.22 s
w = quiet_world()
for _ in range(600): w.update(DT, fire=False)
assert w.bullets == []                                                                    # no fire, no bullets
w = quiet_world(); w.update(DT, fire=True)
y_start = w.bullets[0].y
for _ in range(10): w.update(DT)
assert w.bullets[0].y < y_start - 90                                                      # bullets fly up
for _ in range(120): w.update(DT)
assert w.bullets == []                                                                    # and are removed at the top
w = quiet_world()
peak = 0
for _ in range(1800): w.update(DT, fire=True); peak = max(peak, len(w.bullets))
assert peak <= 6, peak                                                                    # no pile-up

# --- bullets destroy enemies ---
w = quiet_world()
enemy = put_enemy(w, "drifter", 100, 200)
w.bullets.append(sd.Bullet(110, 230))
events = w.update(DT)
assert events == ["enemy_destroyed"] and w.score == 10 and w.kills == 1
assert w.enemies == [] and w.bullets == [] and len(w.effects) == 1                         # one bullet, one enemy
# a bullet that misses
w = quiet_world(); put_enemy(w, "drifter", 100, 200); w.bullets.append(sd.Bullet(400, 230))
assert w.update(DT) == [] and len(w.enemies) == 1 and len(w.bullets) == 1 and w.score == 0
# a bullet only damages ONE enemy even if two overlap it; it picks the lower one
w = quiet_world()
upper = put_enemy(w, "drifter", 100, 180); lower = put_enemy(w, "drifter", 100, 200)
w.bullets.append(sd.Bullet(110, 225)); w.update(DT)
assert upper in w.enemies and lower not in w.enemies and w.score == 10
# a tank needs two hits
w = quiet_world(); tank = put_enemy(w, "tank", 100, 200)
w.bullets.append(sd.Bullet(110, 235))
assert w.update(DT) == ["enemy_hit"] and tank.hp == 1 and w.score == 0 and len(w.bullets) == 0
w.bullets.append(sd.Bullet(110, 235))
assert w.update(DT) == ["enemy_destroyed"] and w.score == 40 and w.kills == 1
# a fast bullet cannot jump over a thin enemy (tunnelling)
w = quiet_world(); w.bullets.append(sd.Bullet(100, 300))
thin = put_enemy(w, "drifter", 95, 282); thin.height = 8
assert w.update(10.0) == ["enemy_destroyed"]                                              # a huge dt is limited to MAX_DT
w = quiet_world(); bullet = sd.Bullet(100, 300); bullet.update(sd.MAX_DT)
gap_enemy = sd.Enemy("drifter", 95); gap_enemy.y, gap_enemy.height = 289, 8
assert not bullet.box.overlaps(gap_enemy.box) and bullet.path.overlaps(gap_enemy.box)     # only the path sees it

# --- levels and difficulty ---
w = quiet_world()
assert w.level == 1 and w.speed_factor == 1 and abs(w.spawn_interval - sd.START_SPAWN_INTERVAL) < 1e-9
assert w.available_kinds() == ["drifter"]
w.kills = sd.KILLS_PER_LEVEL - 1; assert w.level == 1
w.kills += 1; assert w.level == 2 and w.available_kinds() == ["drifter", "zigzag"]
w.kills = 2 * sd.KILLS_PER_LEVEL; assert w.level == 3 and w.available_kinds() == ["drifter", "zigzag", "tank"]
assert w.speed_factor > 1 and w.spawn_interval < sd.START_SPAWN_INTERVAL
w.kills = 10_000; assert w.speed_factor == sd.MAX_SPEED_FACTOR and w.spawn_interval == sd.MIN_SPAWN_INTERVAL
speeds = []
for kills in range(0, 600, sd.KILLS_PER_LEVEL):
    w.kills = kills; speeds.append((w.speed_factor, w.spawn_interval))
assert all(b[0] >= a_[0] and b[1] <= a_[1] for a_, b in zip(speeds, speeds[1:]))            # always harder, never easier
w = quiet_world(); w.kills = sd.KILLS_PER_LEVEL - 1
put_enemy(w, "drifter", 100, 200); w.bullets.append(sd.Bullet(110, 230))
assert w.update(DT) == ["enemy_destroyed", "level_up"] and w.level == 2

# --- spawning ---
w = sd.World(1)
for _ in range(33): w.update(DT)                              # 0.55 s: nothing yet
assert w.enemies == [] and w.escaped == 0
for _ in range(6): w.update(DT)                               # 0.65 s: the first enemy
assert len(w.enemies) == 1 and w.enemies[0].kind == "drifter" and w.enemies[0].y < 0 + 20
w = sd.World(2); w.player.x = 0
for _ in range(600): w.update(DT)
spawned = len(w.enemies) + w.escaped + (sd.START_LIVES - w.lives)
assert 8 <= spawned <= 10, spawned                            # about one per 1.1 s in 10 s
for seed in range(1, 6):                                      # new enemies are always inside the screen
    w = sd.World(seed); w.kills = 3 * sd.KILLS_PER_LEVEL
    for _ in range(1200):
        w.update(DT, right=(seed % 2 == 0))
        for e in w.enemies:
            assert -e.width <= e.x <= sd.WIDTH and e.x + e.width <= sd.WIDTH + 1e-9 and e.x >= -1e-9, (e.kind, e.x)
w = quiet_world(); w.kills = 3 * sd.KILLS_PER_LEVEL; w.spawn_timer = 0
seen = set()
for _ in range(3000):
    w.spawn_timer = 0; w.enemies.clear(); w._spawn_enemies(0)
    seen.add(w.enemies[0].kind)
assert seen == {"drifter", "zigzag", "tank"}
w = quiet_world(); w.kills = 0; w.spawn_timer = 0
kinds = set()
for _ in range(300):
    w.spawn_timer = 0; w.enemies.clear(); w._spawn_enemies(0); kinds.add(w.enemies[0].kind)
assert kinds == {"drifter"}                                   # no zigzag or tank at level 1
w = quiet_world()
for _ in range(100):
    w.spawn_timer = 0; w._spawn_enemies(0)
assert len(w.enemies) == sd.MAX_ENEMIES                       # a safety limit

# --- enemy movement ---
d = sd.Enemy("drifter", 50); d.update(1.0, 1.0)
assert abs(d.y - (-d.height + sd.ENEMY_KINDS["drifter"]["speed"])) < 1e-9 and d.x == 50
z = sd.Enemy("zigzag", 300); xs = []
for _ in range(240): z.update(DT, 1.0); xs.append(z.x)
assert min(xs) < 300 - 40 and max(xs) > 300 + 40 and max(xs) <= 300 + sd.SWAY + 1e-9
edge = sd.Enemy("zigzag", 0)
for _ in range(240): edge.update(DT, 1.0); assert 0 <= edge.x <= sd.WIDTH - edge.width    # clamped at the walls
fast = sd.Enemy("drifter", 0); fast.update(1.0, 2.0)
assert abs(fast.y - (-fast.height + 2 * sd.ENEMY_KINDS["drifter"]["speed"])) < 1e-9
w = quiet_world(); w.player.x = 0; put_enemy(w, "drifter", 700, sd.HEIGHT - 1)
w.update(DT)
assert w.enemies == [] and w.escaped == 1 and w.lives == sd.START_LIVES and w.score == 0   # escaping costs nothing

# --- the player gets hit ---
w = quiet_world(); put_enemy(w, "drifter", w.player.x, w.player.y)
assert w.update(DT) == ["player_hit"] and w.lives == sd.START_LIVES - 1
assert w.enemies == [] and w.score == 0 and w.kills == 0 and len(w.effects) == 2
assert w.player.invulnerable > sd.INVULNERABLE_TIME - 0.1
put_enemy(w, "drifter", w.player.x, w.player.y)               # during the safety time: the enemy is destroyed, no damage
assert w.update(DT) == [] and w.lives == sd.START_LIVES - 1 and w.enemies == []
for _ in range(int(sd.INVULNERABLE_TIME * 60) + 2): w.update(DT)
assert w.player.invulnerable == 0
put_enemy(w, "drifter", w.player.x, w.player.y)
assert w.update(DT) == ["player_hit"] and w.lives == sd.START_LIVES - 2
# a side-by-side near miss does not hurt
w = quiet_world(); put_enemy(w, "drifter", w.player.x + sd.PLAYER_WIDTH + 2, w.player.y); w.update(DT)
assert w.lives == sd.START_LIVES
# game over
w = quiet_world(); w.lives = 1
put_enemy(w, "tank", w.player.x, w.player.y)
events = w.update(DT)
assert events == ["player_hit", "game_over"] and w.lives == 0 and w.game_over
score, x_before, t_before = w.score, w.player.x, w.time
put_enemy(w, "drifter", 100, 100)
assert w.update(DT, right=True, fire=True) == []                                       # nothing more happens
assert (w.score, w.player.x, w.time) == (score, x_before, t_before) and w.bullets == []
for _ in range(60): w.update(DT)
assert w.effects == []                                                                   # but explosions still finish

# --- robust against odd dt values ---
w = quiet_world(); x0 = w.player.x
w.update(-1.0, right=True); assert w.player.x == x0 and w.time == 0
w.update(float("nan"), right=True); assert w.player.x == x0 and w.time == 0
w.update(0, right=True); assert w.player.x == x0
w.update(1e9, right=True); assert abs(w.player.x - (x0 + sd.PLAYER_SPEED * sd.MAX_DT)) < 1e-9
assert math.isfinite(w.player.x) and math.isfinite(w.time)

# --- explosions and stars ---
w = quiet_world(); w.effects.append(sd.Explosion(5, 5, 30))
assert w.effects[0].progress == 0
for _ in range(100): w.update(DT)
assert w.effects == []
assert 0 <= sd.Explosion(0, 0, 1).progress <= 1
w = quiet_world(); before = [s[1] for s in w.stars]
for _ in range(60): w.update(DT)
assert all(s[1] != b for s, b in zip(w.stars, before)) and len(w.stars) == 70
for _ in range(2000): w.update(DT)
assert all(-3 <= s[1] <= sd.HEIGHT + 1 and 0 <= s[0] <= sd.WIDTH for s in w.stars)

# --- the same seed gives the same game ---
def replay(seed):
    w = sd.World(seed); r = random.Random(99); log = []
    for i in range(2400):
        events = w.update(DT, left=(i // 40) % 3 == 0, right=(i // 40) % 3 == 1, fire=True)
        log.append((round(w.player.x, 6), w.score, w.lives, len(w.enemies), tuple(events)))
    return log
assert replay(5) == replay(5) and replay(5) != replay(6)
a_, b_ = sd.World(5), sd.World(6)
assert a_.stars != b_.stars

# =========================================================
# C. Is the game fair? (balance checks with simple robot players)
# =========================================================
# NOTE: if you change the difficulty constants, these numbers may need adjusting.
def play(seed, policy, limit=400.0):
    w = sd.World(seed); t = 0.0
    while not w.game_over and t < limit:
        w.update(DT, *policy(w)); t += DT
    return t, w

def idle(w):
    return (False, False, False)

def robot(w):
    p = w.player; cx = p.x + sd.PLAYER_WIDTH / 2
    above = [e for e in w.enemies if e.y + e.height < p.y + 10]
    threats = [e for e in above if p.y - (e.y + e.height) < 140 and abs(e.x + e.width / 2 - cx) < 55]
    if threats:                                              # dodge away from a close enemy, shooting all the time
        ex = max(threats, key=lambda e: e.y).x + max(threats, key=lambda e: e.y).width / 2
        return (ex >= cx, ex < cx, True)
    if above:                                                # otherwise line up under the nearest enemy
        e = max(above, key=lambda e: e.y); ex = e.x + e.width / 2
        return (ex < cx - 6, ex > cx + 6, True)
    return (False, False, True)

for seed in range(1, 9):
    t, w = play(seed, idle)
    assert w.game_over and t < 150 and w.score == 0, (seed, t)               # standing still always loses
    t, w = play(seed, robot)
    assert t >= 40 and w.level >= 3 and w.score >= 300, (seed, t, w.level, w.score)   # but good play is rewarded
    assert w.escaped >= 0 and w.kills >= w.level - 1

# =========================================================
# D. Stress test: a random player for ten simulated minutes
# =========================================================
rng = random.Random(2026)
w = sd.World(3); left = right = fire = False; last_score = 0; peak_bullets = peak_enemies = peak_effects = 0
games = 1
for i in range(60 * 600):
    if i % 18 == 0:
        left, right, fire = rng.random() < 0.4, rng.random() < 0.4, rng.random() < 0.7
    events = w.update(rng.choice([DT, DT, DT, 0.0, 0.03, 0.05, 0.2]), left, right, fire)
    assert all(isinstance(e, str) for e in events)
    assert 0 <= w.player.x <= sd.WIDTH - sd.PLAYER_WIDTH and 0 <= w.lives <= sd.START_LIVES
    assert w.score >= last_score and w.kills >= 0
    assert all(math.isfinite(v) for v in (w.player.x, w.time, w.score))
    last_score = w.score
    peak_bullets = max(peak_bullets, len(w.bullets)); peak_enemies = max(peak_enemies, len(w.enemies))
    peak_effects = max(peak_effects, len(w.effects))
    if w.game_over:                                           # like the controller: a new game
        w = sd.World(3 + games); games += 1; last_score = 0
assert peak_bullets <= 8 and peak_enemies <= sd.MAX_ENEMIES and peak_effects <= 80, (peak_bullets, peak_enemies, peak_effects)
assert games >= 3                                             # the random player lost several games

# =========================================================
# E. The high score file
# =========================================================
hs = os.path.join(TMP, "hs.txt")
assert sd.load_high_score(hs) == 0                                              # missing file
assert sd.save_high_score(hs, 1234) and sd.load_high_score(hs) == 1234
assert open(hs).read() == "1234" and not os.path.exists(hs + ".tmp")           # no leftover temporary file
for text, expected in [("  77\n", 77), ("abc", 0), ("", 0), ("-5", 0), ("12.5", 0), ("1e3", 0),
                       ("99999999999999999999", sd.MAX_SCORE), ("\x00\x01", 0), ("٣", 0)]:                    # non-ASCII text is ignored
    with open(hs, "w", encoding="utf-8") as f: f.write(text)
    got = sd.load_high_score(hs)
    assert got == expected, (text, got)
with open(hs, "wb") as f: f.write(b"\xff\xfe\xfd")                              # not even text
assert sd.load_high_score(hs) == 0
assert sd.load_high_score(TMP) == 0                                             # a folder, not a file
assert sd.save_high_score(os.path.join(TMP, "no_such_folder", "hs.txt"), 5) is False
assert sd.save_high_score(TMP, 5) is False

# =========================================================
# F. The state machine (menu / playing / paused / game over)
# =========================================================
def controller(**kw):
    return sd.GameController(high_score_path=os.path.join(TMP, f"c{random.random()}.txt"), seed=7, **kw)

c = controller()
assert c.state == "menu" and not c.should_quit and c.high_score == 0
c.handle_action("pause"); assert c.state == "menu"                              # P does nothing in the menu
c.update(1.0, right=True, fire=True); assert c.world.bullets == [] and c.world.score == 0    # the menu ignores the keys
before = [s[1] for s in c.world.stars]; c.update(DT); assert [s[1] for s in c.world.stars] != before   # but the stars move
c.handle_action("confirm"); assert c.state == "playing" and c.games_played == 1
c.handle_action("confirm"); assert c.state == "playing"                         # ENTER does nothing while playing
x0 = c.world.player.x; c.update(DT, right=True); assert c.world.player.x > x0
c.handle_action("pause"); assert c.state == "paused"
t0, x1 = c.world.time, c.world.player.x
for _ in range(60): c.update(DT, right=True, fire=True)
assert c.world.time == t0 and c.world.player.x == x1 and c.world.bullets == []   # the game is frozen
c.handle_action("escape"); assert c.state == "playing"                          # ESC also resumes
c.handle_action("escape"); assert c.state == "paused"
c.handle_action("pause"); assert c.state == "playing"
c.handle_action("pause"); c.handle_action("confirm"); assert c.state == "menu"  # ENTER in the pause screen = menu
assert c.world.score == 0 and not c.should_quit
c.handle_action("escape"); assert c.should_quit                                 # ESC in the menu quits

c = controller(); c.handle_action("confirm")
c.world.lives = 1; put_enemy(c.world, "drifter", c.world.player.x, c.world.player.y)
c.world.spawn_timer = 1e9
c.update(DT)
assert c.state == "game_over" and c.world.game_over
c.handle_action("confirm"); assert c.state == "game_over"                       # ENTER right away is ignored ...
c.handle_action("escape"); assert c.state == "game_over"
for _ in range(int(sd.GAME_OVER_LOCK * 60) + 2): c.update(DT)
c.handle_action("confirm"); assert c.state == "playing" and c.games_played == 2     # ... and works later
assert c.world.lives == sd.START_LIVES and c.world.score == 0 and not c.world.game_over
c.world.lives = 1; put_enemy(c.world, "drifter", c.world.player.x, c.world.player.y); c.world.spawn_timer = 1e9
c.update(DT)
for _ in range(60): c.update(DT)
c.handle_action("escape"); assert c.state == "menu"

# high scores: saved when beaten, never lowered, a record is announced once
path = os.path.join(TMP, "records.txt")
def finish_game_with_score(c, score):
    c.handle_action("confirm")
    c.world.score = score; c.world.lives = 1; c.world.spawn_timer = 1e9
    put_enemy(c.world, "drifter", c.world.player.x, c.world.player.y)
    c.update(DT)
    for _ in range(60): c.update(DT)
c = sd.GameController(high_score_path=path, seed=1)
finish_game_with_score(c, 300)
assert c.new_record and c.high_score == 300 and sd.load_high_score(path) == 300 and not c.save_failed
c.handle_action("confirm"); assert not c.new_record                              # a new game: record flag cleared
c.world.score = 100; c.world.lives = 1; c.world.spawn_timer = 1e9
put_enemy(c.world, "drifter", c.world.player.x, c.world.player.y); c.update(DT)
assert c.state == "game_over" and not c.new_record and c.high_score == 300 and sd.load_high_score(path) == 300
c2 = sd.GameController(high_score_path=path)                                     # the next program start
assert c2.high_score == 300
bad = sd.GameController(high_score_path=os.path.join(TMP, "no_folder", "x.txt"))   # cannot be saved
finish_game_with_score(bad, 50)
assert bad.new_record and bad.high_score == 50 and bad.save_failed

# fuzz: thousands of random actions never break the state machine
rng = random.Random(5)
fz = sd.GameController(high_score_path=os.path.join(TMP, "fuzz.txt"), seed=1)
for i in range(30000):
    if rng.random() < 0.05:
        fz.handle_action(rng.choice(["confirm", "pause", "escape", "bogus"]))
        if fz.should_quit: fz.should_quit = False
    events = fz.update(rng.choice([DT, 0.0, 0.5]), rng.random() < 0.5, rng.random() < 0.5, rng.random() < 0.8)
    assert fz.state in ("menu", "playing", "paused", "game_over")
    if fz.state in ("playing", "paused"): assert not fz.world.game_over
    if fz.state == "game_over": assert fz.world.game_over
    assert fz.high_score >= 0 and fz.world.lives >= 0

# the rules code must work without pygame (it only imports it inside main())
run = subprocess.run([sys.executable, "-c",
                      "import sys; sys.modules['pygame'] = None; import space_defender as s; "
                      "w = s.World(1); w.update(0.016, True, False, True); c = s.GameController(high_score_path='x'); print('ok')"],
                     capture_output=True, text=True, cwd=HERE, timeout=30)
assert run.stdout.strip() == "ok", run.stderr

# the real command line, when pygame-ce is NOT available (we block it, so no window can ever open)
launcher = ("import sys, runpy; sys.modules['pygame'] = None; sys.argv = ['space_defender.py']; "
            "runpy.run_path('space_defender.py', run_name='__main__')")
run = subprocess.run([sys.executable, "-c", launcher], capture_output=True, text=True, cwd=HERE, timeout=30)
assert run.returncode == 1 and "pip install pygame-ce" in run.stdout and "pip uninstall pygame" in run.stdout

# =========================================================
# G, H, I need Pillow (for the stand-in pygame)
# =========================================================
try:
    import PIL  # noqa: F401
except ImportError:
    print("Pillow is not installed: parts G-I (game loop, drawing, step scripts) were SKIPPED.")
    print("All tests passed! (without parts G-I)")
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(0)

import fake_pygame as fp
from fake_pygame import Event

def px(image, x, y):
    return image.getpixel((int(x), int(y)))

def count_color(image, color, box=None):
    """How many pixels of exactly this colour (in the box, or in the whole picture)?"""
    region = image if box is None else image.crop(box)
    counts = {c: n for n, c in region.getcolors(maxcolors=10 ** 7)}
    return counts.get(tuple(color), 0)

def keydown(key):
    return Event(fp.KEYDOWN, key)

def make_controller(**kw):
    return sd.GameController(high_score_path=os.path.join(TMP, f"g{random.random()}.txt"), seed=11, **kw)

# =========================================================
# G. The real game loop and drawing code, on the stand-in pygame
# =========================================================
# --- the menu ---
pg = fp.install(capture={1})
c = make_controller(); c.high_score = 42
sd.run(pg, c, max_frames=3)
img = pg.captured[1]
assert img.size == (sd.WIDTH, sd.HEIGHT) and pg.caption == sd.TITLE and set(pg.fps_requested) == {sd.FPS}
assert px(img, 150, 300) == sd.CYAN and px(img, 400, 142) == sd.CYAN                  # the panel border
assert px(img, 300, 300) == (20, 24, 56)                                              # the panel fill
assert count_color(img, sd.YELLOW, (150, 360, 650, 410)) > 100                        # "Press ENTER to start"
assert count_color(img, sd.CYAN, (200, 180, 600, 230)) > 300                          # the title
assert pg.calls.count("set_mode") == 1                     # run() opens the window once (main() calls init/quit)

# --- a whole play session, driven by the pretend keyboard ---
def held(frame):
    keys = {fp.K_SPACE} if frame > 3 else set()
    phase = (frame // 45) % 4
    if phase == 1: keys.add(fp.K_LEFT)
    if phase == 3: keys.add(fp.K_d)                       # the A and D keys work too
    return keys
pg = fp.install(fp.Script({3: [keydown(fp.K_RETURN)]}, held), capture={600})
c = make_controller()
checks = {"states": set(), "bullet_px": 0, "enemy_px": 0, "ship_px": 0, "life_icons": 0}
xs = []
def look(frame, screen):
    checks["states"].add(c.state)
    xs.append(c.world.player.x)
    if frame == 600:
        img = screen.image
        for b in c.world.bullets:
            checks["bullet_px"] += px(img, b.x + 3, b.y + 8) == sd.YELLOW
        for e in c.world.enemies:
            if -2 < e.y < sd.HEIGHT - 40 and e.kind == "drifter":
                checks["enemy_px"] += px(img, e.x + 8, e.y + 2) == sd.RED
        p = c.world.player
        if not (p.invulnerable > 0):
            checks["ship_px"] += px(img, p.x + 22, p.y + 10) == sd.CYAN
        for n in range(c.world.lives):
            checks["life_icons"] += px(img, sd.WIDTH - 40 - n * 34 + 12, 12 + 5) == sd.GREEN
pg.on_flip = look
sd.run(pg, c, max_frames=900)
assert checks["states"] == {"menu", "playing"} and c.state == "playing" and c.games_played == 1
assert checks["bullet_px"] >= 1 and checks["ship_px"] == 1 and checks["life_icons"] == c.world.lives
assert checks["enemy_px"] >= 1 or not any(e.kind == "drifter" for e in c.world.enemies)
assert c.world.time > 10 and max(xs) - min(xs) > 100                                    # it really ran, and the ship moved
assert c.world.score % 10 == 0

# --- the pause screen, resuming, the menu again; the numpad ENTER ---
events = {2: [keydown(fp.K_KP_ENTER)], 100: [keydown(fp.K_p)], 120: [keydown(fp.K_ESCAPE)],
          200: [keydown(fp.K_ESCAPE)], 210: [keydown(fp.K_RETURN)]}
pg = fp.install(fp.Script(events, lambda f: {fp.K_SPACE}), capture={110, 205, 215})
c = make_controller()
states = {}
pg.on_flip = lambda frame, screen: states.__setitem__(frame, c.state)
sd.run(pg, c, max_frames=220)
assert states[1] == "menu" and states[50] == "playing" and states[110] == "paused"      # P pauses
assert states[130] == "playing" and states[150] == "playing"                              # ESC resumes
assert states[205] == "paused" and states[215] == "menu"                                  # ESC pauses, ENTER = menu
paused = pg.captured[110]
assert px(paused, 150, 300) == sd.CYAN and count_color(paused, sd.YELLOW, (150, 200, 650, 260)) > 200   # "PAUSED" in yellow

# --- game over screen, record message ---
pg = fp.install(fp.Script({2: [keydown(fp.K_RETURN)]}), capture={400})
c = make_controller(); c.high_score = 5
def kill(frame, screen):
    if frame == 100:
        c.world.score = 250; c.world.lives = 0            # pretend the last life was lost
pg.on_flip = kill
sd.run(pg, c, max_frames=420)
img = pg.captured[400]
assert c.state == "game_over" and c.new_record and c.high_score == 250
assert count_color(img, sd.RED, (200, 180, 600, 240)) > 300                           # "GAME OVER"
assert count_color(img, sd.YELLOW, (200, 315, 600, 360)) > 100                        # "NEW RECORD!"
assert px(img, 150, 300) == sd.CYAN
failed = sd.GameController(high_score_path=os.path.join(TMP, "none", "x.txt"), seed=1)
pg = fp.install(fp.Script({2: [keydown(fp.K_RETURN)]}), capture={400})
def kill2(frame, screen):
    if frame == 100: failed.world.score = 80; failed.world.lives = 0
pg.on_flip = kill2
sd.run(pg, failed, max_frames=420)
assert failed.save_failed and count_color(pg.captured[400], sd.RED, (200, 355, 600, 385)) > 100   # the warning line

# --- quitting ---
pg = fp.install(fp.Script({10: [Event(fp.QUIT)]}))
c = make_controller(); sd.run(pg, c)
assert c.should_quit and pg.frame == 11                                   # the loop ended by itself
pg = fp.install(fp.Script({3: [keydown(fp.K_ESCAPE)]}))
c = make_controller(); sd.run(pg, c)
assert c.should_quit and pg.frame == 4                                    # ESC in the menu
pg = fp.install(fp.Script({0: [keydown(fp.K_a), keydown(99999)]}))        # other keys are ignored
c = make_controller(); sd.run(pg, c, max_frames=5); assert c.state == "menu" and pg.frame == 5

# --- a huge frame time (the window was frozen) does not break the game ---
pg = fp.install(fp.Script({2: [keydown(fp.K_RETURN)]}, lambda f: {fp.K_SPACE, fp.K_RIGHT}), frame_ms=2000)
c = make_controller(); sd.run(pg, c, max_frames=120)
assert c.world.time <= 120 * sd.MAX_DT + 1e-9 and c.world.player.x <= sd.WIDTH - sd.PLAYER_WIDTH

# --- main(): options, errors, clean shutdown ---
import io
from contextlib import redirect_stdout
pg = fp.install()
assert sd.main(["--frames", "5", "--seed", "3"]) == 0
assert pg.calls[0] == "init" and pg.calls[-1] == "quit" and pg.frame == 5       # pygame.quit() is always called
for bad_args in (["--bogus"], ["--seed"], ["--seed", "abc"], ["--frames", "x"]):
    out = io.StringIO()
    with redirect_stdout(out):
        assert sd.main(bad_args) == 1
    assert "Usage" in out.getvalue()
pg = fp.install()
def explode(frame, screen):
    raise KeyboardInterrupt
pg.on_flip = explode
assert sd.main(["--frames", "50"]) == 0 and pg.calls[-1] == "quit"            # Ctrl+C: still a clean exit
fp.uninstall(); sys.modules["pygame"] = None
out = io.StringIO()
with redirect_stdout(out):
    assert sd.main([]) == 1
assert "pip install pygame-ce" in out.getvalue()
fp.uninstall()

# --- a long random game through the real loop: nothing crashes ---
rng = random.Random(8)
all_events = {}
for frame in range(0, 6000, 7):
    if rng.random() < 0.3:
        all_events[frame] = [keydown(rng.choice([fp.K_RETURN, fp.K_RETURN, fp.K_p, fp.K_ESCAPE]))]
keys_by_frame = {f: {k for k in (fp.K_LEFT, fp.K_RIGHT, fp.K_SPACE, fp.K_a, fp.K_d) if rng.random() < 0.4}
                 for f in range(6000)}
pg = fp.install(fp.Script(all_events, keys_by_frame), frame_ms=lambda f: rng.choice([16, 16, 17, 33, 100]))
c = make_controller()
visited = set()
killer = random.Random(4)
def invariants(frame, screen):
    visited.add(c.state)
    w = c.world
    if c.state == "playing" and killer.random() < 0.004:
        w.lives = 0                                        # sometimes lose a game on purpose, to reach "game over"
    assert 0 <= w.player.x <= sd.WIDTH - sd.PLAYER_WIDTH and 0 <= w.lives <= sd.START_LIVES
    assert len(w.bullets) <= 8 and len(w.enemies) <= sd.MAX_ENEMIES
    c.should_quit = False                                  # keep fuzzing instead of quitting on ESC in the menu
pg.on_flip = invariants
sd.run(pg, c, max_frames=6000)
assert pg.frame == 6000 and {"menu", "playing", "paused", "game_over"} <= visited, visited

# =========================================================
# H. The four step scripts, on the stand-in pygame
# =========================================================
def load_step(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "steps", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# step 1: a window with shapes; closing it ends the loop
pg = fp.install(fp.Script({30: [Event(fp.QUIT)]}), capture={5})
step1 = load_step("step1_window")
assert step1.main() == 31 and pg.calls[-1] == "quit"
img = pg.captured[5]
assert px(img, 400, 300) == (255, 220, 0) and px(img, 60, 60) == (90, 210, 255) and px(img, 700, 500) == (10, 10, 40)
assert set(pg.fps_requested) == {60} and pg.caption.startswith("Step 1")

# step 2: movement
def run_step2(keys, frames, frame_ms=16):
    pg = fp.install(fp.Script({frames: [Event(fp.QUIT)]}, lambda f: keys), frame_ms=frame_ms)
    return load_step("step2_move_ship").main()
middle = (800 - 44) / 2
assert run_step2(set(), 30) == middle
assert abs(run_step2({fp.K_RIGHT}, 29) - (middle + 380 * 0.016 * 30)) < 1e-6           # 30 frames of movement
assert abs(run_step2({fp.K_LEFT}, 29) - (middle - 380 * 0.016 * 30)) < 1e-6
assert run_step2({fp.K_a}, 29) < middle and run_step2({fp.K_d}, 29) > middle
assert run_step2({fp.K_LEFT, fp.K_RIGHT}, 29) == middle                                # both keys cancel
assert run_step2({fp.K_LEFT}, 400) == 0 and run_step2({fp.K_RIGHT}, 400) == 800 - 44    # the walls
a_fast, b_slow = run_step2({fp.K_RIGHT}, 59, frame_ms=8), run_step2({fp.K_RIGHT}, 29, frame_ms=16)
assert abs(a_fast - b_slow) < 1e-6                                                       # same speed at any frame rate

# step 3: shooting
def run_step3(keys, frames, capture=()):
    pg = fp.install(fp.Script({frames: [Event(fp.QUIT)]}, lambda f: keys), capture=capture)
    shots = load_step("step3_shooting").main()
    return shots, pg
assert run_step3(set(), 60)[0] == 0
shots, pg = run_step3({fp.K_SPACE}, 60, capture={55})
assert shots == 5, shots                                                                  # 0.22 s cooldown at 16 ms frames
assert count_color(pg.captured[55], (255, 225, 80)) >= 3 * 6 * 16                        # several yellow bullets
assert run_step3({fp.K_SPACE}, 600)[0] >= 40

# step 4: enemies and score
def run_step4(held, events, frames, capture=(), seed=1):
    ev = dict(events); ev.setdefault(frames, []); ev[frames] = ev[frames] + [Event(fp.QUIT)]
    pg = fp.install(fp.Script(ev, held), capture=capture)
    random.seed(seed)
    return load_step("step4_enemies_and_score").main(), pg
score, pg = run_step4(lambda f: set(), {}, 2400, capture={5, 2000})
assert score == 0                                                                         # standing still: all 3 lives lost
assert count_color(pg.captured[2000], (235, 70, 70), (250, 225, 550, 295)) > 300        # "GAME OVER" is shown
assert count_color(pg.captured[5], (235, 70, 70), (250, 225, 550, 295)) == 0
score, pg = run_step4(lambda f: {fp.K_SPACE} | ({fp.K_LEFT} if (f // 60) % 2 else {fp.K_RIGHT}), {}, 2400)
assert score >= 0 and score % 10 == 0
best = max(run_step4(lambda f: {fp.K_SPACE} | ({fp.K_LEFT} if (f // 40) % 2 else {fp.K_RIGHT}), {}, 3000, seed=s)[0]
           for s in range(1, 5))
assert best > 0                                                                           # shooting scores points
# ENTER restarts after game over (the program keeps running without errors)
score, pg = run_step4(lambda f: set(), {2100: [keydown(fp.K_RETURN)]}, 2300, capture={2090, 2299})
assert count_color(pg.captured[2090], (235, 70, 70), (250, 225, 550, 295)) > 300
assert count_color(pg.captured[2299], (235, 70, 70), (250, 225, 550, 295)) == 0          # GAME OVER is gone: a new game

fp.uninstall()
shutil.rmtree(TMP, ignore_errors=True)
print("All tests passed!")
