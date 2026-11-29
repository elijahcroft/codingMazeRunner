"""🤖 Bolt the lost robot, 🤝 secret handshakes, 🪨 the cave door and 🔔 doorbells: things in the Hang out that run on code.

Bolt hides somewhere new each day. It follows the student who finds it, does what they code, and
grows as they code it. A handshake is two bits of code, one from each friend: from then on their
high-fives play both.
"""
import ast
import random

import pixel
import pixel_power

# How many new things coded it takes, what Bolt is then, and the command that comes with it.
STAGES = ((0, "Rusty Bolt", "beep"), (2, "Shiny Bolt", "lights"), (5, "Propeller Bolt", "fly"),
          (9, "Bubble Bolt", "bubbles"), (14, "Rocket Bolt", "fireworks"), (20, "Golden Bolt", "rainbow"),
          (30, "Galaxy Bolt", "galaxy"))
POWERS = tuple(power for _, _, power in STAGES)
POWER_MS = {"beep": 500, "lights": 1100, "fly": 1600, "bubbles": 1300, "fireworks": 1300, "rainbow": 1500, "galaxy": 1600}
MOVES = ("say", "jump", "spin", "dance", "hearts", "stars", "confetti", "sound", "note", "wait")
MARK = ""            # how a power's step is told from words: no student can type it by accident
FOUND_COINS = 5
POKE_GAP = 4               # seconds before one Bolt does its code again for a click
# Where it can hide: x in the place, and how deep.
SPOTS = {"park": (200, .86), "beach": (200, .84), "night": (200, .86), "snowy": (120, .86), "candy": (150, .86),
         "space": (170, .86), "sea": (190, .86), "petpark": (242, .86)}

SHAKE_MOVES = ("jump", "spin", "wave", "dance", "cheer", "hearts", "stars", "confetti", "say", "sound", "note", "wait")
SHAKE_CHIPS = ("jump()", "spin()", "wave()", "dance()", "hearts()", 'sound("boing")', 'say("Wow!")')
SHAKE_STARTER = "jump()\nspin()\n"
SHAKE_STEPS = 8            # the most steps one half of a handshake plays
SHAKE_COINS = 10           # for both, the first time two friends finish one
SHAKES_KEPT = 60


def stage(xp):
    """Which of STAGES a Bolt with this many new things coded is."""
    return max(i for i, (need, _, _) in enumerate(STAGES) if xp >= need)


def lost_place(day, places):
    """Where Bolt hides on this day: somewhere else than the day before, and the same for everyone."""
    spots = [place for place in SPOTS if place in places]
    return spots[day % len(spots)]


def chips(xp):
    return [f"{power}()" for power in POWERS[:stage(xp) + 1]] + ["jump()", "spin()", "dance()", "hearts()", 'say("Hello!")']


def starter(loops):
    return 'for i in range(2):\n    jump()\nbeep()\n' if loops else 'say("Hello!")\nbeep()\n'


def run(code, xp):
    """Bolt's code: its steps and what went wrong. A power it doesn't have yet says how to get it."""
    have = POWERS[:stage(xp) + 1]
    try:
        called = {n.func.id for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    except (SyntaxError, ValueError):
        called = set()
    for need, _, power in STAGES:
        if power in called and power not in have:
            left = need - xp
            return [], f"Bolt can't {power}() yet. Code {left} more new thing{'' if left == 1 else 's'} and it can!"
    steps, error = pixel_power.run_defs({p: f'say("{MARK}{p}")' for p in have}, code, MOVES, "Bolt", [*have, *MOVES])
    out = []
    for s in steps:
        power = s["text"][1:] if s["do"] == "say" and s["text"].startswith(MARK) else None
        out.append({"do": "power", "name": power, "ms": POWER_MS[power]} if power in have else s)
    return out, error


def shake_run(code):
    return pixel_power.run_defs({}, code, SHAKE_MOVES, "A handshake", SHAKE_MOVES)


# ---- 🪨 The cave door, at Night: three stones, each lit by a different student's code, open the
# Crystal cave. It shuts when the Hang out is empty, so every class opens it again.
CAVE = "cavern"
CAVE_STONES = 3
CAVE_COINS = 10            # for lighting a stone
CAVE_X, CAVE_DEEP = 240, .12          # the door in the Night place (pixel_hangout.js CAVE_DOOR)
CRYSTAL_COINS = 10         # for touching this week's crystal, once
CAVE_NOTES = ("C", "D", "E", "F", "G", "A", "B", "C2")      # the little crystals sing these, left to right
CRYSTALS = ("Ruby", "Amber", "Emerald", "Sapphire", "Amethyst", "Diamond")


def cave_job(day, opened, stone):
    """The puzzle on one of the stones. They get harder from left to right, and change each time the door shuts."""
    return random.Random(f"cave {day} {opened} {stone}").choice(pixel.RACE_JOBS[stone])


def cave_week(day):
    """Which week this is, counting from day 1: each has its own crystal."""
    return day // 7


# ---- 🔔 Doorbells: what a student's door does when a friend visits ----------------------------------
BELL_MOVES = ("say", "sound", "note", "hearts", "stars", "confetti", "wait")
BELL_CHIPS = ("ring()", 'say("Hello!")', 'sound("tada")', "hearts()", "stars()", 'note("C")')
BELL_STARTER = 'ring()\nsay("Hello!")\n'
BELL_GAP = 3               # seconds between two rings of one door


def bell_run(code):
    steps, error = pixel_power.run_defs({"ring": f'say("{MARK}ring")'}, code, BELL_MOVES, "A doorbell", ["ring", *BELL_MOVES])
    return [{"do": "power", "name": "ring", "ms": 900} if s["do"] == "say" and s["text"] == MARK + "ring" else s for s in steps], error
