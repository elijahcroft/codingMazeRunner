"""🔋 Pal power and 🔧 Tinker tags: the toys in the Hang out run on code students can change.

A toy has one command of its own, like splash(), plus the ones in TOY_COMMANDS.
"""
import ast
import re

import pixel

SPEEDS = {"relaxed": 20 * 60, "normal": 15 * 60, "lots": 10 * 60}     # how long a full battery lasts
BARS = 5
CHARGE = {"tinker": 1 / 3, "code": 8 / 15, "mission": 1}              # how much of a full battery each one gives
TINKER_FOR = 5 * 60        # seconds a student's version of a toy stays for everyone
TINKER_GAP = 1             # seconds between one student's runs
TINKER_STEPS = 14          # the most steps a toy plays
SHAPE_MAX = 2              # times a day the same shape of code (only its numbers or words changed) charges
CODE_MAX = 600
ANSWER_AFTER = 2           # misses before an answer to follow shows
TOY_COMMANDS = ("play", "say", "sound", "note", "hearts", "stars", "confetti", "jump", "spin", "dance", "wait")
CHIPS = ("jump()", "hearts()", "stars()", "spin()", 'sound("boing")', 'note("C")', 'say("Wow!")')
MS = {"play": 900, "say": 1300, "sound": 300, "hearts": 700, "stars": 700, "confetti": 700, "jump": 620, "spin": 560, "dance": 900, "wave": 900, "cheer": 900}


OWN = {"stars": "twinkle", "snow": "snowfall"}       # stars() and snow() are a pal's commands already


def own(toy):
    """The toy's own command."""
    return OWN.get(toy, toy)


# ⚡ Chapter powers: a finished chapter's idea, used in a toy's code. The first time: POWER_COINS.
# (chapter, icon, name, what to do, check(report, toy))
POWERS = (
    ("b", "🔁", "Loop power", "Play your toy 3 times with a for loop.", lambda r, t: r.fors >= 1),
    ("l", "📋", "List power", "Say each word in a list, with a for loop.", lambda r, t: r.lists >= 1 and r.fors >= 1),
    ("w", "🤔", "If power", "Use an if in your toy's code.", lambda r, t: r.ifs >= 1),
    ("r", "🎲", "Surprise power", "Make your toy pick with randint() or choice().", lambda r, t: r.randoms >= 1),
    ("c", "⏳", "While power", "Play your toy with a while loop.", lambda r, t: r.whiles >= 1),
    ("u", "🧩", "Def power", "Make your own def and call it.", lambda r, t: any(d not in (own(t), "__init__") for d in r.defs)),
    ("f", "🗂️", "Card power", "Keep your toy's words in a dict.", lambda r, t: r.cards >= 1),
    ("fs", "💬", "Fill-in power", "Say an f-string with a { } in it.", lambda r, t: r.fstrings >= 1),
    ("wt", "🔠", "Word power", "Use .replace() or .split() in your toy.", lambda r, t: r.methods["replace"] + r.methods["split"] >= 1),
    ("hp", "🧺", "Helper power", "Use sum(), max(), min() or sorted() on a list.", lambda r, t: sum(r.calls[k] for k in ("sum", "max", "min", "sorted")) >= 1),
    ("dv", "🎛️", "Default power", "Make a def with a default, like  def go(times=2):", lambda r, t: r.defaults >= 1),
    ("gr", "🟩", "Grid power", "Read one square of a list of lists, like  grid[0][1]", lambda r, t: r.grid_reads >= 1),
    ("op", "🛟", "Safe power", "Use try: and except in your toy's code.", lambda r, t: bool(r.tree) and any(type(n).__name__ == "Try" for n in __import__("ast").walk(r.tree))),
    ("gl", "♾️", "Forever power", "Use while True, with a break.", lambda r, t: r.forevers >= 1 and r.forever_breaks >= 1),
    ("cl", "🏛️", "Class power", "Make a class and use it in your toy.", lambda r, t: r.classes >= 1),
)
POWER_COINS = 10


def report(toy, code):
    """What a toy's code did (a pixel.Report), for the ⚡ powers."""
    return pixel.perform(f"def {own(toy)}():\n    play()\n" + code, commands=TOY_COMMANDS)["report"]


def level(solved):
    """0 is plain lines, 1 is loops: what the toy's code starts with, from the missions this student has finished."""
    return int(any((stars or [False])[0] and key in pixel.LEVEL_BY_KEY and pixel.LEVEL_BY_KEY[key]["chapter"] >= 2
                   for key, stars in solved.items()))


def starter(toy, lv):
    return f"for i in range(2):\n    {own(toy)}()\n" if lv else f'{own(toy)}()\nsay("Wow!")\n'


def run(toy, code):
    """One go of a toy's code. Its own command is a def put above the student's lines."""
    return run_defs({own(toy): "play()"}, code, TOY_COMMANDS, "A toy", [own(toy), *(c for c in TOY_COMMANDS if c != "play")])


def run_defs(defs, code, commands, who, can):
    """Runs code with extra commands of its own ({name: what it does}), put above it as defs."""
    out = pixel.perform("".join(f"def {name}():\n    {does}\n" for name, does in defs.items()) + code, commands=commands)
    error, line, above = out["error"], out["line"], 2 * len(defs)
    closed = re.search(r"(\w+)\(\) isn't open yet", error or "")
    if closed:
        error = f"{who} can't {closed[1]}(). It can do: " + ", ".join(f"{c}()" for c in can) + "."
    if error:              # the defs above take lines that the student never sees
        error = re.sub(r"\b([Ll]ine )(\d+)", lambda m: m[1] + str(max(1, int(m[2]) - above)), error)
        if line and not error.startswith("Line "):
            error = f"Line {max(1, line - above)}: {error}"
    return out["steps"], error


def steps_for(steps, words_allowed):
    """The steps for the Hang out, and whether any words couldn't be shown."""
    out, hushed = [], False
    for s in steps:
        do = s["do"]
        if do == "say":
            if not (words_allowed or s["text"] in pixel.ROOM_SAYS):
                hushed = True
                continue
            step = {"do": do, "text": str(s["text"])[:pixel.LIVE_WORDS_MAX]}
        elif do == "note":
            step = {"do": do, "name": s["name"], "beats": s["beats"], "ms": pixel.NOTE_MS * s["beats"]}
        elif do == "sound":
            step = {"do": do, "name": s["name"]}
        elif do == "wait":
            step = {"do": do, "ms": min(2000, s["beats"] * 450)}
        elif do == "power":       # 🤖 one of Bolt's own (pixel_bolt.py)
            step = dict(s)
        elif do in MS:
            step = {"do": do}
        else:
            continue
        step.setdefault("ms", MS.get(do, 400))
        if len(out) >= TINKER_STEPS:
            break
        out.append(step)
    return out, hushed


def _tree(code, toy):
    """The code as Python sees it, with this toy's own name taken out, so the same code at two toys is the same code."""
    tree = ast.parse(code)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id == own(toy):
            n.id = "toy"
    return tree


def same(code, toy):
    return ast.dump(_tree(code, toy))


def shape(code, toy):
    """The code without its numbers and words, and with the same line again and again counted once."""
    tree = _tree(code, toy)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant):
            n.value = 0
        for part in ("body", "orelse"):
            rows = getattr(n, part, None)
            if isinstance(rows, list):
                kept = []
                for row in rows:
                    if not kept or ast.dump(row) != ast.dump(kept[-1]):
                        kept.append(row)
                setattr(n, part, kept)
    return ast.dump(tree)


def charges(mine, toy, code):
    """Whether this code is new enough to charge the battery: "" when it is, or what to do."""
    if same(code, toy) in mine["seen"] or same(code, toy) in (same(starter(toy, 0), toy), same(starter(toy, 1), toy)):
        return "That code has been used already. Change a number or a word, or add a line."
    if mine["shapes"].get(shape(code, toy), 0) >= SHAPE_MAX:
        return "You've changed the numbers here a lot. Now add a new line!"
    return ""


def keep(mine, toy, code):
    mine["seen"].append(same(code, toy))
    del mine["seen"][:-60]
    key = shape(code, toy)
    mine["shapes"][key] = mine["shapes"].get(key, 0) + 1


def answer(mine, toy, lv, first=None, chips=CHIPS):
    """Some code that would charge right now, for a student who is stuck."""
    first = first or f"{own(toy)}()"
    for tail in ([], *[[a] for a in chips], *[[a, b] for a in chips for b in chips if a != b]):
        if lv:
            code = "\n".join(["for i in range(3):"] + ["    " + c for c in [first, *tail]])
        else:
            code = "\n".join([first, first, *tail])
        if not charges(mine, toy, code):
            return code
    return first + "\n" + "\n".join(chips)
