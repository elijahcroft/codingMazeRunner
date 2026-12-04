"""🏝️ My island: each student's own island, where their house stands.

It starts as a little sandbar and grows wider (SIZES), one screen at a time. Students buy
pieces for it (PARTS): each stands on a spot of its own kind ("small" or "big") along the
back of the island, so it always looks tidy. A piece can be painted, flipped, moved or put
away, and most can be bought again. The island's sand, grass, sea and sky can be changed
(LOOKS), free, with the special ones opening at island levels. 🎯 Island goals pay coins. Some pieces are homes for creatures
(HABITATS). Every mission finished for the first time washes a 🐚 shell up on the beach,
and a shell opens into a creature for one of the student's habitats (CREATURES), now and
then a ⭐ golden one. The 🏆 trophy pier shows the badges the student picks.
Drawn in pixel_island.js; run by server.py (island_*).
"""

PLACE_W = 320
# What each size costs to grow to: size 1 is the sandbar everyone starts with.
SIZES = {1: 0, 2: 120, 3: 250, 4: 450, 5: 700, 6: 1000}
MAX_SIZE = max(SIZES)
# Where things stand on each screen, from its left: the first screen has the house (HOUSE_X
# is its door) and the 🛶 dock at the far left (DOCK_X), so it has fewer spots.
HOUSE_X, DOCK_X = 92, 20
FIRST_SPOTS = [(190, "small"), (268, "big")]
MORE_SPOTS = [(40, "small"), (120, "big"), (200, "small"), (280, "big")]


def spots(size):
    """Every spot on an island of this size, as [x along the island, kind]."""
    out = [[x, kind] for x, kind in FIRST_SPOTS]
    for screen in range(1, size):
        out += [[screen * PLACE_W + x, kind] for x, kind in MORE_SPOTS]
    return out


# The pieces. "habitat" ones are homes for creatures; "needs" is a piece to own first;
# "legend" is on the 👑 shelf; "level" is the island level it opens at. Homes for creatures,
# legends and "one" pieces are one each (one_only); the rest can be bought again.
PARTS = {
    "palm": {"name": "Palm trees", "icon": "🌴", "spot": "small", "price": 30},
    "flowers": {"name": "Flower patch", "icon": "🌷", "spot": "small", "price": 30},
    "trophies": {"name": "Trophy pier", "icon": "🏆", "spot": "big", "price": 40, "one": True},
    "sandcastle": {"name": "Sand castle", "icon": "🏰", "spot": "small", "price": 50},
    "campfire": {"name": "Campfire", "icon": "🔥", "spot": "small", "price": 60},
    "hammock": {"name": "Hammock", "icon": "🏖️", "spot": "small", "price": 70},
    "forest": {"name": "Little forest", "icon": "🌲", "spot": "big", "price": 90},
    "waterfall": {"name": "Waterfall", "icon": "💦", "spot": "big", "price": 140},
    "balloon": {"name": "Hot-air balloon", "icon": "🎈", "spot": "small", "price": 150},
    "windmill": {"name": "Windmill", "icon": "🌬️", "spot": "big", "price": 160},
    "lighthouse": {"name": "Lighthouse", "icon": "🗼", "spot": "big", "price": 220},
    "volcano": {"name": "Volcano", "icon": "🌋", "spot": "big", "price": 260},
    "bench": {"name": "Bench", "icon": "🪑", "spot": "small", "price": 25},
    "lantern": {"name": "Lanterns", "icon": "🏮", "spot": "small", "price": 30},
    "umbrella": {"name": "Beach umbrella", "icon": "⛱️", "spot": "small", "price": 35},
    "mushrooms": {"name": "Mushrooms", "icon": "🍄", "spot": "small", "price": 35},
    "snowman": {"name": "Snowman", "icon": "⛄", "spot": "small", "price": 45},
    "tent": {"name": "Tent", "icon": "⛺", "spot": "small", "price": 55},
    "blossom": {"name": "Blossom tree", "icon": "🌸", "spot": "small", "price": 60},
    "slide": {"name": "Slide", "icon": "🛝", "spot": "small", "price": 70},
    "icecream": {"name": "Ice cream stand", "icon": "🍦", "spot": "small", "price": 80},
    "fountain": {"name": "Fountain", "icon": "⛲", "spot": "small", "price": 90},
    "chest": {"name": "Treasure chest", "icon": "💰", "spot": "small", "price": 110},
    "cake": {"name": "Giant cake", "icon": "🎂", "spot": "small", "price": 120},
    "statue": {"name": "Unicorn statue", "icon": "🦄", "spot": "small", "price": 180, "level": 4},
    "pond": {"name": "Lily pond", "icon": "🪷", "spot": "big", "price": 85},
    "hearts": {"name": "Heart arch", "icon": "💖", "spot": "big", "price": 120},
    "dino": {"name": "Dino bones", "icon": "🦕", "spot": "big", "price": 170},
    "ship": {"name": "Pirate ship", "icon": "🏴‍☠️", "spot": "big", "price": 240},
    "carousel": {"name": "Carousel", "icon": "🎠", "spot": "big", "price": 260, "level": 4},
    "ferris": {"name": "Ferris wheel", "icon": "🎡", "spot": "big", "price": 300, "level": 5},
    "rocket": {"name": "Rocket", "icon": "🚀", "spot": "big", "price": 320, "level": 6},
    "fairy": {"name": "Fairy castle", "icon": "👑", "spot": "big", "price": 360, "level": 6},
    "rainbow": {"name": "Rainbow arch", "icon": "🌈", "spot": "big", "price": 700, "legend": True},
    "crystal": {"name": "Crystal tower", "icon": "💎", "spot": "big", "price": 750, "legend": True, "level": 7},
    "dragon": {"name": "Sleeping dragon", "icon": "🐉", "spot": "big", "price": 900, "legend": True, "level": 8},
    # 🐾 Homes for creatures
    "pool": {"name": "Tide pool", "icon": "🪸", "spot": "small", "price": 80, "habitat": "sea"},
    "meadow": {"name": "Meadow", "icon": "🌼", "spot": "big", "price": 100, "habitat": "land"},
    "nest": {"name": "Nest tree", "icon": "🪺", "spot": "big", "price": 120, "habitat": "sky"},
    "lava": {"name": "Lava spring", "icon": "♨️", "spot": "small", "price": 200, "habitat": "fire", "needs": "volcano"},
    "garden": {"name": "Butterfly garden", "icon": "🌺", "spot": "big", "price": 110, "habitat": "bug"},
}


def one_only(key):
    """A piece a student can have only one of: a home for creatures, a legend, or a "one"."""
    part = PARTS[key]
    return bool(part.get("habitat") or part.get("legend") or part.get("one"))


# 🖌️ A piece can be painted (0 is how it came: the same eight as home furniture, pixel.FURN_PAINTS) and flipped.
PART_PAINTS = 8
HABITATS = {"sea": {"name": "Sea friends", "part": "pool"}, "land": {"name": "Meadow friends", "part": "meadow"},
            "sky": {"name": "Bird friends", "part": "nest"}, "fire": {"name": "Fire friends", "part": "lava"},
            "bug": {"name": "Bug friends", "part": "garden"}}
HABITAT_SHOWN = 6          # how many creatures a habitat shows at once (golden ones first)
# Each creature: (emoji, name, habitat, weight). A bigger weight comes out of a shell more often.
CREATURES = {
    "crab": ("🦀", "Crab", "sea", 30), "fish": ("🐠", "Clownfish", "sea", 28), "jelly": ("🪼", "Jellyfish", "sea", 18),
    "octopus": ("🐙", "Octopus", "sea", 12), "turtle": ("🐢", "Sea turtle", "sea", 8), "seal": ("🦭", "Seal", "sea", 4),
    "bunny": ("🐰", "Bunny", "land", 30), "hedgehog": ("🦔", "Hedgehog", "land", 24), "fox": ("🦊", "Fox", "land", 16),
    "deer": ("🦌", "Deer", "land", 14), "panda": ("🐼", "Panda", "land", 10), "unicorn": ("🦄", "Unicorn", "land", 6),
    "chick": ("🐥", "Chick", "sky", 30), "owl": ("🦉", "Owl", "sky", 22), "parrot": ("🦜", "Parrot", "sky", 18),
    "flamingo": ("🦩", "Flamingo", "sky", 14), "peacock": ("🦚", "Peacock", "sky", 10), "swan": ("🦢", "Swan", "sky", 6),
    "dragonling": ("🐲", "Baby dragon", "fire", 30), "salamander": ("🦎", "Salamander", "fire", 25), "lavasnail": ("🐌", "Lava snail", "fire", 20),
    "croc": ("🐊", "Magma croc", "fire", 12), "rex": ("🦖", "Lava rex", "fire", 9), "elder": ("🐉", "Elder dragon", "fire", 4),
    "ladybug": ("🐞", "Ladybug", "bug", 30), "bee": ("🐝", "Bumblebee", "bug", 26), "caterpillar": ("🐛", "Caterpillar", "bug", 20),
    "butterfly": ("🦋", "Butterfly", "bug", 14), "cricket": ("🦗", "Cricket", "bug", 7), "beetle": ("🪲", "Beetle", "bug", 4),
}
# 🎁 A first shell with no home for its creature yet builds this one free, so a shell never just says no.
STARTER_HOME = "pool"
# 🎨 The house's paint, free to change: each colour is [main, shade]. The first of each is how it starts.
HOUSE_WALLS = {"cream": ["#fff4dc", "#ecdcbc"], "pink": ["#ffdce8", "#f5bfd3"], "sky": ["#d3e9f8", "#b4d4ee"], "mint": ["#d8f3e6", "#b9e3cf"],
               "lemon": ["#fff3b0", "#f1dc84"], "lilac": ["#e6dcff", "#cdbdf3"], "peach": ["#ffe0c8", "#f5c29e"], "wood": ["#d9a86c", "#bf8d55"],
               "stone": ["#d6d2de", "#bab4c6"], "night": ["#3d4a7a", "#2f3a66"]}
HOUSE_ROOFS = {"coral": ["#e8735c", "#f08a72"], "red": ["#d84a55", "#e86a72"], "blue": ["#4d84d8", "#6b9be3"], "green": ["#4f9a6a", "#68b182"],
               "purple": ["#8a5cc8", "#a27ad6"], "gold": ["#e9b23a", "#f5c95a"], "pink": ["#ff6f9f", "#ff8fb3"], "teal": ["#2f9e9a", "#4fb8b2"],
               "brown": ["#8a5f3c", "#a9744f"], "black": ["#3d3550", "#554b6b"]}
HOUSE_DOORS = {"wood": ["#8a5f3c", "#b5794a"], "red": ["#a8323c", "#d84a55"], "pink": ["#d6588a", "#ff8fb3"], "blue": ["#2f5fa8", "#4d84d8"],
               "green": ["#3d7d52", "#4f9a6a"], "yellow": ["#c99a20", "#ffd93b"], "purple": ["#6a44a8", "#8a5cc8"], "white": ["#c9c4d6", "#fffdf6"],
               "black": ["#1b1530", "#3d3550"]}
HOUSE_PAINTS = {"wall": HOUSE_WALLS, "roof": HOUSE_ROOFS, "door": HOUSE_DOORS}

# 🎨 How the island itself looks: its sky, sea, sand and grass, free to change. The first of each
# is how it starts. "level" is the island level a look opens at (LEVELS); the rest are open at once,
# pink ones too. "c" is its colours (pixel_island.js says which is which); the other keys draw extras.
LOOKS = {
    "sky": {  # c: top, middle, at the sea
        "day": {"name": "Blue sky", "c": ["#5fb6ea", "#9fd8f2", "#e4f6f6"]},
        "pink": {"name": "Pink sky", "c": ["#ff8fc0", "#ffc4de", "#fff0f6"]},
        "sunset": {"name": "Sunset", "c": ["#7a6bd6", "#ff9c8a", "#ffe0a8"]},
        "lilac": {"name": "Lilac sky", "c": ["#a48ee8", "#cdbdf8", "#f2ecff"]},
        "mint": {"name": "Mint sky", "c": ["#5ccfb8", "#a6ecd9", "#eafff6"]},
        "gold": {"name": "Golden sky", "c": ["#f5b340", "#ffd98a", "#fff6d8"], "level": 2},
        "night": {"name": "Starry night", "c": ["#141a44", "#27306a", "#4a4f8f"], "night": True, "level": 4},
        "rainbow": {"name": "Rainbow sky", "c": ["#8fd3ff", "#d8c8ff", "#ffe0ee"], "rainbow": True, "level": 6},
        "aurora": {"name": "Northern lights", "c": ["#0e1638", "#1d3a5c", "#2f5a6a"], "night": True, "aurora": True, "level": 8},
    },
    "sea": {  # c: top, middle, deep, shallows, waves
        "blue": {"name": "Blue sea", "c": ["#6cc6e6", "#45abd8", "#2a7fb8", "#7fdbe0", "#bfe9f6"]},
        "lagoon": {"name": "Lagoon", "c": ["#7fe3d8", "#4fcfc4", "#2a9fa8", "#a8f0e4", "#d8fbf6"]},
        "pink": {"name": "Pink sea", "c": ["#ffb3d1", "#ff8fbd", "#e0679e", "#ffd1e4", "#ffe6f0"]},
        "purple": {"name": "Purple sea", "c": ["#b9a4f0", "#9a80e0", "#6c52c0", "#d6c9ff", "#ebe4ff"]},
        "mint": {"name": "Mint sea", "c": ["#a6ecc8", "#7cd9ae", "#4fb08a", "#c8f5dd", "#e6fff0"]},
        "deep": {"name": "Deep blue", "c": ["#3f6fb8", "#2a4f9a", "#1a3270", "#5a90c8", "#8fb4e0"]},
        "gold": {"name": "Golden sea", "c": ["#ffe08a", "#f5c24a", "#d99a2a", "#fff0b8", "#fff8de"], "level": 3},
        "glow": {"name": "Glowing sea", "c": ["#4fe0f0", "#2fb0e8", "#3a52c8", "#9ff6ff", "#e8ffff"], "sparkle": True, "level": 5},
        "candy": {"name": "Candy sea", "c": ["#ffc2e0", "#c2b8ff", "#8ad0ff", "#ffe0f0", "#ffffff"], "sparkle": True, "level": 7},
    },
    "sand": {  # c: dry top, dry front, wet edge, specks
        "gold": {"name": "Golden sand", "c": ["#f7e6b4", "#ecd193", "#e3c482", "#dfc07c"]},
        "white": {"name": "White sand", "c": ["#fffaf0", "#f2ead8", "#e4d8bc", "#ddd0b0"]},
        "pink": {"name": "Pink sand", "c": ["#ffe0ea", "#f9c4d6", "#eeaec4", "#ee9fba"]},
        "peach": {"name": "Peach sand", "c": ["#ffe2c8", "#f6c9a4", "#e8b48a", "#e0a070"]},
        "lilac": {"name": "Lilac sand", "c": ["#efe4ff", "#dccbf6", "#c9b4ec", "#bda4e6"]},
        "mint": {"name": "Mint sand", "c": ["#e4f8ea", "#c8ecd4", "#b0dcc0", "#9cd0b0"]},
        "black": {"name": "Volcano sand", "c": ["#6a6070", "#4e4656", "#3e3846", "#8a8094"], "level": 3},
        "star": {"name": "Star sand", "c": ["#fff3c4", "#f5d27a", "#e8be5a", "#ffffff"], "sparkle": True, "level": 5},
        "rainbow": {"name": "Rainbow sand", "c": ["#fff0f4", "#f4e8ff", "#e8d8f0", "#ffffff"], "rainbow": True, "level": 8},
    },
    "grass": {  # c: back, front, tufts
        "green": {"name": "Green grass", "c": ["#8cc97a", "#a8dc8e", "#6fb362"]},
        "spring": {"name": "Spring grass", "c": ["#a8e08a", "#c8f0a8", "#88c86a"]},
        "pink": {"name": "Blossom pink", "c": ["#f59ac0", "#ffc0da", "#e07aa8"]},
        "lilac": {"name": "Lavender", "c": ["#b89ae8", "#d4c0f8", "#9a7ad0"]},
        "autumn": {"name": "Autumn", "c": ["#e8a050", "#f5c27a", "#c97a3a"]},
        "teal": {"name": "Sea grass", "c": ["#5cc0a8", "#86dcc4", "#3fa08a"]},
        "snow": {"name": "Snow", "c": ["#d8e6f8", "#ffffff", "#b4c8e4"], "level": 2},
        "candy": {"name": "Candy grass", "c": ["#ff9cc8", "#a8e8ff", "#ff7ab0"], "level": 5},
        "gold": {"name": "Golden grass", "c": ["#e9b23a", "#ffd96a", "#c99020"], "level": 7},
    },
}
LOOK_PARTS = {"sky": "☁️ Sky", "sea": "🌊 Sea", "sand": "🏖️ Sand", "grass": "🌿 Grass"}


def look_open(part, key, level):
    """True if this look can be picked by an island of this level."""
    look = LOOKS.get(part, {}).get(key)
    return bool(look) and level >= look.get("level", 0)


# 🏠 The house on the island grows with the home inside it: how many rooms make each bigger house.
HOUSE_TIERS = [1, 2, 4, 8]      # a cottage, then a wing, then a second floor, then a tower


def house_tier(rooms):
    return max(n for n, need in enumerate(HOUSE_TIERS) if rooms >= need)


# ✏️ A student can name their island (typed, checked like ✏️ Make's names). Ideas to tap:
NAME_IDEAS = ["Sparkle Bay", "Coconut Cove", "Sunny Shores", "Turtle Town", "Rainbow Reef", "Dragon Rock", "Bubble Beach",
              "Star Isle", "Shell Island", "Treasure Cove", "Palm Paradise", "Cloud Cove", "Mango Island", "Pixel Isle"]
# 🍾 Once a day a message in a bottle washes up on your own island's beach: a note and a few coins.
BOTTLE_COINS = 5
BOTTLE_AT = (66, 164)          # x and y on the first screen
BOTTLE_NOTES = [
    "Ahoy! A pirate says: always save your work!",
    "Did you know? Octopuses have three hearts.",
    "Joke: why did the computer go to the doctor? It had a virus!",
    "A mermaid says your island looks AMAZING.",
    "Secret tip: a loop does the same thing again and again.",
    "Joke: what do you call a sleeping dinosaur? A dino-snore!",
    "Did you know? A group of flamingos is called a flamboyance.",
    "A friendly whale says hello! 🐋",
    "Coders fix bugs. Bugs make you a better coder!",
    "Joke: why are fish so smart? They live in schools!",
    "Did you know? Sea otters hold hands when they sleep.",
    "Treasure hint: new missions wash up shells. Shells hold creatures!",
    "Joke: what is a computer's favourite snack? Micro-chips!",
    "Did you know? Some turtles can live for over 100 years.",
    "A seagull says: nice house!",
    "You are a great coder. Keep going!",
]
GOLD_ONE_IN = 20           # ⭐ a golden creature: one shell in this many
SHELLS_MAX = 6             # shells waiting on the beach at most (more missions still count, they just wait)
SHELL_X = [150, 178, 206, 234, 120, 262]     # where waiting shells lie on the first screen's beach
SHOW_MAX = 6               # 🏆 badges on the trophy pier
# 🏝️ Island levels: points are 5 a size, 2 a piece, 1 a kind of creature found, 2 a golden one, 1 a heart.
LEVELS = [(0, "Sandbar"), (8, "Little isle"), (16, "Cozy isle"), (26, "Palm isle"), (38, "Sunny isle"),
          (52, "Treasure isle"), (68, "Dream isle"), (86, "Paradise"), (106, "Rainbow isle"), (128, "Star isle"),
          (155, "Legend isle")]
LEVEL_COINS = 15           # each new level pays this
COINS_HEART = 2            # to the owner, once from each visitor


# 🎯 Island goals: (key, icon, what to do, what's counted, how many, coins). The owner presses one
# that's done to collect its coins, once. A count of None is every one there is. The counts are
# in server.island_goal_counts.
GOALS = (("build_3", "🌴", "Build 3 things on your island", "built", 3, 10),
         ("build_8", "🌴", "Build 8 things on your island", "built", 8, 25),
         ("build_16", "🌴", "Build 16 things on your island", "built", 16, 60),
         ("grow_2", "🗺️", "Grow your island bigger", "size", 2, 10),
         ("grow_4", "🗺️", "Grow your island to 4 screens", "size", 4, 30),
         ("grow_all", "🗺️", "Grow your island as big as it goes", "size", None, 80),
         ("name", "✏️", "Give your island a name", "named", 1, 5),
         ("look", "🎨", "Change your sand, grass, sea or sky", "looks", 1, 5),
         ("paint", "🖌️", "Paint a thing on your island a new colour", "painted", 1, 5),
         ("friends_5", "🐾", "Find 5 kinds of creature", "kinds", 5, 15),
         ("friends_15", "🐾", "Find 15 kinds of creature", "kinds", 15, 40),
         ("friends_all", "📖", "Find every creature in the book", "kinds", None, 150),
         ("gold", "🌟", "Find a golden creature", "golds", 1, 20),
         ("homes_all", "🏡", "Build every home for creatures", "homes", None, 40),
         ("bottles_7", "🍾", "Open 7 messages in a bottle", "bottles", 7, 20),
         ("hearts_5", "❤️", "Get 5 hearts from friends", "hearts", 5, 15),
         ("level_5", "🏝️", "Make your island a Treasure isle", "level", 5, 30),
         ("level_8", "🌈", "Make your island a Rainbow isle", "level", 8, 60),
         ("legend", "👑", "Build a legendary thing", "legends", 1, 50))


def level_of(points):
    return max(n for n, (need, _) in enumerate(LEVELS) if points >= need)


def pick_creature(habitats, roll, gold_roll):
    """Which creature a shell opens into: a weighted pick among the habitats given.
    `roll` and `gold_roll` are numbers from 0 to 1 (server.py passes random.random())."""
    kinds = [(k, c[3]) for k, c in CREATURES.items() if c[2] in habitats]
    at = roll * sum(w for _, w in kinds)
    for key, weight in kinds:
        at -= weight
        if at < 0:
            return key, gold_roll < 1 / GOLD_ONE_IN
    return kinds[-1][0], gold_roll < 1 / GOLD_ONE_IN
