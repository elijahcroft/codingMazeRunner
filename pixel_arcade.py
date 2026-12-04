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

