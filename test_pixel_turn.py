"""Your turn: after each mission, one change a student makes with the guide off."""
import json
import unittest

import pixel
import server
from test_pixel import StudioOverHttp, drawing


def setUpModule():          # 🍀 no surprise double coins here: these count coins exactly
    global lucky
    lucky, pixel.LUCKY_CHANCE = pixel.LUCKY_CHANCE, 0


def tearDownModule():
    pixel.LUCKY_CHANCE = lucky

# One way to do each Your turn, written the way a student might change the guide's code.
CHANGED = {
    "a1": 'say("Hello")\nsay("I am so happy to be here")\nsay("Bye")',
    "a2": 'jump()\nsay("Wheee!")\njump()\njump()',
    "a3": 'right(5)\nsay("Here I am!")\nright(3)\nleft(8)',
    "h1": 'say("Hello!")\nwave()\nwave()\nwave()\njump()',
    "h3": 'feel("sad")\nwait(1)\nfeel("silly")\nwait(1)\nfeel("happy")',
    "h4": "dance()\ndance()\ncheer()\nhearts()",
    "b1": "for i in range(10):\n    jump()",
    "b2": "for i in range(4):\n    right(1)\n    left(1)\n    jump()\nconfetti()",
    "d1": 'wear("tiara")\nspin()\nwear("shades")\nspin()\nsay("So fancy!")',
    "d2": 'wear("party")\nspin()\nwear("shades")\nwave()\nwear("sunhat")\ndance()\nwear("crown")\ncheer()',
    "d3": 'wear("crown")\nfor i in range(5):\n    spin()\nfeel("happy")',
    "e1": 'pet("frog")\nsay("Hi, frog!")\npet_trick("hop")\npet_trick("spin")',
    "e2": 'pet("kitten")\nfor i in range(5):\n    pet_trick("fetch")\nsay("Good kitty!")\npet_trick("love")',
    "e3": 'pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")\n    pet_trick("nap")\npet_trick("love")',
    "m1": 'spin()\nfor i in range(3):\n    jump()\n    hearts()\nfeel("silly")\ndance()\ncheer()',
    "t1": 'grow()\ngrow()\nshake()\nshrink()\nshrink()\nsay("Ta-da!")',
    "t2": 'look("left")\nwait(1)\nlook("right")\nwait(1)\nlook("up")\nlook("down")\nlook("front")\nsay("Oh, hello!")',
    "l1": "for i in range(10):\n    say(i + 1)\n    jump()",
    "l2": 'for name in ["Ana", "Ben", "Cy", "Mia"]:\n    say("Hi " + name)\n    jump()',
    "v1": 'name = "Sparkle"\nsay("I am " + name)\nsay(name.upper() + " IS HERE")',
    "v2": 'jumps = 7\nfor i in range(jumps):\n    jump()\ngrow()\nsay(f"{jumps} jumps!")',
    "w1": "def boogie():\n    jump()\n    spin()\n    jump()\nboogie()\nboogie()\nboogie()",
    "w2": "for i in range(1, 6):\n    say(i)\n    if i == 5:\n        jump()",
    "r1": 'mood = choice(["happy", "silly", "cool", "sleepy"])\nfeel(mood)\nsay("I feel " + mood)',
    "r2": "roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nif roll == 1:\n    jump()",
    "r3": 'jumps = randint(5, 10)\nfor i in range(jumps):\n    jump()\nsay(f"{jumps} lucky jumps!")',
    "c1": 'while x() < 10:\n    right(1)\nsay("The edge!")\nwhile x() > 0:\n    left(1)',
    "c2": 'n = 10\nwhile n > 0:\n    say(n)\n    n = n - 1\ncheer()',
    "k1": 'def on_click():\n    jump()\n    say("Hee hee!")\n    spin()',
    "k2": 'def on_click():\n    say(clicks())\n    if clicks() == 3:\n        cheer()\n        spin()\n    else:\n        jump()',
    "j1": 'snacks = ["cake", "apple", "pie", "taco"]\nfor snack in snacks:\n    say("Yum, " + snack)\nsay(len(snacks))',
    "j2": 'guests = ["Ana"]\nguests.append("Ben")\nguests.append("Cy")\nguests.append("Mia")\nfor guest in guests:\n    say("Hi " + guest)\nwave()',
    "j3": 'moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[1])\nfeel(moods[-1])\nsay("Last: " + moods[-1])',
    "s1": 'points = 0\nfor i in range(5):\n    jump()\n    points += 5\n    say(points)\ncheer()',
    "s2": 'roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nelif roll >= 4:\n    jump()\nelif roll == 1:\n    spin()\nelse:\n    feel("sad")',
    "s3": 'def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop(4)\nhop(6)',
    "n1": "for round in range(4):\n    for i in range(3):\n        wave()\n    jump()",
    "n2": 'for i in range(1, 5):\n    for j in range(1, 5):\n        say(f"{i} x {j} = {i * j}")',
    "n3": "for step in range(4):\n    for i in range(step + 1):\n        right(1)\n    jump()",
    "u1": 'note("C")\nnote("D")\nnote("E")\nnote("C")\ncheer()',
    "u2": 'tune = ["C", "C", "G", "G", "A", "A", "C2"]\nfor n in tune:\n    note(n)\nnote("G", 2)',
    "u3": 'def beat():\n    note("C")\n    note("rest")\n    note("G")\nfor i in range(5):\n    beat()\nnote("C", 2)',
    "p1": 'name = "Mia"\nsay(name * 3)\ncheer()',
    "p2": 'word = "Pixel"\nsay(len(word))\nfor i in range(len(word)):\n    jump()',
    "p3": 'word = "Luna"\nsay(word[0])\nfor letter in word:\n    say(letter)\nsay(word)\ncheer()',
    "g1": 'def double(n):\n    return n * 2\nsay(double(3))\nsay(double(5))\nsay(double(2))',
    "g2": 'def jumps_for(word):\n    return len(word)\nfor i in range(jumps_for("Pip")):\n    jump()\nsay(jumps_for("Pip"))',
    "g3": 'def mood_for(points):\n    if points >= 5:\n        return "happy"\n    return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))\nfeel(mood_for(5))',
    "o1": 'for n in range(1, 10):\n    if n > 3 and n < 8:\n        say(n)\n        jump()',
    "o2": 'for animal in ["cat", "fish", "dog", "frog"]:\n    if animal == "cat" or animal == "dog" or animal == "frog":\n        say(animal + " can run!")',
    "o3": 'for mood in ["happy", "sad", "cool", "silly"]:\n    if mood != "sad":\n        feel(mood)\n        dance()',
    "f1": 'card = {"kind": "puppy", "name": "Rex", "trick": "fetch"}\npet(card["kind"])\nsay("Hi, " + card["name"] + "!")\npet_trick(card["trick"])',
    "f2": 'card = {"mood": "happy"}\nfeel(card["mood"])\ncard["mood"] = "silly"\nfeel(card["mood"])\ncard["mood"] = "cool"\nfeel(card["mood"])',
    "f3": 'moods = {"sun": "happy", "rain": "sad", "snow": "surprised"}\nfor sky in ["sun", "rain", "snow"]:\n    say(sky)\n    feel(moods[sky])',
    "z1": 'scores = [3, 9, 4, 12]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\nsay(best)',
    "z2": 'scores = [3, 9, 4, 7, 6]\nbig = []\nfor s in scores:\n    if s > 5:\n        big.append(s)\nsay(big)',
    "z3": 'pets = ["dog", "fish", "cat"]\nfound = False\nfor p in pets:\n    if p == "cat":\n        found = True\n        say("Found it!")\nif found:\n    cheer()',
    "q1": 'pets = ["dog", "fish", "cat", "frog"]\nif "cat" in pets:\n    cheer()\nif "frog" in pets:\n    jump()',
    "q2": 'snacks = ["cake", "pie", "apple", "broccoli", "jelly"]\nfor s in snacks:\n    if s == "broccoli":\n        break\n    say(s)\nsay("Yuck!")',
    "q3": 'for n in range(2, 21, 2):\n    say(n)\n    jump()\ncheer()',
    "i1": 'ana = {"name": "Ana", "pet": "cat"}\nben = {"name": "Ben", "pet": "dog"}\ncy = {"name": "Cy", "pet": "frog"}\nteam = [ana, ben, cy]\nfor buddy in team:\n    say(buddy["name"] + " has a " + buddy["pet"])',
    "i2": 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 5}\ncy = {"name": "Cy", "stars": 4}\ntotal = 0\nfor buddy in [ana, ben, cy]:\n    total += buddy["stars"]\nsay(total)',
    "i3": 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 7}\ncy = {"name": "Cy", "stars": 5}\ndee = {"name": "Dee", "stars": 9}\ntop = ana\nfor buddy in [ana, ben, cy, dee]:\n    if buddy["stars"] > top["stars"]:\n        top = buddy\nsay(top["name"])',
    "x1": 'votes = {"cake": 0, "pie": 0, "jelly": 0}\nfor v in ["cake", "pie", "cake", "jelly", "cake", "pie", "pie", "pie"]:\n    votes[v] += 1\nbest = "cake"\nfor snack in votes:\n    if votes[snack] > votes[best]:\n        best = snack\nsay(best)',
    "x2": 'word = "watermelon"\ncount = 0\nfor letter in word:\n    if letter in "aeiou":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()',
    "x3": 'def mood_for(n):\n    if n > 4:\n        return "happy"\n    return "sad"\nana = {"name": "Ana", "stars": 6}\nben = {"name": "Ben", "stars": 2}\ncy = {"name": "Cy", "stars": 5}\nfor buddy in [ana, ben, cy]:\n    say(buddy["name"])\n    feel(mood_for(buddy["stars"]))',
    "wt1": 'line = "I love cats"\nline = line.replace("cats", "frogs")\nsay(line)',
    "wt2": 'words = "red blue green pink".split()\nfor w in words:\n    say(w)\n    jump()',
    "wt3": 'sentence = "my pal can dance all day long"\nwords = sentence.split()\nsay(len(words))\nfor i in range(len(words)):\n    spin()',
    "hp1": 'scores = [3, 5, 2, 10]\ntotal = sum(scores)\nsay(total)\ncheer()',
    "hp2": 'names = ["Mia", "Ben", "Ana", "Zoe", "Cy"]\nfor n in sorted(names):\n    say(n)\n    wave()',
    "hp3": 'scores = [4, 9, 3, 7]\nsay(max(scores))\nsay(min(scores))\nfor i in range(min(scores)):\n    jump()',
    "df1": 'def wave_hi(times=3):\n    for i in range(times):\n        wave()\nwave_hi()\nwave_hi(4)',
    "df2": 'def greet(name, word="Hey"):\n    say(f"{word}, {name}!")\ngreet("Ana")\ngreet("Ben", "Hello")',
    "df3": 'def cheer_up(mood="happy"):\n    feel(mood)\n    cheer()\ncheer_up()\ncheer_up("silly")\ncheer_up("sleepy")',
    "gr1": 'grid = [[1, 0, 1], [0, 1, 0], [1, 1, 1]]\nfor row in grid:\n    for spot in row:\n        if spot == 1:\n            jump()\n        else:\n            wave()',
    "gr2": 'grid = [["cat", "dog"], ["fish", "bird"], ["frog", "owl"]]\nsay(grid[0][1])\nsay(grid[1][0])\nsay(grid[2][1])',
    "gr3": 'sky = [[0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1]]\ncount = 0\nfor row in sky:\n    for spot in row:\n        if spot == 1:\n            count += 1\nsay(count)\nstars()',
    "op1": 'word = "7"\ntry:\n    n = int(word)\n    say(n)\nexcept ValueError:\n    say("That is not a number!")',
    "op2": 'for t in ["3", "two", "2", "four", "1"]:\n    try:\n        for i in range(int(t)):\n            jump()\n    except ValueError:\n        say("Oops: " + t)',
    "op3": 'dog = {"name": "Rex", "age": 5}\ntry:\n    say(dog["age"])\nexcept KeyError:\n    say("No age yet")\n    dog["age"] = 3\nsay(dog["age"])',
    "gl1": 'n = 0\nwhile True:\n    jump()\n    n += 1\n    if n == 5:\n        break\ncheer()',
    "gl2": 'while True:\n    roll = randint(1, 6)\n    say(roll)\n    if roll == 1:\n        break\ncheer()',
    "gl3": 'points = 0\nwhile True:\n    points += randint(1, 3)\n    jump()\n    if points >= 20:\n        break\nsay(points)',
    "cl1": 'class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(f"Hi, I am {self.name}!")\nrex = Pet("Rex")\nrex.hello()\ntom = Pet("Tom")\ntom.hello()',
    "cl2": 'class Pal:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(self.name)\n        wave()\nana = Pal("Ana")\nben = Pal("Ben")\ncy = Pal("Cy")\nfor p in [ana, ben, cy]:\n    p.hello()',
    "cl3": 'class Score:\n    def __init__(self):\n        self.points = 0\n    def add(self, n):\n        self.points += n\n        jump()\ns = Score()\ns.add(2)\ns.add(5)\ns.add(10)\nsay(s.points)',
    "pp1": 'words = "cat dog cat bird cat".split()\ncount = 0\nfor w in words:\n    if w == "dog":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()',
    "pp2": 'class Pet:\n    def __init__(self, name, hops):\n        self.name = name\n        self.hops = hops\n    def show(self):\n        say(self.name)\n        for i in range(self.hops):\n            jump()\npets = [Pet("Rex", 2), Pet("Tom", 1), Pet("Bo", 3)]\nfor p in pets:\n    p.show()',
    "pp3": 'total = 0\nfor t in ["4", "x", "3", "ten", "5"]:\n    try:\n        total += int(t)\n    except ValueError:\n        say("Skip " + t)\nsay(total)',
    "y1": 'card = {"kind": "kitten", "trick": "spin", "name": "Tom"}\nfor key in card:\n    say(key + " is " + card[key])',
    "y2": 'votes = {"cake": 0, "pie": 0, "jelly": 0}\nfor snack in ["cake", "pie", "cake", "jelly"]:\n    votes[snack] += 1\nsay(votes["cake"])\nsay(votes["pie"])\nsay(votes["jelly"])',
    "y3": 'scores = {"Ana": 3, "Ben": 7, "Cy": 5, "Dee": 9}\nfor name in scores:\n    if scores[name] > 4:\n        say(name)\n        cheer()',
}


# What really happens when the guide's code runs, in the words of each guess's choices.
def _n(steps, do):
    return sum(1 for s in steps if s["do"] == do)


def _said(steps):
    return [str(s["text"]) for s in steps if s["do"] == "say"]


def _click(steps, i):
    """The steps after click number i (0 is the first), up to the next click."""
    at = [j for j, s in enumerate(steps) if s["do"] == "event"]
    return steps[at[i] + 1: at[i + 1] if i + 1 < len(at) else len(steps)]


def _note_steps(steps):
    return [s for s in steps if s["do"] == "note"]


def _last_note(steps):
    return _note_steps(steps)[-1]


TRUTH = {
    "a1": lambda st: str(_n(st, "say")),
    "a2": lambda st: "Your pal talks" if [s["do"] for s in st] == ["jump", "say", "jump"] else "?",
    "a3": lambda st: "Back on spot 2" if [s for s in st if s["do"] == "walk"][-1]["to"] == 2 else "?",
    "h1": lambda st: str(_n(st, "wave")),
    "h3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][-1].capitalize(),
    "h4": lambda st: {"dance": "Dancing", "cheer": "Cheering", "hearts": "Hearts"}[st[-1]["do"]],
    "b1": lambda st: str(_n(st, "jump")),
    "b2": lambda st: "Once" if _n(st, "confetti") == 1 else "?",
    "d1": lambda st: {"spin": "Spins", "say": 'Says "Fancy!"', "jump": "Jumps"}.get(
        next((s["do"] for s in st if s["do"] != "wear"), ""), "?"),
    "d2": lambda st: {"sunhat": "Sun hat", "party": "Party hat"}.get(
        [s["key"] for s in st if s["do"] == "wear" and s.get("slot") == "hat"][-1], "?"),
    "d3": lambda st: str(_n(st, "spin")),
    "e1": lambda st: {"hop": "Hops", "spin": "Spins"}.get(st[-1].get("name"), "Says hi" if st[-1]["do"] == "say" else "?"),
    "e2": lambda st: str(sum(1 for s in st if s["do"] == "pet_trick" and s["name"] == "fetch")),
    "e3": lambda st: str(sum(1 for s in st if s["do"] == "pet_trick" and s["name"] == "hop")),
    "t1": lambda st: "Small, like at the start" if [s for s in st if s["do"] == "size"][-1]["to"] == 1 else "Big",
    "t2": lambda st: {"left": "Left", "right": "Right", "front": "At us"}[[s for s in st if s["do"] == "look"][-1]["way"]],
    "l1": lambda st: _said(st)[0],
    "l2": lambda st: _said(st)[0],
    "v1": lambda st: _said(st)[0],
    "v2": lambda st: _said(st)[-1],
    "w1": lambda st: str(_n(st, "jump")),
    "w2": lambda st: "Once" if _n(st, "jump") == 1 else "?",
    "r1": lambda st: "Sad" if [s["mood"] for s in st if s["do"] == "feel"][0] in ("happy", "silly", "cool") else "?",
    "r2": lambda st: "6" if 1 <= int(_said(st)[0]) <= 6 else "?",
    "r3": lambda st: "2" if _n(st, "jump") >= 2 else "?",
    "c1": lambda st: str(_n(st, "walk")),
    "c2": lambda st: _said(st)[-1],
    "k1": lambda st: "3 times" if _n(st, "jump") == 3 and _n(st, "event") == 3 else "?",
    "k2": lambda st: "Jumps" if _n(_click(st, 1), "jump") and not _n(_click(st, 1), "cheer") else "?",
    "j1": lambda st: _said(st)[-1],
    "j2": lambda st: str(sum(1 for t in _said(st) if t.startswith("Hi "))),
    "j3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][-1].capitalize(),
    "s1": lambda st: _said(st)[-1],
    "s2": lambda st: _on_five(),
    "s3": lambda st: str(_n(st, "jump")),
    "n1": lambda st: str(_n(st, "wave")),
    "n2": lambda st: str(_n(st, "say")),
    "n3": lambda st: str(_n(st, "jump")),
    "u1": lambda st: str(_n(st, "note")),
    "u2": lambda st: {"C": "A long C", "G": "A long G"}.get(_last_note(st)["name"], "?") if _last_note(st)["beats"] == 2 else "?",
    "u3": lambda st: str(sum(1 for s in _note_steps(st) if s["name"] == "rest")),
    "p1": lambda st: str(_said(st)[0].count("Luna")),
    "p2": lambda st: str(_n(st, "jump")),
    "p3": lambda st: _said(st)[0],
    "g1": lambda st: _said(st)[0],
    "g2": lambda st: str(_n(st, "jump")),
    "g3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][0].capitalize(),
    "o1": lambda st: _said(st)[0],
    "o2": lambda st: _said(st)[0].split()[0],
    "o3": lambda st: str(_n(st, "dance")),
    "f1": lambda st: _said(st)[0],
    "f2": lambda st: [s["mood"] for s in st if s["do"] == "feel"][1].capitalize(),
    "f3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][1].capitalize(),
    "z1": lambda st: _said(st)[0],
    "z2": lambda st: _said(st)[0],
    "z3": lambda st: str(_n(st, "cheer")),
    "q1": lambda st: {(1, 0): "Only cheer", (1, 1): "Cheer and jump", (0, 1): "Only jump"}.get((_n(st, "cheer"), _n(st, "jump")), "?"),
    "q2": lambda st: _said(st)[-1],
    "q3": lambda st: _said(st)[-1],
    "i1": lambda st: _said(st)[0],
    "i2": lambda st: _said(st)[0],
    "i3": lambda st: _said(st)[0],
    "x1": lambda st: _said(st)[0],
    "x2": lambda st: _said(st)[0],
    "x3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][-1].capitalize(),
    "y1": lambda st: _said(st)[0],
    "y2": lambda st: _said(st)[0],
    "y3": lambda st: _said(st)[0],
    "wt1": lambda st: _said(st)[0],
    "wt2": lambda st: str(_n(st, "jump")),
    "wt3": lambda st: _said(st)[0],
    "hp1": lambda st: _said(st)[0],
    "hp2": lambda st: _said(st)[0],
    "hp3": lambda st: str(_n(st, "jump")),
    "df1": lambda st: str(_n(st, "wave")),
    "df2": lambda st: _said(st)[0],
    "df3": lambda st: [s["mood"] for s in st if s["do"] == "feel"][-1].capitalize(),
    "gr1": lambda st: str(_n(st, "jump")),
    "gr2": lambda st: _said(st)[0],
    "gr3": lambda st: _said(st)[0],
    "op1": lambda st: _said(st)[0],
    "op2": lambda st: str(_n(st, "jump")),
    "op3": lambda st: _said(st)[-1],
    "gl1": lambda st: str(_n(st, "jump")),
    "gl2": lambda st: _said(st)[-1],
    "gl3": lambda st: "No" if int(_said(st)[-1]) >= 10 else "Yes",
    "cl1": lambda st: _said(st)[0],
    "cl2": lambda st: str(_n(st, "wave")),
    "cl3": lambda st: _said(st)[0],
    "pp1": lambda st: _said(st)[0],
    "pp2": lambda st: str(_n(st, "jump")),
    "pp3": lambda st: _said(st)[-1],
}


def _on_five():
    """s2's guide code on a roll of 5, found by trying the dice seeds."""
    for seed in range(60):
        st = pixel.perform(pixel.LEVEL_BY_KEY["s2"]["reference"], seed=seed)["steps"]
        if _said(st)[:1] == ["5"]:
            return "Jumps" if _n(st, "jump") and not _n(st, "cheer") and not _n(st, "feel") else "?"
    return "no 5 rolled"


def run(key, code):
    return pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)


class EveryMissionHasATurn(unittest.TestCase):
    def test_every_mission_has_one(self):
        self.assertEqual(set(pixel.REMIXES), set(pixel.LEVEL_ORDER))
        self.assertEqual(set(CHANGED), set(pixel.LEVEL_ORDER))

    def test_the_guides_own_code_is_not_enough(self):
        for lv in pixel.LEVELS:
            with self.subTest(level=lv["key"]):
                self.assertFalse(run(lv["key"], lv["reference"])["remix"])

    def test_a_changed_program_does_the_mission_and_the_turn(self):
        for key, code in CHANGED.items():
            with self.subTest(level=key):
                out = run(key, code)
                self.assertIsNone(out["error"])
                self.assertTrue(out["stars"][0], out["reply"])
                self.assertTrue(out["remix"])

    def test_jumping_on_the_wrong_number_is_not_the_turn(self):
        self.assertFalse(run("w2", "for i in range(1, 6):\n    say(i)\n    if i == 4:\n        jump()")["remix"])


class GuessFirst(unittest.TestCase):
    def test_every_answer_is_what_really_happens(self):
        self.assertEqual(set(pixel.GUESSES), set(TRUTH))
        self.assertEqual(set(pixel.GUESSES), set(pixel.LEVEL_ORDER) - {"m1"})
        for key, (ask, choices, answer) in pixel.GUESSES.items():
            with self.subTest(level=key):
                steps = run(key, pixel.LEVEL_BY_KEY[key]["reference"])["steps"]
                self.assertEqual(TRUTH[key](steps), choices[answer])
                self.assertEqual(len(set(choices)), len(choices))


class TurnOverHttp(unittest.TestCase):
    setUp, tearDown, post, get = StudioOverHttp.setUp, StudioOverHttp.tearDown, StudioOverHttp.post, StudioOverHttp.get

    def test_it_pays_once_with_a_badge_and_shows_on_the_mission(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        first = self.post("/pixel/run", {"id": me, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.assertNotIn("remixed", first["rewards"])
        level = self.get(f"/pixel/level?id={me}&level=a1")
        self.assertEqual(level["remix"]["done"], False)
        self.assertEqual(level["remix"]["ask"], pixel.REMIXES["a1"][0])
        coins = server.pixel_entry(server.players[me])["coins"]
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": CHANGED["a1"]})
        self.assertTrue(out["rewards"]["remixed"])
        self.assertEqual(out["rewards"]["coins"], pixel.REMIX_COINS)
        self.assertIn("Remixer", [b["name"] for b in out["rewards"]["badges"]])
        self.assertEqual(server.pixel_entry(server.players[me])["coins"], coins + pixel.REMIX_COINS)
        again = self.post("/pixel/run", {"id": me, "level": "a1", "code": CHANGED["a1"]})
        self.assertNotIn("remixed", again["rewards"])
        self.assertEqual(again["rewards"]["coins"], 0)
        self.assertTrue(self.get(f"/pixel/level?id={me}&level=a1")["remix"]["done"])
        a1 = next(l for ch in again["state"]["chapters"] for l in ch["levels"] if l["key"] == "a1")
        self.assertTrue(a1["remixed"])

    def test_the_teacher_sees_how_many_turns(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/run", {"id": me, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.post("/pixel/run", {"id": me, "level": "a1", "code": CHANGED["a1"]})
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Mia")
        self.assertEqual(row["turns"], 1)

    def test_a_right_first_guess_pays_and_only_the_first_guess_counts(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        ref = pixel.LEVEL_BY_KEY["a1"]["reference"]
        self.assertEqual(self.get(f"/pixel/level?id={me}&level=a1")["guess"]["choices"], ["1", "2", "3"])
        self.assertNotIn("answer", json.dumps(self.get(f"/pixel/level?id={me}&level=a1")["guess"]))
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": ref, "guess": 1})
        self.assertEqual(out["rewards"]["guess"], {"right": True, "answer": "2"})
        self.assertEqual(out["rewards"]["coins"], pixel.COINS_FIRST + 3 * pixel.COINS_STAR + pixel.GUESS_COINS)
        again = self.post("/pixel/run", {"id": me, "level": "a1", "code": ref, "guess": 1})
        self.assertNotIn("guess", again["rewards"])
        self.assertIsNone(self.get(f"/pixel/level?id={me}&level=a1")["guess"])

    def test_a_wrong_guess_says_the_answer_and_pays_nothing_extra(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"], "guess": 2})
        self.assertEqual(out["rewards"]["guess"], {"right": False, "answer": "2"})
        self.assertEqual(out["rewards"]["coins"], pixel.COINS_FIRST + 3 * pixel.COINS_STAR)

    def test_a_first_finish_is_the_mission_win_not_a_turn(self):
        # My Move is the student's own code, so it may already do what Your turn asks.
        me = self.post("/join", {"name": "Mia"})["id"]
        move = 'feel("silly")\njump()\nspin()\ncheer()'
        for key in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("m1")]:
            self.post("/pixel/run", {"id": me, "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})
        first = self.post("/pixel/run", {"id": me, "level": "m1", "code": move})
        self.assertTrue(first["rewards"]["first"])
        self.assertNotIn("remixed", first["rewards"])
        self.assertFalse(self.get(f"/pixel/level?id={me}&level=m1")["remix"]["done"])
        again = self.post("/pixel/run", {"id": me, "level": "m1", "code": move})
        self.assertTrue(again["rewards"]["remixed"])

    def test_a_turn_that_breaks_the_mission_does_not_count(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("a b c")\nsay("x")\nsay(1/0)'})
        self.assertNotIn("remixed", out["rewards"])


if __name__ == "__main__":
    unittest.main()
