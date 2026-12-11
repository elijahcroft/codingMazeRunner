"""Pixel Pals: more to work towards. Rides, things for the back, the ⭐ Level road, 🏅 coding
prizes and 🧩 furniture sets. pixel.py adds these to GIFTS, FURNITURE, HOME_WALLS and HOME_FLOORS,
and pixel_items.js draws them.

Each thing is got in one way:
  "price"      bought in the Shop ("legend": on the shop's 👑 Legendary shelf: the dearest of each kind)
  "level"      won by getting to that ⭐ pal level (the Level road)
  "goal"       won by reaching a count, as [what is counted, how many] (server.pixel_progress)
  "set_prize"  won by having every piece of that furniture set
  "tickets"    bought at the 🎟️ Ticket booth with golden tickets (pixel_tickets.py): golden, and coins can't buy it
🎄 "xmas" marks a Christmas thing: it has a price, and it is only in the Shop while winter is on
(pixel.winter_on), on a shelf of its own. The ["xmas", n] goals are won by Christmas missions (pixel.XMAS_MISSIONS).
"""

# What pals wear in the Hang out, on top of pixel.WEAR_SLOTS. They can't be used in code.
MORE_SLOTS = ("back", "ride")

# 🛹 Rides: the pal rides it round the Hang out, and gets about faster.
RIDES = {
    "skateboard": {"name": "Skateboard", "price": 60}, "scooter": {"name": "Scooter", "price": 80},
    "snowsled": {"name": "Sled", "price": 90}, "duckride": {"name": "Giant duck", "price": 110},
    "cloudride": {"name": "Cloud", "price": 130}, "carpet": {"name": "Magic carpet", "price": 160},
    "racecar": {"name": "Race car", "price": 190}, "sharkride": {"name": "Shark", "price": 220},
    "ufo": {"name": "UFO", "price": 260}, "unicornride": {"name": "Unicorn", "price": 320},
    "trexride": {"name": "T-rex", "price": 380}, "dragonride": {"name": "Dragon", "price": 500},
    "bouncyball": {"name": "Bouncy ball", "level": 3}, "hoverboard": {"name": "Hoverboard", "level": 8},
    "rocketride": {"name": "Rocket", "level": 15}, "phoenixride": {"name": "Phoenix", "level": 22},
    "starwhale": {"name": "Star whale", "level": 30},
    "bugride": {"name": "Ladybug", "goal": ["fixed", 3]}, "paintbrush": {"name": "Flying paintbrush", "goal": ["remixed", 3]},
    "codetrain": {"name": "Code train", "goal": ["lines", 100]}, "shootingstar": {"name": "Shooting star", "goal": ["memory", 4]},
    "boltboard": {"name": "Hover plate", "goal": ["bolt", 12]},
    "batride": {"name": "Giant bat", "goal": ["crystals", 3]},
    "robotride": {"name": "Robot walker", "goal": ["mastered", 3]}, "gemdragon": {"name": "Crystal dragon", "goal": ["mastered", 12]},
    # 👑 Legendary
    "pegasus": {"name": "Pegasus", "price": 700, "legend": True}, "rainbowphoenix": {"name": "Rainbow phoenix", "price": 1000, "legend": True},
    "golddragon": {"name": "Golden dragon", "price": 1500, "legend": True},
    # 🎟️ Ticket booth
    "tk_board": {"name": "Golden board", "tickets": 2}, "tk_unicorn": {"name": "Golden unicorn", "tickets": 5},
    # 🎄 Christmas
    "reindeerride": {"name": "Reindeer", "price": 180, "xmas": True}, "polarbear": {"name": "Polar bear", "price": 240, "xmas": True},
    "santasleigh": {"name": "Santa's sleigh", "price": 450, "xmas": True}, "flyingsleigh": {"name": "Flying reindeer sleigh", "price": 650, "xmas": True},
    "penguinride": {"name": "Sliding penguin", "goal": ["xmas", 6]},
    # 👑 The teacher's own: only from the Admin button on the teacher's computer, never in the Shop, a box or a wheel.
    "kingdragon": {"name": "Galaxy king dragon", "admin": True},
}
# 🪽 Worn on the back.
BACKS = {
    "backpack": {"name": "Backpack", "price": 40}, "redcape": {"name": "Hero cape", "price": 60},
    "beewings": {"name": "Bee wings", "price": 80}, "fairywings": {"name": "Fairy wings", "price": 100},
    "turtleshell": {"name": "Turtle shell", "price": 110}, "batwings": {"name": "Bat wings", "price": 120},
    "butterflywings": {"name": "Butterfly wings", "price": 140}, "jetpack": {"name": "Jetpack", "price": 200},
    "angelwings": {"name": "Angel wings", "price": 220}, "dragonwings": {"name": "Dragon wings", "price": 280},
    "rainbowwings": {"name": "Rainbow wings", "price": 350},
    "balloonpack": {"name": "Balloon bunch", "level": 5}, "royalcape": {"name": "Royal cape", "level": 12},
    "foxtails": {"name": "Magic fox tails", "level": 18},
    "codecape": {"name": "Code cape", "goal": ["lines", 25]}, "gemwings": {"name": "Gem wings", "goal": ["mastered", 1]},
    "ladywings": {"name": "Ladybug wings", "goal": ["fixed", 8]}, "paintwings": {"name": "Paint splash wings", "goal": ["remixed", 8]},
    "galaxycape": {"name": "Galaxy cape", "goal": ["memory", 10]}, "robowings": {"name": "Robot wings", "goal": ["lines", 150]},
    "pawcape": {"name": "Paw cape", "goal": ["pets", 5]}, "treasurepack": {"name": "Treasure pack", "goal": ["chests", 10]},
    # 👑 Legendary
    "phoenixwings": {"name": "Phoenix wings", "price": 500, "legend": True}, "galaxywings": {"name": "Galaxy wings", "price": 800, "legend": True},
    "goldwings": {"name": "Golden wings", "price": 1200, "legend": True},
    # 🎄 Christmas
    "giftsack": {"name": "Santa's sack", "price": 55, "xmas": True}, "candywings": {"name": "Candy cane wings", "price": 150, "xmas": True},
    "snowangel": {"name": "Snow angel wings", "price": 260, "xmas": True}, "ribbonwings": {"name": "Ribbon wings", "goal": ["xmas", 4]},
    # 🎟️ Ticket booth
    "tk_cape": {"name": "Golden cape", "tickets": 3}, "tk_wings": {"name": "Golden butterfly wings", "tickets": 4},
}
# More hats, faces and sparkles.
WEARS = {
    "shroomhat": {"name": "Mushroom hat", "slot": "hat", "price": 45}, "berryhat": {"name": "Strawberry hat", "slot": "hat", "price": 45},
    "duckhat": {"name": "Duck on your head", "slot": "hat", "price": 50}, "ninjaband": {"name": "Ninja headband", "slot": "hat", "price": 50},
    "conehat": {"name": "Ice cream hat", "slot": "hat", "price": 55}, "pizzahat": {"name": "Pizza hat", "slot": "hat", "price": 55},
    "axolotlhat": {"name": "Axolotl hat", "slot": "hat", "price": 65}, "sharkhat": {"name": "Shark hat", "slot": "hat", "price": 70},
    "rainbowhair": {"name": "Rainbow hair", "slot": "hat", "price": 75}, "dinohood": {"name": "Dino hood", "slot": "hat", "price": 80},
    "jester": {"name": "Jester hat", "slot": "hat", "price": 85}, "raincloud": {"name": "Rain cloud", "slot": "hat", "price": 95},
    "knight": {"name": "Knight helmet", "slot": "hat", "price": 130}, "tvhead": {"name": "TV hat", "slot": "hat", "price": 140},
    "phoenixcrown": {"name": "Fire crown", "slot": "hat", "price": 240},
    "whiskers": {"name": "Cat whiskers", "slot": "face", "price": 35}, "glasses3d": {"name": "3D glasses", "slot": "face", "price": 40},
    "ninjamask": {"name": "Ninja mask", "slot": "face", "price": 45}, "swirlspecs": {"name": "Swirl glasses", "slot": "face", "price": 50},
    "roboteyes": {"name": "Robot eyes", "slot": "face", "price": 90}, "laservisor": {"name": "Laser visor", "slot": "face", "price": 120},
    "thunderspark": {"name": "Lightning sparkles", "slot": "sparkle", "price": 110}, "lavaspark": {"name": "Lava sparkles", "slot": "sparkle", "price": 120},
    "auroraspark": {"name": "Northern lights sparkles", "slot": "sparkle", "price": 150},
    "diamondspark": {"name": "Diamond sparkles", "slot": "sparkle", "price": 200},
    "starcap": {"name": "Star cap", "slot": "hat", "level": 2}, "comicspecs": {"name": "Pop-star glasses", "slot": "face", "level": 4},
    "partyspark": {"name": "Party sparkles", "slot": "sparkle", "level": 7}, "neoncrown": {"name": "Neon crown", "slot": "hat", "level": 10},
    "legendspark": {"name": "Legend sparkles", "slot": "sparkle", "level": 25},
    "gemhat": {"name": "Big gem hat", "slot": "hat", "goal": ["mastered", 6]}, "bughat": {"name": "Bug catcher hat", "slot": "hat", "goal": ["fixed", 1]},
    "brainhat": {"name": "Brain hat", "slot": "hat", "goal": ["memory", 1]}, "brushhat": {"name": "Paint pot hat", "slot": "hat", "goal": ["remixed", 1]},
    "keyhat": {"name": "Keyboard hat", "slot": "hat", "goal": ["lines", 50]}, "medalspecs": {"name": "Gold star glasses", "slot": "face", "goal": ["stars", 45]},
    "crystalcrown": {"name": "Crystal crown", "slot": "hat", "goal": ["crystals", 1]}, "antennahat": {"name": "Robot antenna", "slot": "hat", "goal": ["bolt", 3]}, "handhat": {"name": "High-five hat", "slot": "hat", "goal": ["shakes", 2]},
    "shakespark": {"name": "Friendship sparkles", "slot": "sparkle", "goal": ["shakes", 5]},
    "masterspark": {"name": "Code master sparkles", "slot": "sparkle", "goal": ["mastered", 9]},
    # 👑 Legendary
    "galaxyspecs": {"name": "Galaxy glasses", "slot": "face", "price": 300, "legend": True},
    "phoenixspark": {"name": "Phoenix sparkles", "slot": "sparkle", "price": 400, "legend": True},
    "icecrown": {"name": "Ice queen crown", "slot": "hat", "price": 500, "legend": True},
    "novaspark": {"name": "Supernova sparkles", "slot": "sparkle", "price": 750, "legend": True},
    "cosmiccrown": {"name": "Cosmic crown", "slot": "hat", "price": 1000, "legend": True},
    # 🎄 Christmas
    "rednose": {"name": "Red reindeer nose", "slot": "face", "price": 25, "xmas": True}, "elfhat": {"name": "Elf hat", "slot": "hat", "price": 30, "xmas": True},
    "santabeard": {"name": "Santa beard", "slot": "face", "price": 40, "xmas": True}, "puddinghat": {"name": "Christmas pudding hat", "slot": "hat", "price": 45, "xmas": True},
    "snowspark": {"name": "Snowflake sparkles", "slot": "sparkle", "price": 50, "xmas": True}, "treehat": {"name": "Christmas tree hat", "slot": "hat", "price": 60, "xmas": True},
    "hollyspark": {"name": "Holly sparkles", "slot": "sparkle", "price": 65, "xmas": True}, "frostspecs": {"name": "Snowflake glasses", "slot": "face", "price": 70, "xmas": True},
    "lightshat": {"name": "Fairy lights hat", "slot": "hat", "price": 80, "xmas": True}, "starhat": {"name": "Tree-top star", "slot": "hat", "price": 120, "xmas": True},
    "xmaslights": {"name": "Fairy light sparkles", "slot": "sparkle", "price": 140, "xmas": True}, "snowcrown": {"name": "Snow queen crown", "slot": "hat", "price": 300, "xmas": True},
    "gingerhat": {"name": "Gingerbread hat", "slot": "hat", "goal": ["xmas", 1]}, "jinglespark": {"name": "Jingle bell sparkles", "slot": "sparkle", "goal": ["xmas", 2]},
    # 🎟️ Ticket booth
    "tk_duckhat": {"name": "Golden duck hat", "slot": "hat", "tickets": 1}, "tk_specs": {"name": "Golden glasses", "slot": "face", "tickets": 1},
    "tk_spark": {"name": "Golden ticket sparkles", "slot": "sparkle", "tickets": 2}, "tk_knight": {"name": "Golden knight helmet", "slot": "hat", "tickets": 3},
}
GIFTS = dict({key: dict(item, slot="ride") for key, item in RIDES.items()},
             **{key: dict(item, slot="back") for key, item in BACKS.items()}, **WEARS)

# 🧩 Furniture sets: five things to buy that go together. Having all five wins a big one that
# moves, and it can't be got any other way. (key: icon, name, what wins it, the pieces)
SETS = {
    "sports": {"icon": "⚽", "name": "Sports", "prize": "jumbotron",
               "pieces": {"punchbag": {"name": "Punch bag", "price": 30, "toy": "bounce"}, "goalnet": {"name": "Football goal", "price": 35, "toy": "cheer"},
                          "hoop": {"name": "Basketball hoop", "price": 40, "toy": "bounce"}, "cupshelf": {"name": "Trophy shelf", "price": 45, "toy": "cheer"},
                          "skateramp": {"name": "Skate ramp", "price": 55, "toy": "wheee"}}},
    "sweet": {"icon": "🍭", "name": "Sweet shop", "prize": "carousel",
              "pieces": {"lollilamp": {"name": "Lollipop lamp", "price": 30, "toy": "glow"}, "donutchair": {"name": "Donut chair", "price": 35, "toy": "bounce"},
                         "gummybear": {"name": "Giant gummy bear", "price": 40, "toy": "hug"}, "cupcaketable": {"name": "Cupcake table", "price": 40, "toy": "snack"},
                         "chocofall": {"name": "Chocolate fountain", "price": 60, "toy": "candy"}}},
    "fairy": {"icon": "🧚", "name": "Fairy garden", "prize": "lighttree",
              "pieces": {"toadstool": {"name": "Toadstool seat", "price": 30, "toy": "bounce"}, "beehive": {"name": "Beehive", "price": 35, "toy": "snack"},
                         "rosearch": {"name": "Rose arch", "price": 45, "toy": "petals"}, "frogpond": {"name": "Frog pond", "price": 50, "toy": "splash"},
                         "fairyhouse": {"name": "Fairy house", "price": 55, "toy": "fireflies"}}},
    "spooky": {"icon": "👻", "name": "Spooky", "prize": "ghostking",
               "pieces": {"pumpkin": {"name": "Pumpkin light", "price": 30, "toy": "glow"}, "batlamp": {"name": "Bat lamp", "price": 40, "toy": "glow"},
                          "webchair": {"name": "Web chair", "price": 45, "toy": "boo"}, "skeleton": {"name": "Dancing skeleton", "price": 55, "toy": "boo"},
                          "coffinbed": {"name": "Vampire bed", "price": 60, "toy": "zzz"}}},
    "ocean": {"icon": "🌊", "name": "Ocean", "prize": "kraken",
              "pieces": {"jellylamp": {"name": "Jellyfish lamp", "price": 35, "toy": "glow"}, "clamchair": {"name": "Clam chair", "price": 40, "toy": "bounce"},
                         "coral": {"name": "Coral garden", "price": 40, "toy": "bubbles"}, "sharkbed": {"name": "Shark bed", "price": 65, "toy": "zzz"},
                         "submarine": {"name": "Submarine", "price": 75, "toy": "bubbles"}}},
    "dino": {"icon": "🦖", "name": "Dino land", "prize": "bigrex",
             "pieces": {"dinonest": {"name": "Dino nest", "price": 35, "toy": "hug"}, "fernpot": {"name": "Giant fern", "price": 35, "toy": "petals"},
                        "bonechair": {"name": "Bone chair", "price": 45, "toy": "roar"}, "babytrike": {"name": "Baby triceratops", "price": 65, "toy": "roar"},
                        "volcano": {"name": "Volcano", "price": 80, "toy": "sparks"}}},
    "magic": {"icon": "🧙", "name": "Magic", "prize": "portal",
              "pieces": {"broom": {"name": "Flying broom", "price": 40, "toy": "wheee"}, "potions": {"name": "Potion shelf", "price": 45, "toy": "magic"},
                         "cauldron": {"name": "Cauldron", "price": 50, "toy": "magic"}, "owlperch": {"name": "Owl", "price": 55, "toy": "hoot"},
                         "flybooks": {"name": "Flying books", "price": 70, "toy": "book"}}},
    "gamer": {"icon": "🎮", "name": "Gamer", "prize": "megabot",
              "pieces": {"neonsign": {"name": "Neon sign", "price": 45, "toy": "glow"}, "gamechair": {"name": "Gaming chair", "price": 50, "toy": "spin"},
                         "vrset": {"name": "VR headset", "price": 60, "toy": "arcade"}, "pinball": {"name": "Pinball", "price": 75, "toy": "arcade"},
                         "gamepc": {"name": "Gaming computer", "price": 90, "toy": "arcade"}}},
    "space": {"icon": "🚀", "name": "Space", "prize": "ufobeam",
              "pieces": {"moonlamp": {"name": "Moon lamp", "price": 45, "toy": "glow"}, "alienpal": {"name": "Baby alien", "price": 60, "toy": "beep"},
                         "sleeppod": {"name": "Sleep pod", "price": 75, "toy": "zzz"}, "controldesk": {"name": "Control desk", "price": 85, "toy": "rocket"},
                         "hologlobe": {"name": "Hologram planet", "price": 95, "toy": "stars"}}},
}
SETS["xmas"] = {"icon": "🎄", "name": "Christmas", "prize": "toytrain",
                "pieces": {"giftpile": {"name": "Pile of presents", "price": 25, "toy": "pop", "xmas": True}, "candycane": {"name": "Giant candy cane", "price": 30, "toy": "candy", "xmas": True},
                           "snowpal": {"name": "Snowman", "price": 40, "toy": "snow", "xmas": True}, "fireplace": {"name": "Cosy fireplace", "price": 60, "toy": "glow", "xmas": True},
                           "xmastree": {"name": "Christmas tree", "price": 75, "toy": "stars", "xmas": True}}}
SET_PRIZES = {"toytrain": {"name": "Christmas train", "toy": "wheee"}, "jumbotron": {"name": "Giant screen", "toy": "tv"}, "carousel": {"name": "Candy carousel", "toy": "wheee"},
              "lighttree": {"name": "Tree of lights", "toy": "fireflies"}, "ghostking": {"name": "Ghost king", "toy": "boo"},
              "kraken": {"name": "Friendly kraken", "toy": "splash"}, "bigrex": {"name": "Giant T-rex", "toy": "roar"},
              "portal": {"name": "Magic portal", "toy": "magic"}, "megabot": {"name": "Mega robot", "toy": "beep"},
              "ufobeam": {"name": "Flying saucer", "toy": "stars"}}
FURNITURE = dict({key: dict(piece, set=name) for name, row in SETS.items() for key, piece in row["pieces"].items()},
                 **{row["prize"]: dict(SET_PRIZES[row["prize"]], price=0, set_prize=name) for name, row in SETS.items()},
                 # ⭐ On the Level road.
                 lavalamp={"name": "Lava lamp", "price": 0, "level": 6, "toy": "glow"},
                 jukebox={"name": "Jukebox", "price": 0, "level": 9, "toy": "notes"},
                 dancefloor={"name": "Dance floor", "price": 0, "level": 14, "toy": "party"},
                 levelcrystal={"name": "Level crystal", "price": 0, "level": 20, "toy": "magic"},
                 # 🌟 Dream buys that move.
                 rainbowfall={"name": "Rainbow waterfall", "price": 400, "dream": True, "toy": "splash"},
                 ferriswheel={"name": "Ferris wheel", "price": 550, "dream": True, "toy": "wheee"},
                 icecastle={"name": "Ice castle", "price": 650, "dream": True, "toy": "snow"},
                 blackhole={"name": "Black hole", "price": 800, "dream": True, "toy": "stars"},
                 # 👑 Legendary: they move too
                 rocketpad={"name": "Rocket launch pad", "price": 1000, "legend": True, "toy": "rocket"},
                 dragonhoard={"name": "Dragon on its gold", "price": 1500, "legend": True, "toy": "sparks"},
                 wishstar={"name": "Wishing star", "price": 2000, "legend": True, "toy": "magic"})
WALLS = {"w_pixel": {"name": "Pixel blocks", "price": 45}, "w_sunset": {"name": "Sunset walls", "price": 50},
         "w_city": {"name": "City at night", "price": 60}, "w_haunted": {"name": "Haunted walls", "price": 60},
         "w_neon": {"name": "Neon walls", "price": 70}, "w_aurora": {"name": "Northern lights", "price": 90},
         "w_code": {"name": "Code walls", "price": 0, "level": 16},
         # 👑 Legendary: walls that move
         "w_fireflies": {"name": "Firefly forest", "price": 150, "legend": True}, "w_deepsea": {"name": "Deep sea", "price": 250, "legend": True},
         "w_fireworks": {"name": "Fireworks show", "price": 400, "legend": True}, "w_rainbowlive": {"name": "Rainbow waves", "price": 600, "legend": True},
         "w_galaxylive": {"name": "Living galaxy", "price": 1000, "legend": True}}
FLOORS = {"f_flower": {"name": "Flower floor", "price": 40}, "f_chess": {"name": "Chess floor", "price": 45},
          "f_water": {"name": "Water floor", "price": 60}, "f_neon": {"name": "Neon floor", "price": 65},
          "f_lava": {"name": "Lava floor", "price": 75}, "f_galaxy": {"name": "Galaxy floor", "price": 0, "level": 24},
          # 👑 Legendary: floors that move
          "f_koi": {"name": "Koi pond floor", "price": 150, "legend": True}, "f_disco": {"name": "Disco floor", "price": 300, "legend": True},
          "f_cloudlive": {"name": "Floating clouds", "price": 500, "legend": True}, "f_starlive": {"name": "Shooting stars floor", "price": 800, "legend": True}}
# Every wall and floor that moves (pixel_items.js LIVE), with the 👑 rooms' own walls.
LIVE_LOOKS = tuple(k for k, item in {**WALLS, **FLOORS}.items() if item.get("legend")) + ("w_throne", "w_lair")

# ⭐ The Level road, in order: [level, key].
LEVEL_ROAD = sorted([item["level"], key] for key, item in {**GIFTS, **FURNITURE, **WALLS, **FLOORS}.items() if "level" in item)
# 🏅 What coding is counted for a prize.
CODE_GOALS = ("lines", "memory", "remixed", "fixed", "mastered", "stars", "bolt", "shakes", "bugs", "doors")
