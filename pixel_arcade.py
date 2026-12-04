"""🕹️ The Arcade: students write whole games in real Python and post them for the class to play.

Unlike everything else in Pixel Pals, a game's code is never run by the server. It runs in
each player's browser, in pixel_arcade_frame.html, sealed off from the page (see that file).
This module only keeps games tidy: names, sizes, which pictures a game takes with it, and
the high-score tables.
"""

import re
import time

PYODIDE_VERSION = "0.29.5"
PYODIDE_CDN = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
# What tools/get_pyodide.py keeps as a backup, for when a school's filter blocks the CDN.
PYODIDE_FILES = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
PYODIDE_TYPES = {".js": "text/javascript; charset=utf-8", ".wasm": "application/wasm", ".zip": "application/zip",
                 ".json": "application/json"}

MAX_GAMES = 8              # games one student keeps in 🛠️ My games
MAX_CODE = 40000           # characters in one game
TITLE_MAX = 28
SCORES_KEPT = 10           # rows in a game's high-score table
PLAY_GAP = 60              # seconds: the same player starting again this soon isn't another play
MAKER_PAY = 3              # 🪙 to the maker when someone new plays their game
MAKER_PAY_DAY = 30         # at most this much a day from it
MAX_SCORE = 10 ** 9
SAVE_MAX = 4000            # characters of JSON one player's save() keeps for one game (the kit says the same)
SAVES_KEPT = 30
BUGS_KEPT = 5              # different 🐛 crashes kept for a posted game until it's posted again            # games a player keeps a save for

_GID = re.compile(r"g[a-z0-9]{1,12}\Z")
_SNAP = re.compile(r"data:image/jpeg;base64,[A-Za-z0-9+/]+={0,2}\Z")
SNAP_MAX = 40000           # characters in a card's picture of the game
_LOW = re.compile(r"^LOW_SCORE_WINS\s*=\s*True\s*(#.*)?$", re.M)


def gid_ok(gid):
    return isinstance(gid, str) and bool(_GID.match(gid))


def new_gid(taken):
    n = int(time.time() * 1000) % 36 ** 8
    while True:
        gid = "g" + _base36(n)
        if gid not in taken:
            return gid
        n += 1


def _base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while True:
        n, r = divmod(n, 36)
        out = digits[r] + out
        if not n:
            return out


def clean_title(raw):
    if not isinstance(raw, str):
        return ""
    text = re.sub(r"[^A-Za-z0-9 '!?.:&-]", "", raw)
    return re.sub(r" +", " ", text).strip()[:TITLE_MAX].strip()


def clean_code(raw):
    if not isinstance(raw, str):
        return ""
    return raw.replace("\r\n", "\n").replace("\t", "    ")[:MAX_CODE]


def clean_snap(raw):
    """A card picture the page sent: a small JPEG as a data URL, or None."""
    if isinstance(raw, str) and len(raw) <= SNAP_MAX and _SNAP.match(raw):
        return raw
    return None


def low_wins(code):
    """A game that sets LOW_SCORE_WINS = True ranks the smallest score first (a time, say)."""
    return bool(_LOW.search(code))


def _plain(code):
    """The code without # notes, blank lines and spaces at line ends, for "is it changed at all?"."""
    out = []
    for line in code.replace("\r\n", "\n").split("\n"):
        if "#" in line and "'" not in line and '"' not in line:
            line = line[:line.index("#")]
        line = line.rstrip()
        if line.strip():
            out.append(line)
    return "\n".join(out)


def unchanged_from(code, others):
    """The name of a starter (or one of `others`, (name, code) pairs) this code is the same as, or None.
    📘 First game, step by step isn't counted: posting it is its last step."""
    mine = _plain(code)
    if any(mine == _plain(st["full"]) for st in STEPS):     # everyone who follows the steps writes the same game
        return None
    for s in STARTERS:
        if s["key"] != "steps" and _plain(s["code"]) == mine:
            return f"the {s['name'].split(' ', 1)[1]} starter"
    for name, other in others:
        if _plain(other) == mine:
            return name
    return None


def words_in_code(code):
    """The text inside the game's strings and comments, for the class word check."""
    found = re.findall(r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'|#[^\n]*", code)
    return " ".join(found)


def picture_names(drawings, pal_key):
    """name -> drawing for every drawing a game can use: its title in lower case (or
    "drawing 1", ...), with "pal" for the student's own pal. Names that repeat get a number."""
    out, n = {}, 0
    for d in drawings:
        if not re.search(r"[^.]", d["frames"][0]):
            continue
        n += 1
        base = re.sub(r"\s+", " ", (d.get("title") or "").strip().lower()) or f"drawing {n}"
        name, k = base, 2
        while name in out or name in ("pal", "pip"):
            name, k = f"{base} {k}", k + 1
        out[name] = d
    pal = next((d for d in drawings if d["key"] == pal_key), None)
    if pal is not None:
        out["pal"] = pal
    return out


def picture_data(d):
    return {"size": d["size"], "palette": list(d["palette"]), "frames": list(d["frames"])}


def pictures_for(names, pip, code=None):
    """The pictures to send with a game. With code, only those whose name it mentions
    (and always "pal" and "pip"), so a posted game doesn't carry every drawing."""
    low = code.lower() if code is not None else None
    out = {name: picture_data(d) for name, d in names.items()
           if low is None or name in ("pal",) or name in low}
    out["pip"] = picture_data(pip)
    out.setdefault("pal", out["pip"])         # no pal drawn yet (or Pip picked): "pal" is Pip, like everywhere else
    return out


def score_add(table, pid, name, score, low):
    """Keep each player's best score. Returns True if this was a new best for them."""
    mine = next((row for row in table if row["pid"] == pid), None)
    better = (lambda a, b: a < b) if low else (lambda a, b: a > b)
    if mine and not better(score, mine["score"]):
        return False
    if mine:
        table.remove(mine)
    table.append({"pid": pid, "name": name, "score": score, "at": int(time.time())})
    table.sort(key=lambda row: (row["score"] if low else -row["score"], row["at"]))
    del table[SCORES_KEPT:]
    return any(row["pid"] == pid for row in table)


# ---- Starters: whole little games to play, read and change ----------------------------------

BLANK = '''# 🕹️ My game
# update() runs 30 times a second: move things here.
# draw() runs after it: draw everything here.
# 🎯 Ideas, easy to hard:
#   1. Make your pal faster: change the 5s.
#   2. Stop your pal at the edges, like  if keys.left and x > 0:
#   3. Add a coin to grab: when your pal gets near it, move it somewhere random.

x = 200
y = 150

def update():
    global x, y
    if keys.left:
        x -= 5
    if keys.right:
        x += 5
    if keys.up:
        y -= 5
    if keys.down:
        y += 5

def draw():
    clear("midnightblue")
    sprite("pal", x, y, 64)
    text("Arrow keys to move", 10, 10)
'''

DODGE = '''# ☄️ Dodge: rocks fall, you dodge. How long can you last?
# 🎯 Ideas, easy to hard:
#   1. Change "sienna" and the sizes to make different rocks.
#   2. Give the player 3 lives instead of one hit (look at how Space Blast does it).
#   3. Add a gold rock that gives 50 points when you catch it.
import random

player = Actor("pal", 216, 290, size=48)
rocks = []
score = 0

def update():
    global score
    if keys.left and player.x > 0:
        player.x -= 7
    if keys.right and player.x < WIDTH - player.w:
        player.x += 7

    # A new rock now and then, faster as the score goes up
    if random.random() < 0.05 + score / 20000:
        size = random.randint(18, 40)
        rock = Actor(None, random.randint(0, WIDTH - size), -size, size=size, color="sienna")
        rock.vy = random.uniform(3, 6) + score / 600
        rocks.append(rock)

    for rock in rocks[:]:
        rock.move()
        if rock.touching(player):
            sound("boom")
            game_over(score)
        elif rock.y > HEIGHT:
            rocks.remove(rock)
            score += 10
            sound("blip")

def draw():
    clear("#1b1530")
    for rock in rocks:
        rock.draw()
    player.draw()
    text(f"Score: {score}", 10, 10, "gold")
'''

CATCH = '''# ⭐ Catch: move with the mouse and catch the stars. Miss 3 and it's over.
# 🎯 Ideas, easy to hard:
#   1. Draw your own picture: change the letters in star_pic.
#   2. Make the stars fall faster as your score goes up (look at how Dodge does it).
#   3. Make some stars worth 5: give them  s.big = True  and a picture of their own.
import random

basket = Actor("pal", 200, 300, size=56)
star_pic = picture("star", [
    "...y...",
    "..yyy..",
    "yyyyyyy",
    ".yyyyy.",
    "..y.y..",
    ".y...y.",
], {"y": "gold"})
stars = []
score = 0
missed = 0

def update():
    global score, missed
    basket.x = mouse.x - basket.w / 2
    if random.random() < 0.04:
        s = Actor("star", random.randint(0, WIDTH - 28), -28, size=28)
        s.vy = random.uniform(2, 5)
        stars.append(s)
    for s in stars[:]:
        s.move()
        if s.touching(basket):
            stars.remove(s)
            score += 1
            sound("coin")
        elif s.y > HEIGHT:
            stars.remove(s)
            missed += 1
            sound("lose")
            if missed == 3:
                game_over(score)

def draw():
    clear("#0d2b45")
    for s in stars:
        s.draw()
    basket.draw()
    text(f"Stars: {score}", 10, 10)
    text("❤️" * (3 - missed), WIDTH - 90, 10)
'''

SNAKE = '''# 🐍 Snake: eat the apples, don't bite yourself.
# 🎯 Ideas, easy to hard:
#   1. Make the snake faster: it moves every 4th frame.
#   2. Make the walls deadly instead of wrapping round (it's the % on the head line).
#   3. Add a golden apple worth 3 that disappears after a while.
import random

CELL = 20
COLS, ROWS = WIDTH // CELL, HEIGHT // CELL
TURNS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}

snake = [(5, 5), (4, 5), (3, 5)]
heading = (1, 0)
apple = (12, 8)
wait = 0

def on_key(key):
    global heading
    if key in TURNS:
        dx, dy = TURNS[key]
        if (dx, dy) != (-heading[0], -heading[1]):    # no turning straight back
            heading = (dx, dy)

def update():
    global apple, wait
    wait += 1
    if wait < 4:          # the snake moves every 4th frame
        return
    wait = 0
    head = ((snake[0][0] + heading[0]) % COLS, (snake[0][1] + heading[1]) % ROWS)
    if head in snake:
        sound("hit")
        game_over(len(snake) - 3)
        return
    snake.insert(0, head)
    if head == apple:
        sound("coin")
        while apple in snake:
            apple = (random.randrange(COLS), random.randrange(ROWS))
    else:
        snake.pop()

def draw():
    clear("#123d1f")
    rect(apple[0] * CELL, apple[1] * CELL, CELL, CELL, "red")
    for i, (cx, cy) in enumerate(snake):
        rect(cx * CELL + 1, cy * CELL + 1, CELL - 2, CELL - 2, "lime" if i == 0 else "limegreen")
    text(f"Apples: {len(snake) - 3}", 10, 10)
'''

SHOOTER = '''# 🚀 Space Blast: classes, lists and lots of things moving at once.
# 🎯 Ideas, easy to hard:
#   1. Fire faster: change the cooldown.
#   2. Make a BigAlien(Alien) class that takes 3 hits: give it  self.hp = 3
#   3. Add a power-up that makes the ship shoot two bullets at once.
import random

class Ship(Actor):
    def __init__(self):
        super().__init__("pal", WIDTH / 2 - 24, HEIGHT - 60, size=48)
        self.cooldown = 0

    def update(self):
        if keys.left:
            self.x = max(0, self.x - 6)
        if keys.right:
            self.x = min(WIDTH - self.w, self.x + 6)
        self.cooldown -= 1
        if keys.space and self.cooldown <= 0:
            bullets.append(Bullet(self.cx - 3, self.y))
            self.cooldown = 8
            sound("laser")

class Bullet(Actor):
    def __init__(self, x, y):
        super().__init__(None, x, y, w=6, h=14, color="cyan")
        self.vy = -10

class Alien(Actor):
    def __init__(self):
        super().__init__(None, random.randint(0, WIDTH - 30), -30, size=30, color="violet")
        self.vy = random.uniform(1, 2.5)
        self.vx = random.choice([-2, -1, 1, 2])

    def update(self):
        self.move()
        if self.x < 0 or self.x > WIDTH - self.w:
            self.vx = -self.vx

ship = Ship()
bullets, aliens = [], []
score = 0
lives = 3

def update():
    global score, lives
    ship.update()
    if random.random() < 0.03 + score / 5000:
        aliens.append(Alien())
    for b in bullets[:]:
        b.move()
        if b.y < -20:
            bullets.remove(b)
    for a in aliens[:]:
        a.update()
        hit = next((b for b in bullets if b.touching(a)), None)
        if hit:
            bullets.remove(hit)
            aliens.remove(a)
            score += 10
            sound("pop")
        elif a.touching(ship) or a.y > HEIGHT:
            aliens.remove(a)
            lives -= 1
            sound("hit")
            if lives == 0:
                game_over(score)

def draw():
    clear("black")
    for i in range(40):                       # stars that drift down
        y = (i * 53 + frame_count() * (1 + i % 3)) % HEIGHT
        rect((i * 97) % WIDTH, y, 2, 2, "white")
    for thing in bullets + aliens:
        thing.draw()
    ship.draw()
    text(f"Score {score}", 10, 10)
    text("🚀" * lives, WIDTH - 80, 10)
'''

PLATFORMER = '''# 🧱 Platformer: run, jump, grab the coins, reach the flag.
# The level is a list of strings, so you can draw your own: change it!
#   # ground   o coin   ^ spikes   F flag
# 🎯 Ideas, easy to hard:
#   1. Draw a level of your own in LEVEL.
#   2. A double jump: count the jumps since your pal was last on the ground.
#   3. Add an "e" for an enemy that walks back and forth.
TILE = 24
LEVEL = [
    "                                                  ",
    "                                                  ",
    "                         o o o                    ",
    "                        #######          o        ",
    "            o o                         ###       ",
    "           #####                                  ",
    "                       o           ##         o o ",
    "     o            #####          ####        #####",
    "    ###                                           ",
    "                o                                F",
    "              #####      ^^^              ^^^   ##",
    "##################################  ##############",
    "##################################  ##############",
    "##################################  ##############",
    "##################################  ##############",
]
GRAVITY, JUMP, SPEED = 0.6, -10, 4

solid, coins, spikes, flag = set(), set(), set(), None
for r, row in enumerate(LEVEL):
    for c, ch in enumerate(row):
        if ch == "#":
            solid.add((c, r))
        elif ch == "o":
            coins.add((c, r))
        elif ch == "^":
            spikes.add((c, r))
        elif ch == "F":
            flag = (c, r)

LEVEL_W = len(LEVEL[0]) * TILE
player = Actor("pal", 2 * TILE, 8 * TILE, size=22)
on_ground = False
camera = 0
score = 0

def hits_wall(x, y, w, h):
    """True if a box at x, y would be inside any ground tile."""
    for c in range(int(x // TILE), int((x + w - 0.01) // TILE) + 1):
        for r in range(int(y // TILE), int((y + h - 0.01) // TILE) + 1):
            if (c, r) in solid:
                return True
    return False

def update():
    global on_ground, camera, score
    player.vx = (keys.right - keys.left) * SPEED      # True - False is 1
    if player.vx:
        player.flip = player.vx < 0
    if (pressed("space") or pressed("up")) and on_ground:
        player.vy = JUMP
        sound("jump")
    player.vy = min(player.vy + GRAVITY, 12)

    player.x += player.vx                              # sideways first...
    if hits_wall(player.x, player.y, player.w, player.h):
        player.x -= player.vx
    player.x = max(0, min(player.x, LEVEL_W - player.w))

    player.y += player.vy                              # ...then up and down
    on_ground = False
    if hits_wall(player.x, player.y, player.w, player.h):
        if player.vy > 0:                              # landed on top of a tile
            player.y = (player.y + player.h) // TILE * TILE - player.h
            on_ground = True
        else:                                          # bumped a head
            player.y = (player.y // TILE + 1) * TILE
        player.vy = 0

    here = (int(player.cx) // TILE, int(player.cy) // TILE)
    if here in coins:
        coins.remove(here)
        score += 10
        sound("coin")
    if here in spikes or player.y > HEIGHT:
        sound("lose")
        game_over(score)
    elif here == flag:
        sound("win")
        game_over(score + max(0, 600 - frame_count() // 3))   # faster is better

    camera = max(0, min(player.cx - WIDTH / 2, LEVEL_W - WIDTH))

def draw():
    clear("skyblue")
    first = int(camera) // TILE
    for r, row in enumerate(LEVEL):
        for c in range(first, min(first + WIDTH // TILE + 2, len(row))):
            x, y = c * TILE - camera, r * TILE
            if (c, r) in solid:
                rect(x, y, TILE, TILE, "saddlebrown")
                if (c, r - 1) not in solid:
                    rect(x, y, TILE, 5, "forestgreen")
            elif (c, r) in coins:
                circle(x + TILE / 2, y + TILE / 2, 6, "gold")
            elif (c, r) in spikes:
                polygon([(x, y + TILE), (x + TILE / 2, y + 6), (x + TILE, y + TILE)], "silver")
            elif (c, r) == flag:
                rect(x + 10, y - TILE, 4, TILE * 2, "white")
                polygon([(x + 14, y - TILE), (x + 30, y - TILE + 8), (x + 14, y - TILE + 16)], "red")
    sprite("pal", player.x - camera, player.y, player.w, flip=player.flip)
    text(f"Score {score}", 10, 10, "navy")
'''

# ---- 📘 First game, step by step ------------------------------------------------------
# A starter for students new to the Arcade. The page shows one step at a time under the game.
# Which step is showing is worked out from the code each time (the first step whose checks
# don't all match yet), so nothing extra is saved. Checks are regexes used by both Python (re.M)
# and the browser (RegExp "m"), so keep them to syntax both understand.
STEPS_MARK = "# 📘 First game"

STEPS_START = """# 📘 First game, step by step: follow the yellow box.

x = 200
y = 280

def update():
    pass

def draw():
    clear("midnightblue")
    sprite("pal", x, y, 64)
"""

_S1 = STEPS_START.replace("""    pass
""", """    global x
    if keys.left:
        x -= 6
    if keys.right:
        x += 6
""")
_S2 = _S1.replace("""def update():""", """import random
star_x = 240
star_y = 0

def update():""").replace("""    sprite("pal", x, y, 64)
""", """    sprite("pal", x, y, 64)
    circle(star_x, star_y, 12, "gold")
""")
_S3 = _S2.replace("    global x\n", "    global x, star_x, star_y\n").replace("""        x += 6
""", """        x += 6
    star_y += 4
    if star_y > HEIGHT:
        star_y = 0
        star_x = random.randint(20, WIDTH - 20)
""")
_S4 = _S3.replace("star_y = 0\n\ndef update", "star_y = 0\nscore = 0\n\ndef update").replace(
    "    global x, star_x, star_y\n", "    global x, star_x, star_y, score\n").replace("""    circle(star_x, star_y, 12, "gold")
""", """    circle(star_x, star_y, 12, "gold")
    text(f"Score: {score}", 10, 10, "gold")
""")
_S4b = _S4.replace("""        star_x = random.randint(20, WIDTH - 20)
""", """        star_x = random.randint(20, WIDTH - 20)
    if distance(x + 32, y + 32, star_x, star_y) < 40:
        score += 1
        sound("coin")
        star_y = 0
        star_x = random.randint(20, WIDTH - 20)
""", 1)
_S5 = _S4b.replace("""    if star_y > HEIGHT:
""", """    if star_y > HEIGHT:
        game_over(score)
""")

# Each step: what to do (one sentence), why it works (a kid's words), the parts to type (where,
# a place in the code to point at, the lines, and what each line means), what to try after,
# the checks, and the whole program once the step is done (for 🙋 Do this step for me).
# "at" points the 📍 at a line: "on:REGEX" that line, "above:REGEX", "after:REGEX", or
# "end:NAME" the last line of def NAME().
STEPS = [
    {"title": "Move your pal", "do": "Make the arrow keys move your pal.",
     "why": "`update()` runs 30 times a second. Each time, it checks the arrow keys and moves your pal a little. "
            "`x` is how far your pal is from the left edge.",
     "parts": [
         {"where": "Inside `update()`, in place of `pass`:", "at": r"on:^\s+pass\s*$",
          "lines": "    global x\n    if keys.left:\n        x -= 6\n    if keys.right:\n        x += 6",
          "says": ["update() may change x", "if ← is held down…", "…take 6 from x: move left",
                   "if → is held down…", "…add 6 to x: move right"]}],
     "then": "▶ Run, click the game, and press ← and →.",
     "checks": [r"^\s*global\s+x\b", r"keys\.left", r"keys\.right",
                r"x\s*(?:-=|=\s*x\s*-)", r"x\s*(?:\+=|=\s*x\s*\+)"], "full": _S1},
    {"title": "Add a star", "do": "Put a gold star at the top of the game.",
     "why": "Variables remember things. Two new ones remember where the star is, and `draw()` draws it there.",
     "parts": [
         {"where": "Above `def update():`, add:", "at": r"above:^def update\b",
          "lines": "import random\nstar_x = 240\nstar_y = 0",
          "says": ["lets you pick random numbers (for step 3)", "the star's spot across: 240 is the middle",
                   "the star's spot down: 0 is the very top"]},
         {"where": "At the end of `draw()`, add:", "at": "end:draw",
          "lines": "    circle(star_x, star_y, 12, \"gold\")",
          "says": ["draw a gold circle, 12 big, where the star is"]}],
     "then": "▶ Run: a star sits at the top.",
     "checks": [r"^import[ \t]+random\b", r"^star_x\s*=", r"^star_y\s*=",
                r"circle[ \t]*\(\s*star_x\s*,\s*star_y"], "full": _S2},
    {"title": "Make it fall", "do": "Make the star fall, then start again at the top in a random place.",
     "why": "A bigger `y` is further down. Add a little to `star_y` every frame and the star falls.",
     "parts": [
         {"where": "Change the `global` line to:", "at": r"on:^\s+global\b",
          "lines": "    global x, star_x, star_y",
          "says": ["now update() may change the star too"]},
         {"where": "At the end of `update()`, add:", "at": "end:update",
          "lines": "    star_y += 4\n    if star_y > HEIGHT:\n        star_y = 0\n        star_x = random.randint(20, WIDTH - 20)",
          "says": ["move the star 4 down, every frame", "if it fell past the bottom…",
                   "…put it back at the top", "…at a random spot across"]}],
     "then": "▶ Run: stars keep falling.",
     "checks": [r"^\s*global[^\n]*\bstar_y\b", r"^\s*global[^\n]*\bstar_x\b",
                r"star_y\s*(?:\+=|=\s*star_y\s*\+)", r"random\.randint"], "full": _S3},
    {"title": "Keep score", "do": "Show a score at the top of the game.",
     "why": "A new variable, `score`, remembers your points. `draw()` writes it on the screen.",
     "parts": [
         {"where": "Under `star_y = 0`, add:", "at": r"after:^star_y\s*=",
          "lines": "score = 0", "says": ["points start at 0"]},
         {"where": "Change the `global` line to:", "at": r"on:^\s+global\b",
          "lines": "    global x, star_x, star_y, score", "says": ["now update() may change the score too"]},
         {"where": "At the end of `draw()`, add:", "at": "end:draw",
          "lines": "    text(f\"Score: {score}\", 10, 10, \"gold\")",
          "says": ["write Score: and the number, near the top left"]}],
     "then": "▶ Run: Score: 0 shows at the top.",
     "checks": [r"^score\s*=\s*\d+(?:\.\d+)?", r"^\s*global[^\n]*\bscore\b",
                r"text[ \t]*\([^\n]*score"], "full": _S4},
    {"title": "Catch it", "do": "When your pal touches the star, get a point.",
     "why": "`distance()` says how far apart two spots are. Your pal is 64 big, so its middle is `x + 32, y + 32`.",
     "parts": [
         {"where": "At the end of `update()`, add:", "at": "end:update",
          "lines": "    if distance(x + 32, y + 32, star_x, star_y) < 40:\n        score += 1\n        sound(\"coin\")\n        star_y = 0\n        star_x = random.randint(20, WIDTH - 20)",
          "says": ["if your pal's middle is close to the star…", "…add 1 point", "…play a coin sound",
                   "…send the star back to the top", "…at a random spot across"]}],
     "then": "▶ Run and catch some stars.",
     "checks": [r"distance[ \t]*\(", r"score\s*(?:\+=|=\s*score\s*\+)"], "full": _S4b},
    {"title": "Miss one and it's over", "do": "Make the game end when a star gets past you.",
     "why": "The star falls past the bottom when you miss it. That's the moment to end the game.",
     "parts": [
         {"where": "Right under `if star_y > HEIGHT:`, add:", "at": r"after:^\s+if star_y > HEIGHT",
          "lines": "        game_over(score)",
          "says": ["end the game; your score goes on the 🏆 table"]}],
     "then": "▶ Run and miss a star on purpose.",
     "checks": [r"game_over[ \t]*\(\s*score\s*\)"], "full": _S5},
]


PONG = '''# 🏓 Pong: two players, one keyboard. First to 5 wins.
# Player 1 moves with W and S. Player 2 moves with the Up and Down arrows.
# 🎯 Ideas, easy to hard:
#   1. Make the paddles bigger: change PADDLE to 60.
#   2. Make the ball speed up more: change the 1.05s.
#   3. Add a sound when a player scores, and a middle line.
PADDLE, BALL = 40, 18
left_y = HEIGHT / 2 - PADDLE / 2
right_y = HEIGHT / 2 - PADDLE / 2
ball_x, ball_y = WIDTH / 2, HEIGHT / 2
ball_vx, ball_vy = 5, 4
left_score, right_score = 0, 0

def serve():
    global ball_x, ball_y, ball_vx, ball_vy
    ball_x, ball_y = WIDTH / 2, HEIGHT / 2
    ball_vx = -ball_vx
    ball_vy = 4

def update():
    global left_y, right_y, ball_x, ball_y, ball_vx, ball_vy, left_score, right_score
    if keys.w and left_y > 0:
        left_y -= 6
    if keys.s and left_y < HEIGHT - PADDLE:
        left_y += 6
    if keys.up and right_y > 0:
        right_y -= 6
    if keys.down and right_y < HEIGHT - PADDLE:
        right_y += 6

    ball_x += ball_vx
    ball_y += ball_vy
    if ball_y < 0 or ball_y > HEIGHT - BALL:
        ball_vy = -ball_vy

    left_paddle = (10, left_y, PADDLE, PADDLE)
    right_paddle = (WIDTH - 10 - PADDLE, right_y, PADDLE, PADDLE)
    ball = (ball_x, ball_y, BALL, BALL)
    if ball_vx < 0 and overlap(left_paddle, ball):
        ball_vx = min(14, -ball_vx * 1.05)
        ball_vy *= 1.05
        ball_x = 10 + PADDLE
        sound("blip")
    if ball_vx > 0 and overlap(right_paddle, ball):
        ball_vx = -min(14, ball_vx * 1.05)
        ball_vy *= 1.05
        ball_x = WIDTH - 10 - PADDLE - BALL
        sound("blip")

    if ball_x < -BALL:
        right_score += 1
        sound("lose")
        serve()
    elif ball_x > WIDTH:
        left_score += 1
        sound("coin")
        serve()

    if left_score == 5 or right_score == 5:
        sound("win")
        game_over(max(left_score, right_score))

def draw():
    clear("#0a0a23")
    rect(WIDTH / 2 - 2, 0, 4, HEIGHT, "#333366")
    sprite("pal", 10, left_y, PADDLE)
    sprite("pal", WIDTH - 10 - PADDLE, right_y, PADDLE, flip=True)
    circle(ball_x + BALL / 2, ball_y + BALL / 2, BALL / 2, "gold")
    text(f"{left_score}   {right_score}", WIDTH / 2, 24, "white", 28, center=True)
    text("W / S", 10, HEIGHT - 28, "gray")
    text("Up / Down", WIDTH - 100, HEIGHT - 28, "gray")
'''

BREAKOUT = '''# 💥 Brick break: break every brick with the ball. You have 3 lives.
# The paddle follows the mouse, or use the Left and Right arrows.
# 🎯 Ideas, easy to hard:
#   1. Add another row of bricks in the nested loop.
#   2. Make the ball a little faster each time it hits the paddle.
#   3. Give a brick 2 hits: add a  hits = 2  number to it.
PADDLE, BALL = 44, 14
PADDLE_Y = HEIGHT - 44
paddle_x = WIDTH / 2 - PADDLE / 2
ball_x, ball_y = WIDTH / 2, PADDLE_Y - BALL
ball_vx, ball_vy = 4, -4
lives, score = 3, 0
last_mouse = 0

bricks = []                    # a list of rows. Each row is a list of [x, y] bricks.
for row in range(4):
    line = []
    for col in range(8):
        line.append([20 + col * 55, 30 + row * 26])
    bricks.append(line)

def reset_ball():
    global ball_x, ball_y, ball_vx, ball_vy
    ball_x, ball_y = paddle_x + PADDLE / 2 - BALL / 2, PADDLE_Y - BALL
    ball_vx, ball_vy = 4, -4

def update():
    global paddle_x, ball_x, ball_y, ball_vx, ball_vy, lives, score, last_mouse
    if mouse.x != last_mouse:
        paddle_x = mouse.x - PADDLE / 2
        last_mouse = mouse.x
    if keys.left:
        paddle_x -= 7
    if keys.right:
        paddle_x += 7
    paddle_x = max(0, min(WIDTH - PADDLE, paddle_x))

    ball_x += ball_vx
    ball_y += ball_vy
    if ball_x < 0 or ball_x > WIDTH - BALL:
        ball_vx = -ball_vx
    if ball_y < 0:
        ball_vy = -ball_vy

    if ball_vy > 0 and overlap((paddle_x, PADDLE_Y, PADDLE, PADDLE), (ball_x, ball_y, BALL, BALL)):
        ball_vy = -abs(ball_vy)
        # Where it hits the paddle sets the angle: the middle sends it straight up, the ends send it sideways
        ball_vx = (ball_x + BALL / 2 - (paddle_x + PADDLE / 2)) / 4
        sound("blip")

    for line in bricks:
        hit = [b for b in line if overlap((b[0], b[1], 44, 18), (ball_x, ball_y, BALL, BALL))]
        for b in hit:
            line.remove(b)
            score += 10
            sound("pop")
        if hit:
            ball_vy = -ball_vy
            break

    if ball_y > HEIGHT:
        lives -= 1
        sound("lose")
        if lives == 0:
            game_over(score)
        else:
            reset_ball()

    if not any(bricks):
        sound("win")
        game_over(score + 100)

def draw():
    clear("#101828")
    for line in bricks:
        for b in line:
            rect(b[0], b[1], 44, 18, "tomato")
    sprite("pal", paddle_x, PADDLE_Y, PADDLE)
    circle(ball_x + BALL / 2, ball_y + BALL / 2, BALL / 2, "gold")
    text(f"Score {score}", 10, 10)
    text("❤️" * lives, WIDTH - 90, 10)
'''

MAZE = '''# 🗝️ Maze quest: find the key, open the door, reach the goal.
# Move one square with the arrow keys. Every step counts, so low is best!
# 🎯 Ideas, easy to hard:
#   1. Draw a maze of your own in MAZE. # is a wall.
#   2. Add a second key and a second door.
#   3. Add a "t" trap that sends you back to the start.
LOW_SCORE_WINS = True
CELL = 40
MAZE = [
    "############",
    "#..........#",
    "#..####.##.#",
    "#..#k...#..#",
    "#..#.##.#.##",
    "#....##.#DG#",
    "#.##....#.##",
    "#....#.....#",
    "############",
]
x, y = 1, 1
has_key = False
door_open = False
steps = 0

def on_key(key):
    global x, y, steps, has_key, door_open
    if key == "left":
        dx, dy = -1, 0
    elif key == "right":
        dx, dy = 1, 0
    elif key == "up":
        dx, dy = 0, -1
    elif key == "down":
        dx, dy = 0, 1
    else:
        return

    nx, ny = x + dx, y + dy
    here = MAZE[ny][nx]
    if here == "#":
        return
    if here == "D" and not has_key:
        return
    if here == "D":
        door_open = True
    x, y = nx, ny
    steps += 1
    if here == "k":
        has_key = True
        sound("coin")
    if here == "G":
        sound("win")
        game_over(steps)

def draw():
    clear("#1b1530")
    for row in range(len(MAZE)):
        for col in range(len(MAZE[0])):
            here = MAZE[row][col]
            if here == "#":
                rect(col * CELL, row * CELL, CELL, CELL, "#4050a0")
            elif here == "k" and not has_key:
                circle(col * CELL + CELL / 2, row * CELL + CELL / 2, 10, "gold")
            elif here == "D" and not door_open:
                rect(col * CELL + 4, row * CELL + 4, CELL - 8, CELL - 8, "saddlebrown")
            elif here == "G":
                rect(col * CELL + 6, row * CELL + 6, CELL - 12, CELL - 12, "lime")
    sprite("pal", x * CELL, y * CELL, CELL)
    text(f"Steps: {steps}", 8, 6, "white", 18)
'''

CLICKER = '''# 🍪 Cookie clicker: click the big cookie, buy helpers, get more cookies.
# Your cookies and helpers are saved, so they come back next time you play.
# 🎯 Ideas, easy to hard:
#   1. Change the costs in UPGRADES, or add a new helper to the dict.
#   2. Make each click worth more: change CLICK.
#   3. Add an upgrade that doubles your clicks.
UPGRADES = {"Spoon": 10, "Oven": 120, "Robot": 1200}   # name -> cost
RATES = {"Spoon": 1, "Oven": 8, "Robot": 60}           # cookies each second
saved = load({})
cookies = saved.get("cookies", 0)
owned = saved.get("owned", {"Spoon": 0, "Oven": 0, "Robot": 0})
CLICK = 1
cookie_x, cookie_y, cookie_r = 140, 190, 90
clicked_at = None

def keep():
    save({"cookies": cookies, "owned": owned})

def on_click(mx, my):
    global cookies, clicked_at
    if distance(mx, my, cookie_x, cookie_y) < cookie_r:
        cookies += CLICK
        clicked_at = (mx, my, frame_count())
        sound("coin")
        keep()
        return
    for i, name in enumerate(UPGRADES):
        left, top = 280, 64 + i * 66
        if left < mx < left + 180 and top < my < top + 50:
            if cookies >= UPGRADES[name]:
                cookies -= UPGRADES[name]
                owned[name] = owned.get(name, 0) + 1
                sound("power")
                keep()
            return

def update():
    global cookies
    cookies += sum(RATES[name] * owned.get(name, 0) for name in UPGRADES) / 30
    if frame_count() % 30 == 0:
        keep()

def draw():
    clear("#2a1a10")
    circle(cookie_x, cookie_y, cookie_r, "#d9a066")
    for i in range(7):                     # chocolate chips
        circle(cookie_x - 60 + (i * 37) % 110, cookie_y - 40 + (i * 53) % 90, 7, "#5b3a1a")
    sprite("pal", 10, 300, 48)
    text(f"{int(cookies)} cookies", 280, 12, "gold", 22)
    text(f"{sum(RATES[n] * owned.get(n, 0) for n in UPGRADES)} a second", 280, 36, "wheat", 16)
    for i, name in enumerate(UPGRADES):
        top = 64 + i * 66
        rect(280, top, 180, 50, "#5b3a1a")
        text(f"{name}  {UPGRADES[name]}", 290, top + 5, "white", 18)
        text(f"you have {owned.get(name, 0)}", 290, top + 27, "wheat", 14)
    if clicked_at and frame_count() - clicked_at[2] < 20:
        text(f"+{CLICK}!", clicked_at[0], clicked_at[1], "gold", 22)
'''

STARTERS = [
    {"key": "steps", "level": "start", "name": "📘 First game, step by step", "about": "6 small steps, then post it.", "code": STEPS_START},
    {"key": "blank", "level": "easy", "name": "🆕 Empty game", "about": "Your pal and the arrow keys.", "code": BLANK},
    {"key": "dodge", "level": "easy", "name": "☄️ Dodge", "about": "Lists and random.", "code": DODGE},
    {"key": "catch", "level": "easy", "name": "⭐ Catch", "about": "The mouse and picture().", "code": CATCH},
    {"key": "pong", "level": "easy", "name": "🏓 Pong", "about": "Two players, one keyboard.", "code": PONG},
    {"key": "clicker", "level": "easy", "name": "🍪 Cookie clicker", "about": "Dicts, save() and load().", "code": CLICKER},
    {"key": "snake", "level": "hard", "name": "🐍 Snake", "about": "A grid, tuples and on_key().", "code": SNAKE},
    {"key": "shooter", "level": "hard", "name": "🚀 Space Blast", "about": "Classes that extend Actor.", "code": SHOOTER},
    {"key": "platformer", "level": "hard", "name": "🧱 Platformer", "about": "Gravity and a scrolling level.", "code": PLATFORMER},
    {"key": "breakout", "level": "hard", "name": "💥 Brick break", "about": "Nested loops, lists of lists.", "code": BREAKOUT},
    {"key": "maze", "level": "hard", "name": "🗝️ Maze quest", "about": "A map made of strings.", "code": MAZE},
]
STARTER_BY_KEY = {s["key"]: s for s in STARTERS}


# ---- 🎯 Change-it missions --------------------------------------------------------------
# Every starter but 📘 and 🆕 opens with 3 small missions in the yellow box: change a number, change a look,
# add a small rule. One must be done before the game can be posted, so kids change it instead of only playing.
# A mission's checks all have to match. A check that starts with "!" must NOT match: that's how "you changed
# this line" is told apart from the starter (the original line is gone, its new version is there).
# "sample" is one way to do it, for the tests only: (old, new) swaps on the starter.
def _was(text):
    """A check that the starter's own text is gone (escaped for both Python re and JS RegExp)."""
    return "!" + re.sub(r"([.^$*+?()\[\]{}|\\/])", r"\\\1", text)


def checks_pass(code, checks):
    return all(bool(re.search(c[1:], code, re.M)) != c.startswith("!") for c in checks)


MISSIONS = {
    "dodge": [
        {"title": "Speedy pal", "do": "Make your pal move faster.",
         "why": "Each frame your pal moves 7 to the side. A bigger number moves further each frame, so it's faster.",
         "parts": [{"where": "Change the 7 in these two lines (try 11):", "at": r"on:player\.x -= \d",
                    "lines": "        player.x -= 11\n        player.x += 11",
                    "says": ["← moves 11 each frame", "→ moves 11 each frame"]}],
         "checks": [r"player\.x\s*[-+]=\s*\d", _was("player.x -= 7\n")],
         "sample": [("player.x -= 7", "player.x -= 11"), ("player.x += 7", "player.x += 11")]},
        {"title": "New rocks", "do": "Give the rocks a new colour.",
         "why": "Each rock is an Actor made with `color=\"sienna\"`. Any colour name works: try \"tomato\" or \"violet\".",
         "parts": [{"where": "In this line, change \"sienna\" to a colour you like:", "at": r"on:rock = Actor\(None",
                    "lines": "        rock = Actor(None, random.randint(0, WIDTH - size), -size, size=size, color=\"violet\")",
                    "says": ["a violet rock, the same size as before"]}],
         "checks": [r"color\s*=\s*\"", _was('color="sienna"')],
         "sample": [('color="sienna"', 'color="violet"')]},
        {"title": "Three lives", "do": "Give your pal 3 lives instead of 1.",
         "why": "A new variable, `lives`, counts the hits you have left. A hit takes 1 away. At 0 the game ends.",
         "parts": [{"where": "Under `score = 0`, add:", "at": r"after:^score = 0",
                    "lines": "lives = 3", "says": ["start with 3 lives"]},
                   {"where": "Change `global score` to:", "at": r"on:^\s+global score",
                    "lines": "    global score, lives", "says": ["now update() may change lives too"]},
                   {"where": "Change the 2 lines under `if rock.touching(player):` to:", "at": r"on:if rock\.touching\(player\)",
                    "lines": "            rocks.remove(rock)\n            lives -= 1\n            sound(\"boom\")\n            if lives == 0:\n                game_over(score)",
                    "says": ["take the rock away, so it only hits once", "1 life less", "a boom sound",
                             "if no lives are left…", "…the game ends"]},
                   {"where": "At the end of `draw()`, add:", "at": "end:draw",
                    "lines": "    text(\"❤️\" * lives, WIDTH - 90, 10)", "says": ["a heart for each life left"]}],
         "checks": [r"^lives\s*=\s*\d", r"lives\s*(?:-=|=\s*lives\s*-)"],
         "sample": [("score = 0\n", "score = 0\nlives = 3\n"), ("    global score\n", "    global score, lives\n"),
                    ("            sound(\"boom\")\n            game_over(score)\n",
                     "            rocks.remove(rock)\n            lives -= 1\n            sound(\"boom\")\n            if lives == 0:\n                game_over(score)\n"),
                    ("    text(f\"Score: {score}\", 10, 10, \"gold\")\n",
                     "    text(f\"Score: {score}\", 10, 10, \"gold\")\n    text(\"❤️\" * lives, WIDTH - 90, 10)\n")]},
    ],
    "catch": [
        {"title": "Faster stars", "do": "Make the stars fall faster.",
         "why": "`s.vy` is how fast a star falls. `random.uniform(2, 5)` picks a speed between 2 and 5.",
         "parts": [{"where": "Change the 2 and the 5 in this line:", "at": r"on:s\.vy = random\.uniform",
                    "lines": "        s.vy = random.uniform(4, 8)", "says": ["each star falls between 4 and 8 each frame"]}],
         "checks": [r"s\.vy\s*=", _was("s.vy = random.uniform(2, 5)\n")],
         "sample": [("random.uniform(2, 5)", "random.uniform(4, 8)")]},
        {"title": "Your own star", "do": "Draw a picture of your own for the stars.",
         "why": "Each string is one row of the picture. `y` is gold and `.` is see-through. Change the letters, change the picture.",
         "parts": [{"where": "Change the rows of `star_pic`. This makes a heart:", "at": r"on:^\s+\"\.\.\.y\.\.\.\"",
                    "lines": "    \".yy.yy.\",\n    \"yyyyyyy\",\n    \"yyyyyyy\",\n    \".yyyyy.\",\n    \"..yyy..\",\n    \"...y...\",",
                    "says": ["the top of the heart", "", "", "", "", "the point at the bottom"]}],
         "checks": [r"star_pic\s*=\s*picture", _was('    "...y...",\n    "..yyy..",\n    "yyyyyyy",\n    ".yyyyy.",\n    "..y.y..",\n    ".y...y.",')],
         "sample": [('    "...y...",\n    "..yyy..",\n    "yyyyyyy",\n    ".yyyyy.",\n    "..y.y..",\n    ".y...y.",',
                     '    ".yy.yy.",\n    "yyyyyyy",\n    "yyyyyyy",\n    ".yyyyy.",\n    "..yyy..",\n    "...y...",')]},
        {"title": "More hearts", "do": "Let players miss 5 stars, not 3.",
         "why": "`missed` counts the stars that got past. The game ends when it gets to 3, and the hearts show `3 - missed`.",
         "parts": [{"where": "Change the 3 in this line:", "at": r"on:if missed ==",
                    "lines": "            if missed == 5:", "says": ["the game ends after 5 misses"]},
                   {"where": "And the 3 here, so the hearts match:", "at": r"on:\(\d+ - missed\)",
                    "lines": "    text(\"❤️\" * (5 - missed), WIDTH - 140, 10)", "says": ["a heart for each miss left, moved left to fit"]}],
         "checks": [r"missed\s*(?:==|>=)\s*\d", _was("if missed == 3:")],
         "sample": [("if missed == 3:", "if missed == 5:"), ('text("❤️" * (3 - missed), WIDTH - 90, 10)', 'text("❤️" * (5 - missed), WIDTH - 140, 10)')]},
    ],
    "pong": [
        {"title": "Big paddles", "do": "Make the paddles bigger.",
         "why": "`PADDLE` is how big the paddles are. The whole game uses it, so one number changes both.",
         "parts": [{"where": "Change the 40 in this line:", "at": r"on:^PADDLE, BALL",
                    "lines": "PADDLE, BALL = 70, 18", "says": ["paddles 70 big, the ball 18 big"]}],
         "checks": [r"^PADDLE,\s*BALL\s*=", _was("PADDLE, BALL = 40, 18\n")],
         "sample": [("PADDLE, BALL = 40, 18", "PADDLE, BALL = 70, 18")]},
        {"title": "Wild ball", "do": "Make the ball speed up more on every hit.",
         "why": "On each hit the speed is times 1.05: that's 5% faster. Times 1.2 is 20% faster.",
         "parts": [{"where": "Change the 1.05s in the 4 lines like these (2 for each paddle):", "at": r"on:-ball_vx \*",
                    "lines": "        ball_vx = min(14, -ball_vx * 1.2)\n        ball_vy *= 1.2",
                    "says": ["sideways speed: 20% more (14 at most)", "up-down speed: 20% more"]}],
         "checks": [r"ball_vx\s*\*\s*\d", _was("-ball_vx * 1.05)")],
         "sample": [("1.05", "1.2")]},
        {"title": "Longer match", "do": "Make it first to 10 instead of 5.",
         "why": "The game ends when a score gets to 5. `or` means either player's score counts.",
         "parts": [{"where": "Change both 5s in this line:", "at": r"on:if left_score ==",
                    "lines": "    if left_score == 10 or right_score == 10:", "says": ["if either player has 10…"]}],
         "checks": [r"left_score\s*(?:==|>=)\s*\d", _was("left_score == 5")],
         "sample": [("left_score == 5 or right_score == 5", "left_score == 10 or right_score == 10")]},
    ],
    "clicker": [
        {"title": "Bigger clicks", "do": "Make each click give more cookies.",
         "why": "`CLICK` is how many cookies one click gives.",
         "parts": [{"where": "Change the 1 in this line:", "at": r"on:^CLICK =",
                    "lines": "CLICK = 5", "says": ["5 cookies a click"]}],
         "checks": [r"^CLICK\s*=", _was("CLICK = 1\n")],
         "sample": [("CLICK = 1\n", "CLICK = 5\n")]},
        {"title": "New prices", "do": "Change what the helpers cost.",
         "why": "`UPGRADES` is a dict: each helper's name, then what it costs.",
         "parts": [{"where": "Change the numbers in this line:", "at": r"on:^UPGRADES =",
                    "lines": "UPGRADES = {\"Spoon\": 5, \"Oven\": 60, \"Robot\": 600}", "says": ["everything half price"]}],
         "checks": [r"^UPGRADES\s*=", _was('UPGRADES = {"Spoon": 10, "Oven": 120, "Robot": 1200}')],
         "sample": [('"Spoon": 10, "Oven": 120, "Robot": 1200', '"Spoon": 5, "Oven": 60, "Robot": 600')]},
        {"title": "A new helper", "do": "Add a 4th helper to buy.",
         "why": "Add it to both dicts: `UPGRADES` says what it costs, `RATES` says how many cookies it makes each second.",
         "parts": [{"where": "Add your helper at the end of these two lines:", "at": r"on:^UPGRADES =",
                    "lines": "UPGRADES = {\"Spoon\": 10, \"Oven\": 120, \"Robot\": 1200, \"Granny\": 50}\nRATES = {\"Spoon\": 1, \"Oven\": 8, \"Robot\": 60, \"Granny\": 3}",
                    "says": ["a Granny costs 50 cookies…", "…and bakes 3 a second"]}],
         "checks": [r"^UPGRADES\s*=\s*\{[^}\n]*:[^}\n]*:[^}\n]*:[^}\n]*:", r"^RATES\s*=\s*\{[^}\n]*:[^}\n]*:[^}\n]*:[^}\n]*:"],
         "sample": [('"Robot": 1200}', '"Robot": 1200, "Granny": 50}'), ('"Robot": 60}', '"Robot": 60, "Granny": 3}')]},
    ],
    "snake": [
        {"title": "Faster snake", "do": "Make the snake faster.",
         "why": "`wait` counts frames, and the snake moves when it gets to 4. A smaller number means it moves more often.",
         "parts": [{"where": "Change the 4 in this line:", "at": r"on:if wait <",
                    "lines": "    if wait < 2:", "says": ["move every 2nd frame"]}],
         "checks": [r"if wait\s*<\s*\d", _was("if wait < 4:")],
         "sample": [("if wait < 4:", "if wait < 2:")]},
        {"title": "New colours", "do": "Give the apple a new colour.",
         "why": "The last word in `rect()` is its colour. You can change the grass in `clear()` too.",
         "parts": [{"where": "Change \"red\" in this line:", "at": r"on:rect\(apple",
                    "lines": "    rect(apple[0] * CELL, apple[1] * CELL, CELL, CELL, \"orange\")", "says": ["an orange apple"]}],
         "checks": [r"rect\(apple", _was('CELL, CELL, "red")')],
         "sample": [('CELL, CELL, "red")', 'CELL, CELL, "orange")')]},
        {"title": "Deadly walls", "do": "Make the walls end the game.",
         "why": "`% COLS` wraps the snake round to the other side. Take it away, then check if the head went off the edge.",
         "parts": [{"where": "Change the `head =` line to:", "at": r"on:^\s+head = ",
                    "lines": "    head = (snake[0][0] + heading[0], snake[0][1] + heading[1])", "says": ["the next square, with no wrapping"]},
                   {"where": "Change `if head in snake:` to:", "at": r"on:if head in snake",
                    "lines": "    if head in snake or not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):",
                    "says": ["if you bit yourself, or went off the edge…"]}],
         "checks": [r"<\s*COLS", _was("% COLS")],
         "sample": [("    head = ((snake[0][0] + heading[0]) % COLS, (snake[0][1] + heading[1]) % ROWS)",
                     "    head = (snake[0][0] + heading[0], snake[0][1] + heading[1])"),
                    ("    if head in snake:", "    if head in snake or not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):")]},
    ],
    "shooter": [
        {"title": "Fire faster", "do": "Make the ship shoot faster.",
         "why": "After a shot, `cooldown` is set to 8 and counts down each frame. You can shoot again at 0.",
         "parts": [{"where": "Change the 8 in this line:", "at": r"on:^            self\.cooldown =",
                    "lines": "            self.cooldown = 4", "says": ["wait 4 frames between shots"]}],
         "checks": [r"self\.cooldown\s*=", _was("self.cooldown = 8\n")],
         "sample": [("self.cooldown = 8\n", "self.cooldown = 4\n")]},
        {"title": "More lives", "do": "Start with 5 lives.",
         "why": "`lives` counts how many hits you have left. Each 🚀 at the top is one life.",
         "parts": [{"where": "Change the 3 in this line:", "at": r"on:^lives =",
                    "lines": "lives = 5", "says": ["start with 5 lives"]}],
         "checks": [r"^lives\s*=", _was("lives = 3\n")],
         "sample": [("lives = 3\n", "lives = 5\n")]},
        {"title": "Double shot", "do": "Shoot two bullets at once.",
         "why": "Each `Bullet` is a new Actor in the `bullets` list. Add two and both fly.",
         "parts": [{"where": "Under this line, add a second bullet:", "at": r"after:bullets\.append\(Bullet",
                    "lines": "            bullets.append(Bullet(self.cx + 12, self.y))", "says": ["another bullet, 12 to the right"]}],
         "checks": [r"bullets\.append[\s\S]*bullets\.append"],
         "sample": [("            bullets.append(Bullet(self.cx - 3, self.y))\n",
                     "            bullets.append(Bullet(self.cx - 3, self.y))\n            bullets.append(Bullet(self.cx + 12, self.y))\n")]},
    ],
    "platformer": [
        {"title": "Super jump", "do": "Make your pal jump higher.",
         "why": "`JUMP` is the push when you jump. Minus means up, so -13 is a bigger jump than -10. `GRAVITY` pulls you down, `SPEED` is how fast you run.",
         "parts": [{"where": "Change the -10 in this line:", "at": r"on:^GRAVITY, JUMP, SPEED",
                    "lines": "GRAVITY, JUMP, SPEED = 0.6, -13, 4", "says": ["a bigger jump"]}],
         "checks": [r"^GRAVITY,\s*JUMP,\s*SPEED\s*=", _was("GRAVITY, JUMP, SPEED = 0.6, -10, 4\n")],
         "sample": [("0.6, -10, 4", "0.6, -13, 4")]},
        {"title": "Rich coins", "do": "Make each coin worth more.",
         "why": "`score += 10` adds 10 points when you grab a coin.",
         "parts": [{"where": "Change the 10 in this line:", "at": r"on:^        score \+=",
                    "lines": "        score += 50", "says": ["50 points a coin"]}],
         "checks": [r"score\s*\+=", _was("score += 10\n")],
         "sample": [("score += 10\n", "score += 50\n")]},
        {"title": "Your level", "do": "Change the level: add coins, spikes or ground.",
         "why": "`LEVEL` is a list of strings. Each letter is one square: `#` ground, `o` coin, `^` spikes, `F` flag.",
         "parts": [{"where": "Change any row of `LEVEL`. This adds coins in the sky:", "at": r"on:^\s+\"\s+\",\s*$",
                    "lines": "    \"      o   o   o   o   o   o                       \",", "says": ["a row of coins high up"]}],
         "checks": [r"^LEVEL\s*=", _was("LEVEL = [\n    \"                                                  \",\n    \"                                                  \",\n    \"                         o o o                    \",\n    \"                        #######          o        \",\n    \"            o o                         ###       \",\n    \"           #####                                  \",\n    \"                       o           ##         o o \",\n    \"     o            #####          ####        #####\",\n    \"    ###                                           \",\n    \"                o                                F\",\n    \"              #####      ^^^              ^^^   ##\",")],
         "sample": [("LEVEL = [\n    \"                                                  \",",
                     "LEVEL = [\n    \"      o   o   o   o   o   o                       \",")]},
    ],
    "breakout": [
        {"title": "More bricks", "do": "Add another row of bricks.",
         "why": "`for row in range(4)` makes 4 rows. Inside it, `for col in range(8)` makes 8 bricks in each row.",
         "parts": [{"where": "Change the 4 in this line:", "at": r"on:for row in range",
                    "lines": "for row in range(5):", "says": ["5 rows of bricks"]}],
         "checks": [r"for row in range\(", _was("for row in range(4):")],
         "sample": [("for row in range(4):", "for row in range(5):")]},
        {"title": "New bricks", "do": "Give the bricks a new colour.",
         "why": "The last word in `rect()` is its colour. Try \"orchid\" or \"#33ccff\".",
         "parts": [{"where": "Change \"tomato\" in this line:", "at": r"on:rect\(b\[0\], b\[1\]",
                    "lines": "            rect(b[0], b[1], 44, 18, \"orchid\")", "says": ["orchid bricks"]}],
         "checks": [r"rect\(b\[0\]", _was('"tomato")')],
         "sample": [('"tomato")', '"orchid")')]},
        {"title": "Faster and faster", "do": "Make the ball a bit faster each time it hits the paddle.",
         "why": "Going up, `ball_vy` is a minus number. Take a little more away and it goes up faster.",
         "parts": [{"where": "Change this line (under the paddle bounce):", "at": r"on:ball_vy = -abs\(ball_vy\)",
                    "lines": "        ball_vy = -abs(ball_vy) - 0.3", "says": ["bounce up, 0.3 faster each time"]}],
         "checks": [r"ball_vy\s*=\s*-abs\(ball_vy\)\s*-\s*\d"],
         "sample": [("ball_vy = -abs(ball_vy)\n", "ball_vy = -abs(ball_vy) - 0.3\n")]},
    ],
    "maze": [
        {"title": "Your maze", "do": "Change the maze: move the walls, the key or the door.",
         "why": "`MAZE` is a list of strings. `#` is a wall, `.` is floor, `k` key, `D` door, `G` goal.",
         "parts": [{"where": "Change any row of `MAZE` (the rows start under this line). This one moves a wall:", "at": r"after:^MAZE = \[",
                    "lines": "    \"#.......#..#\",", "says": ["the wall moved to the right"]}],
         "checks": [r"^MAZE\s*=", _was('MAZE = [\n    "############",\n    "#..........#",\n    "#..####.##.#",\n    "#..#k...#..#",\n    "#..#.##.#.##",\n    "#....##.#DG#",\n    "#.##....#.##",\n    "#....#.....#",\n    "############",\n]')],
         "sample": [('    "#....#.....#",', '    "#.......#..#",')]},
        {"title": "New colours", "do": "Give the walls a new colour.",
         "why": "Walls are drawn with `rect()`. The last word is the colour.",
         "parts": [{"where": "Change \"#4050a0\" in this line:", "at": r"on:rect\(col \* CELL, row \* CELL, CELL, CELL",
                    "lines": "                rect(col * CELL, row * CELL, CELL, CELL, \"teal\")", "says": ["teal walls"]}],
         "checks": [r"rect\(col", _was('"#4050a0"')],
         "sample": [('"#4050a0"', '"teal"')]},
        {"title": "Secret trap", "do": "Add a hidden trap that sends you back to the start.",
         "why": "`here` is the letter you stepped on. A new letter, `t`, can mean a trap. It isn't drawn, so it's a secret!",
         "parts": [{"where": "Put a `t` on a floor square in `MAZE`, like this row:", "at": r"after:^MAZE = \[",
                    "lines": "    \"#....#..t..#\",", "says": ["a trap in the bottom row"]},
                   {"where": "At the end of `on_key()`, add:", "at": "end:on_key",
                    "lines": "    if here == \"t\":\n        x, y = 1, 1\n        sound(\"hit\")",
                    "says": ["if you stepped on a trap…", "…back to the start square", "…ouch"]}],
         "checks": [r"here\s*==\s*\"t\"", r"^\s+\"#[^\"\n]*t"],
         "sample": [('    "#....#.....#",', '    "#....#..t..#",'),
                    ('        sound("win")\n        game_over(steps)\n',
                     '        sound("win")\n        game_over(steps)\n    if here == "t":\n        x, y = 1, 1\n        sound("hit")\n')]},
    ],
}


# What the page gets: everything but the test-only samples.
MISSIONS_VIEW = {k: [{f: v for f, v in m.items() if f != "sample"} for m in ms] for k, ms in MISSIONS.items()}


def mission_sample(key, m):
    code = STARTER_BY_KEY[key]["code"]
    for old, new in m["sample"]:
        code = code.replace(old, new)
    return code


def needs_mission(code, key):
    """True if this game from a starter can't be posted yet: it's still mostly the starter and no 🎯 mission is
    done. A game rewritten into something else is the kid's own already."""
    import difflib
    if key not in MISSIONS or missions_done(code, key):
        return False
    return difflib.SequenceMatcher(None, _plain(code), _plain(STARTER_BY_KEY[key]["code"]), autojunk=False).ratio() > 0.8


def missions_done(code, key):
    """How many of a starter's 🎯 missions this code has done."""
    return sum(checks_pass(code, m["checks"]) for m in MISSIONS.get(key, []))

