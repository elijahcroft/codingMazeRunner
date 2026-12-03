"""🏝️ My island: each student's own island, where their house stands.

It starts as a little sandbar and grows wider (SIZES), one screen at a time. Students buy
pieces for it (PARTS): each stands on a spot of its own kind ("small" or "big") along the
back of the island, so it always looks tidy. Some pieces are homes for creatures
(HABITATS). Every mission finished for the first time washes a 🐚 shell up on the beach,
and a shell opens into a creature for one of the student's habitats (CREATURES), now and
then a ⭐ golden one. The 🏆 trophy pier shows the badges the student picks.
Drawn in pixel_island.js; run by server.py (island_*).
"""

PLACE_W = 320
# What each size costs to grow to: size 1 is the sandbar everyone starts with.
SIZES = {1: 0, 2: 120, 3: 250, 4: 450}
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
# "legend" is on the 👑 shelf. Each costs coins once, and a student owns one of each.
PARTS = {
    "palm": {"name": "Palm trees", "icon": "🌴", "spot": "small", "price": 30},
    "flowers": {"name": "Flower patch", "icon": "🌷", "spot": "small", "price": 30},
    "trophies": {"name": "Trophy pier", "icon": "🏆", "spot": "big", "price": 40},
    "sandcastle": {"name": "Sand castle", "icon": "🏰", "spot": "small", "price": 50},
    "campfire": {"name": "Campfire", "icon": "🔥", "spot": "small", "price": 60},
    "hammock": {"name": "Hammock", "icon": "🏖️", "spot": "small", "price": 70},
    "forest": {"name": "Little forest", "icon": "🌲", "spot": "big", "price": 90},
    "waterfall": {"name": "Waterfall", "icon": "💦", "spot": "big", "price": 140},
    "balloon": {"name": "Hot-air balloon", "icon": "🎈", "spot": "small", "price": 150},
    "windmill": {"name": "Windmill", "icon": "🌬️", "spot": "big", "price": 160},
    "lighthouse": {"name": "Lighthouse", "icon": "🗼", "spot": "big", "price": 220},
    "volcano": {"name": "Volcano", "icon": "🌋", "spot": "big", "price": 260},
    "rainbow": {"name": "Rainbow arch", "icon": "🌈", "spot": "big", "price": 700, "legend": True},
    # 🐾 Homes for creatures
    "pool": {"name": "Tide pool", "icon": "🪸", "spot": "small", "price": 80, "habitat": "sea"},
    "meadow": {"name": "Meadow", "icon": "🌼", "spot": "big", "price": 100, "habitat": "land"},
    "nest": {"name": "Nest tree", "icon": "🪺", "spot": "big", "price": 120, "habitat": "sky"},
    "lava": {"name": "Lava spring", "icon": "♨️", "spot": "small", "price": 200, "habitat": "fire", "needs": "volcano"},
}
HABITATS = {"sea": {"name": "Sea friends", "part": "pool"}, "land": {"name": "Meadow friends", "part": "meadow"},
            "sky": {"name": "Bird friends", "part": "nest"}, "fire": {"name": "Fire friends", "part": "lava"}}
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
          (52, "Treasure isle"), (68, "Dream isle"), (86, "Paradise")]
LEVEL_COINS = 15           # each new level pays this
COINS_HEART = 2            # to the owner, once from each visitor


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
