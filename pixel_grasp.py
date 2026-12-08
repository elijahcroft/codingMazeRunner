"""💡 Understanding, not just typing (Pixel Pals).

The guide can be followed one key at a time without thinking about what a line means. This
adds two small steps about meaning, with nothing to fail and a way past each of them:

  👀 Try it first   before a new idea is typed: tap one part of some code and watch what changes
  🤔 Which line?    before a kind of line they've typed before: pick it by what it does
"""
import re

import pixel

# mission -> (code with one {} in it, the choices to tap, what they just saw).
# A choice is the text that goes in the {}, or (words on the button, text). Both of the first
# two choices have to look different on stage: test_pixel_grasp.py checks. Short and literal
# words: one idea a card. Never the guide's own code, so Guess first is still a real guess.
TRY_FIRST = {
    "a1": ("say({})", ['"Hi!"', '"I like cats"'], "Your pal says these words."),
    "a2": ("{}", [("jump on top", 'jump()\nsay("Boo!")'), ("say on top", 'say("Boo!")\njump()')],
           "The top line goes first."),
    "a3": ("right({})", ["1", "3", "6"], "The number is how many steps."),
    "h3": ("feel({})", ['"angry"', '"silly"', '"cool"'], "This word picks the face."),
    "b1": ("for i in range({}):\n    jump()", ["2", "3"], "🔁 The number is how many times."),
    "b2": ("for i in range(3):\n    jump()\n{}", [("wave pushed in", "    wave()"), ("wave not pushed in", "wave()")],
           "Pushed in: 🔁 every time. If not: 1 time."),
    "d1": ("wear({})", ['"tiara"', '"shades"', '"sunhat"'], "This word picks what to wear."),
    "e1": ("pet({})\npet_trick(\"spin\")", ['"frog"', '"bunny"', '"kitten"'], "This word picks the pet."),
    "t2": ("look({})\nwait(1)", ['"up"', '"down"', '"left"'], "This word picks where to look."),
    "l1": ("for i in range({}):\n    say(i)", ["2", "4"], "i counts. It starts at 0."),
    "l2": ("for pal in {}:\n    say(pal)", [("2 names", '["Mo", "Zed"]'), ("3 names", '["Mo", "Zed", "Kit"]')],
           "🔁 One time for each name."),
    "v1": ("word = {}\nsay(word)", ['"Moon"', '"Pizza"'], "word keeps it. Your pal says what is inside."),
    "v2": ("hops = {}\nfor i in range(hops):\n    jump()", ["2", "3"], "hops keeps the number."),
    "w1": ("def hop_spin():\n    jump()\n    spin()\nsay(\"Ready\")\n{}",
           [("don't use it", ""), ("use it 1 time", "hop_spin()"), ("use it 2 times", "hop_spin()\nhop_spin()")],
           "def makes a move. Its name does it."),
    "w2": ("for i in range(1, 5):\n    say(i)\n    if i == {}:\n        spin()", ["2", "4"], "Yes? Spin! No? No spin."),
    "r1": ("feel(choice({}))", [("sad or cool", '["sad", "cool"]'), ("angry or sleepy", '["angry", "sleepy"]')],
           "🎲 A surprise! Tap the same one again."),
    "r2": ("say(randint({}))", ["1, 2", "50, 99"], "🎲 A surprise number between these two."),
    "k1": ("def on_click():\n    {}", [("jump", "jump()"), ("spin", "spin()")], "👆 It happens on every click."),
    "k2": ("def on_click():\n    if clicks() == {}:\n        spin()\n    else:\n        jump()", ["1", "2"], "Yes: spin. No: jump."),
    "c1": ("while x() < {}:\n    right(1)", ["4", "6"], "🔁 Keep going till it gets there."),
    "c2": ("n = {}\nwhile n > 0:\n    jump()\n    n = n - 1", ["2", "3"], "n gets smaller. At 0 it stops."),
    "j1": ("toys = {}\nsay(len(toys))", [("2 things", '["ball", "kite"]'), ("3 things", '["ball", "kite", "car"]')], "len counts the things."),
    "j2": ('names = ["Mo"]\n{}\nfor name in names:\n    say(name)', [("add 1 name", 'names.append("Zed")'), ("add 2 names", 'names.append("Zed")\nnames.append("Kit")')],
           "append adds one more."),
    "j3": ('toys = ["ball", "kite", "car"]\nsay(toys[{}])', ["0", "1", "2"], "The number picks one. It starts at 0."),
    "s1": ("total = 0\nfor i in range(3):\n    total += {}\n    say(total)", ["1", "10"], "This much is added each time."),
    "s2": ('roll = {}\nif roll == 6:\n    cheer()\nelif roll >= 4:\n    spin()\nelse:\n    wave()', ["6", "5", "2"],
           "The first yes wins."),
    "s3": ("def wiggle(n):\n    for i in range(n):\n        spin()\nwiggle({})", ["1", "3"], "n is this number."),
    "n1": ("for a in range(2):\n    for b in range({}):\n        jump()\n    spin()", ["1", "3"], "This many jumps, every round."),
    "u1": ("note({})", ['"C"', '"G"', '"C2"'], "This word picks the note."),
    "p1": ('word = "Ha"\nsay(word * {})', ["2", "5"], "* says it this many times."),
    "p2": ("say(len({}))", ['"cat"', '"rainbow"'], "len counts the letters."),
    "p3": ('word = "star"\nsay(word[{}])', ["0", "1", "3"], "The number picks a letter. It starts at 0."),
    "g1": ("def add_one(n):\n    return n + 1\nsay(add_one({}))", ["4", "9"], "return gives the answer back."),
    "g3": ('def size(n):\n    if n > 5:\n        return "big"\n    return "small"\nsay(size({}))', ["2", "8"], "The if picks the word."),
    "o1": ('for n in range(1, 6):\n    if n > 1 and n < {}:\n        say(n)', ["3", "5"], "Both questions have to say yes."),
    "o2": ('for animal in ["cat", "dog", "fish"]:\n    if animal == "cat" or animal == {}:\n        say(animal)', ['"dog"', '"fish"'], "One yes is enough for or."),
    "o3": ('for mood in ["happy", "sad"]:\n    if mood {} "sad":\n        feel(mood)', ["==", "!="], "== picks sad. != skips it."),
    "f1": ('card = {"pet": "frog", "hi": "Ribbit!"}\nsay(card[{}])', ['"pet"', '"hi"'], "The name in [ ] picks the fact."),
    "f2": ('card = {"mood": "happy"}\ncard["mood"] = {}\nfeel(card["mood"])', ['"sad"', '"cool"'], "The card keeps the new fact."),
    "f3": ('moods = {"sun": "happy", "rain": "sad"}\nfeel(moods[{}])', ['"sun"', '"rain"'], "The card turns a sky into a mood."),
    "z1": ('best = 0\nfor s in [{}]:\n    if s > best:\n        best = s\nsay(best)', ["3, 8, 5", "2, 1, 6"], "best ends up the biggest."),
    "z2": ('big = []\nfor s in [2, 8, 6]:\n    if s > {}:\n        big.append(s)\nsay(big)', ["5", "7"], "Only the ones more than that go in."),
    "z3": ('found = False\nfor p in ["dog", "cat"]:\n    if p == {}:\n        found = True\nsay(found)', ['"cat"', '"frog"'], "found turns True only if it's there."),
    "q1": ('pets = ["dog", "cat"]\nif {} in pets:\n    cheer()', ['"cat"', '"frog"'], "in asks: is it in the list?"),
    "q2": ('for s in ["a", "b", "c"]:\n    if s == {}:\n        break\n    say(s)', ['"b"', '"c"'], "break stops the loop right there."),
    "q3": ('for n in range(0, 7, {}):\n    say(n)', ["2", "3"], "The last number is the step size."),
    "i1": ('a = {"name": "Ana", "pet": "cat"}\nb = {"name": "Ben", "pet": "dog"}\nfor buddy in [a, b]:\n    say(buddy[{}])', ['"name"', '"pet"'], "Each time round, buddy is one card."),
    "i2": ('total = 0\nfor buddy in [{"stars": 2}, {"stars": {}}]:\n    total += buddy["stars"]\nsay(total)', ["1", "6"], "total adds up every card's stars."),
    "i3": ('a = {"name": "Ana", "stars": {}}\nb = {"name": "Ben", "stars": 5}\ntop = a\nfor buddy in [a, b]:\n    if buddy["stars"] > top["stars"]:\n        top = buddy\nsay(top["name"])', ["3", "8"], "top ends up the card with most stars."),
    "fs1": ('a = "Ana"\nb = "Ben"\nsay(f"{a} and {}")', ['{b}', 'b'], "Only what is in { } gets filled in."),
    "fs2": ('for n in range(1, {}):\n    say(f"Number {n}")', ["3", "5"], "The { } gets the new n each time."),
    "fs3": ('a = 6\nb = 2\nsay(f"{a {} b}")', ["+", "-"], "Python does the sum inside the { }."),
    "wt1": ('word = "cat"\nsay(word.replace("c", {}))', ['"b"', '"m"'], ".replace swaps one letter for another."),
    "wt2": ('for w in {}.split():\n    say(w)', ['"hi there"', '"one two three"'], ".split() cuts at each space."),
    "wt3": ('say(len({}))', ['"a b c".split()', '"a b c"'], "Words or letters? .split() makes words."),
    "hp1": ('say(sum({}))', ["[1, 2]", "[5, 5, 5]"], "sum adds up everything in the list."),
    "hp2": ('say({}([3, 8, 1]))', ["max", "min"], "max is the biggest. min is the smallest."),
    "hp3": ('for n in {}:\n    say(n)', ["sorted([3, 1, 2])", "[3, 1, 2]"], "sorted gives a new list, in order."),
    "dv1": ('def hop(times={}):\n    for i in range(times):\n        jump()\nhop()', ["1", "3"], "No number given? It uses the default."),
    "dv2": ('def greet(name="pal"):\n    say(f"Hi {name}")\ngreet({})', [("nothing", ""), '"Mo"'], "Give nothing, and the default is used."),
    "dv3": ('def show_off(times=2, mood="happy"):\n    feel(mood)\n    for i in range(times):\n        spin()\nshow_off({})', [("nothing", ""), '1, "silly"'], "Each one left out uses its default."),
    "op1": ('try:\n    say(int({}))\nexcept ValueError:\n    say("oops")', ['"5"', '"five"'], "except runs only if the try goes wrong."),
    "op2": ('for a in ["1", {}]:\n    try:\n        say(int(a) + 1)\n    except ValueError:\n        say("oops")', ['"2"', '"two"'], "One mistake doesn't stop the loop."),
    "op3": ('for k in [2, {}]:\n    try:\n        say(10 // k)\n    except ZeroDivisionError:\n        say("oops")', ["5", "0"], "Sharing by 0 is caught, not a crash."),
    "gl1": ('n = 0\nwhile True:\n    n += 1\n    say(n)\n    if n == {}:\n        break', ["2", "4"], "break is the only way out."),
    "gl2": ('put("star", {})\nwhile True:\n    right(1)\n    if touching("star"):\n        break', ["4", "7"], "The loop stops at the star."),
    "gl3": ('lives = {}\nwhile True:\n    lives -= 1\n    say(lives)\n    if lives == 0:\n        break', ["2", "4"], "The game ends when lives gets to 0."),
    "gr1": ("grid = [[1, 2], [3, 4]]\nsay(grid{})", ["[0][1]", "[1][0]"], "Row first, then the square."),
    "gr2": ('grid = [["cat", "dog"], ["fish", "bird"]]\nsay(grid{})', ["[1][1]", "[0][0]"], "Row first, then the square."),
    "gr3": ("count = 0\nfor row in [[1, 1], [0, {}]]:\n    for spot in row:\n        count += spot\nsay(count)", ["0", "1"], "Two loops visit every square."),
    "cl1": ('class Pet:\n    def __init__(self, name):\n        self.name = name\nsay(Pet({}).name)', ['"Rex"', '"Mo"'], "Each pet keeps the name you give it."),
    "cl2": ('class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hi(self):\n        say("Hi " + self.name)\nPet({}).hi()', ['"Rex"', '"Mo"'], "self is the pet the method is for."),
    "cl3": ('class Box:\n    def __init__(self):\n        self.n = {}\nb = Box()\nb.n += 1\nsay(b.n)', ["0", "5"], "Each thing keeps its own numbers."),
    "y1": ('card = {"a": "apple", "b": "bee"}\nfor key in card:\n    say({})', ["key", "card[key]"], "key is the name. card[key] is its fact."),
    "y2": ('votes = {"cake": 0}\nfor i in range({}):\n    votes["cake"] += 1\nsay(votes["cake"])', ["2", "5"], "+= 1 adds one each time round."),
    "y3": ('scores = {"Ana": 3, "Ben": 7}\nfor name in scores:\n    if scores[name] > {}:\n        say(name)', ["2", "5"], "Only scores more than this get said."),
}


def try_card(key):
    """What the page shows, or None for a mission with no new idea to try."""
    if key not in TRY_FIRST:
        return None
    code, choices, found = TRY_FIRST[key]
    return {"choices": [{"label": c if isinstance(c, str) else c[0], "code": try_code(key, i), "slot": c if isinstance(c, str) else c[1]} for i, c in enumerate(choices)],
            "before": code.split("{}")[0], "after": code.split("{}")[1], "found": found}


def try_code(key, n):
    code, choices, _ = TRY_FIRST[key]
    c = choices[n]
    return code.replace("{}", c if isinstance(c, str) else c[1]).rstrip()


def try_run(key, n, pal, seed=0):
    lv = pixel.LEVEL_BY_KEY[key]
    code = try_code(key, n)
    events = ("click",) * 3 if "def on_click" in code else ()
    out = pixel.perform(code, pal, events, seed, pixel.commands_for(key), lv.get("setup"))
    return pixel.public(out)


# ---- 🤔 Which line? ------------------------------------------------------------------------
# Two pieces of code, and what we want in plain words. Both are real code: one does something
# else, and a wrong pick says what it would do. Spelling and marks are never what's different.
# Nothing is asked that the line's own name gives away (which line jumps?): only numbers,
# left and right, a name or its word, and whether a line is in the loop. The guide pushes lines
# in and out by itself, so this is the one place they think about that.
def _times(n):
    return f"{n} time" + ("" if n == 1 else "s")


def _steps(n):
    return f"{n} step" + ("" if n == 1 else "s")


def _choices(line):
    """(what we want, right code, wrong code, what the wrong one does) for a line on its own, or None."""
    m = re.fullmatch(r"for \w+ in range\((\d+)\):", line)
    if m:
        n = int(m[1])
        return f"🔁 {_times(n)}", line, line.replace(m[1], str(n + 2)), f"🔁 {_times(n + 2)}"
    m = re.fullmatch(r"(right|left)\((\d+)\)", line)
    if m:
        way = "left" if m[1] == "right" else "right"
        arrow = {"right": "➡️ right", "left": "⬅️ left"}
        return f"{arrow[m[1]]}, {_steps(int(m[2]))}", line, f"{way}({m[2]})", f"{arrow[way]}, {_steps(int(m[2]))}"
    m = re.fullmatch(r"say\((i|n|name|word|letter|roll|points)\)", line)
    if m:
        return f"say what is inside {m[1]}", line, f'say("{m[1]}")', f"say the word {m[1]}"
    return None


def _in_loop(coach, i):
    """The same, for whether line i goes in the plain loop above it."""
    depth = lambda line: len(line) - len(line.lstrip())
    top = next((j for j in range(i - 1, -1, -1) if depth(coach[j]) == 0), None)
    if top is None or not coach[top].startswith("for ") or any(depth(c) != 4 or c.endswith(":") for c in coach[top + 1:i]) \
            or coach[i].endswith(":") or depth(coach[i]) > 4 or i == top + 1:
        return None
    block, bare = coach[top:i], coach[i].strip()
    inside, after = ["\n".join(block + [pad + bare]) for pad in ("    ", "")]
    if depth(coach[i]) == 4:
        return f"{bare} 🔁 every time", inside, after, "1 time, at the end"
    return f"{bare} 1 time, at the end", after, inside, "🔁 every time"


def pick_for(key, steps):
    """This mission's one 🤔 Which line?, for a kind of line the student has typed before
    (`steps` is ease_steps), or None. From memory lines get none: it would show the answer."""
    coach = [line for line, _ in pixel.LEVEL_BY_KEY[key]["coach"]]
    found = [(i, made) for make in (lambda i: _in_loop(coach, i), lambda i: _choices(coach[i].strip()))
             for i, step in enumerate(steps) if step in (1, 2) and (made := make(i))]
    if not found:
        return None
    i, (want, right, wrong, does) = found[0]
    at = (sum(map(ord, key)) + i) % 2            # which comes first is mixed up, but always the same for a mission
    return {"line": i, "want": want, "choices": [right, wrong] if at == 0 else [wrong, right], "right": at, "does": does}
