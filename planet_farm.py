"""
The Rover Farm: a part of Strange Planet with no levels to run out of.

Every student has a field of their own. Their program is one farm day: the
rover drives by compass, as on the planet, and picks and plants as it goes,

    harvest()   plant("berry")   dig()   east(2)   wait()

and asks ripe(), empty(), crop() and look("east"). Each command takes one
tick of battery, and the day ends when the program does or the battery runs
out. Crops sell as they're picked. Coins buy a bigger field, a bigger
battery, more memory (lines of code), new crops and things for the yard.

Nothing is ever lost and no run fails: a weak program earns a little and a
better one earns more, so the reason to learn a loop, an if or a def is the
student's own farm. The same program can run day after day, which is the
point of writing one.

Everything a student can grow, buy or be asked for is in the tables below.
Adding to the farm is adding a row: see "Adding to the farm" in the guide.
"""

import ast
import copy
import datetime
import threading
import zlib

import planet
from cycles import DIRS, BotError, _TooLong
from planet import COMMANDS, COMPASS, MAX_CODE, MAX_PRINTS, Rover, _End, code_lines

# ---- What grows ----------------------------------------------------------------
# days: nights in the ground before it's ripe. pay: coins for picking one.
# cost: coins to unlock it in the shop. alone: only grows with no plant of its
# own kind on the four squares beside it.
CROPS = {
    "berry": {"icon": "🍓", "name": "Glowberry", "days": 1, "pay": 1, "cost": 0,
              "about": "Ripe the very next day."},
    "carrot": {"icon": "🥕", "name": "Moon carrot", "days": 2, "pay": 3, "cost": 30,
               "about": "Ask  ripe()  first, so no battery is wasted."},
    "corn": {"icon": "🌽", "name": "Rocket corn", "days": 1, "pay": 2, "cost": 120,
             "about": "Ripe the next day, like a berry, and pays twice as much."},
    "melon": {"icon": "🍉", "name": "Star melon", "days": 3, "pay": 6, "cost": 300,
              "about": "Slow, but it earns a lot for each tick of battery."},
    "bloom": {"icon": "🌻", "name": "Sun bloom", "days": 1, "pay": 5, "cost": 1200, "alone": True,
              "about": "Only grows with no sun bloom beside it. Plant them like a chess board."},
    "grape": {"icon": "🍇", "name": "Moon grapes", "days": 4, "pay": 14, "cost": 2500, "friends": True,
              "about": "Grows 2 days a night with another grape beside it. Plant them side by side!"},
    "pumpkin": {"icon": "🎃", "name": "Space pumpkin", "days": 3, "pay": 4, "cost": 3000, "giant": True,
                "about": "Ripe pumpkins in a 2×2 or 3×3 square join into a GIANT one overnight. "
                         "Some go bad: dig() them and plant again."},
    "pizza": {"icon": "🍕", "name": "Pizza plant", "days": 4, "pay": 16, "cost": 8000,
              "about": "Yes, it grows pizza."},
    "gem": {"icon": "💎", "name": "Crystal bloom", "days": 6, "pay": 40, "cost": 40000,
            "about": "Worth a lot. Only one crop is worth more."},
    "galaxy": {"icon": "🍍", "name": "Galaxy pineapple", "days": 8, "pay": 150, "cost": 250000,
               "about": "Grown on the far side of the galaxy."},
    "coconut": {"icon": "🥥", "name": "Nebula coconut", "days": 10, "pay": 600, "cost": 1500000,
                "about": "It fell out of a nebula. Nobody knows how."},
    "star": {"icon": "🌟", "name": "Star fruit", "days": 12, "pay": 2500, "cost": 8000000,
             "about": "The best there is: a piece of a real star."},
}
GOLD_PAYS = 5      # and pays this many times over

# ---- Meteors and perfect days: what better code earns -------------------------------
# After the meteor job, space rocks sometimes land in the field at night. A
# rock stops the rover (a loop that drives into one is stuck behind it),
# look() says "rock", and drill("east") cracks it for more than any crop pays.
ROCK = "rock"
SHOWER_ODDS = 8      # and one meteor night in this many brings three
GEM_ODDS = 5         # one rock in this many has a space gem inside
ROCK_PAYS = 3        # a rock pays this many times the best crop the farm has
GEM_PAYS = 5         # and a gem in it, this many times more
# A day with no tick wasted (no bump, nothing picked too early, nothing
# planted twice, no drill at nothing) earns this many percent more.
PERFECT_PAYS = 50
PERFECT_PICKS = 3    # once it picks at least this many

# ---- Pumpkins, water and crop levels ---------------------------------------------------
# A pumpkin that comes ripe goes bad one time in ROT_ODDS (never a golden one).
# Ripe pumpkins filling a 2×2 or 3×3 square join overnight into one giant
# pumpkin, which pays size × size × size pumpkins: 8 for a 2×2, 27 for a 3×3.
GIANT = "giant"      # a giant's cell: ["giant", size, 0, x, y], (x, y) its top-left square
ROTTEN = "rotten"    # a pumpkin gone bad: ["rotten", 0, 0]
ROT_ODDS = 5
# water() on a growing plant makes it grow two days that night. The 💧 tank
# says how many it can water in a day.
# ⭐ A crop's level makes it pay more: level n pays (2 + n) / 2 times as much.
# There's no top level: after these, each costs 4 times the last and needs 2.5 times as many.
LEVEL_PRICE = [50, 200, 800, 3200, 12800, 51200]   # coins for the next level, times the crop's pay
LEVEL_NEEDS = [20, 60, 150, 400, 1000, 2500]       # and that many of it picked, ever


def level_price(at, crop):
    """Coins for a crop's next ⭐ level, from level at (counting from 0)."""
    more = max(0, at - len(LEVEL_PRICE) + 1)
    return LEVEL_PRICE[min(at, len(LEVEL_PRICE) - 1)] * 4 ** more * CROPS[crop]["pay"]


def level_needs(at):
    more = max(0, at - len(LEVEL_NEEDS) + 1)
    return int(LEVEL_NEEDS[min(at, len(LEVEL_NEEDS) - 1)] * 2.5 ** more)

# ---- What coins buy ------------------------------------------------------------
# Each list is the levels in order: the first is what a new farm starts with.
FIELDS = [   # (squares wide, squares tall, coins)
    (3, 1, 0), (3, 2, 15), (4, 3, 60), (5, 4, 240), (6, 5, 900), (7, 6, 5000), (8, 7, 25000), (9, 8, 150000)]
BATTERIES = [   # (ticks in a day, coins)
    (14, 0), (20, 20), (32, 70), (48, 260), (72, 900), (110, 3000), (170, 15000), (260, 60000), (400, 250000)]
MEMORIES = [   # (lines of code the rover remembers, coins)
    (10, 0), (12, 30), (16, 160), (24, 700), (40, 3000), (60, 40000)]
TANKS = [   # (plants water() can water in a day, coins)
    (0, 0), (6, 500), (15, 2500), (30, 9000), (60, 30000), (100, 120000)]
ROVERS = [   # (rovers on the farm, coins): every one after the first runs the 🤖 Helpers code
    (1, 0), (2, 6000), (3, 50000), (4, 250000)]
# Tools: they change the farm's rules a little, each level more.
LUCKS = [   # (one plant in this many grows golden, coins)
    (12, 0), (10, 3000), (8, 20000), (6, 100000), (5, 500000), (4, 2500000)]
MARKETS = [   # (times today's wanted crop pays, coins)
    (2, 0), (3, 8000), (4, 80000), (5, 800000), (6, 5000000)]
MAGNETS = [   # (a meteor lands about one night in this many, coins)
    (3, 0), (2, 15000), (1, 200000)]
DRILLS = [   # (a rock pays this many times the best crop, coins)
    (3, 0), (5, 10000), (8, 120000), (12, 1000000), (20, 6000000)]
# What the 🤖 Helpers code box offers to start with: each helper farms its own row.
HELPER_START = ('# Every helper rover runs this code.\n# rover() says which one: 2, 3 or 4.\n'
                'for i in range(width()):\n    if ripe():\n        harvest()\n    if empty():\n'
                '        plant("berry")\n    if rover() == 2:\n        east()\n    else:\n        west()\n')
# Where each rover starts: yours top left, then bottom left, top right, bottom right.
ROVER_STARTS = (("top", "left"), ("bottom", "left"), ("top", "right"), ("bottom", "right"))
# "needs": the level (counting from 0) -> crops that must have been picked,
# ever, before it can be bought. It's what makes a student grow a crop they'd
# rather skip.
UPGRADES = {
    "field": {"icon": "🌾", "name": "Bigger field", "levels": FIELDS,
              "needs": {6: {"bloom": 40}, 7: {"pumpkin": 300, "gem": 20}}},
    "battery": {"icon": "🔋", "name": "Bigger battery", "levels": BATTERIES, "needs": {8: {"gem": 40}}},
    "memory": {"icon": "🧠", "name": "More memory", "levels": MEMORIES, "needs": {5: {"pizza": 200}}},
    "tank": {"icon": "💧", "name": "Water tank", "levels": TANKS,
             "needs": {1: {"carrot": 20}, 2: {"melon": 40}, 3: {"bloom": 60}, 4: {"pizza": 80}, 5: {"gem": 30}}},
    "rover": {"icon": "🤖", "name": "More rovers", "levels": ROVERS,
              "needs": {1: {"bloom": 30}, 2: {"pumpkin": 100}, 3: {"gem": 30}}},
    "luck": {"icon": "🍀", "name": "Lucky soil", "levels": LUCKS, "tool": True,
             "needs": {3: {"bloom": 300}, 5: {"galaxy": 100}}},
    "market": {"icon": "📈", "name": "Market stall", "levels": MARKETS, "tool": True,
               "needs": {2: {"melon": 300}, 3: {"pizza": 500}, 4: {"coconut": 50}}},
    "magnet": {"icon": "🧲", "name": "Meteor magnet", "levels": MAGNETS, "tool": True},
    "drill": {"icon": "⛏", "name": "Better drill", "levels": DRILLS, "tool": True,
              "needs": {3: {"gem": 100}, 4: {"galaxy": 200}}},
}
CROP_NEEDS = {"pumpkin": {"bloom": 10}, "grape": {"melon": 30}, "galaxy": {"gem": 25},
              "coconut": {"galaxy": 50}, "star": {"coconut": 40}}   # seeds that need other crops picked first

# Things for the yard. They do nothing but look good, and say something when
# clicked ("big" ones are drawn larger). "cost" ones are in the shop. "crate" ones only come out of a 🎁
# crate, which every third order brings. "from" and "until" (month-day) keep
# one in the shop for part of the year only: once bought it stays.
DECOR = [
    {"key": "sign", "icon": "🪧", "name": "Farm sign", "cost": 10, "say": "Welcome to my farm!"},
    {"key": "tree", "icon": "🌳", "name": "Shady tree", "cost": 35, "say": "Rustle rustle."},
    {"key": "scarecrow", "icon": "🧑‍🌾", "name": "Scarecrow", "cost": 80, "say": "No crows today."},
    {"key": "chicken", "icon": "🐔", "name": "Chicken", "cost": 150, "say": "Bok bok!"},
    {"key": "barn", "big": True, "icon": "🏡", "name": "Barn", "cost": 400, "say": "Smells like hay."},
    {"key": "cow", "icon": "🐄", "name": "Space cow", "cost": 900, "say": "Mooooo."},
    {"key": "fountain", "icon": "⛲", "name": "Fountain", "cost": 2000, "say": "Splash!"},
    {"key": "tractor", "icon": "🚜", "name": "Old tractor", "cost": 4500, "say": "Vroom. Putt putt."},
    {"key": "statue", "icon": "🗿", "name": "Stone head", "cost": 10000, "say": "..."},
    {"key": "wheel", "big": True, "icon": "🎡", "name": "Big wheel", "cost": 25000, "say": "Wheee!"},
    {"key": "castle", "big": True, "icon": "🏰", "name": "Castle", "cost": 60000, "say": "Fit for a farm king."},
    {"key": "rocket", "big": True, "icon": "🚀", "name": "Your own rocket", "cost": 150000, "say": "3... 2... 1..."},
    {"key": "planet", "big": True, "icon": "🪐", "name": "Your own planet", "cost": 500000, "say": "It's all yours."},
    {"key": "volcano", "big": True, "icon": "🌋", "name": "Pet volcano", "cost": 800000, "say": "Rumble rumble."},
    {"key": "tower", "big": True, "icon": "🗼", "name": "Space tower", "cost": 1200000, "say": "You can see the whole galaxy."},
    {"key": "stadium", "big": True, "icon": "🏟️", "name": "Rover stadium", "cost": 2000000, "say": "The crowd goes wild!"},
    {"key": "comet", "big": True, "icon": "☄️", "name": "Tame comet", "cost": 3000000, "say": "Whoosh!"},
    {"key": "galaxy", "big": True, "icon": "🌌", "name": "Your own galaxy", "cost": 5000000, "say": "Billions of stars. All yours."},
    {"key": "island", "big": True, "icon": "🏝️", "name": "Your own island", "cost": 10000000, "say": "Sun, sand and rovers."},
    {"key": "fireworks", "big": True, "icon": "🎆", "name": "Fireworks every night", "cost": 25000000, "say": "BOOM! Ooooh."},
    {"key": "turkey", "icon": "🦃", "name": "Turkey", "cost": 120, "say": "Gobble gobble!", "from": "11-01", "until": "11-30"},
    {"key": "snowman", "icon": "⛄", "name": "Snowman", "cost": 200, "say": "Brrr!", "from": "12-01", "until": "01-15"},
    {"key": "xmastree", "icon": "🎄", "name": "Twinkle tree", "cost": 350, "say": "Twinkle twinkle.", "from": "12-01", "until": "01-05"},
    {"key": "heartbush", "icon": "💝", "name": "Heart bush", "cost": 200, "say": "Aww.", "from": "02-01", "until": "02-20"},
    {"key": "clover", "icon": "🍀", "name": "Lucky clover", "cost": 200, "say": "Feeling lucky.", "from": "03-01", "until": "03-20"},
    {"key": "bunny", "icon": "🐇", "name": "Bunny", "cost": 250, "say": "Hop hop.", "from": "03-15", "until": "04-30"},
    {"key": "frog", "icon": "🐸", "name": "Frog", "crate": True, "say": "Ribbit."},
    {"key": "mushroom", "icon": "🍄", "name": "Giant mushroom", "crate": True, "say": "Boing."},
    {"key": "cat", "icon": "🐈", "name": "Farm cat", "crate": True, "say": "Meow."},
    {"key": "dog", "icon": "🐕", "name": "Farm dog", "crate": True, "say": "Woof!"},
    {"key": "rainbow", "big": True, "icon": "🌈", "name": "Rainbow", "crate": True, "say": "Ooooh."},
    {"key": "alien", "icon": "👽", "name": "Friendly alien", "crate": True, "say": "Greetings, farmer."},
    {"key": "dino", "big": True, "icon": "🦖", "name": "Dinosaur", "crate": True, "say": "RAWR!"},
    {"key": "ufo", "big": True, "icon": "🛸", "name": "Parked UFO", "crate": True, "say": "Bzzzzt."},
    {"key": "unicorn", "icon": "🦄", "name": "Unicorn", "crate": True, "say": "Neigh! ✨"},
    {"key": "dragon", "big": True, "icon": "🐉", "name": "Dragon", "crate": True, "say": "It's friendly. Probably."},
]
DECOR_BY_KEY = {d["key"]: d for d in DECOR}

# A title that grows with every coin the farm has ever earned.
TITLES = [(0, "🌱 Sprout"), (60, "🧑‍🌾 Farm Hand"), (400, "🚜 Farmer"), (2500, "🌾 Rancher"),
          (15000, "🏆 Tycoon"), (100000, "👑 Farm Legend"), (750000, "🚀 Space Farmer"),
          (3000000, "🌌 Galaxy Farmer"), (15000000, "🌟 Star Farmer"), (60000000, "♾️ Farmer Forever")]

# 🏅 Goals: always on the board, never in the way. Each pays its prize the day
# it's reached. stat is a count the farm keeps: "picked:<crop>" for a crop ever
# picked, or one of perfects, drills, giants, orders, quotas, day, golden,
# earned or rover_level (counting from 0: 2 is three rovers).
GOALS = [
    {"key": "berry500", "icon": "🍓", "text": "Pick 500 glowberries", "stat": "picked:berry", "need": 500, "prize": 300},
    {"key": "days50", "icon": "📅", "text": "Farm 50 days", "stat": "day", "need": 50, "prize": 200},
    {"key": "carrot100", "icon": "🥕", "text": "Pick 100 moon carrots", "stat": "picked:carrot", "need": 100, "prize": 600},
    {"key": "perfect3", "icon": "💯", "text": "Have 3 perfect days", "stat": "perfects", "need": 3, "prize": 300},
    {"key": "rock10", "icon": "🪨", "text": "Drill 10 rocks", "stat": "drills", "need": 10, "prize": 400},
    {"key": "gold10", "icon": "✨", "text": "Pick 10 golden crops", "stat": "golden", "need": 10, "prize": 800},
    {"key": "order5", "icon": "📦", "text": "Fill 5 orders", "stat": "orders", "need": 5, "prize": 800},
    {"key": "bloom10", "icon": "🌻", "text": "Pick 10 sun blooms", "stat": "picked:bloom", "need": 10, "prize": 500},
    {"key": "melon100", "icon": "🍉", "text": "Pick 100 star melons", "stat": "picked:melon", "need": 100, "prize": 1500},
    {"key": "days200", "icon": "📅", "text": "Farm 200 days", "stat": "day", "need": 200, "prize": 1000},
    {"key": "bloom50", "icon": "🌻", "text": "Pick 50 sun blooms", "stat": "picked:bloom", "need": 50, "prize": 2000},
    {"key": "perfect15", "icon": "💯", "text": "Have 15 perfect days", "stat": "perfects", "need": 15, "prize": 800},
    {"key": "giant1", "icon": "🎃", "text": "Grow a giant pumpkin", "stat": "giants", "need": 1, "prize": 2500},
    {"key": "quota1", "icon": "🗓", "text": "Fill a weekly quota", "stat": "quotas", "need": 1, "prize": 1500},
    {"key": "rock50", "icon": "🪨", "text": "Drill 50 rocks", "stat": "drills", "need": 50, "prize": 4000},
    {"key": "order20", "icon": "📦", "text": "Fill 20 orders", "stat": "orders", "need": 20, "prize": 5000},
    {"key": "bloom200", "icon": "🌻", "text": "Pick 200 sun blooms", "stat": "picked:bloom", "need": 200, "prize": 8000},
    {"key": "pizza100", "icon": "🍕", "text": "Pick 100 pizzas", "stat": "picked:pizza", "need": 100, "prize": 8000},
    {"key": "giant10", "icon": "🎃", "text": "Grow 10 giant pumpkins", "stat": "giants", "need": 10, "prize": 15000},
    {"key": "perfect50", "icon": "💯", "text": "Have 50 perfect days", "stat": "perfects", "need": 50, "prize": 3000},
    {"key": "days500", "icon": "📅", "text": "Farm 500 days", "stat": "day", "need": 500, "prize": 3000},
    {"key": "gem25", "icon": "💎", "text": "Pick 25 crystal blooms", "stat": "picked:gem", "need": 25, "prize": 30000},
    {"key": "quota10", "icon": "🗓", "text": "Fill 10 weekly quotas", "stat": "quotas", "need": 10, "prize": 20000},
    {"key": "earn100k", "icon": "💰", "text": "Earn 100,000 coins", "stat": "earned", "need": 100000, "prize": 5000},
    {"key": "rovers3", "icon": "🤖", "text": "Have 3 rovers", "stat": "rover_level", "need": 2, "prize": 10000},
    {"key": "pumpkin500", "icon": "🎃", "text": "Pick 500 pumpkins", "stat": "picked:pumpkin", "need": 500, "prize": 20000},
    {"key": "giant50", "icon": "🎃", "text": "Grow 50 giant pumpkins", "stat": "giants", "need": 50, "prize": 40000},
    {"key": "galaxy10", "icon": "🍍", "text": "Pick 10 galaxy pineapples", "stat": "picked:galaxy", "need": 10, "prize": 50000},
    {"key": "earn1m", "icon": "💰", "text": "Earn 1,000,000 coins", "stat": "earned", "need": 1000000, "prize": 50000},
    {"key": "rovers4", "icon": "🤖", "text": "Have 4 rovers", "stat": "rover_level", "need": 3, "prize": 50000},
    {"key": "galaxy100", "icon": "🍍", "text": "Pick 100 galaxy pineapples", "stat": "picked:galaxy", "need": 100, "prize": 200000},
    {"key": "earn5m", "icon": "🌌", "text": "Earn 5,000,000 coins", "stat": "earned", "need": 5000000, "prize": 250000},
    {"key": "corn100", "icon": "🌽", "text": "Pick 100 rocket corn", "stat": "picked:corn", "need": 100, "prize": 400},
    {"key": "grape100", "icon": "🍇", "text": "Pick 100 moon grapes", "stat": "picked:grape", "need": 100, "prize": 4000},
    {"key": "coconut10", "icon": "🥥", "text": "Pick 10 nebula coconuts", "stat": "picked:coconut", "need": 10, "prize": 300000},
    {"key": "star10", "icon": "🌟", "text": "Pick 10 star fruit", "stat": "picked:star", "need": 10, "prize": 1000000},
]
# Once a count's last goal above is reached, it gets another twice as big
# (with twice the prize), for ever: there is always a next goal.
LADDERS = {"earned": "Earn {n} coins", "day": "Farm {n} days", "giants": "Grow {n} giant pumpkins",
           "perfects": "Have {n} perfect days", "drills": "Drill {n} rocks", "orders": "Fill {n} orders",
           "quotas": "Fill {n} weekly quotas"}
GOALS_FROM = 5       # the job (counting from 0) the 🏅 Goals board comes with
# 🗓 The weekly quota: one crop the station needs this week, chosen from the
# seeds the farm has picked least of. It can't be swapped, and a new one comes
# each Monday, so one that wasn't filled is simply gone (nothing is lost).
QUOTA_PAYS = 10      # it pays this many times the crops' own pay, and a 🎁 crate

IDLE_DAYS = 25       # days 🔁 Auto runs with nobody touching the page
STUCK_SAME = 2       # days in a row the same code can miss a job before Auto stops and says so
AUTO_FROM = 3        # the job (counting from 0) that brings 🔁 Auto: before it, every job needs new code
CRATE_EVERY = 3      # every third order brings a crate

# ---- Jobs: the first ones teach, one idea each ------------------------------------
# "code" is shown on the card, to type. "done" is checked after every day and
# every buy, against the farm and that day (None after a buy). "goal" is how the
# day's result says how close it came: "need" of "what" ("count" is picked,
# planted or drilled; "crop" counts one crop only; "idea" must be in the code).
# "buy" names the shop thing a shop job wants.

def _picked(day):
    return sum((day or {}).get("picked", {}).values())


def _planted(farm):
    return sum(1 for row in farm["field"] for cell in row if cell)


def _nothing_ripe(farm):
    return not any(cell and cell[0] in CROPS and cell[1] >= CROPS[cell[0]]["days"]
                   for row in farm["field"] for cell in row)


def _day(day, key):
    return (day or {}).get(key, 0)


JOBS = [
    {"key": "run", "title": "Pick your first berry",
     "say": "Your rover is on the first square, and the berry there is ripe. "
            "The code box already says  harvest() . Press ▶ Run a day.",
     "pay": 3, "done": lambda farm, day: _picked(day) >= 1},
    {"key": "drive", "title": "Drive and pick",
     "say": "More berries are ripe. Drive east to each one and pick it. Type this:",
     "code": "east()\nharvest()\neast()\nharvest()\n",
     # Or there's nothing left to pick: a student who picked them all on the
     # first day goes straight on to planting.
     "goal": {"need": 2, "what": "berries picked"},
     "pay": 4, "done": lambda farm, day: _picked(day) >= 2 or _nothing_ripe(farm)
     or (_picked(day) >= 1 and (day or {}).get("moved", 0) >= 1)},
    {"key": "plant", "title": "Plant for tomorrow",
     "say": "The field is empty now. A whole farm day is: pick, plant, drive. "
            "Type this, and the berries will be ripe tomorrow:",
     "code": 'harvest()\nplant("berry")\neast()\nharvest()\nplant("berry")\neast()\nharvest()\nplant("berry")\n',
     "goal": {"need": 3, "what": "squares planted", "count": "planted"},
     "pay": 5, "done": lambda farm, day: day is not None and _planted(farm) >= 3},
    {"key": "again", "title": "They grew!",
     "say": "Run the same code again. That's the trick of a program: write it once, "
            "use it every day. Pick 3 berries in one day.",
     "goal": {"need": 3, "what": "berries picked"},
     "stuck": 'Your code has to pick all 3 berries. On each square:  harvest()  then  plant("berry")  '
              'then  east() . The code from the last job does it.',
     "pay": 5, "done": lambda farm, day: _picked(day) >= 3},
    {"key": "field", "title": "A bigger field",
     "say": "You have coins! Open the 🛒 Shop and buy 🌾 Bigger field. "
            "(🔁 Auto runs your code day after day while you watch.)",
     "buy": ("upgrade", "field"), "pay": 5, "done": lambda farm, day: farm["field_level"] >= 1},
    {"key": "loop", "title": "Teach your rover a loop",
     "say": "Your rover only remembers 10 lines, and the field keeps growing. "
            "A loop says it once and repeats it. Change your code to this:",
     "code": 'for i in range(3):\n    harvest()\n    plant("berry")\n    east()\n',
     "goal": {"need": 3, "what": "picked", "idea": "for"},
     "pay": 10, "done": lambda farm, day: _picked(day) >= 3 and "for" in (day or {}).get("ideas", ())},
    {"key": "battery", "title": "More battery",
     "say": "Two rows need more battery than you have. Open the 🛒 Shop and buy 🔋 Bigger battery.",
     "buy": ("upgrade", "battery"), "pay": 5, "done": lambda farm, day: farm["battery_level"] >= 1},
    {"key": "rows", "title": "Farm both rows",
     "say": "Go along the top row, drive south, and come back along the bottom row. "
            "The new squares are empty, so plant today and pick tomorrow. Pick 6 in one day:",
     "code": 'for i in range(3):\n    harvest()\n    plant("berry")\n    east()\nsouth()\n'
             'for i in range(3):\n    harvest()\n    plant("berry")\n    west()\n',
     "goal": {"need": 6, "what": "picked"},
     "pay": 15, "done": lambda farm, day: _picked(day) >= 6},
    {"key": "carrot", "title": "A new crop",
     "say": "Open the 🛒 Shop and buy 🥕 Moon carrots. Each one pays 3 coins.",
     "buy": ("crop", "carrot"), "pay": 10, "done": lambda farm, day: "carrot" in farm["crops"]},
    {"key": "if", "title": "Only pick what's ripe",
     "say": "Carrots take 2 days. Picking one too early gets nothing and wastes battery. "
            "So ask first:  if ripe():  picks only when it's ready, and  if empty():  "
            "plants only where there's room. Pick a carrot with code like this:",
     "code": 'for i in range(3):\n    if ripe():\n        harvest()\n    if empty():\n        plant("carrot")\n    east()\n',
     "goal": {"need": 1, "what": "carrot picked", "idea": "if", "crop": "carrot"},
     "pay": 20, "done": lambda farm, day: (day or {}).get("picked", {}).get("carrot", 0) >= 1
     and "if" in (day or {}).get("ideas", ())},
    {"key": "memory", "title": "More memory",
     "say": "The next trick takes 12 lines, and your rover remembers 10. "
            "Open the 🛒 Shop and buy 🧠 More memory.",
     "buy": ("upgrade", "memory"), "pay": 5, "done": lambda farm, day: farm["memory_level"] >= 1},
    {"key": "def", "title": "Teach your rover a trick",
     "say": "def gives a name to some lines, so you can use them again and again. "
            "This makes a trick called care, and uses it on every square:",
     "code": 'def care():\n    if ripe():\n        harvest()\n    if empty():\n        plant("carrot")\n'
             'for i in range(3):\n    care()\n    east()\nsouth()\nfor i in range(3):\n    care()\n    west()\n',
     "goal": {"need": 3, "what": "picked", "idea": "def"},
     "pay": 30, "done": lambda farm, day: _picked(day) >= 3 and "def" in (day or {}).get("ideas", ())},
    {"key": "while", "title": "A loop that looks",
     "say": "Your field will get wider. A while loop looks instead of counting, so it works "
            "however wide the field is. This one drives until the fence, then does the last "
            "square. Pick 2 or more on a day that uses while:",
     "code": 'while look("east") != "fence":\n    harvest()\n    plant("berry")\n    east()\n'
             'harvest()\nplant("berry")\n',
     "goal": {"need": 2, "what": "picked", "idea": "while"},
     "pay": 40, "done": lambda farm, day: _picked(day) >= 2 and "while" in (day or {}).get("ideas", ())},
    {"key": "meteor", "title": "A meteor!",
     "say": "A meteor crashed into your field! 🪨 Your rover can't drive through rock, so a loop "
            "that drives east gets stuck. Look first, then drill it. A rock pays more than any crop, "
            "and some have a 💎 inside. Drill the rock:",
     "code": 'while look("east") != "fence":\n    if look("east") == "rock":\n        drill("east")\n'
             '    harvest()\n    plant("berry")\n    east()\nharvest()\nplant("berry")\n',
     "goal": {"need": 1, "what": "rock drilled", "count": "drilled"},
     "pay": 40, "done": lambda farm, day: _day(day, "drilled") >= 1},
    {"key": "perfect", "title": "A perfect day",
     "say": "A tick that does nothing is wasted: a bump, picking too early, planting where "
            "something grows. A day with no wasted ticks is ✨ Perfect, and pays 50% more! "
            "Ask before you act. Pick 3 or more with no wasted ticks:",
     "code": 'def care():\n    if ripe():\n        harvest()\n    if empty():\n        plant("berry")\n'
             'while look("east") != "fence":\n    care()\n    if look("east") == "rock":\n'
             '        drill("east")\n    east()\ncare()\n',
     "goal": {"need": PERFECT_PICKS, "what": "picked", "count": "picked", "perfect": True},
     "pay": 60, "done": lambda farm, day: bool(_day(day, "perfect"))},
    {"key": "bloom", "title": "Sun blooms",
     "say": "Sun blooms pay 5 each and are ripe the next day, but one won't grow with another "
            "sun bloom beside it. Open the 🛒 Shop and buy 🌻 Sun blooms.",
     "buy": ("crop", "bloom"), "pay": 50, "done": lambda farm, day: "bloom" in farm["crops"]},
    {"key": "gap", "title": "Every other square",
     "say": "Leave a gap between sun blooms.  %  is what's left over after dividing, so  "
            "x() % 2  is 1 on squares 1, 3, 5 and 0 on squares 2, 4, 6. Plant only where it's 1, "
            "and pick 2 sun blooms in one day:",
     "code": 'def care():\n    if ripe():\n        harvest()\n    if empty() and x() % 2 == 1:\n'
             '        plant("bloom")\nwhile look("east") != "fence":\n    care()\n'
             '    if look("east") == "rock":\n        drill("east")\n    east()\ncare()\n',
     "goal": {"need": 2, "what": "sun blooms picked", "crop": "bloom"},
     "pay": 100, "done": lambda farm, day: (day or {}).get("picked", {}).get("bloom", 0) >= 2},
]
METEOR_JOB = next(i for i, job in enumerate(JOBS) if job["key"] == "meteor")

# ---- Words -----------------------------------------------------------------------

LOOK_WORDS = {"fence", "empty", "growing", "ripe", ROCK, ROTTEN}
FARM_COMMANDS = ("harvest", "plant", "dig", "drill", "water")
FARM_SENSORS = ("ripe", "empty", "crop", "x", "y", "width", "height", "battery", "coins", "day", "rover")
FARM_WORDS = ('north(), south(), east(), west(), harvest(), plant("berry"), drill("east"), '
              'water(), dig() and wait()')
PLANT_HOW = 'plant() needs a crop in quotes, like  plant("berry")'
PICK = "To pick the plant under the rover, write  harvest()"
SOW = 'To put a plant in the ground, write  plant("berry")'
BREAK = 'To break a rock, write  drill("east")  with the way the rock is'
GUESSES = {
    "pick": PICK, "pickup": PICK, "pick_up": PICK, "collect": PICK, "grab": PICK, "get": PICK,
    "take": PICK, "harvests": PICK, "havest": PICK,
    "seed": SOW, "sow": SOW, "grow": SOW, "plants": SOW, "put": SOW,
    "sell": "Crops sell by themselves as the rover picks them: no command needed.",
    "remove": "To clear a square, write  dig()", "clear": "To clear a square, write  dig()",
    "is_ripe": "Here it's  ripe()", "is_empty": "Here it's  empty()",
    "smash": BREAK, "crack": BREAK, "mine": BREAK, "blast": BREAK, "hit": BREAK, "drills": BREAK,
}


def crop_pay(levels, crop):
    """What one crop pays at the farm's ⭐ level for it."""
    return -(-CROPS[crop]["pay"] * (2 + levels.get(crop, 0)) // 2)


class Turns:
    """Two rovers on one field take a tick each, in turn. Each runs in a
    thread of its own (the interpreter can't pause half way through a line),
    and only the one whose turn it is ever runs: the other waits here."""

    def __init__(self, field, starts):
        self.field, self.cv, self.turn = field, threading.Condition(), 0
        self.state = [[x, y, field.battery] for x, y in starts]
        self.live = [True] * len(starts)

    def wait(self, k):
        with self.cv:
            while self.turn != k:
                self.cv.wait()
        f = self.field
        f.r, (f.x, f.y, f.battery) = k, self.state[k]

    def _hand_on(self, k):
        f = self.field
        self.state[k] = [f.x, f.y, f.battery]
        with self.cv:
            others = [j for j, live in enumerate(self.live) if live and j != k]
            if others:
                self.turn = others[0]
                self.cv.notify_all()
        return bool(others)

    def next(self, k):
        if self._hand_on(k):
            self.wait(k)

    def done(self, k):
        with self.cv:
            self.live[k] = False
        self._hand_on(k)


class Field:
    """One farm day: the field, the rover (or rovers) on it, and the replay."""

    def __init__(self, farm, hot):
        self.w, self.h = FIELDS[farm["field_level"]][:2]
        self.cells = copy.deepcopy(farm["field"])
        self.x = self.y = 1
        self.r = 0             # which rover is acting: 0 yours, 1 the helper
        self.turns = None
        self.t = 0
        self.battery = BATTERIES[farm["battery_level"]][0]
        self.coins, self.days, self.seed, self.hot = farm["coins"], farm["day"], farm["seed"], hot
        self.owned = farm["crops"]
        self.levels = farm["crop_levels"]
        self.tank = TANKS[farm["tank_level"]][0]
        self.hot_pays = MARKETS[farm["market_level"]][0]
        self.gold_odds = LUCKS[farm["luck_level"]][0]
        self.rock_times = DRILLS[farm["drill_level"]][0]
        self.line = None
        self.typed = False     # the planet's rover sets this: nothing here reads it
        self.prints = []
        self.frames = []
        self.end = None
        self.income = 0
        self.picked = {}       # crop -> how many
        self.golden = 0
        self.early = self.nothing = self.full = self.bumps = self.planted = 0
        self.rocked = self.missed = self.drilled = self.gems = 0
        self.watered = self.dry = self.giants = 0

    # What the Rover calls on its world.
    def note(self, line):
        self.prints.append({"t": self.t, "text": line})
        del self.prints[:-MAX_PRINTS]

    def cell(self, x, y):
        return self.cells[y - 1][x - 1]

    def is_ripe(self, cell):
        return bool(cell) and (cell[0] == GIANT or cell[0] in CROPS and cell[1] >= CROPS[cell[0]]["days"])

    def wasted(self):
        """Ticks that did nothing."""
        return self.early + self.nothing + self.full + self.bumps + self.missed + self.dry

    def frame(self, do, **more):
        if self.r:
            more["r"] = self.r
        self.frames.append(dict(more, x=self.x, y=self.y, line=self.line, do=do))
        self.t += 1
        self.battery -= 1
        if self.battery <= 0:
            if not self.r:
                self.end = "flat"
            raise _End()
        if self.turns:
            self.turns.next(self.r)

    def act(self, name, way=None):
        if name == "wait":
            self.frame("wait")
            return
        if name == "drill":
            self.drill(way)
            return
        dr, dc = DIRS[COMPASS[name]]
        x, y = self.x + dc, self.y + dr
        if not (1 <= x <= self.w and 1 <= y <= self.h):
            self.bumps += 1
            self.frame("bump", way=name)
            return
        if self.is_rock(x, y):
            self.bumps += 1
            self.rocked += 1
            self.frame("bump", way=name, rock=True)
            return
        self.x, self.y = x, y
        self.frame("move")

    def is_rock(self, x, y):
        return 1 <= x <= self.w and 1 <= y <= self.h and bool(self.cell(x, y)) \
            and self.cell(x, y)[0] == ROCK

    def drill(self, way):
        """drill(way): the rock on the next square that way cracks, and sells."""
        dr, dc = DIRS[COMPASS[way]]
        x, y = self.x + dc, self.y + dr
        if not self.is_rock(x, y):
            self.missed += 1
            self.frame("nodrill", way=way)
            return
        gem = bool(self.cell(x, y)[2])
        pay = rock_pay(self.owned, self.rock_times) * (GEM_PAYS if gem else 1)
        self.cells[y - 1][x - 1] = None
        self.drilled += 1
        self.gems += gem
        self.income += pay
        self.coins += pay
        self.frame("drill", way=way, at=[x, y], pay=pay, gem=gem)

    def look(self, way):
        dr, dc = DIRS[COMPASS[way]]
        x, y = self.x + dc, self.y + dr
        if not (1 <= x <= self.w and 1 <= y <= self.h):
            return "fence"
        cell = self.cell(x, y)
        return "empty" if not cell else ROCK if cell[0] == ROCK else ROTTEN if cell[0] == ROTTEN \
            else "ripe" if self.is_ripe(cell) else "growing"

    def sense(self, name):
        cell = self.cell(self.x, self.y)
        if name == "ripe":
            return self.is_ripe(cell)
        if name == "empty":
            return not cell
        if name == "crop":
            return ("pumpkin" if cell[0] == GIANT else cell[0]) if cell else "none"
        if name in ("x", "y", "battery", "coins"):
            return getattr(self, name)
        if name == "width":
            return self.w
        if name == "height":
            return self.h
        if name == "day":
            return self.days + 1
        if name == "rover":
            return self.r + 1
        if name == "harvest":
            return self.harvest()
        if name == "water":
            return self.water()
        if name == "dig":
            self.clear(self.x, self.y)
            self.frame("dig")
        return None

    def clear(self, x, y):
        """Empty a square. A giant pumpkin is one thing, so all of it goes."""
        cell = self.cell(x, y)
        if cell and cell[0] == GIANT:
            size, ox, oy = cell[1], cell[3], cell[4]
            for j in range(size):
                for i in range(size):
                    self.cells[oy - 1 + j][ox - 1 + i] = None
        else:
            self.cells[y - 1][x - 1] = None

    def harvest(self):
        cell = self.cell(self.x, self.y)
        if not cell:
            self.nothing += 1
            self.frame("nothing")
        elif cell[0] == ROTTEN:
            # Not wasted: it clears the square for a new pumpkin.
            self.clear(self.x, self.y)
            self.frame("rotten")
        elif cell[0] == GIANT:
            size, ox, oy = cell[1], cell[3], cell[4]
            pay = crop_pay(self.levels, "pumpkin") * size ** 3 * (self.hot_pays if self.hot == "pumpkin" else 1)
            self.clear(self.x, self.y)
            self.picked["pumpkin"] = self.picked.get("pumpkin", 0) + size * size
            self.income += pay
            self.coins += pay
            self.frame("pick", crop="pumpkin", pay=pay, gold=False, giant=[ox, oy, size])
        elif not self.is_ripe(cell):
            self.early += 1
            self.frame("early")
        else:
            crop, gold = cell[0], bool(cell[2])
            pay = crop_pay(self.levels, crop) * (GOLD_PAYS if gold else 1) * (self.hot_pays if crop == self.hot else 1)
            self.cells[self.y - 1][self.x - 1] = None
            self.picked[crop] = self.picked.get(crop, 0) + 1
            self.golden += gold
            self.income += pay
            self.coins += pay
            self.frame("pick", crop=crop, pay=pay, gold=gold)

    def plant(self, crop):
        if self.cell(self.x, self.y):
            self.full += 1
            self.frame("full")
            return
        gold = zlib.crc32(f"{self.seed}:{self.days}:{self.x}:{self.y}".encode()) % self.gold_odds == 0
        self.cells[self.y - 1][self.x - 1] = [crop, 0, int(gold)]
        self.planted += 1
        self.frame("plant", crop=crop, gold=gold)

    def water(self):
        """water(): the plant under the rover grows two days tonight."""
        if not self.tank:
            raise BotError("water() needs a 💧 Water tank. It's in the 🛒 Shop.")
        cell = self.cell(self.x, self.y)
        if self.watered >= self.tank or not cell or cell[0] not in CROPS or self.is_ripe(cell) \
                or (len(cell) > 3 and cell[3]):
            self.dry += 1
            self.frame("dry", empty=self.watered >= self.tank)
            return
        if len(cell) > 3:
            cell[3] = 1
        else:
            cell.append(1)
        self.watered += 1
        self.frame("water")


class Farmer(Rover):
    """A student's program for one farm day."""
    look_words = LOOK_WORDS

    def __init__(self, code, field):
        names = COMMANDS + FARM_COMMANDS + FARM_SENSORS + ("look",)
        super().__init__(code, field, dict.fromkeys(names))

    def eval(self, node, frame):
        # look() compared with a word it never says here: the planet's own
        # check would offer "rock" and "crater".
        if isinstance(node, ast.Compare):
            sides = [node.left] + node.comparators
            if any(isinstance(s, ast.Call) and getattr(s.func, "id", "") == "look" for s in sides):
                for s in sides:
                    if isinstance(s, ast.Constant) and isinstance(s.value, str) and s.value not in LOOK_WORDS:
                        raise BotError(f'look() never gives back "{s.value}" on the farm. It says '
                                       f'"fence", "empty", "growing", "ripe", "rock" or "rotten".')
        return super().eval(node, frame)

    def lookup(self, name, frame):
        if not self.mine(name, frame) and name.lower() in CROPS:
            raise BotError(f'Put quotes round the crop:  plant("{name.lower()}")')
        return super().lookup(name, frame)

    def run_statement(self, node, frame):
        if isinstance(node, ast.FunctionDef) and node.name in FARM_COMMANDS + FARM_SENSORS:
            raise BotError(f"{node.name}() is already one of the rover's farm words. Pick "
                           f"another name, like  def my_{node.name}():")
        super().run_statement(node, frame)

    def call(self, node, frame):
        name = node.func.id if isinstance(node.func, ast.Name) else None
        if name == "plant":
            if len(node.args) != 1:
                raise BotError(PLANT_HOW)
            arg = node.args[0]
            # plant(berry) without quotes is forgiven, as look(east) is.
            crop = arg.id.lower() if isinstance(arg, ast.Name) and arg.id.lower() in CROPS \
                and not self.mine(arg.id, frame) else self.eval(arg, frame)
            if not isinstance(crop, str) or crop.strip().lower() not in CROPS:
                said = f'"{crop}"' if isinstance(crop, str) else repr(crop)
                have = ", ".join(f'"{c}"' for c in self.world.owned)
                raise BotError(f"{said} isn't a crop. You can plant: {have}.")
            crop = crop.strip().lower()
            if crop not in self.world.owned:
                raise BotError(f"You don't have {CROPS[crop]['name'].lower()} seeds yet. "
                               f"Buy them in the 🛒 Shop for {CROPS[crop]['cost']} coins.")
            self.world.plant(crop)
            return None
        if name in GUESSES and name not in self.funcs and name not in self.defs:
            raise BotError(GUESSES[name])
        if name and name not in self.sensors and name not in self.funcs and name not in self.defs \
                and (name in planet.SENSOR_ZONE or name in planet.OWN_COMMANDS):
            raise BotError(f"{name}() is for missions on the planet. On the farm your rover "
                           f"knows {FARM_WORDS}.")
        return super().call(node, frame)


def ideas(tree):
    """The big ideas a program uses, for the jobs and for the teacher."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For):
            found.add("for")
            if any(isinstance(n, (ast.For, ast.While)) for body in node.body for n in ast.walk(body)):
                found.add("nested")
        elif isinstance(node, ast.While):
            found.add("while")
        elif isinstance(node, ast.If):
            found.add("if")
        elif isinstance(node, ast.FunctionDef):
            found.add("def")
        elif isinstance(node, ast.Assign):
            found.add("variable")
    return found


# ---- The farm itself, kept in the student's save ------------------------------------

def new_farm(seed):
    """A farm on its first morning: three ripe berries and the first job."""
    return fill({"coins": 0, "earned": 0, "day": 0, "seed": seed,
                 "field_level": 0, "battery_level": 0, "memory_level": 0,
                 "field": [[["berry", 1, 0] for _ in range(FIELDS[0][0])]],
                 "crops": ["berry"], "decor": [], "code": "harvest()\n",
                 "best": 0, "job": 0, "job_tries": 0, "order": None, "orders": 0,
                 "picked": {}, "golden": 0, "ideas": [], "last": None})


def fill(farm):
    """What a farm saved before the upgrades, goals and quotas didn't have yet."""
    for key, value in (("tank_level", 0), ("rover_level", 0), ("luck_level", 0), ("market_level", 0),
                       ("magnet_level", 0), ("drill_level", 0), ("crop_levels", {}), ("perfects", 0),
                       ("drills", 0), ("giants", 0), ("quotas", 0), ("goals", []), ("quota", None),
                       ("skipped_on", None), ("helper_code", "")):
        farm.setdefault(key, copy.deepcopy(value))
    return farm


def hot_crop(today):
    """The crop the space station wants today: the same for the whole class."""
    keys = list(CROPS)
    return keys[zlib.crc32(f"market:{today}".encode()) % len(keys)]


def in_season(item, today):
    """Is a part-of-the-year thing in the shop today? today is YYYY-MM-DD."""
    if "from" not in item:
        return True
    now, start, end = today[5:], item["from"], item["until"]
    return start <= now <= end if start <= end else now >= start or now <= end


def title(farm):
    return [name for coins, name in TITLES if farm["earned"] >= coins][-1]


def grow(farm):
    """A night passes: everything in the ground is a day older (a day more
    if it was watered, and a day more for a grape beside a grape). A plant
    that has to stand alone waits while one of its own kind is beside it. A
    pumpkin coming ripe may go bad."""
    field = farm["field"]
    shaded = 0
    blocked, friends = set(), set()   # a plant beside one of its own kind
    for y, row in enumerate(field):
        for x, cell in enumerate(row):
            if cell and cell[0] in CROPS and (CROPS[cell[0]].get("alone") or CROPS[cell[0]].get("friends")):
                for dy, dx in DIRS:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < len(field) and 0 <= xx < len(row) and field[yy][xx] \
                            and field[yy][xx][0] == cell[0]:
                        (blocked if CROPS[cell[0]].get("alone") else friends).add((x, y))
    for y, row in enumerate(field):
        for x, cell in enumerate(row):
            if not cell or cell[0] not in CROPS:
                continue
            days, wet = CROPS[cell[0]]["days"], len(cell) > 3 and cell[3]
            if len(cell) > 3:
                cell[3] = 0
            if (x, y) in blocked and cell[1] < days:
                shaded += 1
                continue
            was, cell[1] = cell[1], min(cell[1] + 1 + bool(wet) + ((x, y) in friends), days)
            if CROPS[cell[0]].get("giant") and was < days <= cell[1] and not cell[2] \
                    and zlib.crc32(f"{farm['seed']}:rot:{farm['day']}:{x}:{y}".encode()) % ROT_ODDS == 0:
                row[x] = [ROTTEN, 0, 0]
    return shaded


def join_giants(farm):
    """Ripe pumpkins filling a square join into one giant: 3×3 first, then
    2×2. Returns each new giant as [x, y, size]."""
    field = farm["field"]
    h, w = len(field), len(field[0])
    ripe = lambda c: bool(c) and CROPS.get(c[0], {}).get("giant") and c[1] >= CROPS[c[0]]["days"]
    made = []
    for size in (3, 2):
        for y in range(h - size + 1):
            for x in range(w - size + 1):
                if all(ripe(field[y + j][x + i]) for j in range(size) for i in range(size)):
                    for j in range(size):
                        for i in range(size):
                            field[y + j][x + i] = [GIANT, size, 0, x + 1, y + 1]
                    made.append([x + 1, y + 1, size])
    farm["giants"] += len(made)
    return made


def rock_pay(crops, times=ROCK_PAYS):
    return times * max(CROPS[c]["pay"] for c in crops)


def meteors(farm):
    """Space rocks landing in the night, once the farm has learnt to drill
    them. Never on the rover's square or a golden plant, and never so many
    that a field ignoring them fills up. Returns where they landed."""
    if farm["job"] <= METEOR_JOB or farm["field_level"] < 1:
        return []
    roll = zlib.crc32(f"{farm['seed']}:meteor:{farm['day']}".encode())
    odds = MAGNETS[farm.get("magnet_level", 0)][0]
    if roll % odds:
        return []
    field = farm["field"]
    w, h = len(field[0]), len(field)
    room = max(1, w * h // 5) - sum(1 for row in field for cell in row if cell and cell[0] == ROCK)
    spots = [(x, y) for y in range(h) for x in range(w)
             if (x, y) != (0, 0) and not (field[y][x] and (field[y][x][0] in (ROCK, GIANT) or field[y][x][2]))]
    many = 3 if roll // odds % SHOWER_ODDS == 0 else 1
    landed = []
    for k in range(min(many, room, len(spots))):
        pick = zlib.crc32(f"{farm['seed']}:rock:{farm['day']}:{k}".encode())
        x, y = spots.pop(pick % len(spots))
        field[y][x] = [ROCK, 0, int(pick // 7 % GEM_ODDS == 0)]
        landed.append([x + 1, y + 1])
    return landed


def lesson_rock(farm):
    """The meteor job's own rock, east of where the rover starts, with a gem in it."""
    if farm["job"] == METEOR_JOB and not any(cell and cell[0] == ROCK for row in farm["field"] for cell in row):
        farm["field"][0][1] = [ROCK, 0, 1]


def next_order(farm):
    """An order from the space station: so many of one crop, for a bonus."""
    n = farm["orders"]
    pick = zlib.crc32(f"{farm['seed']}:order:{n}:{farm.get('skips', 0)}".encode())
    crop = farm["crops"][pick % len(farm["crops"])]
    need = max(3, _room(farm, crop) * (1 + pick // 7 % 3) // CROPS[crop]["days"])
    return {"crop": crop, "need": need, "have": 0, "pay": need * crop_pay(farm["crop_levels"], crop) * 2,
            "crate": n % CRATE_EVERY == CRATE_EVERY - 1}


def _room(farm, crop):
    """How many of a crop the field can grow at once: half of it for one that
    grows alone (a chess board)."""
    w, h = FIELDS[farm["field_level"]][:2]
    return (w * h + 1) // 2 if CROPS[crop].get("alone") else w * h


def skip_order(farm, today="2000-01-01"):
    """A different order, for free, once a day: a stuck order shouldn't sit
    there for ever, but a hard one is worth a try. Returns why not, or None.

    The hash can land on the same crop and count twice in a row, which looks
    like the 🔄 button did nothing, so keep looking until the order is really
    different (or give up after a dozen tries)."""
    fill(farm)
    if farm["skipped_on"] == today:
        return "You can swap the order again tomorrow. Today, give it a go!"
    if farm["order"]:
        farm["skipped_on"] = today
        old = (farm["order"]["crop"], farm["order"]["need"])
        for _ in range(12):
            farm["skips"] = farm.get("skips", 0) + 1
            farm["order"] = next_order(farm)
            if (farm["order"]["crop"], farm["order"]["need"]) != old:
                return


def week_of(today):
    year, week, _ = datetime.date.fromisoformat(today).isocalendar()
    return f"{year}-W{week:02d}"


def new_quota(farm, today):
    """This week's quota: the seeds the farm has picked least of (it's what
    a student has been leaving out), enough for a few good days."""
    crop = min(farm["crops"], key=lambda c: (farm["picked"].get(c, 0), -CROPS[c]["pay"]))
    need = max(10, _room(farm, crop) * 2 // CROPS[crop]["days"])
    return {"week": week_of(today), "crop": crop, "need": need, "have": 0, "done": False,
            "pay": need * crop_pay(farm["crop_levels"], crop) * QUOTA_PAYS}


def check_quota(farm, picked, today):
    """A new quota each week once the jobs are done, and a day's crops
    counted towards it. Returns it the day it's filled."""
    if farm["job"] < len(JOBS):
        return None
    quota = farm["quota"]
    if not quota or quota["week"] != week_of(today):
        quota = farm["quota"] = new_quota(farm, today)
    if quota["done"]:
        return None
    quota["have"] = min(quota["need"], quota["have"] + picked.get(quota["crop"], 0))
    if quota["have"] < quota["need"]:
        return None
    quota["done"] = True
    farm["quotas"] += 1
    farm["coins"] += quota["pay"]
    farm["earned"] += quota["pay"]
    return dict(quota, crate=open_crate(farm, f"quota:{quota['week']}"))


def stat(farm, name):
    if name.startswith("picked:"):
        return farm["picked"].get(name[7:], 0)
    return farm[name]


def goal_list(farm):
    """The goals on this farm's board: every one in GOALS, then for each
    ladder the bigger ones it has reached and the next one."""
    out = list(GOALS)
    for name, text in LADDERS.items():
        top = max((g for g in GOALS if g["stat"] == name), key=lambda g: g["need"])
        need, prize = top["need"], top["prize"]
        for _ in range(60):
            need, prize = need * 2, prize * 2
            key = f"{name}:{need}"
            out.append({"key": key, "icon": top["icon"], "text": text.format(n=f"{need:,}"), "stat": name,
                        "need": need, "prize": prize})
            if key not in farm["goals"]:
                break
    return out


def check_goals(farm):
    """Pay every 🏅 goal the farm has just reached (a ladder's next one too)."""
    if farm["job"] < GOALS_FROM:
        return []
    reached = []
    while True:
        new = [g for g in goal_list(farm) if g["key"] not in farm["goals"] and stat(farm, g["stat"]) >= g["need"]]
        if not new:
            return reached
        for goal in new:
            farm["goals"].append(goal["key"])
            farm["coins"] += goal["prize"]
            farm["earned"] += goal["prize"]
            reached.append({"icon": goal["icon"], "text": goal["text"], "prize": goal["prize"]})


def open_crate(farm, why=None):
    """Something for the yard that can't be bought, or coins once they have them all."""
    left = [d for d in DECOR if d.get("crate") and d["key"] not in farm["decor"]]
    if not left:
        coins = 50 * (farm["field_level"] + 1) ** 2
        farm["coins"] += coins
        farm["earned"] += coins
        return {"coins": coins}
    item = left[zlib.crc32(f"{farm['seed']}:crate:{why or farm['orders']}".encode()) % len(left)]
    farm["decor"].append(item["key"])
    return {"key": item["key"], "icon": item["icon"], "name": item["name"]}


def check_jobs(farm, day=None):
    """Pay for every job the farm has just finished, in order. A day counts
    for one job only, so each new idea gets a run of its own."""
    done = []
    while farm["job"] < len(JOBS):
        job = JOBS[farm["job"]]
        if not job["done"](farm, day):
            break
        farm["job"] += 1
        farm["job_tries"] = 0
        farm["same_days"] = 0   # a new job gets its own tries before Auto stops
        farm["coins"] += job["pay"]
        farm["earned"] += job["pay"]
        done.append({"title": job["title"], "pay": job["pay"]})
        if day is not None:
            day = None
    if farm["job"] >= len(JOBS) and not farm["order"]:
        farm["order"] = next_order(farm)
    return done


def check_order(farm, picked):
    """Count a day's crops towards the order. Returns it once it's filled."""
    order = farm["order"]
    if not order:
        return None
    order["have"] = min(order["need"], order["have"] + picked.get(order["crop"], 0))
    if order["have"] < order["need"]:
        return None
    farm["coins"] += order["pay"]
    farm["earned"] += order["pay"]
    filled = dict(order, crate=open_crate(farm) if order["crate"] else None)
    farm["orders"] += 1
    farm["order"] = next_order(farm)
    return filled


def tips(field, error, memory_full, learning=False):
    """One or two plain lines on what would make tomorrow better."""
    out = []
    if error or memory_full:
        return out
    if field.rocked:
        n = field.rocked
        out.append(f"🪨 A rock blocked your rover {n} time{'s' if n > 1 else ''}. Look first, then "
                   f'drill it:  if look("east") == "rock":  then  drill("east")')
    if field.missed and len(out) < 2:
        n = field.missed
        out.append(f"⛏ drill() found no rock {n} time{'s' if n > 1 else ''}. Ask first:  "
                   f'if look("east") == "rock":')
    if field.dry and len(out) < 2:
        n = field.dry
        out.append(f"💧 water() did nothing {n} time{'s' if n > 1 else ''}: the 💧 tank was empty, or the "
                   f"square had nothing growing, or it was watered already. Ask first:  if not ripe():")
    if field.end == "flat" and len(out) < 2:
        out.append(f"🔋 The battery ran out on line {field.line}. Everything picked today still counts. "
                   f"A bigger battery is in the 🛒 Shop.")
    if field.early and len(out) < 2:
        n = field.early
        out.append(f"🌱 {n} plant{'s weren' if n > 1 else ' wasn'}'t ripe yet, and trying to pick "
                   f"{'them' if n > 1 else 'it'} used {n} tick{'s' if n > 1 else ''} of battery. "
                   f"Ask first:  if ripe():")
    if field.full and len(out) < 2:
        n = field.full
        out.append(f"🌱 {n} square{'s' if n > 1 else ''} already had a plant, so plant() did nothing "
                   f"there. Ask first:  if empty():")
    if field.nothing and not field.early and not field.planted and len(out) < 2:
        n = field.nothing
        # Before planting has been taught, point at the berries that are left.
        out.append("There was nothing left to pick on that square. The other berries are "
                   "further east: drive there first with  east()" if learning else
                   f"There was nothing to pick on {n} square{'s' if n > 1 else ''}. "
                   f'Plant there for tomorrow:  plant("berry")')
    if field.bumps - field.rocked >= 4 and len(out) < 2:
        out.append(f"The rover bumped the fence {field.bumps - field.rocked} times. The field is {field.w} wide "
                   f"and {field.h} tall.")
    if not field.frames and not field.prints and not out:
        out.append("The rover didn't do anything today. Give it a command, like  harvest()")
    return out[:2]


def _job_thing(kind, key):
    thing = UPGRADES[key] if kind == "upgrade" else CROPS[key]
    return f"{thing['icon']} {thing['name']}"


def job_note(farm, day, today):
    """How close today came to the job still to do, in one line, and what to
    say when the same code keeps missing it (None when it can't help)."""
    job = JOBS[farm["job"]]
    if job.get("buy"):
        kind, key = job["buy"]
        cost, _ = price(kind, key, farm, today)
        if cost is None:
            return None, None
        if farm["coins"] >= cost:
            line = f"📋 Job: you have the coins! Open the 🛒 Shop and buy {_job_thing(kind, key)}."
            return line, line
        return (f"📋 Job: buy {_job_thing(kind, key)} in the 🛒 Shop. "
                f"It costs 🪙 {cost}, so you need {cost - farm['coins']} more."), None
    goal = job.get("goal")
    if not goal:
        return None, None
    count, crop = goal.get("count", "picked"), goal.get("crop")
    if count == "planted":
        have = _planted(farm)
    elif count == "drilled":
        have = _day(day, "drilled")
    else:
        picked = (day or {}).get("picked", {})
        have = picked.get(crop, 0) if crop else sum(picked.values())
    need, idea = goal["need"], goal.get("idea")
    line = f"📋 Job: {min(have, need)} of {need} {goal['what']}" + ("" if count == "planted" else " today")
    if goal.get("perfect"):
        wasted = _day(day, "wasted")
        line += (f". {wasted} tick{'s' if wasted != 1 else ''} wasted." if wasted else ".")
        line += f" A ✨ Perfect day picks {need} or more and wastes no tick."
    elif have >= need and idea and idea not in (day or {}).get("ideas", ()):
        line += f" ✓, but the job wants  {idea}  in your code."
    elif crop and not have and any(cell and cell[0] == crop and cell[1] < CROPS[crop]["days"]
                                  for row in farm["field"] for cell in row):
        line += f". Your {CROPS[crop]['name'].lower()}s are still growing: run another day."
        return line, None
    else:
        line += "."
    stuck = job.get("stuck") or ("Change your code to the lines in ✍️ Type this, or press "
                                 "✍️ Put this in my code." if job.get("code") else None)
    return line, stuck and f"🔁 Same code, same result: this job needs new code. {stuck}"


def _attempt(run):
    """Run a rover's program: (error, line), both None when it went fine."""
    try:
        run()
    except _End:
        pass
    except _TooLong as e:
        if e.in_loop == "while":
            return ("Your program ran too long. A while loop needs something inside it that "
                    "changes what it asks, like  east()  or  harvest()"), e.line
        return str(e), e.line
    except BotError as e:
        return str(e), e.line or getattr(e, "syntax_line", None)
    except RecursionError:
        return "Your functions call each other too deeply.", None
    return None, None


def helper_tree(tree, line):
    """The helper rover's program: the student's defs (and plain values),
    then  helper() ."""
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) or isinstance(n, ast.Assign)
            and not any(isinstance(m, ast.Call) for m in ast.walk(n.value))]
    call = ast.parse("helper()").body[0]
    ast.increment_lineno(call, line - 1)
    tree.body = keep + [call]


def rover_starts(w, h, n):
    """Where the first n rovers start, as (x, y)."""
    spot = {"top": 1, "bottom": h, "left": 1, "right": w}
    return [(spot[across], spot[down]) for down, across in ROVER_STARTS[:n]]


def run_rovers(field, bots):
    """Your rover and the helpers on one field, a tick each in turn. Your
    rover's trouble is said first, then each helper's."""
    field.turns = Turns(field, rover_starts(field.w, field.h, len(bots)))
    said = [(None, None)] * len(bots)

    crashed = []   # a bug in the game itself, not the student's code: raised again below

    def go(k, bot):
        try:
            field.turns.wait(k)
            said[k] = _attempt(bot.run)
        except Exception as e:
            crashed.append(e)
        finally:
            field.turns.done(k)

    threads = [threading.Thread(target=go, args=(k, bot), daemon=True) for k, bot in enumerate(bots)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    field.r = 0
    if crashed:
        raise crashed[0]
    if said[0][0]:
        return said[0] + ("main",)
    for k, (error, line) in enumerate(said[1:], 2):
        if error:
            return f"🤖 Helper rover {k}: {error}", line, "helper"
    return None, None, None


def run_day(farm, code, stars=0, today="2000-01-01", helper_code=None):
    """Run a program as one farm day, and bank what it earns. Changes farm.

    helper_code is the 🤖 helpers' own program, from their own code box (None
    keeps the one saved). Without one, a  def helper():  in the rover's own
    program is what they run, as it was before they had a box of their own."""
    fill(farm)
    code = str(code)[:MAX_CODE + 1]
    if helper_code is not None:
        farm["helper_code"] = str(helper_code)[:MAX_CODE]
    helper_code = farm["helper_code"] if ROVERS[farm["rover_level"]][0] > 1 else ""
    yesterday = farm["code"]
    lesson_rock(farm)
    hot = hot_crop(today)
    field = Field(farm, hot)
    memory = MEMORIES[farm["memory_level"]][0]
    lines = code_lines(code)
    error = line = farmer = None
    where = "main"           # which code box a mistake is in: "main" or "helper"
    full = lines > memory
    helping = False
    own = bool(helper_code.strip())   # the helpers have code of their own
    if full:
        error = (f"🧠 Your rover remembers {memory} lines, and your program is {lines}. "
                 f"Put the part that repeats in a loop, or buy 🧠 More memory in the 🛒 Shop.")
    elif own and code_lines(helper_code) > memory:
        full, where = True, "helper"
        error = (f"🧠 Your helper rovers remember {memory} lines too, and their program is "
                 f"{code_lines(helper_code)}. Put the part that repeats in a loop.")
    else:
        try:
            farmer = Farmer(code, field)
        except BotError as e:
            error, line = str(e), e.line or getattr(e, "syntax_line", None)
        if farmer and own:
            try:
                Farmer(helper_code, field)
            except BotError as e:
                farmer, where = None, "helper"
                error, line = f"🤖 Helper code: {e}", e.line or getattr(e, "syntax_line", None)
    if farmer:
        many = ROVERS[farm["rover_level"]][0] - 1
        helping = many > 0 and (own or "helper" in farmer.defs)
        if helping and own:
            helpers = [Farmer(helper_code, field) for _ in range(many)]
            error, line, where = run_rovers(field, [farmer] + helpers)
        elif helping:
            helpers = [Farmer(code, field) for _ in range(many)]
            for helper in helpers:
                helper_tree(helper.tree, farmer.defs["helper"])
            error, line, where = run_rovers(field, [farmer] + helpers)
            where = "main" if where else None   # their lines are in the rover's own code
        else:
            error, line = _attempt(farmer.run)
        where = where or "main"
    start = farm["field"]
    used = sorted(ideas(farmer.tree) | (ideas(ast.parse(helper_code)) if farmer and own else set())) \
        if farmer else []
    out = {"error": error, "line": line, "memory_full": full, "frames": field.frames,
           "start": start, "prints": field.prints, "end": "error" if error else field.end or "done",
           "ticks": field.t, "battery": BATTERIES[farm["battery_level"]][0],
           "income": 0, "bonus": 0, "picked": {}, "golden": 0, "hot": hot,
           "say": tips(field, error, full, farm["job"] < 2 and not _nothing_ripe(farm)),
           "jobs": [], "order": None, "counted": False, "stuck": None,
           "ideas": used, "best": False, "shaded": 0, "meteors": [],
           "drilled": 0, "gems": 0, "perfect": 0, "wasted": field.wasted(),
           "helper": helping, "helper_box": helping and own, "error_in": where if error else None,
           "giants": [], "quota": None, "goals": []}
    if farmer and not error and ROVERS[farm["rover_level"]][0] > 1 and not helping and len(out["say"]) < 2:
        out["say"].append("🤖 Your helper rovers are waiting. Open the 🤖 Helpers tab over your code "
                          "and give them a program.")
    farm["code"] = code[:MAX_CODE]
    if farmer:
        farm["ideas"] = sorted(set(farm["ideas"]) | set(used))
    # A day the rover never moved in (the code couldn't be read, or stopped on
    # its first line) isn't used up: nothing happened, so nothing grows.
    if error and not field.frames:
        if farm["job"] < len(JOBS):
            farm["job_tries"] += 1
        return out
    bonus = field.income * stars // 100
    perfect = not error and not field.wasted() and _picked({"picked": field.picked}) >= PERFECT_PICKS
    extra = field.income * PERFECT_PAYS // 100 if perfect else 0
    farm["field"] = field.cells
    farm["coins"] += field.income + bonus + extra
    farm["earned"] += field.income + bonus + extra
    farm["day"] += 1
    farm["golden"] += field.golden
    farm["drills"] += field.drilled
    farm["perfects"] += perfect
    for crop, n in field.picked.items():
        farm["picked"][crop] = farm["picked"].get(crop, 0) + n
    total = field.income + bonus + extra
    out.update(counted=True, income=field.income, bonus=bonus, picked=field.picked,
               golden=field.golden, best=total > farm["best"] and farm["day"] > 1,
               drilled=field.drilled, gems=field.gems, perfect=extra)
    farm["best"] = max(farm["best"], total)
    day = {"picked": field.picked, "ideas": used, "drilled": field.drilled, "perfect": perfect,
           "wasted": field.wasted(), "moved": sum(1 for f in field.frames if f["do"] == "move")}
    before = farm["job"]
    out["jobs"] = check_jobs(farm, day)
    if farm["job"] == before and farm["job"] < len(JOBS):
        farm["job_tries"] += 1
        # The same code day after day can't finish a job that needs new code:
        # say how close it came, and after a few days stop 🔁 Auto and say so.
        same = code.strip() == (yesterday or "").strip()
        farm["same_days"] = farm.get("same_days", 0) + 1 if same else 0
        line, stuck = job_note(farm, day, today)
        # When the stuck line is the job line itself (a buy job with the coins),
        # showing it in both places would just say the same thing twice.
        if line and not (stuck and farm["same_days"] >= STUCK_SAME and stuck == line):
            out["say"].insert(0, line)
        if stuck and farm["same_days"] >= STUCK_SAME:
            out["stuck"] = stuck
    elif farm["job"] != before:   # a job done starts the count again
        farm["same_days"] = 0
    if before >= len(JOBS):
        out["order"] = check_order(farm, field.picked)
        # The same code that never grows the order's crop can't fill it: after a
        # few days, stop 🔁 Auto and say so (a slow crop still growing is fine).
        order = farm["order"]
        if order and not out["order"] and not any(cell and cell[0] == order["crop"]
                                                  for row in farm["field"] for cell in row):
            same = code.strip() == (yesterday or "").strip()
            farm["same_days"] = farm.get("same_days", 0) + 1 if same else 0
            if farm["same_days"] >= STUCK_SAME:
                crop = CROPS[order["crop"]]
                out["stuck"] = (f"🔁 Same code, same result: your code grows no {crop['icon']} {crop['name'].lower()}s "
                                f"for the order. Plant them with  plant(\"{order['crop']}\") , or press 🔄 Different order.")
        else:
            farm["same_days"] = 0
    out["quota"] = check_quota(farm, field.picked, today)
    out["shaded"] = grow(farm)
    out["giants"] = join_giants(farm)
    out["meteors"] = meteors(farm)
    out["goals"] = check_goals(farm)
    if out["shaded"] and len(out["say"]) < 2:
        n = out["shaded"]
        out["say"].append(f"🌻 {n} sun bloom{'s' if n > 1 else ''} didn't grow: one of its own kind is "
                          f"on the square beside it. Leave a gap, like a chess board.")
    return out


def plural(crop):
    name = CROPS[crop]["name"].lower()
    return name[:-1] + "ies" if name.endswith("y") else name + "s"


def needs(kind, key, farm):
    """The crops something needs picked before it can be bought:
    [{"crop", "icon", "have", "need"}], with the ones already done left in."""
    if kind == "upgrade" and key in UPGRADES:
        want = UPGRADES[key].get("needs", {}).get(farm[f"{key}_level"] + 1, {})
    elif kind == "crop":
        want = CROP_NEEDS.get(key, {})
    elif kind == "level" and key in CROPS:
        want = {key: level_needs(farm["crop_levels"].get(key, 0))}
    else:
        want = {}
    return [{"crop": c, "icon": CROPS[c]["icon"], "have": min(n, farm["picked"].get(c, 0)), "need": n}
            for c, n in want.items()]


def price(kind, key, farm, today):
    """What something costs this farm now, or why it can't be bought."""
    if kind == "upgrade" and key in UPGRADES:
        levels, at = UPGRADES[key]["levels"], farm[f"{key}_level"]
        return (levels[at + 1][-1], None) if at + 1 < len(levels) else (None, "That's as big as it gets!")
    if kind == "crop" and key in CROPS:
        return (None, "You already have those seeds.") if key in farm["crops"] else (CROPS[key]["cost"], None)
    if kind == "level" and key in CROPS:
        at = farm["crop_levels"].get(key, 0)
        if key not in farm["crops"]:
            return None, "Buy the seeds first."
        return level_price(at, key), None
    if kind == "decor" and key in DECOR_BY_KEY:
        item = DECOR_BY_KEY[key]
        if key in farm["decor"]:
            return None, "You already have that."
        if "cost" not in item:
            return None, "That only comes out of a 🎁 crate."
        if not in_season(item, today):
            return None, "That isn't in the shop today."
        return item["cost"], None
    return None, "The shop doesn't have that."


def buy(farm, kind, key, today="2000-01-01"):
    """Spend coins. Returns {"error"} or what was bought and the jobs it finished."""
    fill(farm)
    cost, why = price(kind, key, farm, today)
    if cost is None:
        return {"error": why}
    short = [n for n in needs(kind, key, farm) if n["have"] < n["need"]]
    if short:
        return {"error": "First pick " + " and ".join(
            f"{n['need'] - n['have']} more {n['icon']} {plural(n['crop'])}" for n in short) + "."}
    if farm["coins"] < cost:
        return {"error": f"That costs {cost} coins, and you have {farm['coins']}. "
                         f"Run a few more days!"}
    farm["coins"] -= cost
    if kind == "level":
        farm["crop_levels"][key] = farm["crop_levels"].get(key, 0) + 1
        return {"bought": f"⭐ {CROPS[key]['name']} level {farm['crop_levels'][key] + 1}", "jobs": []}
    if kind == "upgrade":
        farm[f"{key}_level"] += 1
        if key == "field":
            # The same plants, in a bigger field: the new squares are empty.
            w, h = FIELDS[farm["field_level"]][:2]
            old = farm["field"]
            farm["field"] = [[old[y][x] if y < len(old) and x < len(old[y]) else None
                              for x in range(w)] for y in range(h)]
        name = UPGRADES[key]["name"]
    elif kind == "crop":
        farm["crops"].append(key)
        name = CROPS[key]["name"]
    else:
        farm["decor"].append(key)
        name = DECOR_BY_KEY[key]["name"]
    return {"bought": name, "jobs": check_jobs(farm)}


def shop(farm, today):
    """Everything in the shop, with what this farm has and can afford."""
    coins = farm["coins"]
    upgrades = []
    sizes = {"field": lambda lv: f"{lv[0]} by {lv[1]}", "battery": lambda lv: f"{lv[0]} ticks",
             "memory": lambda lv: f"{lv[0]} lines", "tank": lambda lv: f"waters {lv[0]} a day",
             "rover": lambda lv: f"{lv[0]} rover{'s' if lv[0] > 1 else ''}",
             "luck": lambda lv: f"1 plant in {lv[0]} golden", "market": lambda lv: f"wanted crop pays {lv[0]}×",
             "magnet": lambda lv: "a meteor every night" if lv[0] == 1 else f"a meteor 1 night in {lv[0]}",
             "drill": lambda lv: f"rocks pay {lv[0]}× your best crop"}
    ready = lambda kind, key: all(n["have"] >= n["need"] for n in needs(kind, key, farm))
    for key, up in UPGRADES.items():
        levels, at = up["levels"], farm[f"{key}_level"]
        nxt = levels[at + 1] if at + 1 < len(levels) else None
        size = sizes[key]
        upgrades.append({"key": key, "icon": up["icon"], "name": up["name"], "now": size(levels[at]),
                         "tool": bool(up.get("tool")),
                         "next": nxt and size(nxt), "cost": nxt and nxt[-1], "needs": needs("upgrade", key, farm),
                         "can": bool(nxt) and coins >= nxt[-1] and ready("upgrade", key)})
    crops = [{"key": key, "icon": c["icon"], "name": c["name"], "days": c["days"],
              "pay": crop_pay(farm["crop_levels"], key), "about": c["about"], "cost": c["cost"],
              "have": key in farm["crops"], "needs": [] if key in farm["crops"] else needs("crop", key, farm),
              "can": key not in farm["crops"] and coins >= c["cost"] and ready("crop", key)}
             for key, c in CROPS.items()]
    levels = []
    for key in farm["crops"]:
        at = farm["crop_levels"].get(key, 0)
        cost = level_price(at, key)
        levels.append({"key": key, "icon": CROPS[key]["icon"], "name": CROPS[key]["name"], "level": at + 1,
                       "pay": crop_pay(farm["crop_levels"], key), "next": crop_pay({key: at + 1}, key),
                       "cost": cost, "needs": needs("level", key, farm),
                       "can": coins >= cost and ready("level", key)})
    decor = [{"key": d["key"], "icon": d["icon"], "name": d["name"], "cost": d.get("cost"),
              "have": d["key"] in farm["decor"], "crate": bool(d.get("crate")),
              "until": d.get("until") if "cost" in d else None,
              "can": d["key"] not in farm["decor"] and "cost" in d and coins >= d["cost"]}
             for d in DECOR if d["key"] in farm["decor"] or d.get("crate") or in_season(d, today)]
    return {"upgrades": upgrades, "crops": crops, "levels": levels, "decor": decor}


def yard(farm):
    """What anyone may see of a farm: the field and the things round it."""
    w, h = FIELDS[farm["field_level"]][:2]
    return {"w": w, "h": h, "field": farm["field"], "title": title(farm), "day": farm["day"],
            "rovers": ROVERS[farm.get("rover_level", 0)][0],
            "decor": [{"key": k, "icon": DECOR_BY_KEY[k]["icon"], "name": DECOR_BY_KEY[k]["name"],
                       "say": DECOR_BY_KEY[k]["say"], "big": bool(DECOR_BY_KEY[k].get("big"))}
                      for k in farm["decor"] if k in DECOR_BY_KEY]}


def view(farm, stars=0, today="2000-01-01"):
    """Everything the student's page shows."""
    fill(farm)
    lesson_rock(farm)
    if farm["job"] >= len(JOBS) and (not farm["quota"] or farm["quota"]["week"] != week_of(today)):
        farm["quota"] = new_quota(farm, today)
    job = JOBS[farm["job"]] if farm["job"] < len(JOBS) else None
    order = farm["order"]
    hot = hot_crop(today)
    nxt = FIELDS[farm["field_level"] + 1] if farm["field_level"] + 1 < len(FIELDS) else None
    out = dict(yard(farm), coins=farm["coins"], earned=farm["earned"], best=farm["best"],
               code=farm["code"], helper_code=farm["helper_code"], helper_start=HELPER_START,
               battery=BATTERIES[farm["battery_level"]][0],
               memory=MEMORIES[farm["memory_level"]][0], crops=farm["crops"],
               stars=stars, golden=farm["golden"], orders=farm["orders"],
               hot={"key": hot, "icon": CROPS[hot]["icon"], "name": CROPS[hot]["name"],
                    "have": hot in farm["crops"], "times": MARKETS[farm["market_level"]][0]},
               next_field=nxt and {"w": nxt[0], "h": nxt[1], "cost": nxt[2]},
               shop=shop(farm, today), idle_days=IDLE_DAYS,
               icons={key: c["icon"] for key, c in CROPS.items()},
               days={key: c["days"] for key, c in CROPS.items()})
    out["job"] = job and {"n": farm["job"] + 1, "of": len(JOBS), "title": job["title"], "say": job["say"],
                          "code": job.get("code"), "pay": job["pay"], "auto": farm["job"] >= AUTO_FROM,
                          "give": bool(job.get("code")) and farm["job_tries"] >= 2}
    out["order"] = order and dict(order, icon=CROPS[order["crop"]]["icon"],
                                  name=CROPS[order["crop"]]["name"], swap=farm["skipped_on"] != today)
    quota = farm["quota"]
    out["quota"] = quota and dict(quota, icon=CROPS[quota["crop"]]["icon"], name=CROPS[quota["crop"]]["name"])
    out["goals"] = None if farm["job"] < GOALS_FROM else [
        dict(goal, have=min(goal["need"], stat(farm, goal["stat"])), done=goal["key"] in farm["goals"])
        for goal in goal_list(farm)]
    out["tank"] = TANKS[farm["tank_level"]][0]
    out["next_up"] = None if farm["job"] < GOALS_FROM else next_up(out["shop"], farm["coins"])
    return out


def next_up(shop, coins):
    """The cheapest thing in the shop this farm can't buy yet, so there's
    always something to work towards (yard things only once nothing else is left)."""
    def short(g):
        return any(n["have"] < n["need"] for n in g.get("needs", ()))
    things = [(g["cost"], g["icon"], f"{g['name']}: {g['next']}", g) for g in shop["upgrades"] if g["next"]] \
        + [(g["cost"], g["icon"], f"{g['name']} seeds", g) for g in shop["crops"] if not g["have"]] \
        + [(g["cost"], g["icon"], f"{g['name']} ⭐ {g['level'] + 1}", g) for g in shop["levels"]]
    left = [t for t in things if t[0] > coins or short(t[3])]
    if not left:
        left = [(g["cost"], g["icon"], g["name"], g) for g in shop["decor"]
                if g["cost"] and not g["have"] and g["cost"] > coins]
    if not left:
        return None
    cost, icon, name, g = min(left, key=lambda t: t[0])
    return {"icon": icon, "name": name, "cost": cost, "needs": g.get("needs", [])}
