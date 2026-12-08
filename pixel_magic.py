"""Pixel Pals: 🪄 Magic, 🏷️ titles and the 🎡 Fun Park, all won only by coding.

Finishing every mission of a chapter wins its magic (a trick everyone sees in the Hang out) and its
title (worn on the name tag). Mastering every mission of it (3 stars, Your turn and Fix it) makes the
magic SUPER. Every finish, Your turn and Fix it is also a brick, and the class's bricks build the rides.

pixel_magic.js draws the magic, and pixel_park.js the rides.
"""

# chapter: what its magic is, how it looks in a few words, how long it lasts, and the title that comes with it.
SPELLS = {
    "a": {"icon": "🔦", "name": "Spotlight", "say": "A big light shines on you!", "ms": 6000, "title": "Rising Star"},
    "h": {"icon": "🎈", "name": "Float", "say": "You float up in the air!", "ms": 8000, "title": "Cloud Walker"},
    "b": {"icon": "🦘", "name": "Mega bounce", "say": "You bounce super high!", "ms": 5400, "title": "Loop Hopper"},
    "m": {"icon": "☄️", "name": "Shooting stars", "say": "Stars shoot over you!", "ms": 6000, "title": "Move Maker"},
    "d": {"icon": "🌈", "name": "Rainbow", "say": "You change colours!", "ms": 8000, "title": "Style Icon"},
    "e": {"icon": "🐾", "name": "Pet parade", "say": "Pets run round you!", "ms": 8000, "title": "Pet Trainer"},
    "t": {"icon": "🏔️", "name": "Giant", "say": "You grow giant!", "ms": 8000, "title": "Big Deal"},
    "l": {"icon": "👯", "name": "Copycats", "say": "Copies of you dance!", "ms": 8000, "title": "Number Ninja"},
    "v": {"icon": "💡", "name": "Name in lights", "say": "Your name lights up!", "ms": 8000, "title": "Famous Coder"},
    "w": {"icon": "🤖", "name": "Hologram", "say": "You turn into light!", "ms": 8000, "title": "Brainiac"},
    "r": {"icon": "📦", "name": "Disguise", "say": "You turn into a thing!", "ms": 8000, "title": "Trickster"},
    "k": {"icon": "💥", "name": "Shockwave", "say": "Everyone near you hops!", "ms": 2600, "title": "Button Boss"},
    "c": {"icon": "🌪️", "name": "Tornado", "say": "You spin up a tornado!", "ms": 6500, "title": "Unstoppable"},
    "j": {"icon": "🍕", "name": "Snack rain", "say": "It rains snacks!", "ms": 6500, "title": "Snack Boss"},
    "s": {"icon": "🏆", "name": "Gold statue", "say": "You turn to gold!", "ms": 8000, "title": "High Scorer"},
    "n": {"icon": "🪐", "name": "Planets", "say": "Planets go round you!", "ms": 9000, "title": "Space Coder"},
    "u": {"icon": "🪩", "name": "Dance floor", "say": "Everyone near you dances!", "ms": 8000, "title": "Music Star"},
    "p": {"icon": "🔤", "name": "Letter storm", "say": "Letters fly round you!", "ms": 8000, "title": "Word Wizard"},
    "g": {"icon": "🐉", "name": "Dragon", "say": "A dragon flies over!", "ms": 7000, "title": "Code Legend"},
    "o": {"icon": "⚡", "name": "Lightning", "say": "Lightning flashes all round you!", "ms": 6000, "title": "Logic Boss"},
    "f": {"icon": "🃏", "name": "Card trick", "say": "Cards fly out and spin round you!", "ms": 7000, "title": "Fact Finder"},
    "y": {"icon": "⛲", "name": "Number fountain", "say": "Numbers spray up all round you!", "ms": 7000, "title": "Data Wizard"},
    "z": {"icon": "🧲", "name": "Magnet", "say": "Stars zoom in to you from everywhere!", "ms": 6500, "title": "Super Sleuth"},
    "q": {"icon": "🌠", "name": "Zoom stars", "say": "Stars zoom past you!", "ms": 6000, "title": "Shortcut Pro"},
    "i": {"icon": "🎉", "name": "Balloons", "say": "Balloons float up all round you!", "ms": 7000, "title": "Team Captain"},
    "x": {"icon": "🎆", "name": "Fireworks", "say": "Fireworks burst over you!", "ms": 7000, "title": "Challenge Champ"},
    "fs": {"icon": "💬", "name": "Chatterbox", "say": "Speech bubbles pop out all round you!", "ms": 7000, "title": "Smooth Talker"},
    "wt": {"icon": "🔠", "name": "Word swirl", "say": "Letters swirl round you!", "ms": 7000, "title": "Word Bender"},
    "hp": {"icon": "🧺", "name": "Number spray", "say": "Numbers spray up round you!", "ms": 7000, "title": "Helper Hero"},
    "dv": {"icon": "🎛️", "name": "Balloon party", "say": "Balloons float up round you!", "ms": 7000, "title": "Default Pro"},
    "gr": {"icon": "🟩", "name": "Pixel rain", "say": "Coloured squares rain down round you!", "ms": 7000, "title": "Grid Painter"},
    "op": {"icon": "🛟", "name": "Shield", "say": "A glowing shield keeps you safe!", "ms": 7000, "title": "Safe Coder"},
    "gl": {"icon": "🔄", "name": "Star ring", "say": "Stars race round and round you!", "ms": 7000, "title": "Game Maker"},
    "cl": {"icon": "🐣", "name": "Hatchlings", "say": "Little copies of you hatch out!", "ms": 8000, "title": "Class Act"},
}
GAP = 5                    # seconds after one trick ends before the next
SUPER_MORE = 1.4           # SUPER magic lasts this much longer
ALL_TITLE = "Grand Master" # for finishing every mission there is

# 🍓 Grow berries: one for every finish, Your turn and Fix it. Fed to a pet, they grow it up.
# (how many berries it has eaten, what it's called then, what's new)
PET_GROW = ((0, "Baby", ""), (2, "Kid", "bigger"), (5, "Big", "bigger still"), (9, "Giant", "big enough to ride"), (14, "Legend", "a glow and wings"))
PET_FULL = PET_GROW[-1][0]
PET_RIDE = 3               # from this one on, a pal can ride it


def pet_stage(grown):
    return sum(grown >= need for need, _, _ in PET_GROW) - 1


# 🎡 The Fun Park: what the class builds, in order, and how many bricks each one takes. `x` is where a
# pal stands to get on, and `seats` how many fit. The last one is a show, not a ride.
PARK = "funpark"
RIDES = {
    "carousel": {"icon": "🎠", "name": "Carousel", "bricks": 15, "x": 176, "deep": .3, "seats": 6},
    "wheel": {"icon": "🎡", "name": "Ferris wheel", "bricks": 30, "x": 78, "deep": .12, "seats": 8},
    "tower": {"icon": "🗼", "name": "Drop tower", "bricks": 45, "x": 262, "deep": .16, "seats": 4},
    "coaster": {"icon": "🎢", "name": "Roller coaster", "bricks": 60, "x": 40, "deep": .3, "seats": 8},
    "fireworks": {"icon": "🎆", "name": "Fireworks", "bricks": 75, "x": 226, "deep": .62, "seats": 0},
}
RIDE_ORDER = list(RIDES)
FIREWORKS_GAP = 12
# 🌟 Once all five are open, the class turns them to gold, one at a time.
GOLD = "gold:"
GOLD_BRICKS = 60
BUILDS = RIDE_ORDER + [GOLD + key for key in RIDE_ORDER]


def build_name(build):
    return "Gold " + RIDES[build[len(GOLD):]]["name"] if build.startswith(GOLD) else RIDES[build]["name"]


def stage(bricks):
    """(how many of BUILDS are done, bricks in the one being built, bricks it needs or 0 when all are done)."""
    for n, build in enumerate(BUILDS):
        need = GOLD_BRICKS if build.startswith(GOLD) else RIDES[build]["bricks"]
        if bricks < need:
            return n, bricks, need
        bricks -= need
    return len(BUILDS), 0, 0
