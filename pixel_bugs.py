"""🫙 The Bug jar: a mistake that gets fixed is a bug caught.

When a show stops with an error and the next run works, the student catches
that kind of bug. Each kind has a card that says what it is and how to fix it,
so the jar doubles as a picture book of the mistakes every coder makes.
Finishing a 🐞 Fix it catches a Sneaky Fly (code that runs but does the wrong thing).
Catching pays nothing: it is there to make a mistake feel like a find, not a fail.
"""
import re

# key: (emoji, name, what it is, how to fix it, wrong line, right line)
BUGS = {
    "colon": ("🪲", "Colon Beetle", "A line that starts a block (for, if, def, while) needs a : at the end.",
              "Add a : at the very end of the line.", "for i in range(3)\n    jump()", "for i in range(3):\n    jump()"),
    "snail": ("🐌", "Push-in Snail", "The lines under a : must be pushed in, and lines side by side must line up.",
              "Use Tab to push a line in, or Backspace to pull it back.", "for i in range(3):\njump()", "for i in range(3):\n    jump()"),
    "quote": ("🐛", "Quote Caterpillar", 'Words need a " at both ends.',
              'Add the missing ". Hold Shift and press the " key.', 'say("Hello)', 'say("Hello")'),
    "bracket": ("🦗", "Bracket Cricket", "Every ( needs a ) to close it, and every [ needs a ].",
                "Count the brackets. Add the one that is missing.", "jump(", "jump()"),
    "typo": ("🐜", "Typo Ant", "A word is spelled a bit wrong, so the computer doesn't know it.",
             "Check each letter. It has to match exactly.", "jupm()", "jump()"),
    "capital": ("🦋", "Capital Butterfly", "Python cares about BIG and small letters. Say is not say.",
                "Use small letters, the same as the word you made.", 'Say("Hi")', 'say("Hi")'),
    "equals": ("🐝", "Equals Bee", "One = puts a value in a name. Two == ask if things are the same.",
               "To ask a question, use ==.", "roll = 6\nif roll = 6:\n    cheer()", "roll = 6\nif roll == 6:\n    cheer()"),
    "join": ("🐞", "Join-up Ladybug", "Things in a list need commas, and words are joined with +.",
             "Add the comma or the + between the two things.", 'names = ["Ana" "Ben"]', 'names = ["Ana", "Ben"]'),
    "missing": ("🦟", "Missing Mosquito", "A name is used before it has anything in it.",
                "Set it on a line above first, like  points = 0", "points += 2", "points = 0\npoints += 2"),
    "forever": ("🕷️", "Forever Spider", "A loop that never stops, or a def that calls itself again and again.",
                "Make something change each time round, so the loop can end.", "n = 5\nwhile n > 0:\n    say(n)", "n = 5\nwhile n > 0:\n    say(n)\n    n = n - 1"),
    "sneaky": ("🪰", "Sneaky Fly", "The code runs, but it does the wrong thing. No red message!",
               "Watch the show, find the line that does it, change it.", "for i in range(2):\n    jump()", "for i in range(3):\n    jump()"),
    "mystery": ("🦠", "Mystery Germ", "A rare bug that doesn't fit the others.",
                "Read the message slowly. It says which line and what to change.", "", ""),
}
ORDER = list(BUGS)
FEED_NEW = True     # the projector hears about a student's first catch of each kind
BADGE_KINDS = 6     # 🫙 Bug Collector: this many kinds in the jar

# Not a bug: something that isn't open yet, or the computer not answering.
_NOT_A_BUG = re.compile(r"isn't open yet|🔒|didn't answer|isn't open|You'll get it")

# Checked in order: the first match wins. The message is the student's own plain one (pixel.py).
_RULES = [
    ("forever", r"never stopped|never stops|too many times|forever|took too long|too long to"),
    ("snail", r"pushed in|push (it|them|the)\b|line up|lines up|lined up|too far to the right|Tab\b|indent"),
    ("missing", r"has nothing in it yet|Set it on a line above|Start it on a line above|got nothing back|return only works"),
    ("capital", r"Capital letters|small letters|BIG letters"),
    ("equals", r"==|One  =  |two equals"),
    ("colon", r"\bcolon\b|a  :  at|with a  :|  :  at the end|End the line with a  :"),
    ("quote", r"quote|  \"  |\" at both|f-string"),
    ("bracket", r"bracket|  \(  |  \)  |  \[  |  \]  |\( straight after|add brackets"),
    ("join", r"comma|  \+  |joined|join them|join words"),
    ("typo", r"I don't know|Did you mean|spelling|isn't part of|doesn't understand|has no  \""),
]
_RULES = [(k, re.compile(p)) for k, p in _RULES]
_UNKNOWN = re.compile(r"I don't know '([^']+)'")


def kind(error):
    """Which bug a plain error message is, or None when it isn't a mistake in the code."""
    if not error or _NOT_A_BUG.search(error):
        return None
    msg = re.sub(r"^Line \d+: ", "", error)
    unknown = _UNKNOWN.match(msg)
    if unknown and unknown[1] != unknown[1].lower() and unknown[1].lower() in msg.lower().replace(unknown[1].lower(), "", 1):
        return "capital"                # I don't know 'Say'. Did you mean say("Hello")?
    for key, rule in _RULES:
        if rule.search(msg):
            return key
    return "mystery"


def card(key):
    e, name, what, fix, bad, good = BUGS[key]
    return {"key": key, "emoji": e, "name": name, "what": what, "fix": fix, "bad": bad, "good": good}


def cards():
    return [card(k) for k in ORDER]


def catch(entry, key):
    """Put one bug of this kind in the jar. Returns what the page shows: the card, and whether it's new."""
    jar = entry.setdefault("bugs", {})
    new = key not in jar
    jar[key] = jar.get(key, 0) + 1
    return dict(card(key), new=new, kinds=len(jar), count=jar[key])


# ---- 🐞 Wild bugs in the Hang out -------------------------------------------------------------------
# A few bugs crawl round the Hang out each day, different for each student. Standing on one opens
# a short bit of code it's hiding in: tap the line with the bug, then pick the fix. No typing, no
# timer, and a wrong tap only gives a hint. Each puzzle only uses what the student has met in
# missions: `needs` is the chapter (pixel.CHAPTERS) a finished mission must reach.
# A puzzle: (needs, lines, bad line, fix, wrong fix, goal or None). A fix with a new line keeps both.
PUZZLES = {
    "colon": [(2, ["for i in range(3)", "    jump()", 'say("Done!")'], 0, "for i in range(3):", "for i in range(3);", None),
              (9, ["def boogie()", "    jump()", "boogie()"], 0, "def boogie():", "def boogie:", None),
              (9, ["for i in range(1, 6):", "    if i == 3", "        jump()"], 1, "    if i == 3:", "    if i == 3.", None)],
    "snail": [(2, ["for i in range(2):", "jump()", 'say("Done!")'], 1, "    jump()", "jump();", None),
              (0, ['say("Hi")', "   jump()", 'say("Bye")'], 1, "jump()", "      jump()", None)],
    "quote": [(0, ['say("Hello)', "jump()"], 0, 'say("Hello")', "say(Hello)", None),
              (1, ['feel(happy")', "wave()"], 0, 'feel("happy")', "feel(happy)", None),
              (7, ['for name in ["Ana", "Ben]:', '    say("Hi " + name)'], 0, 'for name in ["Ana", "Ben"]:', 'for name in [Ana, Ben]:', None)],
    "bracket": [(0, ["jump()", 'say("Wow!"', "jump()"], 1, 'say("Wow!")', 'say("Wow!"(', None),
                (2, ["for i in range(3:", "    jump()"], 0, "for i in range(3):", "for i in range(3)):", None),
                (1, ["wave()", "cheer(", 'say("Yay!")'], 1, "cheer()", "cheer(()", None)],
    "typo": [(0, ["jupm()", 'say("Yay!")'], 0, "jump()", "jumpp()", None),
             (1, ['say("Hi")', "wvae()"], 1, "wave()", "wav()", None),
             (2, ["for i in rnage(2):", "    jump()"], 0, "for i in range(2):", "for i in rang(2):", None)],
    "capital": [(0, ['Say("Hello")', "jump()"], 0, 'say("Hello")', 'SAY("Hello")', None),
                (2, ["For i in range(2):", "    jump()"], 0, "for i in range(2):", "FOR i in range(2):", None),
                (8, ['name = "Luna"', "say(Name)"], 1, "say(name)", 'say("Name")', None)],
    "equals": [(9, ["for i in range(1, 4):", "    if i = 3:", "        jump()"], 1, "    if i == 3:", "    if i === 3:", None),
               (10, ["roll = randint(1, 6)", "if roll = 6:", "    cheer()"], 1, "if roll == 6:", "if roll =: 6:", None)],
    "join": [(7, ['for name in ["Ana" "Ben"]:', '    say("Hi " + name)'], 0, 'for name in ["Ana", "Ben"]:', 'for name in ["Ana" + "Ben"]:', None),
             (8, ['name = "Luna"', 'say("I am " name)'], 1, 'say("I am " + name)', 'say("I am " - name)', None)],
    "missing": [(8, ["say(n)", "n = 5"], 0, "n = 5\nsay(n)", 'say("n")', "Say what n holds"),
                (8, ["total = total + 2", "say(total)"], 0, "total = 2", "total + 2 = total", None)],
    "forever": [(12, ["n = 3", "while n > 0:", "    say(n)"], 2, "    say(n)\n    n = n - 1", "    say(n + 1)", "Count down 3, 2, 1, then stop")],
    "sneaky": [(2, ["for i in range(2):", "    jump()"], 0, "for i in range(3):", "for i in range(2, 3):", "Jump 3 times"),
               (0, ['say("Hi Ben")'], 0, 'say("Hi Ana")', 'say("Hi Ben!")', "Say hi to Ana"),
               (1, ['feel("sad")', 'say("I am happy")'], 0, 'feel("happy")', 'feel("sad!")', "Look happy, then say so")],
}
WILD_EACH_DAY = 3
WILD_COINS = 5
WILD_SHOW_AFTER = 2       # wrong taps before the bug sits on its line
WILD_PLACES = ("park", "wedding", "beach", "night", "snowy", "candy", "space", "sea", "petpark")


def puzzles_for(known):
    """(kind, index) for every puzzle a student who has reached chapter `known` can read."""
    return [(k, i) for k in ORDER for i, pz in enumerate(PUZZLES.get(k, [])) if pz[0] <= known]


def wild_on(day, pid, known, places, have=()):
    """Today's wild bugs for one student: where each sits and which puzzle it hides in.
    Kinds not in their jar yet come first, and each bug is a different kind."""
    import random
    rng = random.Random(f"bugs {day} {pid}")
    pool, here = puzzles_for(known), [p for p in WILD_PLACES if p in places]
    if not pool or not here:
        return []
    rng.shuffle(pool)
    pool.sort(key=lambda kp: kp[0] in have)
    picked, used = [], set()
    for k, i in pool:
        if k not in used:
            picked.append((k, i))
            used.add(k)
        if len(picked) == WILD_EACH_DAY:
            break
    spots = rng.sample(here, min(len(here), len(picked)))
    return [{"place": place, "x": rng.randint(30, 290), "deep": round(rng.uniform(.4, .92), 2), "kind": k, "n": i}
            for (k, i), place in zip(picked, spots)]


def puzzle_public(kind, n):
    """What the page shows before the right line is found: the lines and the goal, not the answer."""
    needs, lines, bad, fix, wrong, goal = PUZZLES[kind][n]
    return {"lines": lines, "goal": goal}


# ---- 🐞 Bug swarm: the whole class catches a swarm together (the teacher starts it) ------------------
# Every kind in a swarm has a puzzle for a beginner, and a student who knows more gets a harder
# puzzle of the same kind. No winners or losers: everyone fills the same jar.
SWARM_KINDS = tuple(k for k in ORDER if any(pz[0] == 0 for pz in PUZZLES.get(k, [])))
SWARM_SECONDS = 5 * 60
SWARM_MIN, SWARM_MAX, SWARM_EACH = 8, 24, 2      # bugs: two for each student here, within these
SWARM_COINS = 3            # each catch
SWARM_BONUS = 10           # everyone who caught one, when the swarm is all caught


def swarm_make(seed, places, students):
    import random
    rng = random.Random(seed)
    here = [p for p in WILD_PLACES if p in places] or list(places[:1])
    n = max(SWARM_MIN, min(SWARM_MAX, SWARM_EACH * students))
    return [{"id": j, "place": here[j % len(here)], "x": rng.randint(30, 290), "deep": round(rng.uniform(.4, .92), 2),
             "kind": rng.choice(SWARM_KINDS)} for j in range(n)]


def swarm_puzzle(kind, known, seed):
    """The puzzle one student gets for one swarm bug: the hardest of its kind they can read, or a beginner one."""
    import random
    ok = [n for n, pz in enumerate(PUZZLES[kind]) if pz[0] <= max(0, known)]
    top = max(PUZZLES[kind][n][0] for n in ok)
    return random.Random(seed).choice([n for n in ok if PUZZLES[kind][n][0] == top])


# ---- 🛠️ Make a bug for the class: a student writes code that works, then breaks one line ---------------
MAKE_AFTER = 3            # kinds in the jar before a student can make one
MAKE_LINES = 4
MAKE_WIDE = 40
MADE_MAX = 80             # bugs kept for the class (one each; the oldest go first)
MADE_CAUGHT_COINS = 2     # for the maker, each time a classmate catches theirs
# The chapter (pixel.CHAPTERS) whose mission first uses each idea: a made bug only goes to students who've met it.
NEEDS_WORDS = (("for ", 2), ("def ", 9), ("if ", 9), ("elif", 14), ("else", 11), ("while ", 12), ("randint", 10), ("choice", 10),
               ("[", 7), (" = ", 8), ("+=", 14), ("append", 13), ("{", 20), (" and ", 19), (" or ", 19), ("!=", 19),
               ("return", 18), ("note(", 16), ("wear(", 4), ("pet(", 5), ("pet_trick", 5), ("grow(", 6), ("shrink(", 6),
               ("look(", 6), ("len(", 17), ("upper", 8))


def made_needs(code):
    return max([ch for word, ch in NEEDS_WORDS if word in code], default=0)


def _wrong_fix(lines, bad, broken, perform):
    """A second fix to pick from that is also wrong: the good line with one more mistake of another kind."""
    good, out = lines[bad], []
    for i, ch in enumerate(good):
        if ch in ':()"[],+=':
            out.append(good[:i] + good[i + 1:])
    out += [good + ")", good.replace('"', "'", 1) + '"', good.capitalize()]
    for cand in out:
        if cand in (good, broken) or not cand.strip():
            continue
        code = "\n".join(lines[:bad] + [cand] + lines[bad + 1:])
        if perform(code)["error"]:
            return cand
    return None


def make_check(lines, bad, broken, perform, word_ok):
    """A student's bug, checked: (puzzle dict, None) or (None, why not, in plain words)."""
    if not isinstance(lines, list) or not all(isinstance(l, str) for l in lines) or not isinstance(broken, str):
        return None, "bad"
    lines = [l.rstrip() for l in lines][:MAKE_LINES]
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return None, "Write some code first."
    if any(len(l) > MAKE_WIDE for l in lines) or len(broken) > MAKE_WIDE:
        return None, f"Keep each line short: {MAKE_WIDE} letters at most."
    if not all(word_ok(l) for l in lines + [broken]):
        return None, "Pick kinder words for your code."
    if not isinstance(bad, int) or isinstance(bad, bool) or not 0 <= bad < len(lines) or not lines[bad].strip():
        return None, "Tap the line you want to break."
    out = perform("\n".join(lines))
    if out["error"]:
        return None, "First make your code work. " + out["error"]
    if not out["steps"]:
        return None, "Your code should make your pal do something, like  jump()"
    if broken.rstrip() == lines[bad]:
        return None, "Now change that line to put a bug in it."
    broke = perform("\n".join(lines[:bad] + [broken.rstrip()] + lines[bad + 1:]))
    k = kind(broke["error"])
    if not k or k == "mystery":
        return None, "That line still works! Make a mistake a computer would stop at, like taking away a  )  or a  :"
    wrong = _wrong_fix(lines, bad, broken.rstrip(), perform)
    if not wrong:
        return None, "Try breaking a different line."
    shown = lines[:bad] + [broken.rstrip()] + lines[bad + 1:]
    return {"lines": shown, "bad": bad, "fix": lines[bad], "wrong": wrong, "kind": k, "needs": made_needs("\n".join(lines))}, None
