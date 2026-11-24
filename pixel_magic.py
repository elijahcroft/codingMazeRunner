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
}
GAP = 5                    # seconds after one trick ends before the next
SUPER_MORE = 1.4           # SUPER magic lasts this much longer
ALL_TITLE = "Grand Master" # for finishing every mission there is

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


def stage(bricks):
    """(how many rides are open, bricks in the one being built, bricks it needs or 0 when all are open)."""
    for n, key in enumerate(RIDE_ORDER):
        if bricks < RIDES[key]["bricks"]:
            return n, bricks, RIDES[key]["bricks"]
        bricks -= RIDES[key]["bricks"]
    return len(RIDE_ORDER), 0, 0
