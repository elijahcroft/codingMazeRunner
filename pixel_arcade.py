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

# Each step: what to do (one sentence), where, the lines to type, what to try after, the checks,
# and the whole program once the step is done (for 🙋 Do this step for me).
STEPS = [
    {"title": "Move your pal", "do": "Make the arrow keys move your pal.",
     "where": "Inside `update()`, in place of `pass`, type:",
     "lines": "    global x\n    if keys.left:\n        x -= 6\n    if keys.right:\n        x += 6",
     "then": "▶ Run, click the game, and press ← and →.",
     "checks": [r"^\s*global\s+x\b", r"keys\.left", r"keys\.right", r"x\s*-=", r"x\s*\+="], "full": _S1},
    {"title": "Add a star", "do": "Put a gold star at the top of the game.",
     "where": "Above `def update():`, add:",
     "lines": "import random\nstar_x = 240\nstar_y = 0",
     "where2": "and at the end of `draw()`:",
     "lines2": "    circle(star_x, star_y, 12, \"gold\")",
     "then": "▶ Run: a star sits at the top.",
     "checks": [r"^import random", r"^star_x\s*=", r"^star_y\s*=", r"circle\(\s*star_x\s*,\s*star_y"], "full": _S2},
    {"title": "Make it fall", "do": "Make the star fall, then start again at the top in a random place.",
     "where": "Change `global x` to `global x, star_x, star_y`. Then at the end of `update()`, add:",
     "lines": "    star_y += 4\n    if star_y > HEIGHT:\n        star_y = 0\n        star_x = random.randint(20, WIDTH - 20)",
     "then": "▶ Run: stars keep falling.",
     "checks": [r"^\s*global[^\n]*\bstar_y\b", r"^\s*global[^\n]*\bstar_x\b", r"star_y\s*\+=", r"random\.randint"], "full": _S3},
    {"title": "Keep score", "do": "Show a score at the top of the game.",
     "where": "Under `star_y = 0` at the top, add:",
     "lines": "score = 0",
     "where2": "Add `, score` to the end of the `global` line. Then at the end of `draw()`, add:",
     "lines2": "    text(f\"Score: {score}\", 10, 10, \"gold\")",
     "then": "▶ Run: Score: 0 shows at the top.",
     "checks": [r"^score\s*=\s*0", r"^\s*global[^\n]*\bscore\b", r"text\([^\n]*score"], "full": _S4},
    {"title": "Catch it", "do": "When your pal touches the star, get a point.",
     "where": "At the end of `update()`, add:",
     "lines": "    if distance(x + 32, y + 32, star_x, star_y) < 40:\n        score += 1\n        sound(\"coin\")\n        star_y = 0\n        star_x = random.randint(20, WIDTH - 20)",
     "then": "▶ Run and catch some stars.",
     "checks": [r"distance\(", r"score\s*\+="], "full": _S4b},
    {"title": "Miss one and it's over", "do": "Make the game end when a star gets past you.",
     "where": "Inside `if star_y > HEIGHT:`, add this as its first line:",
     "lines": "        game_over(score)",
     "then": "▶ Run and miss a star on purpose. Your score goes on the 🏆 table when it's posted.",
     "checks": [r"game_over\(\s*score\s*\)"], "full": _S5},
]


STARTERS = [
    {"key": "steps", "name": "📘 First game, step by step", "about": "New to the Arcade? Start here: 6 small steps, then post it.", "code": STEPS_START},
    {"key": "blank", "name": "🆕 Empty game", "about": "Move your pal with the arrow keys. Build anything from here.", "code": BLANK},
    {"key": "dodge", "name": "☄️ Dodge", "about": "Lists, random and game_over(score).", "code": DODGE},
    {"key": "catch", "name": "⭐ Catch", "about": "The mouse, and a picture() made from code.", "code": CATCH},
    {"key": "snake", "name": "🐍 Snake", "about": "A grid, tuples, a dict and on_key().", "code": SNAKE},
    {"key": "shooter", "name": "🚀 Space Blast", "about": "Classes that extend Actor.", "code": SHOOTER},
    {"key": "platformer", "name": "🧱 Platformer", "about": "A level made of strings, gravity, a scrolling camera.", "code": PLATFORMER},
]
STARTER_BY_KEY = {s["key"]: s for s in STARTERS}

