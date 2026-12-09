"""
Strange Planet: drive a rover across an alien planet with Python.

Every zone has ONE hidden physics rule that nobody explains. Students find it
by running code, watching the replay and reading the log, then write a
program that works with it. Each zone has three sites:

    A  Notice      a field measurement: the rule shows up, and the mission is
                   to find its number and report() it (Crumbling Crust and
                   the Portal Fields notice it on a normal mission instead)
    B  Use         the site can only be solved by using the rule on purpose
    C  Generalise  the rule's details differ per student, so only a program
                   built on sensors and variables works (and copying doesn't)

This is not the maze game. The rover never turns: it drives by compass on
open ground,

    north()  south(3)  east()  west(2)  wait()

and every square of driving (or wait) takes one tick of planet time. It
senses with look("east"), which says what's on the next square in words
("rock", "ice", "crater"...), and x() and y(), the square it's on. Each site
has a mission: reach the beacon, collect every sample, or report() a number
to mission control. Sensors arrive zone by zone. Student code runs in the
Light Cycles interpreter (cycles.Brain): a whitelist of the parse tree, so no
imports, attribute access or real builtins ever run on the teacher's laptop.

Map squares:
    #  rock          .  ground        S  start (ground)   G  beacon
    ~  ice           O  crater        *  sample           +  sunny ground
    P  portal pad

A site with a beacon is reached by stopping on it (with every sample
collected first, if there are any). Without a beacon, collecting the last
sample completes it. A variant with an "answer" is a field measurement:
report() the right number. Crystals are bonus pick-ups listed beside the map
(a variant's "crystals"), lying on top of whatever square they're on.

Every site has three stars: complete the mission, the site's bonus
challenge, and compact code (that many lines or fewer). Re-running to earn
them is the practice.
"""

import ast
import difflib
import random
import re
import zlib

from cycles import (DIRS, BotError, Brain, _Break, _Continue, _Frame, _TooLong,
                    syntax_message)

MAX_TICKS = 1000          # planet time before the rover gives up
PROGRAM_BUDGET = 200_000  # interpreter operations for one whole run
MAX_CODE = 4000           # characters in one program
MAX_PRINTS = 80           # print() lines kept: the LAST ones
MAX_MOVE = 50             # east(n) drives at most this many squares
BATTERY_MAX = 100
SUN_CHARGE = 2            # battery gained each tick the rover ends in sunlight

COMMANDS = ("north", "south", "east", "west", "wait")
COMPASS = {"north": 0, "east": 1, "south": 2, "west": 3}   # index into DIRS

# The zones in order, by key (a test checks ZONES matches). Each sensor
# arrives with a zone and stays for every zone after it.
ZONE_ORDER = ["landing", "ice", "wind", "crumble", "solar", "portals", "signal",
              "hops", "belts", "drill", "gates", "relay", "push", "laser", "cargo",
              "tour", "uncharted"]
SENSOR_ARRIVES = {
    "look": "landing", "at_beacon": "landing",
    "x": "ice", "y": "ice", "report": "ice",
    "tick": "wind",
    "samples_left": "crumble",
    "battery": "solar", "in_sun": "solar",
    "beacon_x": "signal", "beacon_y": "signal",
    "jump": "hops",
    "drill": "drill", "drills_left": "drill",
    "has_key": "gates", "key_x": "gates", "key_y": "gates",
    "next_x": "relay", "next_y": "relay", "flags_left": "relay",
    "distance": "laser",
    "cargo": "cargo", "home_x": "cargo", "home_y": "cargo",
    "sample_x": "cargo", "sample_y": "cargo",
    "gust_in": "uncharted",
}
SENSOR_ZONE = {name: ZONE_ORDER.index(key) for name, key in SENSOR_ARRIVES.items()}
RELAY_ZONE = ZONE_ORDER.index("relay")

# The typing help comes off a piece at a time as a student gets further, so by
# the end they write every character themselves. Each piece stays off once
# they've reached its zone, even back on old sites. "say" tells them once.
TYPE_YOURSELF = [
    {"key": "brackets", "zone": "wind",
     "say": "You're getting good, so now you try more yourself! Picking a word or "
            "pressing a chip won't add the brackets any more. Type  (  after the "
            "word: hold Shift and press 9."},
    {"key": "closing", "zone": "solar",
     "say": "New skill: closing brackets. Every  (  needs a  )  or the rover can't "
            "read the line. Hold Shift and press 0. 📋 Use as code has gone too, "
            "because you can write the code yourself now."},
    {"key": "quotes", "zone": "signal",
     "say": 'New skill: quotes. A word needs a  "  at both ends, so the rover knows '
            "it's a word and not a command:  look(\"east\") . Hold Shift and press "
            'the key that shows  " .'},
    {"key": "shapes", "zone": "belts",
     "say": "New skill: whole lines. Type all of  for i in range(3):  yourself. The  "
            ":  at the end (hold Shift and press ;) tells the rover more lines are "
            "coming under it."},
    {"key": "indent", "zone": "gates",
     "say": "New skill: pushing in. Press Tab on the line under a  :  and it moves "
            "right. That's how the rover knows the line belongs to the loop or if "
            "above it."},
    {"key": "names", "zone": "push",
     "say": "New skill: spelling. Words stop popping up now, because you know them! "
            "Stuck? Hold Ctrl and press Space to see the list."},
]

# What look() calls each square.
WORDS = {"#": "rock", ".": "ground", "S": "ground", "G": "beacon", "~": "ice",
         "O": "crater", "*": "ground", "+": "sun", "P": "pad",
         ">": "belt", "<": "belt", "^": "belt", "v": "belt",
         "k": "ground", "D": "gate", **{str(n): "ground" for n in range(1, 10)},
         "B": "boulder", "H": "home",
         # Halloween night: a lit house, a haunted one, candy on the ground,
         # and a grave (ground with a tombstone on it, where ghosts rise).
         "h": "house", "z": "haunted", "c": "ground", "g": "ground"}
# Every word look() can give back, for spotting one written without quotes.
LOOK_WORDS = set(WORDS.values()) | {"crack", "sample", "key", "flag", "sun", "candy", "ghost", "paint"}
OPEN_WORDS = {"empty", "open", "space", "free", "clear", "nothing", "floor", ""}


def check_look_words(node, words=LOOK_WORDS):
    """look() compared with a word it never gives back, like "wall" from the
    maze game or "Rock": the check is never true, so say so before it runs."""
    sides = [node.left] + node.comparators
    if not any(isinstance(s, ast.Call) and getattr(s.func, "id", "") == "look"
               for s in sides):
        return
    for s in sides:
        if isinstance(s, ast.Constant) and isinstance(s.value, str) and \
                s.value not in words:
            word = s.value.strip().lower()
            near = difflib.get_close_matches(word, words, 1, 0.6)
            raise BotError(f'look() never gives back "{s.value}". '
                           + ('An open square is "ground".' if word in OPEN_WORDS else
                              f'Did you mean "{near[0]}"?' if near else
                              'It gives back words like "rock", "ground" and '
                              '"crater", in small letters.'))


def check_drive_math(node):
    """A drive command in a sum, like  east(2) + south(2):  it gives back
    nothing to add, so say what to write instead of "not None"."""
    parts = node.values if isinstance(node, ast.BoolOp) else [node.left, node.right]
    for part in parts:
        name = getattr(getattr(part, "func", None), "id", "")
        if isinstance(part, ast.Call) and name in COMMANDS:
            raise BotError(f"{name}() drives the rover: it doesn't give back a "
                           f"number to add up. Put each command on its own line, "
                           f"and to go 3 squares write  {name}(3)")
BELTS = {"^": 0, ">": 1, "v": 2, "<": 3}   # which way each belt carries, into DIRS

# The maze game's words, each with what to write on this planet instead.
COMPASS_ONLY = ("This rover doesn't turn: it drives by compass. Write  "
                "north()  south()  east()  or  west(),  like  east(3)")
LOOK_INSTEAD = ('There\'s no "ahead" on this planet. To check the square to '
                'the east, write  look("east") == "rock"')
MAZE_HABITS = {
    "move": COMPASS_ONLY, "turn_left": COMPASS_ONLY, "turn_right": COMPASS_ONLY,
    "turn": COMPASS_ONLY, "forward": COMPASS_ONLY, "go": COMPASS_ONLY,
    "drive": COMPASS_ONLY, "steer": COMPASS_ONLY, "left": COMPASS_ONLY,
    "right": COMPASS_ONLY,
    "wall_ahead": LOOK_INSTEAD, "wall_left": LOOK_INSTEAD,
    "wall_right": LOOK_INSTEAD, "crater_ahead": LOOK_INSTEAD,
    "cracked_ahead": LOOK_INSTEAD,
    "at_goal": "Here it's  at_beacon()",
}
# Commands students guess for this planet's own things, which happen by
# driving (or are theirs to make with def).
PICK_UP = "Samples are picked up by driving over them: no command needed."
UNLOAD = ("Samples unload by themselves when the rover drives onto home 📦. "
          "home_x() and home_y() say where it is.")
GUESSES = {
    "pickup": PICK_UP, "pick_up": PICK_UP, "collect": PICK_UP, "grab": PICK_UP,
    "deliver": UNLOAD, "unload": UNLOAD, "drop": UNLOAD, "home": UNLOAD,
    "go_home": UNLOAD,
    "push": "Drive into a boulder to push it: east() pushes a boulder that's "
            "just east of the rover.",
    "unlock": "A gate opens when you drive into it holding a key: no command needed.",
    "open": "A gate opens when you drive into it holding a key: no command needed.",
    "laser": 'distance("east") measures how many squares the rover can drive east.',
    "measure": 'distance("east") measures how many squares the rover can drive east.',
    "go_to": "go_to() isn't built in: make it with  def go_to(tx, ty):  above "
             "where you use it (📻 Hints shows how). If you saved one, 🧰 "
             "Functions adds it to your code.",
    "knock": "knock() only works on Halloween night, where there are doors to knock on. 🎃",
    "candy": "candy() only works on Halloween night, where there's candy to count. 🎃",
    "trick_or_treat": 'To trick-or-treat, drive next to a house and knock on its '
                      'door, like  knock("north")',
}
LOOK_HOW = ('look() needs a direction in quotes: "north", "south", "east" or '
            '"west", like  look("east")')
JUMP_HOW = ('jump() needs a direction in quotes: "north", "south", "east" or '
            '"west", like  jump("east")')
DRILL_HOW = ('drill() needs a direction in quotes: "north", "south", "east" or '
             '"west", like  drill("east")')
DISTANCE_HOW = ('distance() needs a direction in quotes: "north", "south", "east" '
                'or "west", like  distance("east")')
KNOCK_HOW = ('knock() needs the way to the door in quotes: "north", "south", '
             '"east" or "west", like  knock("north")')
CARGO_MAX = 3             # samples the rover can carry home at once
# Squares that stop a slide, a belt ride or a gust, as rock does.
SOLID = "#DBhz"
HOUSES = "hz"   # a lit house and a haunted one: the rover can't drive in
# Commands that aren't plain driving, so a def can't take their name.
OWN_COMMANDS = ("look", "report", "jump", "drill", "distance", "knock")


def literal(node):
    """A number typed straight in, like 6 or -2 (not worked out by code)."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    return isinstance(node, ast.Constant)


READINGS = ("x", "y", "battery", "beacon_x", "beacon_y")   # where things are, not changes


def fixed(node):
    """Typed numbers only, maybe summed like 1+5: no sensor or variable in it."""
    return not any(isinstance(n, (ast.Name, ast.Call)) for n in ast.walk(node))


class _End(Exception):
    """The run is over (mission done, fall, flat battery, out of time): stop
    the program."""


def loop_size(node):
    """How many times a for loop goes round, when range() has plain numbers."""
    it = node.iter if isinstance(node, ast.For) else None
    if isinstance(it, ast.Call) and getattr(it.func, "id", None) == "range" and 1 <= len(it.args) <= 3 \
            and all(isinstance(a, ast.Constant) and type(a.value) is int for a in it.args) \
            and not (len(it.args) == 3 and it.args[2].value == 0):
        return len(range(*(a.value for a in it.args)))
    return None


class Rover(Brain):
    """One student's program driving one rover. Unlike a Light Cycles bot,
    the program runs once from top to bottom, and its commands move the rover."""
    look_words = LOOK_WORDS

    def __init__(self, code, world, sensors):
        self.world = world
        self.sensors = sensors            # every name the program may call
        self.prints = []
        self.globals = _Frame(module=True)
        self.funcs = {}
        self.ops = 0
        self.budget = PROGRAM_BUDGET
        self.steering = False
        self.depth = 0
        # When planet time last moved on, and the last drive of 0 squares, to
        # say why a while loop that stopped the rover never ends.
        self.seen_t = self.still_since = 0
        self.zero = None
        # The loops running now, inside out last: [line, times round, of how
        # many (when range() is given plain numbers), the loop's body]. The
        # replay shows the innermost: "🔁 time 2 of 5".
        self.loops = []
        if len(code) > MAX_CODE:
            raise BotError(f"Your program is too long: the limit is {MAX_CODE} "
                           f"characters (about 100 lines). Delete some comments "
                           f"or lines you don't need.")
        code = code.replace(" ", " ").replace("​", "").replace("﻿", "")
        self.source = code   # to quote a student's own line back to them
        try:
            self.tree = ast.parse(code)
        except SyntaxError as e:
            # The maze game's sensor isn't on this planet: give one that is.
            err = BotError(cant_read(e, code))
            err.syntax_line = e.lineno   # for the editor; the text already says it
            raise err
        # Every def in the program, so a call above its def can say where it is,
        # and the ones that ran, so a def nobody calls can be pointed out.
        self.defs = {n.name: n.lineno for n in ast.walk(self.tree)
                     if isinstance(n, ast.FunctionDef)}
        self.called = set()

    def run(self):
        try:
            self.run_block(self.tree.body, self.globals)
        except (_Break, _Continue):
            raise BotError("break and continue only work inside a loop.")

    def tick(self):
        self.ops += 1
        if self.world.t != self.seen_t:
            self.seen_t, self.still_since = self.world.t, self.ops
        if self.ops > self.budget:
            raise _TooLong("Your program ran too long")

    # Strange Planet's own wording for things the interpreter doesn't allow.
    def eval(self, node, frame):
        if isinstance(node, (ast.Call, ast.Name, ast.Constant)):     # the commonest kinds: none of the checks below is about them
            return super().eval(node, frame)
        if isinstance(node, (ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp,
                             ast.Subscript)):
            raise BotError("Lists and [ ] aren't part of Strange Planet — use a "
                           "few separate variables instead.")
        if isinstance(node, ast.JoinedStr):
            raise BotError("f-strings aren't part of Strange Planet. To print words "
                           'and a number use a comma:  print("tick", tick())')
        if isinstance(node, ast.Attribute):
            raise BotError("Dots like  random.choice  aren't part of Strange "
                           "Planet — use the commands and sensors, or make your "
                           "own with def.")
        if isinstance(node, ast.Compare):
            check_look_words(node, self.look_words)
        if isinstance(node, (ast.BinOp, ast.BoolOp)):
            check_drive_math(node)
        return super().eval(node, frame)

    def math(self, op, a, b):
        # Light Cycles' example uses its wall_ahead(): use this planet's sensor.
        if isinstance(op, (ast.BitAnd, ast.BitOr)):
            word = "and" if isinstance(op, ast.BitAnd) else "or"
            raise BotError(f'Use the word  {word}  to join two checks, like:  '
                           f'if look("east") == "rock" {word} look("south") == "rock":')
        return super().math(op, a, b)

    def mine(self, name, frame):
        return name in frame.vars or name in self.globals.vars

    def lookup(self, name, frame):
        if not self.mine(name, frame):
            if name.lower() in ("left", "right", "straight", "forward"):
                raise BotError(COMPASS_ONLY)
            if name.lower() in COMPASS:
                raise BotError(f'To drive, write  {name.lower()}()  with brackets. '
                               f'To name the direction, put it in quotes: '
                               f'"{name.lower()}"')
            if name in self.sensors and name not in self.defs:
                raise BotError(f"{name} needs brackets to run: write  {name}()")
            if name.lower() in self.look_words and name not in self.defs:
                raise BotError(f'Put quotes round words:  "{name.lower()}". look() '
                               f'gives back a word, like  look("east") == '
                               f'"{name.lower()}"')
            if name.lower() in NUMBER_WORDS:
                raise BotError(f"Use the number, not the word: write  "
                               f"{NUMBER_WORDS[name.lower()]}  instead of  {name}")
            try:
                return super().lookup(name, frame)
            except BotError as e:
                if "the variable" not in str(e):
                    raise
                raise BotError(f'I don\'t know the word  {name} . If you meant words, '
                               f'put quotes round them:  "{name}" . If you meant a '
                               f"number to remember, set it first, like  {name} = 0")
        return super().lookup(name, frame)

    def assign(self, name, value, frame):
        if name in ("x", "y") and name in self.sensors:
            raise BotError(f"{name}() is the rover's sensor for where it is, so "
                           f"{name} can't be a variable too. Pick another name, "
                           f"like  n  or  steps")
        if name in ("x", "y") and type(self) is Rover:
            # Before x() arrives too, on a level: code that works now would break
            # the day it does. (The Paint Shop and the farm have their own rules.)
            raise BotError(f"{name} is saved for one of the rover's own sensors (it comes "
                           f"later), so pick another name, like  n  or  steps")
        super().assign(name, value, frame)

    def run_statement(self, node, frame):
        self.world.line = node.lineno
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise BotError("import isn't allowed on Strange Planet — "
                           "everything you need is already here.")
        if isinstance(node, ast.FunctionDef) and \
                (node.name in COMMANDS or node.name in OWN_COMMANDS):
            raise BotError(f"{node.name}() is already one of the rover's commands — "
                           f"pick another name, like  def hop():")
        if isinstance(node, ast.Expr) and not isinstance(node.value, (ast.Call, ast.Name, ast.Tuple)) \
                and not (isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            if isinstance(node.value, ast.Constant) and node.value.value is Ellipsis:
                raise BotError("The hints' ... only marks where your own lines go. "
                               "Replace it with the commands you need.")
            if isinstance(node.value, (ast.BinOp, ast.BoolOp)):
                check_drive_math(node.value)
            # Worked out and then dropped: show where it could go.
            src = ast.get_source_segment(self.source, node.value) or ast.unparse(node.value)
            text = (f"That line checks something but doesn't use the answer. Put it "
                    f"after if or while, like:  if {src}:"
                    if isinstance(node.value, ast.Compare) else
                    f"That line works something out but doesn't use it. Keep it in a "
                    f"variable, like  n = {src}  or put it inside print() or report().")
            raise BotError(text if frame.module else
                           text + " Inside a def, return hands it back.")
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Tuple) and \
                all(isinstance(e, ast.Call) for e in node.value.elts):
            raise BotError("Put each command on its own line, with no comma "
                           "between them.")
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Name):
            name = node.value.id
            if name in self.sensors or name in self.defs:
                raise BotError(f"{name} needs brackets to run: write  {name}()")
            self.lookup(name, frame)   # left, north, or a name it doesn't know
            if frame.module:
                raise BotError("That line doesn't do anything on its own. "
                               "Commands need brackets, like  east()")
        if isinstance(node, (ast.If, ast.While)):
            check = node.test
            if isinstance(check, ast.UnaryOp) and isinstance(check.op, ast.Not):
                check = check.operand
            if isinstance(check, ast.Call) and isinstance(check.func, ast.Name) \
                    and check.func.id == "look":
                raise BotError('look() gives back a word, not True or False. Compare '
                               'it with a word:  if look("east") == "rock":')
        if isinstance(node, (ast.For, ast.While)):
            self.loops.append([node.lineno, 0, loop_size(node), node.body])
            try:
                super().run_statement(node, frame)
            finally:
                self.loops.pop()
                self.world.loop = self.loops[-1][:3] if self.loops else None
            return
        super().run_statement(node, frame)

    def run_loop_body(self, body, frame):
        if self.loops and self.loops[-1][3] is body:
            self.loops[-1][1] += 1
            self.world.loop = self.loops[-1][:3]
        return super().run_loop_body(body, frame)

    def call_user(self, fn, args):
        self.called.add(fn.name)
        want = len(fn.args.args)
        if len(args) != want:
            raise BotError(f"{fn.name}() doesn't take anything in the ( ), because "
                           f"it was made with  def {fn.name}():" if not want else
                           f"{fn.name}() needs {want} value{'s' if want > 1 else ''} "
                           f"in the ( ), like  {fn.name}({', '.join(['3'] * want)})")
        return super().call_user(fn, args)

    def direction(self, node, frame, how=LOOK_HOW):
        """look()'s or jump()'s direction: "east" in quotes, a variable
        holding it, or (forgiven) the bare word east."""
        if isinstance(node, ast.Name) and node.id.lower() in COMPASS and \
                not self.mine(node.id, frame):
            return node.id.lower()
        way = self.eval(node, frame)
        if not isinstance(way, str) or way.strip().lower() not in COMPASS:
            raise BotError(how)
        return way.strip().lower()

    def call(self, node, frame):
        if isinstance(node.func, ast.Attribute):
            raise BotError(f"{ast.unparse(node.func)}() isn't part of Strange "
                           f"Planet — use the commands and sensors, or make your "
                           f"own with def.")
        if not isinstance(node.func, ast.Name):
            raise BotError("I can only call plain commands, like  east()")
        if node.keywords:
            raise BotError("Commands don't take name=value arguments here.")
        name = node.func.id
        world = self.world
        if name in COMMANDS:
            args = [self.eval(a, frame) for a in node.args]
            if len(args) > 1:
                raise BotError(f"{name}() takes one number at most, like  {name}(3)")
            n = self.number(args[0], f"{name}()") if args else 1
            if args and literal(node.args[0]):
                world.typed = True   # a number typed in, not measured
            back = {"north": "south", "south": "north", "east": "west", "west": "east"}.get(name)
            if n < 0 and back and not fixed(node.args[0]):
                said = ast.unparse(node.args[0]).replace("'", '"')
                raise BotError(f"{name}({said}) asked to drive {n} squares, which is "
                               f"less than 0. Check what {said} is when the rover gets "
                               f"to this line: it should never be below 0.")
            if n < 0 and back:
                raise BotError(f"{name}() only drives {name}. To go the other way, "
                               f"use  {back}({-n})")
            if n < 0 or n > MAX_MOVE:
                raise BotError(f"{name}() can only go up to {MAX_MOVE} squares in one "
                               f"line. Use a smaller number.")
            if n == 0:
                said = ast.unparse(node.args[0]).replace("'", '"')
                self.zero = (f"{name}({said})", self.ops)
            for _ in range(n):
                world.act(name)
            return None
        if name == "look" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError(LOOK_HOW)
            return world.look(self.direction(node.args[0], frame))
        if name == "jump" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError(JUMP_HOW)
            world.act("jump", self.direction(node.args[0], frame, JUMP_HOW))
            return None
        if name == "distance" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError(DISTANCE_HOW)
            return world.distance(self.direction(node.args[0], frame, DISTANCE_HOW))
        if name == "drill" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError(DRILL_HOW)
            world.act("drill", self.direction(node.args[0], frame, DRILL_HOW))
            return None
        if name == "knock" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError(KNOCK_HOW)
            world.act("knock", self.direction(node.args[0], frame, KNOCK_HOW))
            return None
        if name == "report" and name in self.sensors:
            if len(node.args) != 1:
                raise BotError("report() sends one number, like  report(6)")
            value = self.eval(node.args[0], frame)
            if isinstance(value, bool) or not isinstance(value, int):
                raise BotError(f"report() sends a whole number, like  report(6), "
                               f"not {value!r}.")
            arg = node.args[0]
            # report(battery()) sends a reading, not a change: worth naming.
            reading = arg.func.id if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name) \
                and not arg.args and arg.func.id in READINGS else None
            world.report(value, not literal(arg), fixed(arg), reading)
            return None
        if name in self.sensors:
            if node.args:
                raise BotError(f"{name}() doesn't take anything in the ( ).")
            return world.sense(name)
        if name in SENSOR_ZONE:
            raise BotError(f"{name}() hasn't been unlocked yet: it arrives in "
                           f"{ZONE_NAMES[SENSOR_ZONE[name]]}.")
        if name in MAZE_HABITS and name not in self.funcs and name not in self.defs:
            raise BotError(MAZE_HABITS[name])
        if name in GUESSES and name not in self.funcs and name not in self.defs:
            raise BotError(GUESSES[name])
        if name == "print":
            args = [self.eval(a, frame) for a in node.args]
            line = " ".join(str(a) for a in args)
            world.note(line if len(line) <= 200 else line[:199] + "…")
            return None
        if name in ("str", "int"):
            raise BotError(f"{name}() isn't needed here. To print words and a "
                           f'number use a comma:  print("tick", tick())')
        if name in ("max", "min") and len(node.args) < 2:
            raise BotError(f"{name}() needs at least two numbers, like "
                           f"{name}(3, battery())")
        if name not in self.funcs and name in self.defs:
            raise BotError(f"{name}() is made with def further down, on line "
                           f"{self.defs[name]}. The program runs from the top, so "
                           f"move the def above the first line that uses {name}().")
        known = list(self.sensors) + list(self.funcs) + ["print", "max", "min", "abs", "range"]
        if name not in known and not difflib.get_close_matches(name.lower(), known, 1, 0.75):
            raise BotError(f"I don't know the command '{name}'. The rover's commands "
                           f"and sensors are the buttons under your code — or make "
                           f"{name}() yourself with def.")
        return super().call(node, frame)


class World:
    """The planet during one run: the rover, the hidden rules, and the replay."""

    def __init__(self, variant, rules):
        self.grid = [list(row) for row in variant["map"]]
        self.rows, self.cols = len(self.grid), len(self.grid[0])
        self.rules = rules
        self.v = variant
        self.r, self.c = next((r, c) for r, row in enumerate(self.grid)
                              for c, ch in enumerate(row) if ch in "SH")
        self.goal = next(((r, c) for r, row in enumerate(self.grid)
                          for c, ch in enumerate(row) if ch == "G"), None)
        self.mission = mission_of(variant)
        self.loop = None     # [line, times round, of how many]: see Rover.loops
        self.d = variant.get("dir", 1)   # the way the rover last drove: for drawing it
        self.t = 0
        self.battery = variant.get("battery", BATTERY_MAX)
        self.cracked = set()
        self.crack = None    # the square that just cracked, for the next frame
        self.crystals = {tuple(p) for p in variant.get("crystals", [])}
        self.bumps = self.pushes = 0
        self.gusted = []        # the ticks a gust pushed the rover
        self.computed = False   # the right report() was worked out by code
        self.sent = None        # the number report() sent on a measuring site
        self.reading = None     # (sensor, value) when report() sent a reading as it was
        self.copied = False     # report()ed the answer on a classmate's planet,
                                # or "old": the answer from before each had their own
        self.samples = {(r, c) for r, row in enumerate(self.grid)
                        for c, ch in enumerate(row) if ch == "*"}
        self.keys = {(r, c) for r, row in enumerate(self.grid)
                     for c, ch in enumerate(row) if ch == "k"}
        self.held = 0          # keys picked up and not used on a gate yet
        self.last_key = None   # where the last key was picked up
        self.locked = None     # the last gate the rover found locked
        # Flags by number: they count only in order, 1 first.
        self.flags = {int(ch): (r, c) for r, row in enumerate(self.grid)
                      for c, ch in enumerate(row) if ch.isdigit()}
        self.flag = 1          # the next flag to reach
        self.drills = variant.get("drills", 0)
        self.drill_out = False  # a drill() found none left
        self.sunlit = None      # (tick, square, battery) the last time it stood in sun
        self.how = None        # how the rover got onto its last square
        self.opened = None     # the square that just turned to ground, for the next frame
        self.moved = []        # squares a pushed boulder just changed, for the next frame
        self.stuck = None      # the last boulder that wouldn't move
        self.typed = False     # a drive was given a typed-in number
        self.laser = None      # the last distance() measured, for the next frame
        self.home = next(((r, c) for r, row in enumerate(self.grid)
                          for c, ch in enumerate(row) if ch == "H"), None)
        self.cargo = 0         # samples on board, not yet brought home
        self.picked = None     # the sample just picked up, for the next frame
        # Halloween night. Mystery houses ("m") are lit or haunted, picked
        # afresh for every run from the variant's seed.
        mystery = [(r, c) for r, row in enumerate(self.grid)
                   for c, ch in enumerate(row) if ch == "m"]
        if mystery:
            haunted = set(random.Random(variant.get("seed", 0)).sample(mystery, variant.get("haunts", 1)))
            for r, c in mystery:
                self.grid[r][c] = "z" if (r, c) in haunted else "h"
        self.start_map = ["".join(row) for row in self.grid] if mystery else None
        self.houses = {(r, c) for r, row in enumerate(self.grid)
                       for c, ch in enumerate(row) if ch == "h"}
        # The number to report(): written in the variant, or ("lit") all the
        # candy this run's lit houses give, for the witch's candy counts.
        self.answer = sum(self.treat(r, c) for r, c in self.houses) \
            if variant.get("answer") == "lit" else variant.get("answer")
        self.knocked = set()   # lit houses that have given their candy
        self.candies = {(r, c) for r, row in enumerate(self.grid)
                        for c, ch in enumerate(row) if ch == "c"}
        self.candy = 0         # candy in the bag
        self.no_door = 0       # knock()s with no house there
        self.spooked = None    # "ghost" or "haunted": what scared the rover off
        self.knock_at = None   # the house just knocked on, for the next frame
        self.ghosts = [g["path"] for g in variant.get("ghosts", [])]
        self.ghost_start = [g.get("start", 0) for g in variant.get("ghosts", [])]
        self.links = {}
        for a, b in variant.get("pairs", []):
            self.links[tuple(a)] = tuple(b)
            self.links[tuple(b)] = tuple(a)
        for a, b in variant.get("oneway", []):
            self.links[tuple(a)] = tuple(b)
        self.log = []
        self.prints = []
        self.line = 0        # the line of code running now, for the editor to follow
        self.frames = [self.frame()]
        self.end = None      # "goal", "wrong", "fell", "battery", "ticks" once it's over

    # ---- what the rover sees ----------------------------------------------

    def at(self, r, c):
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return self.grid[r][c]
        return "#"

    def ahead(self):
        dr, dc = DIRS[self.d]
        return self.r + dr, self.c + dc

    def sunny(self, r, c):
        if self.at(r, c) == "+":
            return True
        band = self.v.get("sun")
        if not band or self.at(r, c) == "#":
            return False
        return (c - self.sun_at(self.t)) % self.cols < band["width"]

    def in_sun(self):
        return self.sunny(self.r, self.c)

    def sun_at(self, t):
        band = self.v["sun"]
        return (band["start"] + t // band["every"]) % self.cols

    def gust_in(self):
        every = self.v.get("wind")
        if not every:
            return 0
        return every - self.t % every

    def ghost_squares(self, t):
        """Where every ghost is on tick t. A ghost floats to and fro along
        its path, a square a tick, starting `start` squares in."""
        spots = set()
        for path, start in zip(self.ghosts, self.ghost_start):
            span = 2 * (len(path) - 1) or 1
            i = (start + t) % span
            spots.add(tuple(path[i if i < len(path) else span - i]))
        return spots

    def look(self, way):
        dr, dc = DIRS[COMPASS[way]]
        r, c = self.r + dr, self.c + dc
        if (r, c) in self.ghost_squares(self.t):
            return "ghost"
        if (r, c) in self.candies:
            return "candy"
        if (r, c) in self.cracked:
            return "crack"
        if (r, c) in self.samples:
            return "paint" if "paint" in self.v else "sample"
        if (r, c) in self.keys:
            return "key"
        if (r, c) in self.flags.values() and self.flag_at(r, c) >= self.flag:
            return "flag"
        word = WORDS[self.at(r, c)]
        return "sun" if word == "ground" and self.sunny(r, c) else word

    def sense(self, name):
        if name == "at_beacon":
            return (self.r, self.c) == self.goal
        if name == "x":
            return self.c
        if name == "y":
            return self.r
        if name == "tick":
            return self.t
        if name == "samples_left":
            return len(self.samples)
        if name == "candy":
            return self.candy
        if name == "battery":
            return self.battery
        if name == "in_sun":
            return self.in_sun()
        if name == "gust_in":
            return self.gust_in()
        if name in ("beacon_x", "beacon_y"):
            if self.goal is None:
                return -1
            return self.goal[1] if name == "beacon_x" else self.goal[0]
        if name == "drills_left":
            return self.drills
        if name == "has_key":
            return self.held > 0
        if name in ("key_x", "key_y"):
            # The nearest key still lying there, else where the last one was.
            spot = min(self.keys, key=lambda p: (abs(p[0] - self.r) + abs(p[1] - self.c), p),
                       default=self.last_key)
            if spot is None:
                return -1
            return spot[1] if name == "key_x" else spot[0]
        if name == "cargo":
            return self.cargo
        if name in ("home_x", "home_y"):
            if self.home is None:
                return -1
            return self.home[1] if name == "home_x" else self.home[0]
        if name in ("sample_x", "sample_y"):
            # The nearest sample still out there.
            spot = min(self.samples, key=lambda p: (abs(p[0] - self.r) + abs(p[1] - self.c), p),
                       default=None)
            if spot is None:
                return -1
            return spot[1] if name == "sample_x" else spot[0]
        if name == "flags_left":
            return len(self.flags) - self.flag + 1
        if name in ("next_x", "next_y"):
            # The next flag, then the beacon once every flag is done.
            spot = self.flags.get(self.flag, self.goal)
            if spot is None:
                return -1
            return spot[1] if name == "next_x" else spot[0]
        raise BotError(f"I don't know the sensor '{name}'.")

    def distance(self, way):
        """How many squares the rover could drive `way` before something is
        in the way: rock, a crater, a boulder or a gate."""
        dr, dc = DIRS[COMPASS[way]]
        n = 0
        while self.at(self.r + dr * (n + 1), self.c + dc * (n + 1)) not in SOLID + "O":
            n += 1
        self.laser = [COMPASS[way], n]
        return n

    def flag_at(self, r, c):
        return next(n for n, p in self.flags.items() if p == (r, c))

    # ---- the replay ----------------------------------------------------------

    def frame(self, event=None):
        f = {"r": self.r, "c": self.c, "d": self.d, "t": self.t}
        if "battery" in self.rules:
            f["b"] = self.battery
        if self.v.get("sun"):
            f["sun"] = self.sun_at(self.t)
        if self.crack:
            f["x"] = self.crack
            self.crack = None
        if self.v.get("drills") is not None:
            f["dl"] = self.drills
        if self.held or self.last_key:
            f["k"] = self.held
        if self.flags:
            f["fl"] = self.flag
        if self.opened:
            f["g"] = self.opened   # a gate opened or a rock drilled: ground now
            self.opened = None
        if self.moved:
            f["m"] = self.moved    # [r, c, what's there now] for each square
            self.moved = []
        if self.laser:
            f["ls"] = self.laser
            self.laser = None
        if self.picked:
            f["p"] = self.picked
            self.picked = None
        if self.ghosts:
            f["gh"] = [list(p) for p in sorted(self.ghost_squares(self.t))]
        if self.knock_at:
            f["kn"] = self.knock_at   # [r, c, candy given]
            self.knock_at = None
        if self.houses or self.candies or self.candy:
            f["cy"] = self.candy
        if self.home:
            f["cg"] = self.cargo
        if self.line:
            f["ln"] = self.line
        if self.loop:
            f["lp"] = list(self.loop)
        if event:
            f["e"] = event
        return f

    def note(self, text):
        self.prints.append({"t": self.t, "text": text})
        del self.prints[:-MAX_PRINTS]

    def say(self, text):
        self.log.append(f"tick {self.t}: {text}")

    def finish(self, why, text):
        self.end = why
        self.say(text)
        self.frames.append(self.frame(why))
        raise _End()

    # ---- what the rover does -------------------------------------------------

    def leave(self):
        """The rover is about to leave its square: on crumbling ground it cracks."""
        if "crumble" in self.rules and self.at(self.r, self.c) in ".S*+":
            self.cracked.add((self.r, self.c))
            self.crack = [self.r, self.c]

    def enter(self, r, c, how="move"):
        """Put the rover on (r, c) and deal with whatever is there."""
        self.leave()
        self.r, self.c = r, c
        self.how = how
        ch = self.at(r, c)
        if (r, c) in self.cracked:
            self.frames.append(self.frame("jump" if how == "jump" else None))
            self.finish("fell", "💥 cracked ground gave way")
        if ch == "O":
            self.frames.append(self.frame("jump" if how == "jump" else None))
            self.finish("fell", "💥 fell into a crater")
        if (r, c) in self.crystals:
            self.crystals.discard((r, c))
            self.say("🎃 golden pumpkin collected" if self.houses or self.candies
                     else "💎 crystal collected")
        if (r, c) in self.candies:
            self.candies.discard((r, c))
            self.candy += 1
            self.picked = [r, c]
            self.say(f"🍬 picked up a candy, {self.candy} in the bag")
        if (r, c) in self.samples:
            if self.home and self.cargo >= CARGO_MAX:
                self.say(f"🧪 the cargo bay is full ({CARGO_MAX}): unload at home first")
            else:
                self.samples.discard((r, c))
                self.picked = [r, c]
                if self.home:
                    self.cargo += 1
                    self.say(f"🧪 sample on board, {self.cargo} of {CARGO_MAX}")
                elif "paint" in self.v:
                    left = len(self.samples)
                    self.say(f"🎨 painted! {left} dot{'s' if left != 1 else ''} left" if left else "🎨 painted the last dot!")
                else:
                    self.say(f"🧪 sample collected, {len(self.samples)} left")
        if (r, c) == self.home and self.cargo:
            self.say(f"📦 brought {self.cargo} sample{'s' if self.cargo != 1 else ''} home, "
                     f"{len(self.samples)} still out")
            self.cargo = 0
        if (r, c) in self.keys:
            self.keys.discard((r, c))
            self.held += 1
            self.last_key = (r, c)
            self.say("🔑 picked up a key")
        if ch.isdigit() and int(ch) >= self.flag:
            if int(ch) == self.flag:
                self.flag += 1
                left = len(self.flags) - self.flag + 1
                self.say(f"🚩 flag {ch} reached, " +
                         (f"{left} to go" if left else "every flag done"))
            else:
                self.say(f"🚩 that's flag {ch}: flag {self.flag} comes first")
        self.frames.append(self.frame(how if how in ("jump", "gust") else None))

    def act(self, command, way=None):
        """One tick: drive, wait, or jump `way`."""
        if self.end:
            raise _End()
        if "battery" in self.rules and self.in_sun():
            self.sunlit = (self.t, (self.r, self.c), self.battery)
        if self.t >= MAX_TICKS:
            self.finish("ticks", f"⏱ out of time ({MAX_TICKS} ticks)")
        if "battery" in self.rules and command != "wait" and self.battery <= 0:
            self.finish("battery", "🔋 battery empty")
        self.t += 1
        if "battery" in self.rules and command != "wait":
            self.battery -= 1
        if command == "wait":
            self.frames.append(self.frame("wait"))
        elif command == "drill":
            self.d = COMPASS[way]
            self.drill()
        elif command == "knock":
            self.d = COMPASS[way]
            self.knock()
        else:
            self.d = COMPASS[way or command]
            self.drive(way or command, 2 if command == "jump" else 1)
        if "wind" in self.rules and self.t % self.v["wind"] == 0:
            if command not in ("wait", "drill"):
                self.gust()
            elif self.v.get("forecast"):
                self.say("💨 gust blew past: the rover was waiting, so it held on")
        if "battery" in self.rules and self.in_sun():
            self.battery = min(BATTERY_MAX, self.battery + SUN_CHARGE)
            self.frames[-1]["b"] = self.battery
        self.check_goal()

    def drive(self, command, squares=1):
        """Drive one square, or jump two: over whatever is in between, onto
        the square beyond."""
        dr, dc = DIRS[self.d]
        r, c = self.r + dr * squares, self.c + dc * squares
        if self.at(r, c) in HOUSES:
            self.bumps += 1
            self.say("🏠 bumped into a house: knock() on its door instead" if squares == 1
                     else "🏠 a jump can't land on a house")
            self.frames.append(self.frame("bump"))
            return
        if self.at(r, c) == "#":
            self.bumps += 1
            self.say("🧱 bumped into rock" if squares == 1 else
                     "🧱 a jump can't land on rock")
            self.frames.append(self.frame("bump"))
            return
        if self.at(r, c) == "B":
            if squares == 2:
                self.say("🧱 a jump can't land on a boulder")
                self.frames.append(self.frame("bump"))
                return
            br, bc = r + dr, c + dc
            if self.at(br, bc) not in ".+O" or (br, bc) in self.cracked:
                self.stuck = (r, c)
                self.say("🪨 the boulder won't move: something is behind it")
                self.frames.append(self.frame("bump"))
                return
            filled = self.at(br, bc) == "O"
            self.grid[r][c] = "."
            self.grid[br][bc] = "." if filled else "B"
            self.moved = [[r, c, "."], [br, bc, "." if filled else "B"]]
            self.say("🪨 pushed the boulder into the crater: it's filled in" if filled
                     else f"🪨 pushed the boulder {command}")
        if squares == 2 and self.at(self.r + dr, self.c + dc) == "D":
            self.say("🚪 a gate is too tall to jump over")
            self.frames.append(self.frame("bump"))
            return
        if self.at(r, c) == "D":
            if squares == 2 or not self.held:
                if squares == 1:
                    self.locked = (r, c)
                self.say(f"🔒 the gate at x {c}, y {r} is locked: it needs a key"
                         if squares == 1 else "🧱 a jump can't land on a gate")
                self.frames.append(self.frame("bump"))
                return
            self.held -= 1
            self.grid[r][c] = "."
            self.opened = [r, c]
            self.say("🚪 the key opened the gate")
        if (r, c) in self.ghost_squares(self.t - 1):
            # Ghosts float through a rover that waits, but drive into one and BOO.
            self.r, self.c = r, c
            self.spooked = "ghost"
            self.frames.append(self.frame("spooked"))
            self.finish("spooked", f"👻 BOO! The rover drove right into a ghost at "
                                   f"x {c}, y {r}, and ran away screaming")
        if squares == 2:
            self.say(f"🦘 jumped {command}")
        self.enter(r, c, "jump" if squares == 2 else "move")
        self.portal()
        # On ice the rover keeps sliding until something stops it.
        slid = False
        while "ice" in self.rules and self.at(self.r, self.c) == "~":
            r, c = self.ahead()
            if self.at(r, c) in SOLID:
                break
            self.enter(r, c, "slide")
            slid = True
        if slid:
            self.say(f"⛸ one {'jump' if squares == 2 else command}() kept sliding")
        self.ride()

    def ride(self):
        """A belt carries the rover the way its arrow points, belt after belt,
        onto the square after the last one (unless that's rock: then it stays
        on the last belt). All in the same tick, like a slide on ice."""
        seen = set()
        while self.at(self.r, self.c) in BELTS and (self.r, self.c) not in seen:
            seen.add((self.r, self.c))
            dr, dc = DIRS[BELTS[self.at(self.r, self.c)]]
            r, c = self.r + dr, self.c + dc
            if self.at(r, c) in SOLID:
                break
            self.enter(r, c, "belt")
        if seen:
            self.say(f"🛤 a belt carried the rover to x {self.c}, y {self.r}")

    def drill(self):
        """drill(way): the rock on the next square that way becomes ground."""
        dr, dc = DIRS[self.d]
        r, c = self.r + dr, self.c + dc
        if self.at(r, c) != "#" or not (0 < r < self.rows - 1 and 0 < c < self.cols - 1):
            self.say("⛏ nothing to drill there" if self.at(r, c) != "#" else
                     "⛏ the edge of the map is too hard to drill")
        elif not self.drills:
            self.drill_out = True
            self.say("⛏ no drills left")
        else:
            self.drills -= 1
            self.grid[r][c] = "."
            self.opened = [r, c]
            self.say(f"⛏ drilled through the rock, {self.drills} "
                     f"drill{'s' if self.drills != 1 else ''} left")
        self.frames.append(self.frame("drill"))

    def treat(self, r, c):
        """The candy the lit house at (r, c) gives."""
        return self.v.get("treats", {}).get(f"{r},{c}") or treats(r, c)

    def knock(self):
        """knock(way): trick or treat at the house next to the rover that way."""
        dr, dc = DIRS[self.d]
        r, c = self.r + dr, self.c + dc
        ch = self.at(r, c)
        if ch == "z":
            self.spooked = "haunted"
            self.knock_at = [r, c, -1]
            self.frames.append(self.frame("knock"))
            self.finish("spooked", f"👻 BOO! The house at x {c}, y {r} was haunted. "
                                   f"The rover ran away screaming")
        if ch != "h":
            self.no_door += 1
            self.say("🚪 knock knock… but there's no door there" if ch not in "#O"
                     else f"🚪 knock knock… on {WORDS.get(ch, 'rock')}: no door there")
        elif (r, c) in self.knocked:
            self.say("🚪 knock knock… nobody comes: you already got candy here")
        else:
            n = self.treat(r, c)
            self.knocked.add((r, c))
            self.candy += n
            self.knock_at = [r, c, n]
            left = len(self.houses - self.knocked)
            self.say(f"🍬 trick or treat! +{n} candy, {self.candy} in the bag"
                     + (f" ({left} lit house{'s' if left != 1 else ''} to go)" if left else ""))
        self.frames.append(self.frame("knock"))

    def portal(self):
        if self.at(self.r, self.c) != "P":
            return
        to = self.links.get((self.r, self.c))
        if to is None:
            return
        frm = (self.r, self.c)
        self.r, self.c = to
        self.frames.append(self.frame("portal"))
        self.say(f"✨ pad at x {frm[1]} y {frm[0]} → x {to[1]} y {to[0]}")

    def gust(self):
        r, c = self.r, self.c + 1
        if self.at(r, c) in SOLID:
            self.say("💨 gust, but a rock sheltered the rover")
            return
        self.pushes += 1
        self.gusted.append(self.t)
        self.say("💨 gust pushed the rover east")
        self.enter(r, c, "gust")

    def report(self, value, computed, fixed=True, reading=None):
        if self.end:
            raise _End()
        if self.mission != "report":
            self.say(f"📡 report sent: {value}")
            return
        self.computed = computed
        self.sent = value
        if self.houses and value == self.answer:   # the witch's candy count
            self.finish("goal", f"🧙 you told the witch {value}. The witch: "
                                f"that's exactly what I counted!")
        if self.houses and fixed and value in self.v.get("others", ()):
            self.copied = True
            self.finish("wrong", f"🧙 you told the witch {value}. That's someone "
                                 f"else's candy count: count your own.")
        if self.houses:
            self.finish("wrong", f"🧙 you told the witch {value}. The witch "
                                 f"counted something different.")
        if value == self.answer:
            self.finish("goal", f"📡 you reported {value}. Mission control: "
                                f"that matches what we measured!")
        # A number the code found itself (report(y())) isn't a copy, even
        # when it happens to be someone else's.
        if fixed and value == self.v.get("old"):
            self.copied = "old"
            self.finish("wrong", f"📡 you reported {value}. That was the number "
                                 f"before every planet got its own: measure yours.")
        if reading:
            self.reading = (reading, value)
            self.finish("wrong", f"📡 you reported {value}: what {reading}() says "
                                 f"right now, not " + ("how far away it is." if reading.startswith("beacon_")
                                                       else "how much it changed."))
        if fixed and value in self.v.get("others", ()):
            self.copied = True
            self.finish("wrong", f"📡 you reported {value}. That's the number on "
                                 f"someone else's planet: measure your own.")
        self.finish("wrong", f"📡 you reported {value}. Mission control "
                             f"measured something different.")

    def check_goal(self):
        if self.mission == "beacon" and (self.r, self.c) == self.goal:
            left = len(self.houses - self.knocked)
            if left:
                self.say(f"🛰 the beacon needs every lit house first ({left} to go)")
            elif self.samples:
                self.say(f"🛰 the beacon needs every sample first "
                         f"({len(self.samples)} left)")
            elif self.flag in self.flags:
                self.say(f"🛰 the beacon needs every flag first "
                         f"(flag {self.flag} is next)")
            else:
                self.finish("goal", "🎉 beacon reached")
        elif self.mission == "samples" and not self.samples:
            self.finish("goal", "🎉 the picture is painted!" if "paint" in self.v else "🎉 every sample collected")
        elif self.mission == "deliver" and not self.samples and not self.cargo:
            self.finish("goal", "🎉 every sample brought home")
        elif self.mission == "treats" and self.houses <= self.knocked:
            self.finish("goal", "🎉 every lit house trick-or-treated")
        elif self.mission == "candy" and not self.candies:
            self.finish("goal", "🎉 every candy collected")


def treats(r, c):
    """How much candy the house at (r, c) gives: 2 to 5, the same every night."""
    return 2 + zlib.crc32(f"treat {r},{c}".encode()) % 4


def n_squares(n, way):
    return f"{n} square{'s' if n != 1 else ''} {way}"


def far(frm, to):
    """How far `to` is from `frm` by compass, like '5 squares east and 2 south'."""
    (r, c), (tr, tc) = frm, to
    parts = []
    if tc != c:
        parts.append(n_squares(abs(tc - c), "east →" if tc > c else "west ←"))
    if tr != r:
        parts.append(n_squares(abs(tr - r), "south ↓" if tr > r else "north ↑"))
    return " and ".join(parts)


# Python's word for a mistake, and the shared wording for one, said for a child.
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10}
PLAINER = {
    "a bracket  (  is never closed with  )":
        "This line opens a bracket  (  but never closes it. Add a  )  to close it: "
        "hold Shift and press 0",
    "a line that starts with def, if, elif, else, while or for has to end with a  :":
        "Add a  :  at the very end of this line (hold Shift and press the ; key). It "
        "shows the rover that more lines are coming under this one",
    "the lines inside it need pushing in (indenting) with spaces":
        "The line above ends with a  :  so this line has to be pushed in. Click at "
        "the start of this line and press Tab",
    "this line is pushed in further than the line above it":
        "This line starts too far to the right. Click at the start of it and press "
        "Backspace until it lines up with the line above",
    "this line doesn't line up with the lines above it — check its spaces":
        "This line doesn't line up with the lines above it. Click at the start of it "
        "and use Tab or Backspace to move it",
    'some text is missing its closing quote  "':
        'A word needs a  "  at both ends. Add the missing  "  at the end of the word',
    "there's a  )  with no  (  before it":
        "This line has a  )  with no  (  to match it. Add the  (  or delete the  )",
    "put each command on its own line":
        "Only one command fits on a line. Press Enter to start a new line for the next one",
}


def read_fix(line):
    """What to type for the slips a beginner makes most, or None."""
    wrote = re.fullmatch(r"([A-Za-z_]+)\s+(\d+)", line)
    near = wrote and difflib.get_close_matches(wrote[1].lower(), COMMANDS, 1, 0.6)
    if near:
        return f"The number goes inside brackets. Write  {near[0]}({wrote[2]})"
    if re.match(r"for\b", line) and " in " not in line:
        return "To repeat lines, write it like this:  for i in range(3):"
    way = re.search(r"\b(north|south|east|west)\b", line.lower())
    if way and "(" not in line and not re.match(r"(if|elif|while|def|else|return|print)\b", line):
        return (f'Write it like this:  look("{way[1]}")' if line.lower().startswith("look")
                else f"To drive that way, write  {way[1]}()")
    return None


def cant_read(e, code):
    """Why the rover can't read a line, and what to do about it, for a child
    who has never met a syntax error."""
    lines = code.split("\n")
    n = e.lineno or 1
    line = lines[n - 1].strip() if n <= len(lines) else ""
    hint = read_fix(line)
    if not hint:
        hint = re.sub(r"^Syntax error on line \S+: ", "", syntax_message(e, "def step():")
                      .replace("if not wall_ahead():", "while not at_beacon():")).rstrip(".")
        hint = PLAINER.get(hint, hint)
        if hint.startswith("Python couldn't read it"):
            hint = (f"The rover doesn't know what  {line}  means. Commands look like  "
                    f"east(3) : a word, with brackets straight after it. Check the spelling")
    return f"Line {n}: {hint}" + ("" if hint[-1] in ':)"' else ".")


def where(p):
    return f"x {p[1]}, y {p[0]}"


def first_line_to(frm, to, world=None):
    """The one line that starts the rover towards `to`, like  east(2).
    Never sends it into rock or a crater: on a map that bends, the straight
    compass way can be the wrong way."""
    (r, c), (tr, tc) = frm, to
    ways = []
    if tc != c:
        ways.append((("east" if tc > c else "west"), abs(tc - c),
                     0, 1 if tc > c else -1))
    if tr != r:
        ways.append((("south" if tr > r else "north"), abs(tr - r),
                     1 if tr > r else -1, 0))
    for way, n, dr, dc in ways:
        if world is not None:
            # Stop at the first square that would block the drive, so the line
            # to add never sends the rover into rock or a crater.
            step = 1
            while step <= n and world.at(r + dr * step, c + dc * step) not in SOLID + "O":
                step += 1
            n = step - 1
            if not n:
                continue
        return f"{way}({n})" if n > 1 else f"{way}()"
    return ""


# Why the rover fell, by how it got onto the square.
FELL = {"gust": "A 💨 gust pushed the rover into a crater",
        "slide": "The rover slid across the ice into a crater",
        "belt": "A belt carried the rover into a crater",
        "jump": "The rover jumped into a crater",
        "move": "The rover drove into a crater"}
FELL_NEXT = {"slide": "On ice, one move keeps sliding until rock stops it. Pick a "
                      "rock to stop against.",
             "belt": "Belts carry the rover the way their arrows point. Jump over a "
                     "belt you don't want to ride.",
             "jump": "A jump lands two squares away. Check that square is ground "
                     "before you jump.",
             "move": 'Check the square before you drive, like  '
                     'if look("east") == "crater":'}


def locked_gate(world, at):
    """The next step when a locked gate stopped the rover and a key is still out."""
    if not (world.locked and world.at(*world.locked) == "D" and world.keys):
        return ""
    key = min(world.keys)
    return (f"The gate at {where(world.locked)} is locked. Pick up the key at "
            f"{where(key)} first: {far(at, key)}.")


def drill_next(world):
    """The next step when rock stopped the rover and it still has drills."""
    dr, dc = DIRS[world.d]
    r, c = world.r + dr, world.c + dc
    if not (world.bumps and world.drills and world.at(r, c) == "#"
            and 0 < r < world.rows - 1 and 0 < c < world.cols - 1):
        return ""
    way = next(w for w, d in COMPASS.items() if d == world.d)
    return (f'Rock stopped it going {way}. drill("{way}") turns that rock into '
            f"ground, then drive on. You have {world.drills} "
            f"drill{'s' if world.drills != 1 else ''} left.")


def gust_numbers(code):
    """The numbers a program divides tick() by, like 9 in  tick() % 9 == 8,
    or in  GUST = 9  then  tick() % GUST."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    named = {t.id: n.value.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
             and isinstance(n.value, ast.Constant) and type(n.value.value) is int
             for t in n.targets if isinstance(t, ast.Name)}
    numbers = []
    for n in ast.walk(tree):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod) and \
                isinstance(n.left, ast.Call) and getattr(n.left.func, "id", "") == "tick":
            if isinstance(n.right, ast.Constant) and type(n.right.value) is int:
                numbers.append(n.right.value)
            elif isinstance(n.right, ast.Name) and n.right.id in named:
                numbers.append(named[n.right.id])
    return numbers


def gust_next(world, code):
    """The next step after a gust blew the rover into a crater. A number
    copied from a classmate's planet is the usual reason, so say so."""
    every, numbers = world.v["wind"], gust_numbers(code)
    # What the telemetry's 💨 lines show, said plainly.
    when = f"{every}, {2 * every}, {3 * every} and so on"
    wrong = [n for n in numbers if n != every]
    if wrong:
        return (f"Your code waits with tick() % {wrong[0]}, but the gusts here "
                f"don't come every {wrong[0]} ticks: they come on ticks {when}.")
    if numbers:
        return (f"tick() % {every} is the right number here, but the gust caught "
                f"the rover driving on tick {world.gusted[-1]}. Check before every single "
                f"square, and wait() when tick() % {every} == {every - 1}.")
    return (f"The gusts here come on ticks {when}, and only catch a rover that "
            f"is driving. wait() just before each one: tick() tells your code "
            f"which tick it is.")


def pacing(world, unlocked):
    """A rover that ran out of time going to and fro over the same two or three
    squares: say which, and a crater it could jump from one of them."""
    spots = []
    for f in world.frames[-40:]:
        if (f["r"], f["c"]) not in spots:
            spots.append((f["r"], f["c"]))
    if len(world.frames) < 40 or not 2 <= len(spots) <= 3:
        return None
    names = [where(p) for p in spots]
    what = (f": the rover kept going back and forth between {names[0]} and {names[1]}"
            if len(spots) == 2 else
            f": the rover kept going round {names[0]}, {names[1]} and {names[2]}")
    nxt = ("Your loop keeps making the same moves there, because what it checks "
           "there never changes. Give it another way to go.")
    if "jump" in unlocked:
        jumps = []
        for r, c in spots:
            for way, d in COMPASS.items():
                dr, dc = DIRS[d]
                land = (r + 2 * dr, c + 2 * dc)
                if world.at(r + dr, c + dc) == "O" and world.at(*land) not in SOLID + "O":
                    near = abs(land[0] - world.goal[0]) + abs(land[1] - world.goal[1]) \
                        if world.goal else 0
                    jumps.append((near, way, (r, c)))
        if jumps:
            _, way, frm = min(jumps)
            nxt = f'A crater is in the way. jump("{way}") from {where(frm)} goes over it.'
    return what, nxt


def called_once(code):
    """A def of drives called just once, outside any loop: the likeliest
    reason a program that found the repeat stopped short. Its name, or None."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    calls = [n.func.id for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    top = [n.value.func.id for n in tree.body if isinstance(n, ast.Expr)
           and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)]
    for d in tree.body:
        drives = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                     and n.func.id in COMMANDS for n in ast.walk(d))
        if isinstance(d, ast.FunctionDef) and drives and calls.count(d.name) == 1 \
                and d.name in top:
            return d.name
    return None


def call_example(code, name):
    """How to call a def the student made:  step()  or  stair(1).
    Returns (call, takes_a_number)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return f"{name}()", False
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            args = node.args.args
            if not args:
                return f"{name}()", False
            return f"{name}({', '.join(str(i + 1) for i in range(len(args)))})", True
    return f"{name}()", False


def drive_number(code):
    """(name, line, value, changes later) when the code's drives take a number
    kept in a variable, set at the top with a typed-in number, like  size = 4
    then  east(size)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    used = {a.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id in COMPASS for a in ast.walk(ast.Module(body=[ast.Expr(x) for x in n.args], type_ignores=[]))
            if isinstance(a, ast.Name)}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in used and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, int):
            name = node.targets[0].id
            sets = sum(1 for n in ast.walk(tree) if isinstance(n, ast.AugAssign) and getattr(n.target, "id", None) == name
                       or isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets))
            return name, node.lineno, node.value.value, sets > 1
    return None


def loop_never_ran(world, code):
    """A stopped run where a while loop's check was already False at the start.
    A child who writes  while look("east") == "rock":  has the loop backwards,
    and "add a line east(8)" would only teach the hand route. Returns
    {"what": ..., "next": ...} or None."""
    if world.t:
        return None
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    loops = [n for n in tree.body if isinstance(n, ast.While)]
    if not loops:
        return None
    node = loops[0]
    check = (ast.get_source_segment(code, node.test) or "the check").strip()
    ways = [a.args[0].value for a in ast.walk(node.test) if isinstance(a, ast.Call)
            and isinstance(a.func, ast.Name) and a.func.id == "look" and a.args
            and isinstance(a.args[0], ast.Constant) and a.args[0].value in COMPASS]
    if ways:
        saw = f'look("{ways[0]}") says "{world.look(ways[0])}"'
        nxt = ("A while loop only runs while its check is True, so check which "
               "way it looks and whether it should be  ==  or  != .")
        if isinstance(node.test, ast.Compare) and any(isinstance(op, ast.Eq)
                                                      for op in node.test.ops):
            nxt = ('== means "is the same as". A while loop only runs while its '
                   "check is True, so check which way it looks and whether == "
                   "should be !=.")
    elif any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
             and n.func.id == "at_beacon" for n in ast.walk(node.test)):
        saw = "the rover wasn't on the beacon yet"
        nxt = ("To keep going until the rover is on the beacon, write  "
               "while not at_beacon():")
    else:
        saw = "its check was False at the start"
        nxt = "A while loop only runs while its check is True. Check what it waits for."
    return {"what": f"Your while loop never ran: {saw}, so  {check}  was False at the start",
            "next": nxt}


def if_never_ran(world, code):
    """A stopped run where an if had no else, so when its check was False
    nothing happened. Returns {"what": ..., "next": ...} or None."""
    if world.t:
        return None
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    if any(isinstance(n, ast.While) for n in ast.walk(tree)):
        return None      # the while loop's own message is the right one
    for node in [n for n in tree.body if isinstance(n, ast.If) and not n.orelse]:
        check = (ast.get_source_segment(code, node.test) or "the check").strip()
        ways = [a.args[0].value for a in ast.walk(node.test) if isinstance(a, ast.Call)
                and isinstance(a.func, ast.Name) and a.func.id == "look" and a.args
                and isinstance(a.args[0], ast.Constant) and a.args[0].value in COMPASS]
        drives = {c.func.id for c in ast.walk(node)
                  if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                  and c.func.id in COMMANDS}
        # It is the if/else lesson only when the check looks one way and the
        # body drives another: an if that drives the way it looked is not this.
        if not ways or not drives - {ways[0]}:
            continue
        saw = f'look("{ways[0]}") says "{world.look(ways[0])}"'
        return {"what": f"Your if didn't run: {saw}, so  {check}  was False",
                "next": ("An if only runs the lines pushed in under it when its "
                         "check is True. Add an else: line below the if at the "
                         "start of the line, then push the other drive in under "
                         "the else.")}
    return None


def out_of_time(code):
    """What to change when time ran out and nothing else explains it: a while
    loop that never stops, or (with no while in the code) numbers too big."""
    try:
        nodes = list(ast.walk(ast.parse(code)))
    except SyntaxError:
        nodes = []
    if not nodes or any(isinstance(n, ast.While) for n in nodes):
        return ("A while loop is probably going round forever. Check that "
                "what it waits for can happen.")
    if any(isinstance(n, ast.For) for n in nodes):
        return (f"Your for loop repeats more often than the rover has time for: "
                f"{MAX_TICKS} ticks in all. Use a smaller number in range().")
    return (f"Your code asks for more driving than the rover has time for: "
            f"{MAX_TICKS} ticks in all. Use smaller numbers.")


def explain(world, unlocked=(), code=""):
    """What went wrong in plain words, for the banner after a run that didn't
    finish its mission: {"what": what happened, "next": one thing to try}.
    Statements, not questions, and always where it happened."""
    at = (world.r, world.c)
    end = world.end
    what = nxt = ""
    bumps_said = False
    aim = line = None   # code that stopped short: where the rover points, and what it says
    if end == "fell":
        if at in world.cracked:
            what = (f"The ground at {where(at)} had cracked from driving over it "
                    f"before, and gave way")
            nxt = "Ground cracks when the rover leaves it. Never drive back over your own tracks."
        else:
            what = f"{FELL.get(world.how, FELL['move'])} at {where(at)}"
            nxt = FELL_NEXT.get(world.how, FELL_NEXT["move"])
            if world.how == "gust" and "gust_in" in unlocked:
                nxt = ("gust_in() says how many ticks until the next gust. Before "
                       "each square:  if gust_in() == 1: wait()")
            elif world.how == "gust":
                what += f" on tick {world.t}"
                nxt = gust_next(world, code)
            elif world.how == "move" and world.gusted and "gust_in" not in unlocked:
                # Blown off its path earlier, then drove on into the crater.
                what += (f", after a 💨 gust pushed it off its path on tick "
                         f"{world.gusted[-1]}")
                nxt = gust_next(world, code)
            elif world.how == "move":
                # Name the way it was driving, and a crater it could have jumped.
                way = next(w for w, d in COMPASS.items() if d == world.d)
                dr, dc = DIRS[world.d]
                beyond = world.at(at[0] + dr, at[1] + dc)
                if "jump" in unlocked and beyond not in SOLID and beyond != "O":
                    nxt = (f'That crater is one square wide: jump("{way}") from '
                           f"{where((at[0] - dr, at[1] - dc))} goes over it.")
                else:
                    nxt = f'Check the square before you drive, like  if look("{way}") == "crater":'
    elif end == "spooked" and world.spooked == "haunted":
        dr, dc = DIRS[world.d]
        way = next(w for w, d in COMPASS.items() if d == world.d)
        what = f"The house at {where((at[0] + dr, at[1] + dc))} was haunted 👻"
        nxt = (f'Check before you knock: look("{way}") says "haunted" for a haunted '
               f'house and "house" for a lit one, so  if look("{way}") == "house":  '
               f'then knock("{way}").')
    elif end == "spooked":
        way = next(w for w, d in COMPASS.items() if d == world.d)
        what = f"A ghost was at {where(at)} on tick {world.t - 1}, and the rover drove right into it"
        nxt = (f'Ghosts float through a rover that waits, but never drive into one. '
               f'look("{way}") says "ghost" when one is there:  while look("{way}") '
               f'== "ghost":  wait()')
    elif end == "battery":
        what = f"The battery ran out at {where(at)}, on tick {world.t}"
        # Flat because it sat in one place driving into rock: charging first
        # wouldn't have helped, so say what really used the battery up.
        still = 0
        for f in reversed(world.frames):
            if (f["r"], f["c"]) != at:
                break
            still += 1
        paced = None if still >= 10 else pacing(world, unlocked)
        if still >= 10 and world.bumps >= 10:
            way = next(w for w, d in COMPASS.items() if d == world.d)
            what += f": the rover was stuck there for {still - 1} ticks, bumping into rock"
            nxt = (f'It kept driving {way} into rock, and every try used battery. Check '
                   f'look("{way}") first, and drive another way when it says "rock".')
        elif paced:
            what += paced[0]
            nxt = paced[1]
        elif world.sunlit:
            t, spot, charge = world.sunlit
            nxt = (f"It was in the sun at {where(spot)} on tick {t} with {charge} "
                   f"battery, and drove on. Charge up there before you go:  "
                   f"while in_sun() and battery() < 40: wait()")
        else:
            nxt = ("Driving uses 1 battery a square, and the rover never stood in "
                   "the sun. Waiting in sunlight charges it: in_sun() says when "
                   "you're there.")
    elif end == "ticks":
        what = f"Your program ran for {world.t} ticks without finishing"
        nxt = locked_gate(world, at) or drill_next(world)
        if not nxt and world.bumps * 3 > world.t:
            # Stuck driving into rock (a third of the time is plenty, as
            # waits can fill the rest): say where, and which way.
            way = next(w for w, d in COMPASS.items() if d == world.d)
            what += f": the rover was stuck at {where(at)}, bumping into rock"
            nxt = (f'It kept driving {way} into rock. Check look("{way}") first, '
                   f'and drive another way when it says "rock".')
            bumps_said = True
        paced = None if nxt else pacing(world, unlocked)
        if paced:
            what += paced[0]
            nxt = paced[1]
        nxt = nxt or out_of_time(code)
    elif end == "wrong" and world.copied == "old":
        what = "That was the number before every planet got its own"
        nxt = ("Everyone's planet is different now, so everyone's number is too. "
               "Measure your own.")
    elif end == "wrong" and world.reading:
        name, value = world.reading
        what = f"You reported {name}() as it was at the end: {value}"
        if name.startswith("beacon_"):
            own = name[-1]
            nxt = (f"Mission control wants how far the beacon is from the rover, not "
                   f"where it is: take the rover's {own}() away from {name}().")
        else:
            nxt = (f"Mission control wants how much it changed. Remember it first, "
                   f"before = {name}(), then report({name}() - before).")
    elif end == "wrong" and world.houses:
        left = len(world.houses - world.knocked)
        what = ("That's the candy count on someone else's street" if world.copied else
                f"The witch counted a different number: {left} lit "
                f"house{'s' if left != 1 else ''} still had candy" if left else
                "The witch counted a different number")
        nxt = ("Knock on every lit house first. Then  report(candy())  tells the "
               "witch exactly what's in the bag, whatever your street is like.")
    elif end == "wrong" and world.copied:
        what = "That's the number on someone else's planet"
        nxt = ("Everyone's planet is different, so everyone's number is too. "
               "Measure your own.")
    elif end == "wrong":
        what = "Mission control measured a different number"
        nxt = "Play the replay and count again."
    elif end == "stopped":
        # The coordinates are in the telemetry; here it's what a child can see.
        what = "Your code finished"
        squares = lambda p: abs(p[0] - at[0]) + abs(p[1] - at[1])
        if world.mission == "report":
            what += " without sending a number"
            nxt = "Nothing was sent. Add a last line with your number inside report( ), and transmit again."
            line = "Nothing sent yet!"
        elif world.mission == "deliver" and world.cargo >= CARGO_MAX and world.samples:
            what += f" with the rover carrying {CARGO_MAX} samples: the cargo bay is full"
            nxt = f"Drive home to {where(world.home)} to unload them: {far(at, world.home)}."
            aim, line = world.home, "Home is that way!"
        elif world.mission == "deliver" and world.cargo and not world.samples:
            what += (f" with the rover carrying the last {world.cargo} "
                     f"sample{'s' if world.cargo != 1 else ''}")
            nxt = f"Bring them home to {where(world.home)}: {far(at, world.home)}."
            aim, line = world.home, "Home is that way!"
        elif world.samples:
            near = min(world.samples, key=lambda p: (squares(p), p))
            n = len(world.samples)
            if "paint" in world.v:
                # Paint Planet and the picture zones collect samples too, but a
                # child sees dots of paint; don't call them samples.
                what += f" with {n} dot{'s' if n != 1 else ''} still to paint"
                nxt = f"The closest is at {where(near)}: {far(at, near)}."
                aim, line = near, f"{n} more dot{'s' if n != 1 else ''} to paint!"
            else:
                what += f" with {n} sample{'s' if n != 1 else ''} still out"
                nxt = f"The closest is at {where(near)}: {far(at, near)}."
                aim, line = near, f"{n} more sample{'s' if n != 1 else ''}!"
        elif world.flag in world.flags:
            spot = world.flags[world.flag]
            what += f" before flag {world.flag}"
            nxt = f"Flag {world.flag} is next, at {where(spot)}: {far(at, spot)}."
            aim, line = spot, f"Flag {world.flag} is that way!"
        elif world.houses - world.knocked:
            left = world.houses - world.knocked
            near = min(left, key=lambda p: (squares(p), p))
            n = len(left)
            what += f" with {n} lit house{'s' if n != 1 else ''} still to visit"
            nxt = (f"The closest is at {where(near)}. Drive next to it and "
                   f"knock() on it, the way the house is from the rover.")
            aim, line = near, f"{n} more house{'s' if n != 1 else ''}!"
        elif world.mission == "candy" and world.candies:
            near = min(world.candies, key=lambda p: (squares(p), p))
            n = len(world.candies)
            what += f" with {n} cand{'ies' if n != 1 else 'y'} still on the ground"
            nxt = f"The closest is at {where(near)}: {far(at, near)}."
            aim, line = near, f"{n} more cand{'ies' if n != 1 else 'y'}!"
        elif world.goal:
            what += " before the beacon"
            n = squares(world.goal)
            # On ice or through a pad, squares to go say little.
            aim = world.goal
            line = "Not there yet!" if "ice" in world.rules or any("P" in row for row in world.grid) else \
                f"{n} more square{'s' if n != 1 else ''}!"
        if world.goal and not nxt and locked_gate(world, at):
            nxt = locked_gate(world, at)
        elif world.goal and not nxt and drill_next(world):
            nxt = drill_next(world)
        elif world.goal and not nxt:
            nxt = f"The beacon is {far(at, world.goal)} of the rover."
            if "ice" in world.rules and "gust_in" not in unlocked:
                # Squares to go mean little when one move slides to a rock.
                nxt += (" On ice one move slides until rock stops it, so work "
                        "back from the beacon: find a rock that would stop a "
                        "slide right next to it.")
    # A while loop that never ran is not a hand-route problem: say why.
    never = end == "stopped" and loop_never_ran(world, code)
    if never:
        what += ". " + never["what"]
        nxt = (nxt + " " + never["next"]).strip()
    branch = end == "stopped" and not never and if_never_ran(world, code)
    if branch:
        what += ". " + branch["what"]
        nxt = (nxt + " " + branch["next"]).strip()
    once = end == "stopped" and world.mission != "report" and nxt and called_once(code)
    # On the very first levels, say the exact line to add. Not when a loop, an
    # if or a def is the idea, and never into rock or a crater.
    held = end == "stopped" and aim and nxt and not never and not branch and not once \
        and drive_number(code)
    if held:   # the drives use a number kept in a variable: that's what to change
        name, set_line, value, grows = held
        nxt += (f" Your drives use  {name} , set to {value} on line {set_line}. "
                + (f"Try a different start number there, or change how {name} grows or shrinks, "
                   if grows else "Try a different number there ")
                + "before adding new lines.")
    elif end == "stopped" and aim and nxt and "x" not in unlocked \
            and not never and not branch and not once:
        step = first_line_to(at, aim, world)
        if step:
            nxt += f" Add a new line at the bottom of your code, like  {step}"
        else:
            nxt += " The straight way is blocked, so go round it and drive on."
    if once:
        call, takes = call_example(code, once)
        if takes:
            nxt = (f"{call} ran once. To do its moves again, call it again with a "
                   f"number, or put {call} inside a for loop. {nxt}")
        else:
            nxt = (f"{once}() ran once. To do its moves again, call it again, or put "
                   f"{once}() inside a for loop. {nxt}")
    if not what:
        return None
    extra = []
    if end == "stopped" and "tick" not in unlocked:
        extra.append("That's not a mistake: the rover does every line you wrote, then waits for more.")
    if world.drill_out:
        extra.append("The rover ran out of drills.")
    if world.stuck and end in ("stopped", "ticks"):
        extra.append(f"The boulder at {where(world.stuck)} couldn't move: something "
                     f"was behind it.")
    if world.no_door and end in ("stopped", "ticks"):
        extra.append(f"knock() found no door {world.no_door} "
                     f"time{'s' if world.no_door != 1 else ''}: knock the way the "
                     f"house is from the rover, right next to it.")
    if world.bumps and end in ("stopped", "ticks") and not bumps_said:
        extra.append(f"The rover bumped into {'a house or rock' if world.houses else 'rock'} "
                     f"{world.bumps} time{'s' if world.bumps != 1 else ''}: when it bumps, it doesn't move.")
    out = {"what": " ".join([what + "."] + extra), "next": nxt}
    if end == "stopped":
        out.update(aim=aim, say=line)
    if world.copied:
        out["copied"] = True   # the coach leads with it
    if world.reading:
        out["lead"] = True     # so does a reading sent as it was
    return out


def progress(variant, run):
    """How far a missed run got, to compare with the student's best:
    ("more", n, words) when more is better (samples), ("less", n, words) when
    less is (squares from the beacon by open ground), or None when distance
    says little (a map with portal pads) or the mission isn't one of those."""
    grid = variant["map"]
    mission = mission_of(variant)
    if mission == "treats" and "houses" in run:
        got, total = run["houses"]
        return ("more", got, f"{got} of {total} houses") if total else None
    if mission == "candy":
        total = sum(row.count("c") for row in grid)
        got = total - run.get("candy_left", total)
        return ("more", got, f"{got} of {total} candies") if total else None
    if mission == "samples":
        total = sum(row.count("*") for row in grid)
        got = total - run["samples"]
        return ("more", got, f"{got} of {total} samples") if total else None
    if mission != "beacon" or any("P" in row for row in grid) or not run["frames"]:
        return None
    start = (run["frames"][-1]["r"], run["frames"][-1]["c"])
    seen, edge, d = {start}, [start], 0
    while edge:
        if any(grid[r][c] == "G" for r, c in edge):
            return ("less", d, f"{d} square{'s' if d != 1 else ''} from the beacon")
        nxt = []
        for r, c in edge:
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < len(grid) and 0 <= cc < len(grid[rr]) \
                        and grid[rr][cc] not in "#O" and (rr, cc) not in seen:
                    seen.add((rr, cc))
                    nxt.append((rr, cc))
        edge, d = nxt, d + 1
    return None


def mission_of(variant):
    """"report" (a field measurement), "beacon" or "samples"."""
    if "answer" in variant:
        return "report"
    if any("H" in row for row in variant["map"]):
        return "deliver"
    if any("G" in row for row in variant["map"]):
        return "beacon"
    if any(ch in row for row in variant["map"] for ch in "hm"):
        return "treats"
    return "candy" if any("c" in row for row in variant["map"]) else "samples"


ENDED_SHORT = {"report": "🏁 program ended without a report()",
               "treats": "🏁 program ended with lit houses still to visit",
               "candy": "🏁 program ended with candy still on the ground",
               "beacon": "🏁 program ended away from the beacon",
               "samples": "🏁 program ended with samples still out there",
               "deliver": "🏁 program ended before every sample was home"}


def stalled(line, world, rover):
    """Why a while loop went round forever after the rover stopped moving."""
    text = (f"Line {line}: This while loop kept going round, but the rover had "
            f"stopped at {where((world.r, world.c))}.")
    if rover.zero and rover.zero[1] >= rover.still_since:
        drove = rover.zero[0]
        if "distance(" in drove:
            return (f"{text} {drove} drove 0 squares there, because something "
                    f"is right next to the rover. Jump it or go round it, so the "
                    f"loop can get further.")
        return f"{text} {drove} drove 0 squares there, so nothing changed."
    if world.mission == "deliver" and world.cargo >= CARGO_MAX:
        return (f"{text} The cargo bay was full, so the sample there stayed put. "
                f"When cargo() is {CARGO_MAX}, drive home to {where(world.home)} "
                f"to unload.")
    # Steering that can't reach where it's going: say which way it never drives.
    at, spot, what = (world.r, world.c), None, ""
    if world.samples:
        spot = min(world.samples, key=lambda p: (abs(p[0] - at[0]) + abs(p[1] - at[1]), p))
        what = "The closest sample"
    elif world.flag in world.flags:
        spot, what = world.flags[world.flag], f"Flag {world.flag}"
    elif world.goal:
        spot, what = world.goal, "The beacon"
    if spot and spot != at:
        drives = {n.func.id for n in ast.walk(rover.tree) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Name) and n.func.id in COMPASS}
        need = [w for w, go in (("north", spot[0] < at[0]), ("south", spot[0] > at[0]),
                                ("east", spot[1] > at[1]), ("west", spot[1] < at[1]))
                if go and w not in drives]
        if need:
            return (f"{text} {what} is {far(at, spot)} of there, but nothing in "
                    f"your code drives {' or '.join(need)}: add a part that does.")
    # What its look() checks were seeing there, which no branch drove on.
    ways = sorted({n.args[0].value for n in ast.walk(rover.tree) if isinstance(n, ast.Call)
                   and isinstance(n.func, ast.Name) and n.func.id == "look" and n.args
                   and isinstance(n.args[0], ast.Constant) and n.args[0].value in COMPASS})
    saw = " ".join(f'look("{w}") says "{world.look(w)}".' for w in ways)
    return (f"{text} {'There, ' + saw + ' ' if saw else ''}Nothing in the loop moved it "
            f"then, so the loop could never end. Make sure the loop moves the rover "
            f"every time round, whatever it sees.")


def drive(code, variant, rules, zone, use_memory=True):
    """Run one program on one planet. Returns the replay the browser animates.

    Scouting by hand passes use_memory=False: the editor's line memory is about
    how long a program is, not how far a student may drive with the arrows."""
    world = World(variant, rules)
    sensors = {name: None for name, z in SENSOR_ZONE.items() if z <= zone}
    sensors.update({name: None for name in COMMANDS})
    if "spooky" in rules:   # Halloween night, where the witch wants report()s too
        sensors.update(knock=None, candy=None, report=None)
    error = line = rover = None
    memory = variant.get("memory") if use_memory else None
    full = bool(memory) and code_lines(code) > memory
    try:
        if full:
            raise BotError(f"🧠 Too many lines to remember! This rover's memory holds {memory} lines, "
                           f"and your program is {code_lines(code)}. Find the lines that are the same "
                           f"again and again, and put them in a loop once.")
        rover = Rover(str(code)[:MAX_CODE + 1], world, sensors)
        rover.run()
    except _End:
        pass
    except _TooLong as e:
        error, line = str(e), e.line
        if e.in_loop == "while" and rover.ops - rover.still_since > 1000:
            error = stalled(e.line, world, rover)
    except BotError as e:
        error, line = str(e), e.line or getattr(e, "syntax_line", None)
    except RecursionError:
        error = "Your functions call each other too deeply."
    if error is None and world.end is None:
        world.end = "stopped"
        for name in [n for n in rover.defs if n not in rover.called][:1]:
            call, _ = call_example(str(code), name)
            world.say(f"🧩 {name}() was made with def but never used. Add a "
                      f"line  {call}  to run it.")
        if world.mission == "samples" and "paint" in world.v:
            ended = "🏁 program ended with dots still to paint"
        else:
            ended = ENDED_SHORT[world.mission]
        world.say(f"{ended}, at {where((world.r, world.c))}")
    out = {"reached": world.end == "goal", "end": "error" if error else world.end,
            "mission": world.mission, "memory_full": full,
            "ticks": world.t, "error": error, "line": line,
            "frames": world.frames, "log": world.log, "prints": world.prints,
            "cracked": sorted(world.cracked),
            "sun_width": (variant.get("sun") or {}).get("width", 0),
            "crystals": [len(variant.get("crystals", [])) - len(world.crystals),
                         len(variant.get("crystals", []))],
            "samples": len(world.samples),
            "bumps": world.bumps, "pushes": world.pushes,
            "computed": world.computed, "sent": world.sent,
            "explain": None if error else explain(world, sensors, code),
            "drills": world.drills if "drills" in variant else None,
            "typed": world.typed,
            # A def the program actually ran, for the def star and badge.
            "own_function": bool(rover and rover.called),
            "battery": world.battery if "battery" in rules else None,
            # Halloween night: the candy in the bag, lit houses visited of all
            # of them, candy left on the ground, and this run's houses when
            # they were picked for it.
            "candy": world.candy, "houses": [len(world.knocked), len(world.houses)],
            "candy_left": len(world.candies), "spooked": world.spooked}
    if world.start_map:
        out["map"] = world.start_map
    return out


# ---- The Paint Shop: code your own rover paint --------------------------------
# paint(x, y, "red") colours one square of the rover's body, seen from above
# with the front on the right, like the rover at the start of a map. x runs
# 1 to 10 back to front, y 1 to 7 top to bottom. The paint is kept as 70
# letters, a row at a time ("." is unpainted).

ART_COLS, ART_ROWS = 10, 7
ART_COLORS = {"red": "r", "orange": "o", "yellow": "y", "lime": "l", "green": "g",
              "mint": "m", "cyan": "c", "blue": "b", "navy": "v", "purple": "p",
              "pink": "k", "brown": "d", "gold": "a", "white": "w", "gray": "e",
              "grey": "e", "black": "n"}
PAINT_STEPS = 700   # paint() calls kept for the page to animate
COLOR_LIST = ", ".join(f'"{c}"' for c in ART_COLORS if c != "grey")


def blank_art():
    return "." * (ART_COLS * ART_ROWS)


class Easel:
    """What a Painter paints on, standing in for the World: planet time never
    moves, and there's nothing to drive into."""
    t = 0

    def __init__(self):
        self.line = None
        self.typed = False
        self.prints = []
        self.art = list(blank_art())
        self.steps = []

    def note(self, line):
        self.prints.append(line)
        del self.prints[:-MAX_PRINTS]

    def put(self, i, letter):
        if self.art[i] != letter and len(self.steps) < PAINT_STEPS:
            self.steps.append([i, letter])
        self.art[i] = letter


class Painter(Rover):
    """A program in the Paint Shop: the rover stays put and gets painted."""

    def __init__(self, code):
        super().__init__(code, Easel(), {"paint": None, "fill": None})

    def lookup(self, name, frame):
        if not self.mine(name, frame) and name.lower() in ART_COLORS:
            raise BotError(f'Put quotes round colours:  "{name.lower()}"')
        return super().lookup(name, frame)

    def run_statement(self, node, frame):
        if isinstance(node, ast.FunctionDef) and node.name in ("paint", "fill"):
            raise BotError(f"{node.name}() is already a Paint Shop command — pick "
                           f"another name, like  def stripe(y, colour):")
        super().run_statement(node, frame)

    def colour(self, value, how):
        if not isinstance(value, str) or value.strip().lower() not in ART_COLORS:
            said = f'"{value}"' if isinstance(value, str) else repr(value)
            raise BotError(f"{said} isn't one of the paints. {how} The colours: {COLOR_LIST}.")
        return ART_COLORS[value.strip().lower()]

    def square(self, value, what, top):
        n = self.number(value, "paint()")
        if not 1 <= n <= top:
            hint = (f" range({top}) counts 0 to {top - 1}: range(1, {top + 1}) counts 1 to {top}."
                    if n in (0, top) else "")
            raise BotError(f"{what} {n} is off the rover: {what} goes from 1 to {top}.{hint}")
        return n

    def call(self, node, frame):
        name = node.func.id if isinstance(node.func, ast.Name) else None
        if name == "paint":
            if len(node.args) != 3:
                raise BotError('paint() needs three things: x, y and a colour, like  '
                               'paint(3, 2, "red")')
            x, y, color = [self.eval(a, frame) for a in node.args]
            x = self.square(x, "x", ART_COLS)
            y = self.square(y, "y", ART_ROWS)
            self.world.put((y - 1) * ART_COLS + x - 1,
                           self.colour(color, 'Like  paint(3, 2, "red").'))
            return None
        if name == "fill":
            if len(node.args) != 1:
                raise BotError('fill() needs one colour, like  fill("navy")')
            letter = self.colour(self.eval(node.args[0], frame), 'Like  fill("navy").')
            for i in range(ART_COLS * ART_ROWS):
                self.world.put(i, letter)
            return None
        if name in COMMANDS or name in SENSOR_ZONE or name in OWN_COMMANDS:
            raise BotError(f"{name}() is for missions on the planet. In the Paint Shop "
                           f'there\'s paint(x, y, colour) and fill(colour), like  '
                           f'paint(3, 2, "red")')
        return super().call(node, frame)


def paint_shop(code):
    """Run a Paint Shop program. Returns the paint and the order it went on."""
    error = line = painter = None
    try:
        painter = Painter(str(code)[:MAX_CODE + 1])
        painter.run()
    except _TooLong as e:
        error, line = str(e), e.line
    except BotError as e:
        error, line = str(e), e.line or getattr(e, "syntax_line", None)
    except RecursionError:
        error = "Your functions call each other too deeply."
    easel = painter.world if painter else Easel()
    return {"art": "".join(easel.art), "steps": easel.steps, "error": error,
            "line": line, "prints": easel.prints,
            "loops": bool(painter) and any(isinstance(n, (ast.For, ast.While))
                                           for n in ast.walk(painter.tree))}


# ---- 🐛 Bug hunts: the whole class fixes one broken program ---------------------
# (level, what's wrong, the broken program, the one change that fixes it). Each
# is played in test_team.py: the broken one must lose and the fixed one must win.

BUG_HUNTS = (
    ("1a", "a number that's one too small",
     "south(2)\neast()\nsouth()\neast(6)\nsouth()\nnorth(3)\nwest()\n", ("east(6)", "east(7)")),
    ("1a", "a wrong direction",
     "south(2)\neast()\nsouth()\neast(7)\nnorth()\nnorth(3)\nwest()\n", ("east(7)\nnorth()", "east(7)\nsouth()")),
    ("1a", "a missing bracket",
     "south(2)\neast()\nsouth()\neast(7\nsouth()\nnorth(3)\nwest()\n", ("east(7\n", "east(7)\n")),
    ("1b", "a loop that stops too soon",
     "for i in range(3):\n    east()\n    south()\n", ("range(3)", "range(8)")),
    ("1b", "a missing colon",
     "for i in range(8)\n    east()\n    south()\n", ("range(8)\n", "range(8):\n")),
    ("1b", "a line that isn't indented",
     "for i in range(8):\n    east()\nsouth()\n", ("\nsouth()", "\n    south()")),
    ("1b1", "a number inside the loop",
     "for i in range(6):\n    east()\n    south()\n", ("east()", "east(2)")),
    ("1c", "a loop that checks the wrong thing",
     'for i in range(4):\n    while look("east") == "rock":\n        east()\n'
     '    while look("south") != "rock":\n        south()\n', ('look("east") ==', 'look("east") !=')),
    ("2b", "a slide that goes the wrong way",
     "north()\neast()\nsouth()\neast()\nsouth()\neast()\n", ("south()\neast()\nsouth()\neast()\n", "south()\neast()\nsouth()\nwest()\n")),
)


# ---- The Rover Lounge's stage: a show written in code -------------------------

SHOW_TRICKS = ("spin", "dance", "honk", "wave")
SHOW_WORDS = "north(), south(), east(), west(), spin(), dance(), honk(), wave() and wait()"
SHOW_BEATS = {"north": .5, "south": .5, "east": .5, "west": .5, "wait": .5,   # seconds each
              "spin": 1, "dance": 1.6, "honk": .8, "wave": .9}
SHOW_STEPS = 30      # a turn on the stage is short, so everyone gets one
SHOW_SECONDS = 20
SHOW_BASIC = "spin()\ndance()\nhonk()\nwave()\n"   # for anyone without a show of their own


class _ShowOver(Exception):
    """The show has used up its turn on the stage."""


class ShowFloor(Easel):
    """What a Performer runs on: nothing to drive into, and the steps are the show."""
    spent = 0

    def act(self, word, way=None):
        if len(self.steps) >= SHOW_STEPS or self.spent + SHOW_BEATS[word] > SHOW_SECONDS:
            raise _ShowOver()
        self.spent += SHOW_BEATS[word]
        self.steps.append([word, SHOW_BEATS[word]])


class Performer(Rover):
    """A show for the lounge's stage: loops, ifs and def all work, and the
    only words are the fixed ones, so a show can't say anything to the class."""

    def __init__(self, code):
        super().__init__(code, ShowFloor(), dict.fromkeys(SHOW_TRICKS))

    def run_statement(self, node, frame):
        if isinstance(node, ast.FunctionDef) and node.name in SHOW_TRICKS:
            raise BotError(f"{node.name}() is already a word your rover knows. Pick "
                           f"another name, like  def my_{node.name}():")
        super().run_statement(node, frame)

    def call(self, node, frame):
        name = node.func.id if isinstance(node.func, ast.Name) else None
        if name in SHOW_TRICKS:
            if node.args:
                raise BotError(f"{name}() doesn't take anything in the ( ). To do it more "
                               f"than once, put it in a loop.")
            self.world.act(name)
            return None
        if name in SENSOR_ZONE or name in OWN_COMMANDS:
            raise BotError(f"{name}() is for missions on the planet. In a show your "
                           f"rover knows {SHOW_WORDS}.")
        return super().call(node, frame)


def rover_show(code):
    """Run a show's code. Returns its steps as [word, seconds], and "cut" when
    the show was longer than one turn on the stage and stops early."""
    error = line = show = None
    cut = False
    try:
        show = Performer(str(code)[:MAX_CODE + 1])
        show.run()
    except _ShowOver:
        cut = True
    except _TooLong as e:
        error, line = str(e), e.line
    except BotError as e:
        error, line = str(e), e.line or getattr(e, "syntax_line", None)
    except RecursionError:
        error = "Your functions call each other too deeply."
    return {"steps": show.world.steps if show else [], "error": error, "line": line, "cut": cut}


# ---- building planets --------------------------------------------------------

def path_map(legs, pad=1):
    """A one-square-wide track from S that follows `legs` [(direction, squares)]
    and ends at the beacon. Everything off the track is rock. Directions are
    0 N, 1 E, 2 S, 3 W. Returns (grid as lists, the track squares in order)."""
    r = c = 0
    track = [(0, 0)]
    for d, n in legs:
        dr, dc = DIRS[d]
        for _ in range(n):
            r, c = r + dr, c + dc
            track.append((r, c))
    top = min(p[0] for p in track) - pad
    left = min(p[1] for p in track) - pad
    rows = max(p[0] for p in track) - top + pad + 1
    cols = max(p[1] for p in track) - left + pad + 1
    track = [(r - top, c - left) for r, c in track]
    grid = [["#"] * cols for _ in range(rows)]
    for r, c in track:
        grid[r][c] = "."
    grid[track[0][0]][track[0][1]] = "S"
    grid[track[-1][0]][track[-1][1]] = "G"
    return grid, track


def strings(grid):
    return ["".join(row) for row in grid]


def open_ground(rows, cols):
    """An empty field: ground with a rock border."""
    return [["#"] * cols] + [["#"] + ["."] * (cols - 2) + ["#"]
                             for _ in range(rows - 2)] + [["#"] * cols]


def boulder_run(pairs, seed):
    """Open ground with a sample at every stop of a rover that drives east
    until the next square is rock, then south until it's rock, `len(pairs)`
    times over. `pairs` are the (east, south) squares of each stretch. A few
    loose boulders lie well away from the way through."""
    r = c = 1
    path, rocks, stops = [(r, c)], [], []
    for east, south in pairs:
        for _ in range(east):
            c += 1
            path.append((r, c))
        rocks.append((r, c + 1))
        stops.append((r, c))
        for _ in range(south):
            r += 1
            path.append((r, c))
        rocks.append((r + 1, c))
        stops.append((r, c))
    rows = r + 4
    cols = max(p[1] for p in path) + 4
    grid = open_ground(rows, cols)
    for rr, cc in rocks:
        grid[rr][cc] = "#"
    rng = random.Random(seed)
    for _ in range(14):
        rr, cc = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        if all(max(abs(rr - a), abs(cc - b)) > 1 for a, b in path + rocks):
            grid[rr][cc] = "#"
    for rr, cc in stops:
        grid[rr][cc] = "*"
    grid[1][1] = "S"
    return strings(grid)


def windy_ledge(legs):
    """A track with craters just east of every square, wherever there's room:
    a gust that catches the rover driving pushes it over the edge."""
    grid, track = path_map(legs)
    for r, c in track:
        if grid[r][c + 1] == "#":
            grid[r][c + 1] = "O"
    return strings(grid)


def sunny(legs, pads):
    """A track with sunny ground at the given track squares (by index)."""
    grid, track = path_map(legs)
    for i in pads:
        r, c = track[i]
        if grid[r][c] == ".":
            grid[r][c] = "+"
    return strings(grid)


def crust_room(rows, cols, seed):
    """An empty crumbling room with a sample somewhere on every row but the
    first, so sweeping it like mowing a lawn collects them all."""
    rng = random.Random(seed)
    grid = open_ground(rows + 2, cols + 2)
    c = 1
    for r in range(2, rows + 1):   # never straight below the last one
        c = rng.choice([x for x in range(1, cols + 1) if x != c])
        grid[r][c] = "*"
    grid[1][1] = "S"
    return strings(grid)


# The 2C ice fields, one per student. Each takes 7 or 8 slides, found by a
# search over random rock layouts and checked in test_planet.py.
FROZEN_LAKES = [
    ["##########",
     "#~G~~#~~~#",
     "#~~~~~~~##",
     "#~#~##~~~#",
     "##~~~~#~~#",
     "#~~~~~~~~#",
     "#~#~~~~~~#",
     "#S~~~#~#~#",
     "##########"],
    ["##########",
     "#~###~~~~#",
     "#~~~~~##~#",
     "#~#~~~~~~#",
     "##~~#~~~~#",
     "#~~~#~~~G#",
     "#~~#~~~~~#",
     "#S~~##~~~#",
     "##########"],
    ["##########",
     "#~~~~~~~~#",
     "#~~~~~~~~#",
     "##~~~~#~##",
     "#~#~#~~~~#",
     "#~G~~~~###",
     "#~~#~#~~##",
     "#S~~~~~~##",
     "##########"],
    ["##########",
     "#~#~~#~~##",
     "#~#G~~~#~#",
     "#~~#~~~~~#",
     "#~#~~~~~##",
     "#~~~~~~~##",
     "#~~~~~~#~#",
     "#S~~##~~~#",
     "##########"],
    ["##########",
     "#~~~G~~~~#",
     "#~~~~#~#~#",
     "#~~~#~~#~#",
     "##~~~~~~~#",
     "#~##~#~~~#",
     "#~~~~~~~##",
     "#S~~#~~~~#",
     "##########"],
    ["##########",
     "#~~####~~#",
     "#~~~~~#~~#",
     "##~~~~~~~#",
     "#~~~~#~G~#",
     "#~~~~~~~~#",
     "#~~~~~~~~#",
     "#S~~#~~###",
     "##########"],
    ["##########",
     "#~##~#~~~#",
     "#~~~~~#~~#",
     "#~~~~~~~~#",
     "#~~~~~G~~#",
     "#~~~####~#",
     "#~#~~~~~~#",
     "#S~~~~~#~#",
     "##########"],
    ["##########",
     "#~~#~~~~~#",
     "#~##~~#~~#",
     "#~~~~~#~~#",
     "#~~##~~~~#",
     "#~G#~~~~~#",
     "###~~~~~~#",
     "#S~~~~~~~#",
     "##########"],
]



def stairs(widths):
    """Legs for stairs that go east by each width, then one square south."""
    return [leg for n in widths for leg in (("east", n), ("south", 1))]


def corridor(legs):
    """A map that's all rock but for a path along `legs`, from the top left
    to the beacon: where a program's moves have nowhere else to go."""
    r, c = 0, 0
    path = [(r, c)]
    for way, n in legs:
        dr, dc = DIRS[COMPASS[way]]
        for _ in range(n):
            r, c = r + dr, c + dc
            path.append((r, c))
    rows, cols = max(p[0] for p in path) + 3, max(p[1] for p in path) + 3
    grid = [["#"] * cols for _ in range(rows)]
    for r, c in path:
        grid[r + 1][c + 1] = "."
    grid[1][1], grid[path[-1][0] + 1][path[-1][1] + 1] = "S", "G"
    return ["".join(row) for row in grid]


def site(key, name, brief, variants, per_student=False, reference="",
         bonus=None, compact=99, coach=None):
    """One site. Every variant is a dict with a "map" and the hidden details
    (wind, sun, portal pairs, battery, the answer to report). `per_student`
    sites give each student their own variant; `reference` is a program that
    clears every variant. `bonus` is the site's challenge star and `compact`
    the most lines of code for the compact star; a variant may set its own of
    either. `coach` walks a field measurement through step by step: an
    `intro` when the site opens, what mission control wants to know (`ask`), a
    tip for a run with no report() (`short`), and `steps` that go further after
    each miss. `watch` is what a run shows about the number: see saw()."""
    if per_student and "answer" in variants[0]:
        # Each planet knows its classmates' numbers, to spot a copied one.
        for v in variants:
            v["others"] = sorted({w["answer"] for w in variants} - {v["answer"]})
    return {"key": key, "name": name, "brief": brief, "variants": variants,
            "per_student": per_student, "reference": reference,
            "bonus": bonus or {"kind": "no_bump"}, "compact": compact,
            "coach": coach}


# The 1B field: eight samples on a diagonal, loose boulders off it.
STEPS_FIELD = open_ground(11, 11)
for _k in range(2, 10):
    STEPS_FIELD[_k][_k] = "*"
for _r, _c in ((1, 6), (2, 9), (4, 1), (6, 3), (7, 9), (9, 5)):
    STEPS_FIELD[_r][_c] = "#"
STEPS_FIELD[1][1] = "S"
STEPS_FIELD = strings(STEPS_FIELD)

ZONES = [
    {"key": "landing", "name": "Landing Site", "rules": set(),
     "blurb": "This is where you learn to drive your rover.",
     "hints": [
         "The rover doesn't turn: it drives by compass. east(3) drives three "
         "squares east (to the right), south() one square down. Count the "
         "squares on the map.",
         "for i in range(8):  repeats the lines pushed in under it 8 times. "
         "Find the piece of the route that repeats.",
         "look(\"east\") says what's on the next square to the east, like "
         "\"rock\". Drive until it's rock:\n\nwhile look(\"east\") != \"rock\":\n"
         "    east()",
     ],
     "sites": [
         site("1a", "Touchdown",
              "Your job: drive over the 3 green samples to collect them. north() goes "
              "up ↑, south() goes down ↓, east() goes right →, west() goes left ←. "
              "A number in the brackets goes further: east(3) goes 3 squares right.",
              [{"map": ["############",
                        "#S...#.....#",
                        "#....#..*..#",
                        "#.*..#.....#",
                        "#..........#",
                        "#....##..*.#",
                        "############"]}],
              reference="south(2)\neast()\nsouth()\neast(7)\nsouth()\n"
                        "north(3)\nwest()\n"),
         site("1b", "Crystal Steps",
              "Collect the eight samples. They sit on steps: one square east,"
              " one square south, and again.\n"
              "A for loop repeats the lines pushed in under it. This one "
              "drives east 3 times:\n\n"
              "for i in range(3):\n    east()",
              [{"map": STEPS_FIELD}],
              reference="for i in range(8):\n    east()\n    south()\n"),
         site("1b1", "Short Memory",
              "This rover's memory holds 4 lines, so the long way won't fit. "
              "Each step is the same two moves, and a loop remembers them for "
              "you:\n\nfor i in range(6):\n    east(2)\n    south()",
              [{"map": corridor(stairs([2] * 6)), "memory": 4}],
              reference="for i in range(6):\n    east(2)\n    south()\n"),
         site("1b2", "Memory Full",
              "A long snake: east 7, south 2, west 7, south 2, and that's 3 times. "
              "Put all 4 moves in a loop. Here's the start. After the loop, add one "
              "last  east(7)  that is not pushed in.\n\n"
              "for i in range(3):\n    east(7)\n    south(2)",
              [{"map": corridor([("east", 7), ("south", 2), ("west", 7), ("south", 2)] * 3 + [("east", 7)]),
                "memory": 8}],   # two to spare: the ✂️ star still asks for 6
              reference="for i in range(3):\n    east(7)\n    south(2)\n    west(7)\n"
                        "    south(2)\neast(7)\n"),
         site("1c", "Rock Run",
              "Collect the sample in front of every rock. Your rocks aren't where "
              "anyone else's are, so let look() find them.\n"
              "look(\"east\") says what's on the next square east. This while "
              "loop drives east until that's \"rock\":\n\n"
              "while look(\"east\") != \"rock\":\n    east()",
              [{"map": boulder_run(pairs, i)} for i, pairs in enumerate((
                  [(4, 2), (3, 4), (5, 2), (2, 3)],
                  [(6, 3), (2, 2), (3, 4), (4, 2)],
                  [(3, 4), (5, 3), (2, 2), (3, 3)],
                  [(5, 2), (4, 3), (3, 3), (2, 2)],
                  [(2, 3), (3, 2), (6, 3), (3, 4)],
                  [(4, 4), (2, 3), (4, 2), (5, 3)],
                  [(3, 2), (6, 2), (2, 4), (4, 2)],
                  [(5, 3), (3, 4), (2, 2), (2, 3)]))],
              per_student=True,
              # A route counted off the map is 8 lines; this is 5, so only
              # it is compact.
              reference="for i in range(4):\n"
                        "    while look(\"east\") != \"rock\":\n        east()\n"
                        "    while look(\"south\") != \"rock\":\n        south()\n"),
     ]},
    {"key": "ice", "name": "Ice Field", "rules": {"ice"},
     "blurb": "Shiny ground. Watch closely how the rover moves on it.",
     "hints": [
         "Watch the replay closely. How many squares does ONE east() take "
         "on the shiny ground? x() says which column the rover is on.",
         "On ice, one east() slides until something stops it: rock, or "
         "ordinary ground. You can't stop in the middle of the ice.",
         "Rocks are your brakes. Work backwards from the beacon: which rock "
         "could stop you right next to it? To measure a slide in code:\n\n"
         "before = x()\neast()\nreport(x() - before)",
     ],
     "sites": [
         site("2a", "First Frost",
              "📡 Your job: measure how far ONE east() slides on your ice, then "
              "send that number to mission control. report(4) sends the number "
              "4: it doesn't move the rover. Everyone's number is different.\n"
              "1. Write east() and press Transmit.\n"
              "2. Watch where the rover stops. Which x is it on? The x "
              "numbers run along the top of the map.\n"
              "3. It started on x 1, so take 1 away from that x.\n"
              "4. Under east(), add a line:  report( )  with your number inside "
              "the brackets. Transmit again.",
              # Each student's ice is a different length, so a classmate's
              # number is wrong here. 4 and 6 (the old answer) are left out.
              [{"map": ["#" * 14,
                        "#" + "." * 12 + "#",
                        "#S" + "~" * n + "#" + "." * (10 - n) + "#",
                        "#" + "." * 12 + "#",
                        "#" * 14], "answer": n, "old": 6}
               for n in (5, 7, 8, 9)],
              per_student=True,
              reference="east()\nreport(x() - 1)\n",
              coach={
                  "ask": "How many squares does ONE east() slide?", "watch": "x",
                  "intro": "📡 To measure, use the numbers along the top of "
                           "the map: that's x, the column the rover is on. "
                           "x() tells your code the same number.",
                  "short": "Your rover slid, but no number reached mission "
                           "control. Add a last line: report() with how many "
                           "squares ONE east() slid, like report(4).",
                  "steps": [
                      "Not quite. Play the replay and watch ONE east(): "
                      "where does the rover start, and where does it stop? "
                      "Use the numbers along the top of the map.",
                      "Drag the timeline to the very start: the rover is on "
                      "x 1. Drag it to the end: which x is it on now? The "
                      "slide is the end x take away the start x.",
                      "Let the rover measure it: remember x() before the "
                      "slide, and take it away after.\n\n"
                      "before = x()\neast()\nreport(x() - before)",
                  ]}),
         site("2b", "Glacier",
              "Reach the beacon. It's only two squares away, but the ice "
              "won't let you stop where you want.",
              [{"map": ["#########",
                        "#~~~#~~~#",
                        "#~~~#~~~#",
                        "#~~~~~~~#",
                        "#~###~~~#",
                        "#~~#~~#~#",
                        "#S#G~~~~#",
                        "#########"]}],
              reference="north()\neast()\nsouth()\neast()\nsouth()\nwest()\n"),
         site("2c", "Frozen Lake",
              "Reach the beacon across your own frozen lake. Rocks are the "
              "only way to stop on ice.",
              [{"map": m} for m in FROZEN_LAKES], per_student=True),
     ]},
    {"key": "wind", "name": "Wind Canyon", "rules": {"wind"},
     "blurb": "Something keeps pushing the rover. Watch the replay to see "
              "when.",
     "hints": [
         "Watch WHEN the rover gets pushed. print(tick()) before each "
         "south() and compare the numbers.",
         "A gust comes every few ticks, and it only catches a rover that is "
         "driving. A rover that wait()s holds on. tick() % 5 is 4 just "
         "before a gust that comes every 5 ticks.",
         "Make your own guard, and call it before every square:\n\n"
         "def guard():\n    if tick() % 5 == 4:\n        wait()\n\n"
         "for i in range(6):\n    guard()\n    south()",
     ],
     "sites": [
         site("3a", "Canyon Floor",
              "📡 Your job: find out how often the wind 💨 pushes the rover, "
              "then send that number to mission control. The clock is hidden "
              "now, so you have to watch. Everyone's wind is different.\n"
              "1. Write south(16) and press Transmit.\n"
              "2. Find the 💨 lines in the list of what the rover did. The "
              "number at the start of each line is its tick.\n"
              "3. Take the first 💨 tick away from the second one.\n"
              "4. Under south(16), add a line:  report( )  with your number "
              "inside the brackets. Transmit again.",
              # Each student's gusts keep their own time. 3B's 5 is left out,
              # and south(16) shows two pushes even at 8.
              [{"map": ["########",
                        "#.S....#"] + ["#......#"] * 16 + ["########"],
                "dir": 2, "wind": n, "answer": n, "old": 5}
               for n in (4, 6, 7, 8)],
              per_student=True,
              reference="while x() == 2:\n    south()\nreport(tick())\n",
              coach={
                  "ask": "How many ticks from one 💨 push to the next?", "watch": "gusts",
                  "intro": "⏱ Planet time is counted in ticks. Every command "
                           "takes one tick: south() is 1 tick, south(4) is 4 "
                           "ticks, wait() is 1 tick. The tick counter at the "
                           "top left of the map counts them, and tick() tells "
                           "your code which tick it is.",
                  "short": "Your rover drove, but no number reached mission "
                           "control. Watch for the 💨 pushes, then add a last "
                           "line: report() with how many ticks apart they are.",
                  "steps": [
                      "Not quite. In the list of what the rover did, the number "
                      "at the start of each line is the tick it happened on. Find the 💨 "
                      "pushes: which ticks did they come on? Drive far "
                      "enough to see two of them, like south(16).",
                      "The pushes come at the same gap every time. If they "
                      "came on ticks 3 and 6, the gap would be 6 − 3 = 3. "
                      "Find your two 💨 tick numbers and take one away from "
                      "the other.",
                      "Let the rover measure it: keep driving south until "
                      "the first push moves it off its column, then report "
                      "the tick.\n\nwhile x() == 2:\n    south()\nreport(tick())",
                  ]}),
         site("3a1", "Hold On!",
              "Gusts blow on ticks 5, 10, 15 and so on, but a rover that is "
              "waiting holds on. Drive 4 squares, wait() while the gust blows "
              "past, then drive on to the beacon:\n\n"
              "south(4)\nwait()\nsouth(4)",
              [{"map": windy_ledge([(2, 8)]), "dir": 2, "wind": 5, "forecast": True}],
              reference="south(4)\nwait()\nsouth(4)\n"),
         site("3a2", "Gust Guard",
              "A longer ledge means a lot of waiting to work out, so let the "
              "rover read the clock. tick() % 5 is 4 just before each gust. "
              "Check it before every square:\n\n"
              "for i in range(13):\n    if tick() % 5 == 4:\n        wait()\n"
              "    south()",
              [{"map": windy_ledge([(2, 13)]), "dir": 2, "wind": 5, "forecast": True}],
              reference="for i in range(13):\n    if tick() % 5 == 4:\n"
                        "        wait()\n    south()\n"),
         site("3b", "The Ledge",
              "Now the ledge turns corners, and the gusts still come every 5 "
              "ticks. Give your gust check a name with def, then use it before "
              "every square:\n\n"
              "def guard():\n    if tick() % 5 == 4:\n        wait()\n\n"
              "for i in range(6):\n    guard()\n    south()",
              [{"map": windy_ledge([(2, 6), (1, 5), (2, 6), (1, 4), (2, 5)]),
                "dir": 2, "wind": 5, "forecast": True}],
              reference="def guard():\n    if tick() % 5 == 4:\n        wait()\n\n"
                        "def go_south(n):\n    for i in range(n):\n"
                        "        guard()\n        south()\n\n"
                        "def go_east(n):\n    for i in range(n):\n"
                        "        guard()\n        east()\n\n"
                        "go_south(6)\ngo_east(5)\ngo_south(6)\ngo_east(4)\n"
                        "go_south(5)\n"),
         site("3c", "Gale Ridge",
              "Reach the beacon without being blown into a crater. Your gusts "
              "and your ridge aren't your classmates': measure your gusts as "
              "on Canyon Floor, then use your number in The Ledge's check.",
              [{"map": windy_ledge(legs), "dir": 2, "wind": n, "legs": legs}
               for legs in ([(2, 5), (1, 7), (2, 4), (1, 3), (2, 7)],
                            [(2, 4), (1, 5), (2, 6), (1, 4), (2, 5)])
               for n in (4, 6, 7, 9)],
              per_student=True),
     ]},
    {"key": "crumble", "name": "Crumbling Crust", "rules": {"crumble"},
     "blurb": "The ground here is thin. Watch what happens to the squares you"
              " drive over.",
     "hints": [
         "Look at the squares the rover has already driven over. What "
         "happens if it drives over one again?",
         "Ground cracks as soon as the rover leaves it, and cracked ground "
         "gives way. Never go back the way you came: find a loop. "
         "look(\"south\") says \"crack\" for a cracked square.",
         "Sweep like mowing a lawn: east to the rock, down one, west to "
         "the rock, down one, and again. You never cross your own tracks:\n\n"
         "while look(\"east\") != \"rock\":\n    east()\nsouth()",
     ],
     "sites": [
         site("4a", "Thin Crust",
              "Grab the sample, then reach the beacon.",
              [{"map": ["###########",
                        "#S.......G#",
                        "#####..####",
                        "#####..####",
                        "#####*.####",
                        "###########"]}],
              reference="east(4)\nsouth(3)\neast()\nnorth(3)\neast(3)\n"),
         site("4b", "Three Pits",
              "Collect the sample at the bottom of each pit, then reach the "
              "beacon. Never drive back over your own tracks.",
              [{"map": ["####################",
                        "#S................G#",
                        "#####..###..###..###",
                        "#####..###..###..###",
                        "#####*.###*.###*.###",
                        "####################"]}],
              reference="def pit():\n    south(3)\n    east()\n    north(3)\n\n"
                        "for i in range(3):\n    east(4)\n    pit()\neast(2)\n"),
         site("4c", "Sample Field",
              "Collect every sample in the field without crossing your own "
              "tracks. Yours are scattered differently from everyone else's.",
              [{"map": crust_room(rows, cols, i)} for i, (rows, cols) in enumerate(
                  [(6, 7), (7, 6), (6, 8), (7, 8), (6, 9), (7, 7), (6, 6), (7, 9)])],
              per_student=True,
              reference="while samples_left() > 0:\n"
                        "    while look(\"east\") != \"rock\":\n        east()\n"
                        "    south()\n"
                        "    while look(\"west\") != \"rock\":\n        west()\n"
                        "    south()\n"),
     ]},
    {"key": "solar", "name": "Solar Valley", "rules": {"battery"},
     "blurb": "Long shadows. Keep an eye on the battery gauge at the top "
              "left.",
     "hints": [
         "print(battery()) as you go. What makes it go down? Does anything "
         "make it go up?",
         "Driving costs 1 battery a square. Waiting is free, and every "
         "tick the rover spends in sunlight adds 2.",
         "Charge until you have enough for the next stretch:\n\n"
         "def charge_to(n):\n    while battery() < n:\n        wait()",
     ],
     "sites": [
         site("5a", "First Light",
              "📡 Your job: find out how much battery ONE wait() in the sun "
              "gives, then send that number to mission control.\n"
              "1. Write east() to drive onto the bright ground, and wait() "
              "under it. Press Transmit.\n"
              "2. Watch the 🔋 gauge at the top left. How much does it go up "
              "on the wait()?\n"
              "3. Under wait(), add a line:  report( )  with your number inside "
              "the brackets. Transmit again.",
              [{"map": ["############",
                        "#S++++.....#",
                        "############"], "battery": 12, "answer": 2}],
              reference="east()\nbefore = battery()\nwait()\n"
                        "report(battery() - before)\n",
              coach={
                  "ask": "How much does the battery go UP on ONE wait() in the sun?", "watch": "wait",
                  "intro": "🔋 The gauge at the top left is the battery, and "
                           "battery() tells your code the same number. Watch "
                           "it as the rover drives and waits.",
                  "short": "No number reached mission control. Drive onto "
                           "the bright ground, wait() for one tick, and "
                           "report() how much the battery went up.",
                  "steps": [
                      "Not quite. Play the replay and watch the 🔋 gauge on "
                      "a wait() in the bright squares. How much does it "
                      "change in that ONE tick?",
                      "Only measure the wait(). Driving uses battery too, so "
                      "print(battery()) just before and just after one "
                      "wait(): the telemetry shows both numbers, and the "
                      "answer is the difference.",
                      "Let the rover measure it: step into the sun, remember "
                      "the battery, wait, then take it away.\n\neast()\n"
                      "before = battery()\nwait()\nreport(battery() - before)",
                  ]}),
         site("5b", "Shadow Steps",
              "Reach the beacon. Driving uses battery, so charge up in each "
              "sunny corner before the long shadow.",
              [{"map": sunny([(1, 12), (2, 5), (3, 16), (2, 5), (1, 20)],
                             [12, 17, 33, 38]), "dir": 1, "battery": 14}],
              reference="def charge_to(n):\n    while battery() < n:\n"
                        "        wait()\n\neast(12)\ncharge_to(5)\nsouth(5)\n"
                        "charge_to(16)\nwest(16)\ncharge_to(5)\nsouth(5)\n"
                        "charge_to(20)\neast(20)\n"),
         site("5c", "Moving Shadows",
              "Drive to the beacon. The sunny patch moves along the valley: "
              "charge while you're in it.",
              [{"map": ["#" * 44, "#S" + "." * 40 + "G#", "#" * 44],
                "battery": 10, "sun": sun}
               # The rover can catch each band before its 10 battery runs out.
               for sun in ({"start": 8, "width": 4, "every": 3},
                           {"start": 5, "width": 3, "every": 2},
                           {"start": 4, "width": 3, "every": 5},
                           {"start": 5, "width": 4, "every": 2},
                           {"start": 3, "width": 4, "every": 5},
                           {"start": 8, "width": 3, "every": 3},
                           {"start": 6, "width": 3, "every": 4},
                           {"start": 8, "width": 3, "every": 5})],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if in_sun() and battery() < 90:\n        wait()\n"
                        "    else:\n        east()\n"),
     ]},
]

PORTAL_MAP = ["#######################",
              "#S....#..P..#.....#...#",
              "#.....#.....#...P.#.G.#",
              "#.P.P.#.....#.....#.P.#",
              "#.....#.P...#.P...#...#",
              "#######################"]
# The pads on PORTAL_MAP, by field: A is the lander's, D has the beacon. Each
# field has its pads in different places, so the moves for one wiring never
# happen to fit another.
A1, A2, B1, B2, C1, C2, D1 = (3, 2), (3, 4), (1, 9), (4, 8), (4, 14), (2, 16), (3, 20)

ZONES.append(
    {"key": "portals", "name": "Portal Fields", "rules": set(),
     "blurb": "Strange pads, all alike. Drive onto one and see where you come"
              " out.",
     "hints": [
         "Drive onto one pad at a time and read the log: it says the x and "
         "y where the rover came out. Write it down.",
         "Pads work in pairs: go in one, come out of its partner. But some "
         "pads only send one way, and some send nowhere.",
         "Make one function per trip, then chain them:\n\n"
         "def to_middle():\n    south(2)\n    east(3)\n\n"
         "to_middle()\n...",
     ],
     "sites": [
         site("6a", "The Pads",
              "Reach the beacon behind the rock. Drive onto a pad and see "
              "where you come out.",
              [{"map": ["#############",
                        "#S....#.....#",
                        "#.....#..G..#",
                        "#P.P.P#.....#",
                        "#.....#P....#",
                        "#############"],
                "pairs": [[(3, 3), (4, 7)], [(3, 1), (3, 5)]]}],
              reference="east(2)\nsouth(2)\nnorth(2)\neast(2)\n"),
         site("6b", "Relay",
              "Reach the beacon behind two rock walls. Use the pads to get "
              "through.",
              [{"map": ["###################",
                        "#S....#.....#.....#",
                        "#.....#.....#..G..#",
                        "#.P.P.#.P.P.#.....#",
                        "#.....#.....#.P...#",
                        "###################"],
                "pairs": [[(3, 4), (3, 8)], [(3, 10), (4, 14)], [(3, 2), (1, 10)]]}],
              reference="east(3)\nsouth(2)\neast(2)\nnorth(2)\neast()\n"),
         site("6c", "Portal Maze",
              "Reach the beacon. Your seven pads are wired differently from "
              "everyone else's: test each one.",
              [{"map": PORTAL_MAP, "pairs": pairs, "oneway": oneway}
               for pairs, oneway in (
                   ([(A1, B2), (B1, C2)], [(C1, D1), (A2, B1)]),
                   ([(A2, C1), (C2, B1)], [(B2, D1), (A1, C2)]),
                   ([(A1, C2), (C1, B2)], [(B1, D1), (A2, A1)]),
                   ([(A2, B1), (B2, C1)], [(C2, D1), (A1, C1)]),
                   ([(B1, A2), (C1, C2)], [(B2, D1), (A1, C2)]),
                   ([(C2, B2), (B1, A2)], [(C1, D1), (A1, B2)]),
                   ([(A1, B1), (B2, C2)], [(C1, D1), (A2, B2)]),
                   ([(B2, A2), (C1, A1)], [(B1, D1), (C2, C1)]))],
              per_student=True),
     ]})


def open_plain(rows, cols, start, goal, seed):
    """Open ground with loose boulders, none of them on either straight way
    from the lander to the beacon: east or west first, or north or south first."""
    grid = open_ground(rows, cols)
    (sr, sc), (gr, gc) = start, goal
    lanes = {(sr, c) for c in range(min(sc, gc), max(sc, gc) + 1)} | \
            {(gr, c) for c in range(min(sc, gc), max(sc, gc) + 1)} | \
            {(r, sc) for r in range(min(sr, gr), max(sr, gr) + 1)} | \
            {(r, gc) for r in range(min(sr, gr), max(sr, gr) + 1)}
    rng = random.Random(seed)
    for _ in range(14):
        r, c = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        if all(abs(r - a) + abs(c - b) > 1 for a, b in lanes):
            grid[r][c] = "#"
    grid[sr][sc] = "S"
    grid[gr][gc] = "G"
    return strings(grid)


def boulder_plain(seed):
    """A wide field with rock ridges and crater lines between the lander and
    the beacon, in opposite corners. Like Uncharted's planets, without the
    ice, wind and sunshine."""
    rng = random.Random(seed)
    rows, cols = rng.randint(10, 12), rng.randint(20, 24)
    grid = open_ground(rows, cols)
    start = (rng.randint(1, 3), rng.randint(1, 3))
    goal = (rng.randint(rows - 4, rows - 2), rng.randint(cols - 5, cols - 2))
    clear = {(p[0] + dr, p[1] + dc) for p in (start, goal)
             for dr in (-1, 0, 1) for dc in (-1, 0, 1)}

    def put(r, c, ch):
        if 0 < r < rows - 1 and 0 < c < cols - 1 and (r, c) not in clear \
                and grid[r][c] == ".":
            grid[r][c] = ch

    for _ in range(rng.randint(7, 10)):         # rock ridges, 2 to 5 long
        r, c = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        dr, dc = rng.choice(DIRS)
        for i in range(rng.randint(2, 5)):
            put(r + dr * i, c + dc * i, "#")
    for _ in range(rng.randint(2, 4)):          # crater lines, north to south
        r, c = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        for i in range(rng.randint(2, 3)):
            put(r + i, c, "O")
    grid[start[0]][start[1]] = "S"
    grid[goal[0]][goal[1]] = "G"
    if rng.random() < .5:
        grid.reverse()
    if rng.random() < .5:
        grid = [row[::-1] for row in grid]
    return strings(grid)


# Signal Plains comes before Uncharted and takes its ideas one at a time, on
# calm ground: what beacon_x() says, steering by it, then steering round
# rock and craters. Uncharted then only adds the rules from earlier zones.
SIGNAL_STEER = ("while x() < beacon_x():\n    east()\n"
                "while x() > beacon_x():\n    west()\n"
                "while y() < beacon_y():\n    south()\n"
                "while y() > beacon_y():\n    north()\n")
SIGNAL_ROUND = """def safe(way):
    return look(way) != "rock" and look(way) != "crater"

while not at_beacon():
    if x() < beacon_x() and safe("east"):
        east()
    elif y() < beacon_y() and safe("south"):
        south()
    elif x() > beacon_x() and safe("west"):
        west()
    elif y() > beacon_y() and safe("north"):
        north()
    elif safe("south"):
        south()
    else:
        north()
"""

ZONES.append(
    {"key": "signal", "name": "Signal Plains", "rules": set(),
     "blurb": "Calm, open ground. A new signal says where the beacon is.",
     "hints": [
         "beacon_x() is the beacon's column, the same numbers along the top "
         "as x(). If x() is smaller, the beacon is to the east:\n\n"
         "while x() < beacon_x():\n    east()",
         "Each plain has its beacon somewhere else. Write one loop for each "
         "way: east while x() is smaller, west while it's bigger, then the "
         "same for y() with south and north.",
         "To go round rock, only drive a way that's safe, and when no good "
         "way is safe, step south (or north) and try again:\n\n"
         "def safe(way):\n    return look(way) != \"rock\" and "
         "look(way) != \"crater\"",
     ],
     "sites": [
         site("7a", "Homing Signal",
              "📡 Your job: find out how many squares east of the rover your "
              "beacon 🛰 is, then send that number to mission control. You "
              "don't have to drive there.\n"
              "1. Which x is the rover on, and which x is the beacon on? The x "
              "numbers run along the top of the map.\n"
              "2. Take the rover's x away from the beacon's x.\n"
              "3. Write  report( )  with your number inside the brackets, and "
              "press Transmit.",
              # Each student's beacon is a different distance away, so a
              # classmate's number is wrong here. 12 (the old answer) is left out.
              [{"map": ["#" * 20,
                        "#" + "." * 18 + "#",
                        "#S" + "." * (n - 1) + "G" + "." * (17 - n) + "#",
                        "#" + "." * 18 + "#",
                        "#" * 20], "answer": n, "old": 12}
               for n in (9, 11, 14, 16)],
              per_student=True,
              reference="report(beacon_x() - x())\n",
              coach={
                  "ask": "How many squares east of the rover is the beacon?",
                  "intro": "🛰 Two new sensors: beacon_x() is the beacon's "
                           "column, numbered like x() along the top of the "
                           "map, and beacon_y() is its row.",
                  "short": "No number reached mission control. Add a line: "
                           "report() with how many squares east the beacon "
                           "is, like report(5).",
                  "steps": [
                      "Not quite. Use the numbers along the top of the map: "
                      "which x is the lander on, and which x is the beacon on?",
                      "The lander is on x 1. Find the beacon's x. The gap is "
                      "the beacon's x take away the lander's x.",
                      "Let the rover work it out: beacon_x() is the beacon's "
                      "column and x() is yours.\n\nreport(beacon_x() - x())",
                  ]}),
         site("7b", "Open Plain",
              "Reach the beacon. Yours isn't where anyone else's is: steer "
              "with x(), y(), beacon_x() and beacon_y().",
              [{"map": open_plain(rows, cols, start, goal, i)}
               for i, (rows, cols, start, goal) in enumerate((
                   (9, 16, (1, 1), (6, 12)), (9, 16, (7, 2), (2, 13)),
                   (9, 16, (1, 14), (6, 3)), (9, 16, (7, 13), (1, 4)),
                   (10, 15, (4, 1), (8, 10)), (10, 15, (1, 7), (8, 9)),
                   (10, 17, (8, 1), (3, 9)), (10, 17, (2, 15), (7, 9))))],
              per_student=True, reference=SIGNAL_STEER),
         site("7c", "Rocky Plain",
              "Reach the beacon across the plain, going round rock and "
              "craters. Yours aren't where anyone else's are.",
              [{"map": boulder_plain(seed)}
               # Fields where only going round gets there, picked by a search.
               for seed in (31, 63, 90, 143, 180, 183, 224, 252)],
              per_student=True, reference=SIGNAL_ROUND),
     ]})


def hop_field(seed):
    """A long field crossed by walls of rock or craters, one square thick and
    wall to wall, with the beacon on the lander's row. Ground beyond the
    beacon, so jumping at anything that isn't ground overshoots it."""
    rng = random.Random(seed)
    rows, cols = 7, rng.randint(22, 26)
    grid = open_ground(rows, cols)
    c = rng.randint(3, 4)
    while c < cols - 5:
        wall = rng.choice("OO#")
        for r in range(1, rows - 1):
            grid[r][c] = wall
        c += rng.randint(2, 4)
    row = rng.randint(1, rows - 2)
    grid[row][1] = "S"
    grid[row][cols - 3] = "G"
    return strings(grid)


# Crater Hops gives the rover a new trick instead of a new rule: jump("east")
# leaps two squares in one tick, over whatever is in between.
ZONES.append(
    {"key": "hops", "name": "Crater Hops", "rules": set(),
     "blurb": "Trenches everywhere. Good thing the rover has a new trick: "
              "jump(\"east\").",
     "hints": [
         "jump(\"east\") leaps two squares east in one tick, right over "
         "whatever is in between: a crater, a rock, anything.",
         "A jump needs somewhere to land: ground two squares away. It can't "
         "land on rock, and landing in a crater is still a fall.",
         "Let a sensor decide when to jump:\n\n"
         "while not at_beacon():\n    if look(\"east\") == \"crater\":\n"
         "        jump(\"east\")\n    else:\n        east()",
     ],
     "sites": [
         site("8a", "The Trench",
              "Jump over the crater trench to the beacon. New command: "
              "jump(\"east\") leaps two squares.",
              [{"map": ["###########",
                        "#.....O...#",
                        "#S....O..G#",
                        "#.....O...#",
                        "###########"]}],
              reference="east(4)\njump(\"east\")\neast(2)\n"),
         site("8b", "Stepping Stones",
              "Jump wall after wall to the beacon. Every hop is the same, so "
              "use a loop.",
              [{"map": ["###################",
                        "#..O..#..O..#..O..#",
                        "#S.O..#..O..#..O.G#",
                        "#..O..#..O..#..O..#",
                        "###################"]}],
              reference="for i in range(5):\n    east()\n    jump(\"east\")\n"
                        "east()\n"),
         site("8c", "Crater Field",
              "Reach the beacon across walls and trenches. Yours aren't where"
              " anyone else's are, so let look() decide when to jump.",
              # Seed 6 left out: its route also fits another field.
              [{"map": hop_field(seed)} for seed in (0, 1, 2, 3, 4, 5, 7, 8)],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if look(\"east\") == \"crater\" or look(\"east\") == \"rock\":\n"
                        "        jump(\"east\")\n    else:\n        east()\n"),
     ]})


def belt_steps(n):
    """1B's steps again, but on belts: east() lands on a belt that carries the
    rover two more squares to a sample, and south() on one that carries it
    down another. `n` steps."""
    grid = open_ground(2 * n + 3, 3 * n + 3)
    r = c = 1
    for _ in range(n):
        grid[r][c + 1] = grid[r][c + 2] = ">"
        grid[r][c + 3] = "*"
        grid[r + 1][c + 3] = "v"
        r, c = r + 2, c + 3
    grid[1][1] = "S"
    return strings(grid)


def belt_field(seed):
    """Crater Hops' long field, but most walls are belts running to a crater
    at their end: step onto one and it carries the rover in."""
    rng = random.Random(seed)
    rows, cols = 7, rng.randint(22, 26)
    grid = open_ground(rows, cols)
    walls, c = [], rng.randint(3, 4)
    while c < cols - 5:
        walls.append([c, rng.choice("v^vO")])
        c += rng.randint(2, 4)
    if not any(w in "v^" for _, w in walls):
        walls[0][1] = "v"
    for c, w in walls:
        for r in range(1, rows - 1):
            grid[r][c] = w
        if w == "v":
            grid[rows - 2][c] = "O"
        if w == "^":
            grid[1][c] = "O"
    row = rng.randint(2, rows - 3)   # where every belt wall is still a belt
    grid[row][1] = "S"
    grid[row][cols - 3] = "G"
    return strings(grid)


def quarry_field(seed):
    """A long field crossed by rock walls two squares thick (too thick to
    jump: drill through) and crater trenches (can't be drilled: jump). Returns
    the map and the drills it needs, plus one to spare."""
    rng = random.Random(seed)
    rows, cols = 7, rng.randint(22, 26)
    grid = open_ground(rows, cols)
    kinds, c = [], rng.randint(3, 4)
    while c < cols - 6:
        kind = rng.choice("##O") if len(kinds) > 1 else "#O"[len(kinds) % 2]
        kinds.append(kind)
        width = 2 if kind == "#" else 1
        for r in range(1, rows - 1):
            for w in range(width):
                grid[r][c + w] = kind
        c += width + rng.randint(1, 3)
    row = rng.randint(1, rows - 2)
    grid[row][1] = "S"
    grid[row][cols - 3] = "G"
    return {"map": strings(grid), "drills": 2 * kinds.count("#") + 1}


def gate_yard(seed):
    """Open ground with the beacon in a rock box. Its gate faces the rest of
    the yard, and the key lies somewhere out there, as does the lander."""
    rng = random.Random(seed)
    rows, cols = rng.randint(9, 10), rng.randint(14, 17)
    grid = open_ground(rows, cols)
    gr, gc = rows - 3, rng.randint(3, cols - 4)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            grid[gr + dr][gc + dc] = "#"
    grid[gr][gc] = "G"
    grid[gr - 1][gc] = "D"
    spots = [(r, c) for r in range(1, gr - 2) for c in range(1, cols - 1)]
    (sr, sc), (kr, kc) = rng.sample(spots, 2)
    while abs(sr - kr) + abs(sc - kc) < 6:   # the key is a trip away
        (sr, sc), (kr, kc) = rng.sample(spots, 2)
    grid[sr][sc] = "S"
    grid[kr][kc] = "k"
    if rng.random() < .5:
        grid.reverse()
    if rng.random() < .5:
        grid = [row[::-1] for row in grid]
    return strings(grid)


def flag_map(rows, cols, start, goal, flags):
    """Open ground with numbered flags, in order, at `flags`."""
    grid = open_ground(rows, cols)
    for n, (r, c) in enumerate(flags, 1):
        grid[r][c] = str(n)
    grid[start[0]][start[1]] = "S"
    grid[goal[0]][goal[1]] = "G"
    return strings(grid)


def relay_field(seed):
    """Open ground with rock ridges, four flags and the beacon."""
    rng = random.Random(seed)
    rows, cols = rng.randint(9, 10), rng.randint(14, 17)
    grid = open_ground(rows, cols)
    inside = [(r, c) for r in range(1, rows - 1) for c in range(1, cols - 1)]
    start, goal, *flags = rng.sample(inside, 6)
    keep = {start, goal, *flags}
    for _ in range(rng.randint(4, 6)):           # rock ridges, 2 or 3 long
        r, c = rng.choice(inside)
        dr, dc = rng.choice(DIRS)
        for i in range(rng.randint(2, 3)):
            if (r + dr * i, c + dc * i) in inside and (r + dr * i, c + dc * i) not in keep:
                grid[r + dr * i][c + dc * i] = "#"
    for n, (r, c) in enumerate(flags, 1):
        grid[r][c] = str(n)
    grid[start[0]][start[1]] = "S"
    grid[goal[0]][goal[1]] = "G"
    return strings(grid)


# Steering to a square, made into a function: Signal Plains' four loops with
# the square passed in. Gate Station uses it twice, the Flag Relay in a loop.
GO_TO = """def go_to(tx, ty):
    while x() < tx:
        east()
    while x() > tx:
        west()
    while y() < ty:
        south()
    while y() > ty:
        north()

"""
RELAY_ROUND = SIGNAL_ROUND.replace("beacon_x", "next_x").replace("beacon_y", "next_y")


def relay_fields():
    """Eight relay fields where steering round the rock reaches every flag
    and the beacon, but steering straight at them doesn't."""
    fields, seed = [], 0
    while len(fields) < 8:
        m = relay_field(seed)
        seed += 1
        if drive(RELAY_ROUND, {"map": m}, set(), RELAY_ZONE)["reached"] and \
                not drive(GO_TO + "while not at_beacon():\n    go_to(next_x(), next_y())\n",
                          {"map": m}, set(), RELAY_ZONE)["reached"]:
            fields.append(m)
    return fields


# Four zones that each give the rover one new thing to work with, told and
# drawn on the map rather than hidden: belts, a drill, keys and gates, flags.
# Each has four sites: A tries the new thing once, B uses it with a choice to
# make, C repeats it (so a loop or def earns the ✂️ star), and D gives every
# student their own planet.
ZONES.append(
    {"key": "belts", "name": "Conveyor Works", "rules": set(),
     "blurb": "Belts! Drive onto one and it carries the rover the way its "
              "arrows point.",
     "new": {"icon": "🛤", "what": "Belts carry the rover the way their arrows "
                                    "point, right to the end, in one tick. "
                                    "look() says \"belt\".",
             "example": "east(2)"},
     "hints": [
         "Follow the arrows with your finger: where does the belt end? The "
         "rover lands on the square just after the last arrow.",
         "You don't have to ride every belt. jump(\"east\") hops right over "
         "one, the same as over a crater.",
         "Let a sensor decide when to jump:\n\n"
         "while not at_beacon():\n    if look(\"east\") == \"belt\":\n"
         "        jump(\"east\")\n    else:\n        east()",
     ],
     "sites": [
         site("9a", "First Ride",
              "Drive onto the belt and let it carry you to the beacon. Try  east(2)",
              [{"map": ["##########",
                        "#S.>>>>v.#",
                        "#......v.#",
                        "#####..v.#",
                        "#G<<<<<<.#",
                        "##########"]}],
              reference="east(2)\n"),
         site("9b", "Two Belts",
              "Pick the belt that goes the right way, then grab the sample "
              "and reach the beacon.",
              [{"map": ["##############",
                        "#v<<<<S>>>>>v#",
                        "#v##########v#",
                        "#v#.....*..#v#",
                        "#>>>>......#v#",
                        "#.........G#O#",
                        "##############"]}],
              reference="west()\nnorth()\neast(3)\nsouth(2)\neast(2)\n"),
         site("9c", "Belt Steps",
              "Collect the five samples. Each step is the same: east() onto a "
              "belt, then south() onto another.",
              [{"map": belt_steps(5)}],
              reference="for i in range(5):\n    east()\n    south()\n"),
         site("9d", "Cross Belts",
              "Reach the beacon. Belts cross your way and run into craters: "
              "jump over them. Yours aren't where anyone else's are.",
              [{"map": belt_field(seed)} for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if look(\"east\") == \"belt\" or look(\"east\") == \"crater\":\n"
                        "        jump(\"east\")\n    else:\n        east()\n"),
     ]})

ZONES.append(
    {"key": "drill", "name": "The Quarry", "rules": set(),
     "blurb": "Rock everywhere. The rover has a drill now, but only a few "
              "drill bits.",
     "new": {"icon": "⛏", "what": "drill(\"east\") turns the rock next to the "
                                   "rover into ground. Each site gives you a "
                                   "few drills: drills_left() counts them.",
             "example": "drill(\"east\")"},
     "hints": [
         "drill(\"east\") drills the square right next to the rover, then "
         "you still have to drive onto it with east().",
         "Count your drills before you start (the gauge at the top). If "
         "there's a way round a wall, save your drill for one you can't "
         "go round.",
         "Three choices, one for each kind of square:\n\n"
         "if look(\"east\") == \"rock\":\n    drill(\"east\")\n"
         "elif look(\"east\") == \"crater\":\n    jump(\"east\")\nelse:\n    east()",
     ],
     "sites": [
         site("10a", "First Drill",
              "A rock wall stands between you and the beacon. Drive up to it, "
              "drill(\"east\"), and drive on.",
              [{"map": ["###########",
                        "#....#....#",
                        "#S...#...G#",
                        "#....#....#",
                        "###########"], "drills": 1}],
              reference="east(3)\ndrill(\"east\")\neast(5)\n"),
         site("10b", "Drill or Go Round",
              "Three walls and only 2 drills. One wall has a gap: go round "
              "that one.",
              [{"map": ["################",
                        "#...#...#...#..#",
                        "#S..#...#...#.G#",
                        "#...#.......#..#",
                        "################"], "drills": 2}],
              reference="east(2)\ndrill(\"east\")\neast(4)\nsouth()\neast(4)\n"
                        "north()\ndrill(\"east\")\neast(3)\n"),
         site("10c", "Tunnel",
              "Drill a tunnel to the beacon. Every other square is rock: drill, "
              "drive two, and again.",
              [{"map": ["###############",
                        "###############",
                        "#S#.#.#.#.#.#G#",
                        "###############",
                        "###############"], "drills": 8}],
              reference="for i in range(6):\n    drill(\"east\")\n    east(2)\n"),
         site("10d", "Your Quarry",
              "Reach the beacon through thick rock walls and crater trenches. "
              "Yours aren't where anyone else's are.",
              [quarry_field(seed) for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if look(\"east\") == \"rock\":\n        drill(\"east\")\n"
                        "    elif look(\"east\") == \"crater\":\n        jump(\"east\")\n"
                        "    else:\n        east()\n"),
     ]})

ZONES.append(
    {"key": "gates", "name": "Gate Station", "rules": set(),
     "blurb": "Locked gates. Drive over a key to pick it up, and a gate "
              "opens when you drive into it with a key.",
     "new": {"icon": "🔑", "what": "Drive over a 🔑 to pick it up. Drive into a "
                                   "🚪 gate with a key and it opens (the key is "
                                   "used up). has_key() is True when you hold one.",
             "example": "print(has_key())"},
     "hints": [
         "A gate without a key is like rock: the rover stops. Get the key "
         "first, then drive into the gate.",
         "Each key opens one gate. key_x() and key_y() say where the nearest "
         "key is, numbered like x() and y().",
         "Steer to the key, then to the beacon, with one function for both:\n\n"
         "def go_to(tx, ty):\n    while x() < tx:\n        east()\n    ...\n\n"
         "go_to(key_x(), key_y())\ngo_to(beacon_x(), beacon_y())",
     ],
     "sites": [
         site("11a", "The Gate",
              "The key is on your way. Drive east over it, through the gate, "
              "to the beacon.",
              [{"map": ["#############",
                        "#.....#.....#",
                        "#S.k..D...G.#",
                        "#.....#.....#",
                        "#############"]}],
              reference="east(9)\n"),
         site("11b", "Key First",
              "The gate is locked. Fetch the key from the corner first, then "
              "go through to the beacon.",
              [{"map": ["#############",
                        "#..k..#.....#",
                        "#.....#.....#",
                        "#S....D...G.#",
                        "#############"]}],
              reference="north(2)\neast(2)\nsouth(2)\neast(7)\n"),
         site("11c", "Three Rooms",
              "Three rooms, three gates, a key in each room. Every room is the "
              "same, so make one function for a room and repeat it.",
              [{"map": ["#####################",
                        "#.k..#.k..#.k..#....#",
                        "#....#....#....#....#",
                        "#S...D....D....D..G.#",
                        "#####################"]}],
              reference="def room():\n    east()\n    north(2)\n    south(2)\n"
                        "    east(4)\n\nfor i in range(3):\n    room()\neast(2)\n"),
         site("11d", "Your Key",
              "Get the key, then reach the beacon behind its gate. Your key "
              "and beacon aren't where anyone else's are: key_x() and key_y() "
              "say where the key is.",
              [{"map": gate_yard(seed)} for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference=GO_TO + "go_to(key_x(), key_y())\n"
                                "go_to(beacon_x(), beacon_y())\n"),
     ]})

ZONES.append(
    {"key": "relay", "name": "Flag Relay", "rules": set(),
     "blurb": "Numbered flags. Drive over them in order, 1 first, then reach "
              "the beacon.",
     "new": {"icon": "🚩", "what": "Drive over the flags in order: 1, then 2, "
                                   "then 3. next_x() and next_y() say where the "
                                   "next one is (the beacon, once they're all done).",
             "example": "print(next_x(), next_y())"},
     "hints": [
         "A flag only counts when it's the next one. Driving over flag 3 "
         "before flag 2 doesn't count, and that's fine: come back later.",
         "next_x() is the next flag's column, like beacon_x() was the "
         "beacon's. Steer to it with the same while loops.",
         "Make steering a function, and let the flags tell it where to go:\n\n"
         "def go_to(tx, ty):\n    while x() < tx:\n        east()\n    ...\n\n"
         "while not at_beacon():\n    go_to(next_x(), next_y())",
     ],
     "sites": [
         site("12a", "First Flags",
              "Drive over flags 1, 2 and 3, then reach the beacon.",
              [{"map": ["############",
                        "#S..1..2..3#",
                        "#..........#",
                        "#.........G#",
                        "############"]}],
              reference="east(9)\nsouth(2)\n"),
         site("12b", "Zig-Zag",
              "Four flags, all over the field. Visit them in order, 1 to 4, "
              "then the beacon.",
              [{"map": ["#############",
                        "#S....3.....#",
                        "#...........#",
                        "#.1.....4...#",
                        "#...........#",
                        "#.....2....G#",
                        "#############"]}],
              reference="south(2)\neast()\nsouth(2)\neast(4)\nnorth(4)\n"
                        "south(2)\neast(2)\nsouth(2)\neast(3)\n"),
         site("12c", "Long Relay",
              "Seven flags. Steering to each one by hand is long: make a "
              "go_to(tx, ty) function and let next_x() and next_y() fill it in.",
              [{"map": flag_map(9, 15, (1, 1), (1, 12),
                                [(2, 3), (6, 2), (7, 8), (2, 9), (4, 12), (7, 13), (5, 6)])}],
              reference=GO_TO + "while not at_beacon():\n"
                                "    go_to(next_x(), next_y())\n"),
         site("12d", "Your Relay",
              "Four flags and the beacon, with rock in the way. Yours aren't "
              "where anyone else's are. Steer round the rock.",
              [{"map": m} for m in relay_fields()],
              per_student=True, reference=RELAY_ROUND),
     ]})


def boulder_lane(seed):
    """A long field crossed by crater trenches. A one-wide trench can be
    jumped; a two-wide one has a boulder in front of it on the lander's row,
    to push into the near half before jumping the rest."""
    rng = random.Random(seed)
    rows, cols = 7, rng.randint(22, 26)
    grid = open_ground(rows, cols)
    row = rng.randint(1, rows - 2)
    kinds, c = [], rng.randint(3, 4)
    while c < cols - 6:
        kind = rng.choice("BBO") if len(kinds) > 1 else "BO"[len(kinds) % 2]
        kinds.append(kind)
        if kind == "B":
            for r in range(1, rows - 1):
                grid[r][c + 1] = grid[r][c + 2] = "O"
            grid[row][c] = "B"
            c += 3 + rng.randint(1, 2)
        else:
            for r in range(1, rows - 1):
                grid[r][c] = "O"
            c += 1 + rng.randint(1, 3)
    grid[row][1] = "S"
    grid[row][cols - 3] = "G"
    return strings(grid)


def laser_steps(pairs):
    """Steps east and south with a sample at every corner, each corner one
    square short of the rock that ends its stretch: east(distance("east") - 1)."""
    r = c = 1
    rocks, stops = [], []
    for east, south in pairs:
        c += east
        rocks.append((r, c + 2))
        stops.append((r, c))
        r += south
        rocks.append((r + 2, c))
        stops.append((r, c))
    grid = open_ground(r + 4, max(p[1] for p in rocks) + 2)
    for rr, cc in rocks:
        grid[rr][cc] = "#"
    for rr, cc in stops:
        grid[rr][cc] = "*"
    grid[1][1] = "S"
    return strings(grid)


def laser_lane(seed):
    """A long field crossed by walls of rock and crater trenches, one square
    thick, with the beacon on the last square before the far edge: drive up
    to each one with distance() and jump it."""
    rng = random.Random(seed)
    rows, cols = 7, rng.randint(22, 26)
    grid = open_ground(rows, cols)
    kinds, c = [], rng.randint(3, 5)
    while c < cols - 4:
        kind = rng.choice("#O") if len(kinds) > 1 else "#O"[len(kinds) % 2]
        kinds.append(kind)
        for r in range(1, rows - 1):
            grid[r][c] = kind
        c += 1 + rng.randint(2, 4)
    row = rng.randint(1, rows - 2)
    grid[row][1] = "S"
    grid[row][cols - 2] = "G"
    return strings(grid)


def cargo_field(seed):
    """Open ground with home somewhere on it and six samples around."""
    rng = random.Random(seed)
    rows, cols = rng.randint(9, 10), rng.randint(13, 16)
    grid = open_ground(rows, cols)
    inside = [(r, c) for r in range(1, rows - 1) for c in range(1, cols - 1)]
    home, *samples = rng.sample(inside, 7)
    for r, c in samples:
        grid[r][c] = "*"
    grid[home[0]][home[1]] = "H"
    return strings(grid)


# Three more zones that build on the four before: pushing (with Crater Hops'
# loop), measuring (numbers from a sensor, worked on with - 1), and carrying
# (a counter, and go_to() from Gate Station and the Flag Relay).
ZONES.append(
    {"key": "push", "name": "Boulder Yard", "rules": set(),
     "blurb": "Boulders! Drive into one and the rover pushes it. Push it into "
              "a crater and the crater is filled in.",
     "new": {"icon": "🪨", "what": "Drive into a boulder to push it one square. "
                                   "Push it into a crater and you can drive over. "
                                   "It won't move if something is behind it. "
                                   "look() says \"boulder\".",
             "example": "east(8)"},
     "hints": [
         "Push from the side you want it to go away from: to push a boulder "
         "south, drive into it from the north.",
         "A trench two squares wide is too wide to jump. Push a boulder into "
         "the near half, drive onto it, then jump the other half.",
         "Driving into a boulder pushes it, so only craters need a jump:\n\n"
         "while not at_beacon():\n    if look(\"east\") == \"crater\":\n"
         "        jump(\"east\")\n    else:\n        east()",
     ],
     "sites": [
         site("13a", "First Push",
              "Push the boulder into the crater, then drive over to the beacon. "
              "Try  east(8)",
              [{"map": ["###########",
                        "#....O....#",
                        "#S.B.O...G#",
                        "#....O....#",
                        "###########"]}],
              reference="east(8)\n"),
         site("13b", "Push South",
              "The trench is two squares wide: too far to jump. Push the boulder "
              "into it from above, then jump the rest.",
              [{"map": ["#########",
                        "#S......#",
                        "#...B...#",
                        "#.......#",
                        "#OOOOOOO#",
                        "#OOOOOOO#",
                        "#...G...#",
                        "#########"]}],
              reference="east(3)\nsouth(3)\njump(\"south\")\n"),
         site("13c", "Boulder Steps",
              "Four wide trenches, a boulder before each. Every one is the same: "
              "push, step, jump.",
              [{"map": ["####################",
                        "#.OO..OO..OO..OO...#",
                        "#SBOO.BOO.BOO.BOO.G#",
                        "#.OO..OO..OO..OO...#",
                        "####################"]}],
              reference="for i in range(4):\n    east(2)\n    jump(\"east\")\neast()\n"),
         site("13d", "Your Boulders",
              "Reach the beacon across wide and narrow trenches. Yours aren't "
              "where anyone else's are.",
              [{"map": boulder_lane(seed)} for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if look(\"east\") == \"crater\":\n        jump(\"east\")\n"
                        "    else:\n        east()\n"),
     ]})

ZONES.append(
    {"key": "laser", "name": "Laser Range", "rules": set(),
     "blurb": "A laser on the rover measures how far it can drive. No more "
              "counting squares.",
     "new": {"icon": "🔦", "what": "distance(\"east\") is how many squares the "
                                   "rover can drive east before rock, a crater, "
                                   "a boulder or a gate. Put it inside a drive.",
             "example": "east(distance(\"east\"))"},
     "hints": [
         "distance(\"east\") is a number, so it can go inside the ( ) of a "
         "drive: east(distance(\"east\")) drives right up to the next thing.",
         "You can do sums with it. To stop one square short of the rock:\n\n"
         "east(distance(\"east\") - 1)",
         "Drive up to it, jump it, and again:\n\n"
         "while not at_beacon():\n    east(distance(\"east\"))\n    jump(\"east\")",
     ],
     "sites": [
         site("14a", "First Laser",
              "Drive to the beacon at the far end without counting. Try  "
              "east(distance(\"east\"))",
              [{"map": ["################",
                        "#..............#",
                        "#S............G#",
                        "#..............#",
                        "################"]}],
              reference="east(distance(\"east\"))\n"),
         site("14b", "Crater Edge",
              "Two trenches on the way. Drive up to each edge with distance(), "
              "then jump.",
              [{"map": ["################",
                        "#......O...O...#",
                        "#S.....O...O..G#",
                        "#......O...O...#",
                        "################"]}],
              reference="while not at_beacon():\n    east(distance(\"east\"))\n"
                        "    jump(\"east\")\n"),
         site("14c", "Laser Steps",
              "Collect the samples on the steps. Each one is one square before "
              "the rock, so drive distance() - 1.",
              [{"map": laser_steps([(4, 2), (3, 3), (5, 2)])}],
              reference="for i in range(3):\n    east(distance(\"east\") - 1)\n"
                        "    south(distance(\"south\") - 1)\n"),
         site("14d", "Your Range",
              "Reach the beacon at the far end, past walls and trenches. Yours "
              "aren't where anyone else's are.",
              [{"map": laser_lane(seed)} for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference="while not at_beacon():\n    east(distance(\"east\"))\n"
                        "    jump(\"east\")\n"),
     ]})

ZONES.append(
    {"key": "cargo", "name": "Cargo Run", "rules": set(),
     "blurb": "Bring the samples home to 📦. The rover only has room for 3 at "
              "a time.",
     "new": {"icon": "📦", "what": "Samples go in the cargo bay, 3 at most, and "
                                   "count when you bring them home to 📦. cargo() "
                                   "says how many you carry; home_x() and home_y() "
                                   "say where home is.",
             "example": "print(cargo())"},
     "hints": [
         "With 3 on board the bay is full: the rover drives over a sample "
         "and leaves it. Go home, then come back for the rest.",
         "for i in range(4):  counts i = 0, 1, 2, 3. Use i inside the loop "
         "to go one row further each time, like  south(i).",
         "Decide each trip with an if, and steer with go_to():\n\n"
         "while True:\n    if cargo() == 3 or samples_left() == 0:\n"
         "        go_to(home_x(), home_y())\n    else:\n"
         "        go_to(sample_x(), sample_y())",
     ],
     "sites": [
         site("15a", "First Load",
              "Pick up the three samples and bring them home to 📦. Try  "
              "east(7)  then  west(7)",
              [{"map": ["############",
                        "#..........#",
                        "#H..*.*.*..#",
                        "#..........#",
                        "############"]}],
              reference="east(7)\nwest(7)\n"),
         site("15b", "Two Trips",
              "Six samples, but room for only 3 at a time. Bring one row home, "
              "then go back for the other.",
              [{"map": ["############",
                        "#H..*.*.*..#",
                        "#..........#",
                        "#...*.*.*..#",
                        "############"]}],
              reference="east(7)\nwest(7)\nsouth(2)\neast(7)\nwest(7)\nnorth(2)\n"),
         site("15c", "Shuttle",
              "Four rows of samples, one trip each. Every trip goes one row "
              "further down: use the loop's i.",
              [{"map": ["#########",
                        "#H.*.*.*#",
                        "#..*.*.*#",
                        "#..*.*.*#",
                        "#..*.*.*#",
                        "#########"]}],
              reference="for i in range(4):\n    south(i)\n    east(6)\n"
                        "    west(6)\n    north(i)\n"),
         site("15d", "Your Cargo",
              "Bring all six samples home, 3 at a time. Your home and samples "
              "aren't where anyone else's are.",
              [{"map": cargo_field(seed)} for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference=GO_TO + "while True:\n"
                                "    if cargo() == 3 or samples_left() == 0:\n"
                                "        go_to(home_x(), home_y())\n"
                                "    else:\n"
                                "        go_to(sample_x(), sample_y())\n"),
     ]})


def expedition(seed):
    """A long field crossed by one of everything from the zones before, in a
    different order on every planet: rock two thick (drill), a crater trench
    (jump), a belt running into a crater (jump), a wide trench with a boulder
    before it (push, then jump), and a gate with its key lying on the way."""
    rng = random.Random(seed)
    rows = 7
    row = rng.randint(2, rows - 3)   # where every belt wall is still a belt
    kinds = ["#", "O", "v", "B", "D", rng.choice("#Ov")]
    rng.shuffle(kinds)
    width = {"#": 2, "O": 1, "v": 1, "B": 3, "D": 1}
    walls, c = [], rng.randint(4, 5)
    for kind in kinds:
        walls.append((c, kind))
        c += width[kind] + rng.randint(2, 3)
    cols = c + 2
    grid = open_ground(rows, cols)
    for c, kind in walls:
        for r in range(1, rows - 1):
            if kind == "#":
                grid[r][c] = grid[r][c + 1] = "#"
            elif kind == "B":
                grid[r][c + 1] = grid[r][c + 2] = "O"
            else:
                grid[r][c] = "#" if kind == "D" else kind
        if kind == "v":
            grid[rows - 2][c] = "O"
        if kind in "BD":
            grid[row][c] = kind
        if kind == "D":   # the key lies somewhere on the way to its gate
            key = rng.randint(2, c - 1)
            while grid[row][key] != ".":
                key -= 1
            grid[row][key] = "k"
    grid[row][1] = "S"
    grid[row][cols - 2] = "G"
    return {"map": strings(grid), "drills": 2 * kinds.count("#")}


# The last zone before Uncharted mixes the things from the zones before it,
# several on every site: nothing new, but more to keep track of at once.
ZONES.append(
    {"key": "tour", "name": "Grand Tour", "rules": set(),
     "blurb": "Everything at once: belts, drills, keys, flags, boulders and the "
              "laser, all on the same planets.",
     "hints": [
         "Plan before you drive. Trace the route on the map with your finger, "
         "and say what each square needs: drill it, jump it, push it, or "
         "pick it up first.",
         "Some things only work one way. A belt never carries you back, so "
         "pick up anything you need before you ride it.",
         "One loop can handle every kind of square, with an if for each:\n\n"
         "while not at_beacon():\n    if look(\"east\") == \"rock\":\n"
         "        drill(\"east\")\n    elif look(\"east\") == \"crater\":\n"
         "        jump(\"east\")\n    else:\n        east()",
     ],
     "sites": [
         site("16a", "Locked Workshop",
              "Reach the beacon. You'll need the key, but it's behind a wall "
              "and you only have 1 drill. The belt only goes one way!",
              [{"map": ["################",
                        "#S...#....k....#",
                        "#....#.........#",
                        "#....#.>>>>>>>v#",
                        "#....#########v#",
                        "#....#########v#",
                        "######G..D.....#",
                        "################"], "drills": 1}],
              reference="east(3)\ndrill(\"east\")\neast(6)\nsouth(2)\nwest(8)\n"),
         site("16b", "Bridge Builder",
              "Visit flags 1, 2 and 3, then reach the beacon. The trench is too "
              "wide to jump: push a boulder in to make a bridge. Only one "
              "boulder can get there.",
              [{"map": ["###############",
                        "#S....#OO.....#",
                        "#..B..#OO..2..#",
                        "#.....BOO.....#",
                        "#..1..#OO.....#",
                        "#.....#OO..3G.#",
                        "###############"]}],
              reference="south(3)\neast(2)\nnorth()\neast(4)\njump(\"east\")\n"
                        "north()\neast(2)\nsouth(3)\neast()\n"),
         site("16c", "Supply Line",
              "Bring all the samples home to 📦. Every row has a crater in a "
              "different place, so let distance() find it, then jump.",
              [{"map": ["################",
                        "#H...O.***.....#",
                        "#......O.***...#",
                        "#..O.***.......#",
                        "#........O.***.#",
                        "################"]}],
              reference="for i in range(4):\n    south(i)\n"
                        "    east(distance(\"east\"))\n    jump(\"east\")\n"
                        "    east(distance(\"east\"))\n    west(distance(\"west\"))\n"
                        "    jump(\"west\")\n    west(distance(\"west\"))\n"
                        "    north(i)\n"),
         site("16d", "Your Expedition",
              "Reach the beacon past rock, craters, belts, a boulder and a "
              "locked gate. Yours aren't in the same order as anyone else's.",
              [expedition(seed) for seed in (0, 1, 2, 3, 4, 5, 6, 7)],
              per_student=True,
              reference="while not at_beacon():\n"
                        "    if look(\"east\") == \"rock\":\n        drill(\"east\")\n"
                        "    elif look(\"east\") == \"crater\" or look(\"east\") == \"belt\":\n"
                        "        jump(\"east\")\n"
                        "    else:\n        east()\n"),
     ]})


# A mix at the end of Zones 8 to 15: the zone's new thing with one or two from
# before, on a small planet with more than one way through. Any way earns the
# mission; the challenge star picks out one of them.
MIX_SITES = {
    "hops": site("8d", "Hop or Pad",
                 "Reach the beacon. Hop over the trenches, or find the pad that "
                 "goes round them. Either way works!",
                 [{"map": ["##############",
                           "#S.O..O..O...#",
                           "#..O..O..O...#",
                           "#..O..O..O.G.#",
                           "#P.O..O..O..P#",
                           "##############"], "pairs": [[[4, 1], [4, 12]]]}],
                 reference="south(3)\nnorth()\nwest()\n"),
    "belts": site("9e", "Belt and Hop",
                  "Reach the beacon. Ride the belt and hop the trench, or drive "
                  "the long way round.",
                  [{"map": ["##############",
                            "#S>>>>>>>.O..#",
                            "#.........O..#",
                            "#.........O..#",
                            "#.........O.G#",
                            "#............#",
                            "##############"]}],
                  reference="east()\njump(\"east\")\nsouth(3)\neast()\n"),
    "drill": site("10e", "Through or Round",
                  "Reach the beacon. Drill through the wall, or let the belt "
                  "carry you round it.",
                  [{"map": ["#############",
                            "#S....#....G#",
                            "#.....#.....#",
                            "#.....#.....#",
                            "#>>>>>>>>>>^#",
                            "#############"], "drills": 1}],
                  reference="south(3)\nnorth(2)\n"),
    "gates": site("11e", "Two Ways In",
                  "The beacon is in a locked box. Fetch the key for the gate, or "
                  "drill your way in. Your choice!",
                  [{"map": ["#############",
                            "#S.........k#",
                            "#...........#",
                            "#...#####...#",
                            "#...#.G.#...#",
                            "#...#...D...#",
                            "#...#####...#",
                            "#...........#",
                            "#############"], "drills": 1}],
                  reference="east(10)\nsouth(4)\nwest(4)\nnorth()\nwest()\n"),
    "relay": site("12e", "Flag Express",
                  "Drive over flags 1, 2 and 3, then reach the beacon. Drive "
                  "all the way, or let the belt carry you to flag 3.",
                  [{"map": ["##############",
                            "#S....1......#",
                            "#............#",
                            "#.>>>>>>>>>v.#",
                            "#..........v.#",
                            "#2.........3G#",
                            "##############"]}],
                  reference="east(5)\nwest(5)\nsouth(4)\nnorth(2)\neast(2)\n"),
    "push": site("13e", "Bridge or Tunnel",
                 "Cross the trench to the beacon. Push the boulder in for a "
                 "bridge, or drill through the rock below the trench.",
                 [{"map": ["#############",
                           "#S.B.OO....G#",
                           "#....OO.....#",
                           "#....OO.....#",
                           "#....##.....#",
                           "#############"], "drills": 2}],
                 reference="east(4)\njump(\"east\")\neast(4)\n"),
    "laser": site("14e", "Laser Locks",
                  "Pick up the key, open the gate and jump the trench. Count "
                  "the squares, or let distance() measure them.",
                  [{"map": ["##################",
                            "#.......#....O...#",
                            "#S..k...D....O..G#",
                            "#.......#....O...#",
                            "##################"]}],
                  reference="east(distance(\"east\"))\neast()\n"
                            "east(distance(\"east\"))\njump(\"east\")\n"
                            "east(distance(\"east\"))\n"),
    "cargo": site("15e", "Express Delivery",
                  "Bring the three samples home to 📦. Drive back the way you "
                  "came, or ride the belt.",
                  [{"map": ["#############",
                            "#H....O....*#",
                            "#.....O....*#",
                            "#.....O....*#",
                            "#<<<<<<<<<<<#",
                            "#############"]}],
                  reference="east(4)\njump(\"east\")\neast(4)\nsouth(3)\nnorth(3)\n"),
}
for _zone in ZONES:
    if _zone["key"] in MIX_SITES:
        _zone["sites"].append(MIX_SITES[_zone["key"]])


# Each site's challenge star and compact-code star. Crystals sit on a fixed
# site's only planet; on the per-student lakes and portal mazes the compact
# target follows that student's own shortest route. Where the star needs a
# loop, def or sensor, the target leaves up to 2 spare lines over the
# shortest program, but stays under a route counted out by hand.
CHALLENGES = {
    "1a": {"bonus": {"kind": "crystals"}, "compact": 7, "crystals": [(1, 10)]},
    "1b": {"bonus": {"kind": "def"}, "compact": 3},
    # Counting squares off your own map works, so the star wants look().
    "1b1": {"bonus": {"kind": "no_bump"}, "compact": 3},
    "1b2": {"bonus": {"kind": "no_bump"}, "compact": 6},
    "1c": {"bonus": {"kind": "everywhere", "of": "rock run"}, "compact": 7},
    "2a": {"bonus": {"kind": "computed"}, "compact": 3},
    "2b": {"bonus": {"kind": "crystals"}, "compact": 6, "crystals": [(1, 7)]},
    "2c": {"bonus": {"kind": "no_bump"}, "compact": [8, 8, 8, 9, 8, 8, 8, 8]},
    "3a": {"bonus": {"kind": "computed"}, "compact": 3},
    "3a1": {"bonus": {"kind": "no_push"}, "compact": 3},
    "3a2": {"bonus": {"kind": "no_push"}, "compact": 4},
    "3b": {"bonus": {"kind": "no_push"}, "compact": 16},
    "3c": {"bonus": {"kind": "no_push"}, "compact": 17},
    "4a": {"bonus": {"kind": "ticks", "max": 14}, "compact": 5},
    "4b": {"bonus": {"kind": "def"}, "compact": 10},
    "4c": {"bonus": {"kind": "no_bump"}, "compact": 9},
    "5a": {"bonus": {"kind": "computed"}, "compact": 4},
    "5b": {"bonus": {"kind": "ticks", "max": 80}, "compact": 14},
    "5c": {"bonus": {"kind": "battery", "min": 30}, "compact": 7},
    "6a": {"bonus": {"kind": "crystals"}, "compact": 4, "crystals": [(4, 1)]},
    "6b": {"bonus": {"kind": "ticks", "max": 8}, "compact": 5},
    "6c": {"bonus": {"kind": "no_bump"}, "compact": [8, 7, 8, 6, 8, 7, 8, 8]},
    "7a": {"bonus": {"kind": "computed"}, "compact": 2},
    "7b": {"bonus": {"kind": "everywhere"}, "compact": 10},
    "7c": {"bonus": {"kind": "everywhere"}, "compact": 17},
    "8a": {"bonus": {"kind": "ticks", "max": 4}, "compact": 3},
    "8b": {"bonus": {"kind": "def"}, "compact": 4},
    "8c": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 7},
    "9a": {"bonus": {"kind": "ticks", "max": 2}, "compact": 2},
    "9b": {"bonus": {"kind": "ticks", "max": 9}, "compact": 6},
    "9c": {"bonus": {"kind": "def"}, "compact": 3},
    "9d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 7},
    "10a": {"bonus": {"kind": "no_bump"}, "compact": 3},
    "10b": {"bonus": {"kind": "no_bump"}, "compact": 8},
    "10c": {"bonus": {"kind": "drills", "min": 2}, "compact": 3},
    "10d": {"bonus": {"kind": "drills", "min": 1}, "compact": 9},
    "11a": {"bonus": {"kind": "no_bump"}, "compact": 2},
    "11b": {"bonus": {"kind": "no_bump"}, "compact": 4},
    "11c": {"bonus": {"kind": "def"}, "compact": 9},
    "11d": {"bonus": {"kind": "everywhere", "of": "yard"}, "compact": 13},
    "12a": {"bonus": {"kind": "no_bump"}, "compact": 2},
    "12b": {"bonus": {"kind": "no_bump"}, "compact": 9},
    "12c": {"bonus": {"kind": "def"}, "compact": 13},
    "12d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 17},
    "13a": {"bonus": {"kind": "ticks", "max": 8}, "compact": 2},
    "13b": {"bonus": {"kind": "no_bump"}, "compact": 3},
    "13c": {"bonus": {"kind": "def"}, "compact": 6},
    "13d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 7},
    "14a": {"bonus": {"kind": "measured"}, "compact": 2},
    "14b": {"bonus": {"kind": "measured"}, "compact": 5},
    "14c": {"bonus": {"kind": "measured"}, "compact": 5},
    "14d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 5},
    "15a": {"bonus": {"kind": "ticks", "max": 14}, "compact": 2},
    "15b": {"bonus": {"kind": "no_bump"}, "compact": 6},
    "15c": {"bonus": {"kind": "def"}, "compact": 7},
    "15d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 16},
    "8d": {"bonus": {"kind": "ticks", "max": 5}, "compact": 5},
    "9e": {"bonus": {"kind": "ticks", "max": 6}, "compact": 4},
    "10e": {"bonus": {"kind": "drills", "min": 1}, "compact": 3},
    "11e": {"bonus": {"kind": "drills", "min": 1}, "compact": 5},
    "12e": {"bonus": {"kind": "ticks", "max": 18}, "compact": 6},
    "13e": {"bonus": {"kind": "ticks", "max": 9}, "compact": 4},
    "14e": {"bonus": {"kind": "measured"}, "compact": 5},
    "15e": {"bonus": {"kind": "ticks", "max": 15}, "compact": 5},
    "16a": {"bonus": {"kind": "crystals"}, "compact": 5, "crystals": [(1, 14)]},
    "16b": {"bonus": {"kind": "no_bump"}, "compact": 9},
    "16c": {"bonus": {"kind": "measured"}, "compact": 11},
    "16d": {"bonus": {"kind": "everywhere", "of": "field"}, "compact": 9},
}
for _zone in ZONES:
    for _s in _zone["sites"]:
        _c = CHALLENGES[_s["key"]]
        _s["bonus"] = _c["bonus"]
        if isinstance(_c["compact"], list):
            for _v, _n in zip(_s["variants"], _c["compact"]):
                _v["compact"] = _n
        else:
            _s["compact"] = _c["compact"]
        if "crystals" in _c:
            _s["variants"][0]["crystals"] = _c["crystals"]


# A hint for a star still to earn: shown when a student comes back to a site
# they've completed, and after a run. It says which idea gets the star, not
# the code. Bonus stars have one hint per kind unless a site needs its own.
BONUS_TIPS = {
    "crystals": "💎 The crystal isn't on the way. Find it on the map and add a "
                "detour that drives over it.",
    "def": "🧩 Find lines that repeat. Put them under  def name():  and call "
           "name() where they were. The def has to run to count.",
    "variable": "🔢 Name the number on a line of its own, like  n = 4 , then "
                "write  east(n)  instead of  east(4) .",
    "no_bump": "🧱 Watch the replay for the 🧱 in the telemetry. Make that drive "
               "stop one square sooner, or check look() before you move.",
    "no_push": "💨 Note the ticks the gusts came on. wait() on the tick just "
               "before each one, and the rover holds on.",
    "computed": "🔢 Put sensors inside report() instead of a typed number, so "
                "the rover works it out.",
    "everywhere": "🌍 Your code is also tried on everyone else's {of}. Steer with "
                  "sensors instead of counted squares. The telemetry says how "
                  "many it reached.",
    "ticks": "⚡ Every square and every wait() is a tick. Find a quicker way.",
    "drills": "⛏ Only drill a wall you can't go round. Every drill() you skip is "
              "one to spare.",
    "measured": "🔢 Put distance() inside the ( ) instead of a number you "
                "counted, like  east(distance(\"east\")).",
    "battery": "🔋 Charge for longer in the sun before you leave it.",
    "pumpkin": "🎃 The golden pumpkin isn't on the way. Drive over it before "
               "your last knock: the mission ends there.",
    "candy": "🍬 Some candy lies on the ground off the road. Drive over every "
             "piece before your last knock: the mission ends there.",
}
STAR_TIPS = {
    "1a": {"bonus": "💎 The crystal is in the top right corner. Add a detour "
                    "that drives over it.",
           "compact": "One line can drive a whole straight stretch: east(7) "
                      "instead of seven east() lines. 7 lines means 7 straight "
                      "drives, so pick the order of samples with the fewest turns."},
    "1b": {"compact": "The steps repeat: east(), then south(), 8 times. A for "
                      "loop writes them only once."},
    "1c": {"compact": "Counting squares takes a line for every drive. A while "
                      "loop with look() drives up to the next rock however "
                      "far it is. One loop east and one loop south, repeated "
                      "4 times, reaches every sample."},
    "2a": {"compact": "Drive once, then report(). Delete any other lines."},
    "2b": {"bonus": "💎 The crystal is in the top right corner. A slide stops "
                    "against rock: find one that stops on the crystal.",
           "compact": "Every line is one slide. Find a route with fewer slides, "
                      "stopping against different rocks."},
    "2c": {"compact": "Every line is one slide. Find a route with fewer slides, "
                      "stopping against different rocks."},
    "3a": {"compact": "Let a while loop drive south until the push moves the "
                      "rover off its column, then report the tick."},
    "3b": {"compact": "Skip counting the legs. One while not at_beacon(): loop "
                      "can choose every tick: wait() just before a gust, "
                      "otherwise south() if south isn't rock, otherwise east()."},
    "3c": {"compact": "Skip counting the legs. One while not at_beacon(): loop "
                      "can choose every tick: wait() just before a gust, "
                      "otherwise south() if south isn't rock, otherwise east()."},
    "4a": {"bonus": "⚡ Drive no square you don't need: down one side of the "
                    "pit, across, and up the other side.",
           "compact": "One line can drive a whole straight stretch: east(4) "
                      "instead of four east() lines. 5 lines means 5 straight "
                      "drives."},
    "4b": {"compact": "The three pits are the same. Write one pit's drive once, "
                      "and repeat it 3 times with a for loop."},
    "4c": {"compact": "Sweep the field like mowing a lawn. While loops with "
                      "look() drive to the rock and back, and one more while "
                      "loop repeats the sweep until samples_left() is 0."},
    "5a": {"compact": "Four lines are enough: drive into the light, keep the "
                      "battery in a variable, wait() once, report the difference."},
    "5b": {"bonus": "⚡ Waiting is slow. Charge only as much as the next stretch "
                    "needs.",
           "compact": "Charging is the same job every time: wait() until the "
                      "battery is high enough. Make a def with a while loop, "
                      "and each charge is one line."},
    "5c": {"compact": "One while not at_beacon(): loop can decide every tick: "
                      "wait() when you're in the sun, otherwise drive east()."},
    "6a": {"bonus": "💎 The crystal is in the bottom left corner, next to a pad. "
                    "Get it before you step on a pad.",
           "compact": "Each line is one straight drive. 4 lines means 4 drives: "
                      "find the pad that takes you nearest the beacon."},
    "6b": {"bonus": "⚡ Another pad gets you there sooner. Test the pads you "
                    "haven't used yet.",
           "compact": "Each line is one straight drive, like east(3). 5 lines "
                      "means 5 drives: find the two pads that take you through "
                      "both walls."},
    "6c": {"compact": "Each line is one straight drive. Once you know where the "
                      "pads go, use as few as you can and drive each stretch in "
                      "one line."},
    "7a": {"compact": "You don't need to drive. The sensors can work the "
                      "number out right inside report( )."},
    "7b": {"compact": "Four while loops, one for each way: keep driving east "
                      "while x() is less than beacon_x(), and the same for the "
                      "other three. Nothing else is needed."},
    "7c": {"compact": "Make a def safe(way) that says whether look(way) is "
                      "clear. Then one while not at_beacon(): loop with if and "
                      "elif picks a safe way toward the beacon each step."},
    "8a": {"bonus": "⚡ A jump covers 2 squares in 1 tick, and works on plain "
                    "ground too.",
           "compact": "Drive to the trench in one line, jump, and drive the rest "
                      "in one line."},
    "8b": {"compact": "Every hop is the same: east(), then jump(\"east\"). A for "
                      "loop repeats them, and one more line finishes."},
    "8c": {"compact": "One while not at_beacon(): loop with an if: jump when "
                      "look(\"east\") is crater or rock, otherwise drive east()."},
    "9a": {"compact": "east(2) is all you need. Delete the other lines."},
    "9b": {"bonus": "⚡ Try the other belt and compare the ticks.",
           "compact": "Each line is one straight drive, like east(3). The belts "
                      "do some of the driving for you."},
    "9c": {"compact": "Each step is the same: east(), then south(). A for loop "
                      "repeats them 5 times."},
    "9d": {"compact": "One while not at_beacon(): loop with an if: jump when "
                      "there's a belt or crater east, otherwise drive east()."},
    "10a": {"compact": "Drive up to the wall in one line, drill, and drive the "
                       "rest in one line."},
    "10b": {"compact": "Each line is one straight drive, like east(4). Drill "
                       "two walls and go round the one with the gap."},
    "10c": {"compact": "The tunnel repeats: drill, then drive two. A for loop "
                       "writes it only once."},
    "10d": {"compact": "One while not at_beacon(): loop with if, elif and else: "
                       "drill rock, jump craters, otherwise drive east()."},
    "11a": {"compact": "One line can do it: drive east all the way, over the key "
                       "and through the gate."},
    "11b": {"compact": "Each line is one straight drive. 4 drives are enough: "
                       "up, across to the key, down, and through the gate."},
    "11c": {"compact": "The rooms are the same. Make one def room(), call it 3 "
                       "times in a for loop, then drive to the beacon."},
    "11d": {"compact": "Make one def go_to(tx, ty) that drives with four while "
                       "loops. Then call it twice: once for the key, once for "
                       "the beacon."},
    "12a": {"compact": "The flags are in a row: 2 straight drives are enough."},
    "12b": {"compact": "Each line is one straight drive. Go straight on from one "
                       "flag to the next wherever you can."},
    "12c": {"compact": "Make def go_to(tx, ty) with four while loops. Then one "
                       "while not at_beacon(): loop calls go_to(next_x(), next_y())."},
    "12d": {"compact": "Use your safe(way) idea from 7C Rocky Plain, and steer "
                       "toward next_x() and next_y() instead of the beacon."},
    "13a": {"compact": "One line: east(8) pushes the boulder in and drives on."},
    "13b": {"compact": "3 lines: drive above the boulder, push it south into "
                       "the trench, then jump."},
    "13c": {"compact": "Every trench is the same: east(2), then jump(\"east\"). "
                       "A for loop repeats them, and one more line finishes."},
    "13d": {"compact": "One while not at_beacon(): loop with an if: jump a "
                       "crater, otherwise drive east() (that pushes boulders too)."},
    "14a": {"compact": "One line: east(distance(\"east\"))."},
    "14b": {"compact": "Drive and jump repeat. Put them in a while not "
                       "at_beacon(): loop."},
    "14c": {"compact": "The steps repeat: east to one before the rock, south to "
                       "one before the rock. A for loop does it 3 times."},
    "14d": {"compact": "One while not at_beacon(): loop: east(distance(\"east\")), "
                       "then jump(\"east\")."},
    "15a": {"compact": "Two straight drives: out east over the samples, and back."},
    "15b": {"compact": "Each line is one straight drive. Out and back along one "
                       "row, then down to the other row, out and back, and up home."},
    "15c": {"compact": "Each trip is the same but one row further down. In "
                       "for i in range(4):  use south(i) and north(i)."},
    "15d": {"compact": "Make def go_to(tx, ty). Then a while True: loop with an "
                       "if: go home when the bay is full or nothing is left, "
                       "otherwise go to the nearest sample."},
    "8d": {"bonus": "⚡ Hopping is quick, but a pad is quicker. Where does the "
                    "bottom left pad take you?",
           "compact": "Each line is one straight drive, a jump, or a for loop. "
                      "The pad route is only 3 lines."},
    "9e": {"bonus": "⚡ The long way round is slow. Ride the belt, then hop the "
                    "trench where the belt drops you.",
           "compact": "The belt does the long drive for you: east() onto it, "
                      "a jump, and two short drives."},
    "10e": {"bonus": "⛏ Drilling isn't the only way through. Where does the belt "
                     "along the bottom take you?",
            "compact": "Each line is one straight drive or a drill. 3 lines "
                       "is enough either way."},
    "11e": {"bonus": "⛏ Keep your drill: the key opens the gate. Or can a jump "
                     "get you over the wall?",
            "compact": "Each line is one straight drive. Go straight on from the "
                       "key to the gate wherever you can."},
    "12e": {"bonus": "⚡ Driving all the way to flag 3 is slow. After flag 2, "
                     "the belt carries you there in one tick.",
            "compact": "Each line is one straight drive. The belt does the long "
                       "drive to flag 3 for you."},
    "13e": {"bonus": "⚡ The tunnel is the long way. Push the boulder into the "
                     "trench and jump the rest.",
            "compact": "3 lines: push the boulder in as you drive east, jump, and "
                       "drive on to the beacon."},
    "14e": {"compact": "Drive with distance() up to the gate, one more east() "
                       "to open it, then the same up to the trench, jump, and on."},
    "15e": {"bonus": "⚡ Driving back over the trench is slow. Ride the belt "
                     "along the bottom: it goes all the way home.",
            "compact": "Out east with one jump, down the samples, and the belt "
                       "takes you home. 5 lines."},
    "16a": {"bonus": "💎 The crystal is in the top right corner. There's a way "
                     "onto the belt that drives right past it.",
            "compact": "Each line is one straight drive (or the drill). The belt "
                       "does the long bit for you: 5 lines are enough."},
    "16b": {"compact": "Each line is one straight drive, or the jump. Go straight "
                       "on from one flag to the next wherever you can."},
    "16c": {"compact": "Every trip is the same, one row further down. Put it in "
                       "for i in range(4):  with south(i) and north(i)."},
    "16d": {"compact": "One while not at_beacon(): loop with if, elif and else: "
                       "drill rock, jump craters and belts, otherwise east()."},
}


def stars_max(s):
    """How many stars a site gives: three, or one on a practice site."""
    return s.get("stars_max", 3)


def star_tips(s, variant):
    """A hint for each of the site's three stars (none for the mission: the
    zone's 📻 hints cover that)."""
    if s["key"] in CLASS_LEVELS:   # the mission's star, and no more
        return [None]
    bonus = variant.get("bonus", s["bonus"])
    tips = STAR_TIPS.get(s["key"], {})
    return [None,
            tips.get("bonus") or BONUS_TIPS[bonus["kind"]].format(of=bonus.get("of", "plain")),
            "✂️ " + tips["compact"]][:stars_max(s)]


# A mystery gift waits on one site in each zone. Driving over it in a
# transmitted run (the mission needn't be done) finds a garage item. Most sit
# on a square picked by hand; where every student has their own planet (None)
# it goes a short detour off the reference route on that planet.
GIFT_SQUARES = {"1a": (1, 4), "2b": (4, 5), "3b": (13, 9), "4c": None,
                "5b": (11, 9), "6a": (4, 11), "7b": None, "8b": (3, 10),
                "9b": (5, 4), "10b": (1, 10), "11b": (1, 9), "12b": (2, 10),
                "13b": (3, 7), "14b": (1, 13), "15b": (2, 10),
                "16b": (1, 12),
                # One in each practice zone, a square or so off the way, for
                # the younger class (easy mode).
                "p2": (2, 3), "p10": (3, 4), "p17": (1, 4), "p26": (3, 1), "p34": (3, 1),
                "p66": (2, 4), "p73": (4, 4), "p83": (4, 3),
                "p43": None, "p47": None, "p54": None, "p60": None}
_gifts = {}


def gift_square(key, vi):
    """(row, col) of the gift on variant `vi` of site `key`, or None."""
    if key not in GIFT_SQUARES:
        return None
    if GIFT_SQUARES[key]:
        return GIFT_SQUARES[key]
    if (key, vi) not in _gifts:
        zi, zone, s = find_site(key)
        v = s["variants"][vi]
        run = drive(s["reference"], v, zone["rules"], zi)
        route = {(f["r"], f["c"]) for f in run["frames"]}
        taken = route | {tuple(p) for p in v.get("crystals", [])}
        far = {p: 0 for p in route}
        queue = list(route)
        for r, c in queue:   # breadth first over plain ground
            for dr, dc in DIRS:
                n = (r + dr, c + dc)
                if n not in far and n not in taken and v["map"][n[0]][n[1]] == ".":
                    far[n] = far[(r, c)] + 1
                    queue.append(n)
        # Two squares off the route, or as far off as the planet leaves room for.
        want = min(2, max(far.values()))
        spots = sorted(p for p, d in far.items() if d == want)
        _gifts[(key, vi)] = spots[zlib.crc32(f"{key}:{vi}".encode()) % len(spots)]
    return _gifts[(key, vi)]


def code_lines(code):
    """Lines that do something: not blank, not only a comment."""
    return sum(1 for line in str(code).split("\n")
               if line.strip() and not line.strip().startswith("#"))


def bonus_label(bonus):
    kind = bonus["kind"]
    return {"crystals": "💎 Grab every crystal",
            "def": "🧩 Use a function you made with def",
            "variable": "🔢 Give a number a name, and use the name",
            "no_bump": "🧱 Never bump into rock",
            "no_push": "💨 Never get blown off course",
            "computed": "🔢 Work the number out in code, not typed in",
            "everywhere": f"🌍 The same code works on every {bonus.get('of', 'plain')}",
            "ticks": f"⚡ Done in {bonus.get('max')} ticks or fewer",
            "drills": f"⛏ Finish with {bonus.get('min')} drill"
                      f"{'s' if bonus.get('min') != 1 else ''} to spare",
            "battery": f"🔋 Finish with {bonus.get('min')} battery or more",
            "measured": "🔢 No typed-in numbers: let distance() measure",
            "pumpkin": "🎃 Grab the golden pumpkin",
            "candy": "🍬 Pick up every candy on the ground"}[kind]


MISSION_LABELS = {"beacon": "🛰 Reach the beacon",
                  "treats": "🏠 Trick-or-treat at every lit house",
                  "candy": "🍬 Collect every candy",
                  "samples": "🧪 Collect every sample",
                  "report": "📡 Report the right number",
                  "deliver": "📦 Bring every sample home"}


def goals(s, variant):
    """The three stars a site offers, as the student sees them."""
    compact = variant.get("compact", s["compact"])
    mission = MISSION_LABELS[mission_of(variant)]
    if mission_of(variant) == "beacon" and any(ch in row for row in variant["map"] for ch in "hm"):
        mission = "🏠 Every lit house, then 🛰 the beacon"
    elif mission_of(variant) == "beacon" and any("*" in row for row in variant["map"]):
        mission = "🧪 Every sample, then 🛰 the beacon"
    elif mission_of(variant) == "report" and any(ch in row for row in variant["map"] for ch in "hm"):
        mission = "🧙 Tell the witch your candy count"
    elif "paint" in variant:
        mission = "🎨 Paint every dot"
    return [mission,
            bonus_label(variant.get("bonus", s["bonus"])),
            f"✂️ {compact} line{'' if compact == 1 else 's'} of code or fewer"][:stars_max(s)]


def uses_variable(code):
    """Does the code give something a name, and then use that name?"""
    tree = ast.parse(code)
    named = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign)
             for t in n.targets if isinstance(t, ast.Name)}
    return any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in named
               for n in ast.walk(tree))


def stars(s, variant, run, code):
    """Which of the site's three stars this run earned."""
    if not run["reached"]:
        return [False, False, False]
    if stars_max(s) == 1:
        return [True, False, False]
    bonus = variant.get("bonus", s["bonus"])
    kind = bonus["kind"]
    if kind == "crystals":
        met = run["crystals"][0] == run["crystals"][1]
    elif kind == "def":
        met = run.get("own_function", False)
    elif kind == "variable":
        met = uses_variable(code)
    elif kind == "no_bump":
        met = run["bumps"] == 0
    elif kind == "no_push":
        met = run["pushes"] == 0
    elif kind == "computed":
        met = run.get("computed", False)
    elif kind == "everywhere":
        met = everywhere(s, code, run)
    elif kind == "ticks":
        met = run["ticks"] <= bonus["max"]
    elif kind == "drills":
        met = (run["drills"] or 0) >= bonus["min"]
    elif kind == "measured":
        met = not run["typed"]
    elif kind == "pumpkin":
        met = run["crystals"][0] == run["crystals"][1]
    elif kind == "candy":
        met = run["candy_left"] == 0
    else:
        met = (run["battery"] or 0) >= bonus["min"]
    return [True, met, code_lines(code) <= variant.get("compact", s["compact"])]


MISSION_DONE = {"beacon": "reached the beacon", "samples": "collected every sample",
                "treats": "trick-or-treated every lit house", "candy": "collected every candy",
                "deliver": "brought every sample home", "report": "reported the right number"}
ENDED_WHY = {"fell": "fell in a crater", "battery": "ran flat", "spooked": "got spooked",
             "ticks": "ran out of time", "stopped": "stopped short",
             "error": "hit a code error"}


def everywhere(s, code, run):
    """Does this run's code reach the beacon on every variant of the site,
    the classmates' ones too? The run's telemetry gets a line saying how
    many it reached and what stopped the rest. Worked out once per run."""
    if "everywhere" not in run:
        zi, zone, _ = find_site(s["key"])
        ends = [drive(code, v, zone["rules"], zi)["end"] for v in s["variants"]]
        reached = ends.count("goal")
        missed = {}
        for end in ends:
            if end != "goal":
                missed[end] = missed.get(end, 0) + 1
        why = ", ".join(f"{n} {ENDED_WHY.get(end, end)}" for end, n in missed.items())
        of = s["bonus"].get("of", "plain")
        did = "painted every dot" if "paint" in s["variants"][0] \
            else MISSION_DONE[mission_of(s["variants"][0])]
        run["log"].append(f"tick {run['ticks']}: 🌍 the same code {did} "
                          f"on {reached} of the {len(ends)} {of}s"
                          + (f" ({why})" if why else ""))
        run["everywhere"] = reached == len(ends)
    return run["everywhere"]


def elsewhere(s, code, run, own):
    """A run that missed on the student's own planet: if the same code works
    on classmates' planets, a copied route is the likely reason, so the next
    step says their planet is different."""
    zi, zone, _ = find_site(s["key"])
    n = sum(drive(code, v, zone["rules"], zi)["reached"]
            for i, v in enumerate(s["variants"]) if i != own)
    if n:
        run["explain"]["next"] = (
            f"This code works on {n} other planet{'s' if n != 1 else ''} in the "
            f"class, but yours is different. {run['explain']['next'] or ''}").strip()
    return n


# ---- Zone 9: five planets -------------------------------------------------------

# Uncharted is five planets of open ground, each with its beacon somewhere
# else, and the same five every run. The rover knows where it is, x() and y(), and where the beacon is, beacon_x()
# and beacon_y(): the program compares them to pick a way, and goes round
# whatever is in the way.
UNCHARTED_REFERENCE = """def safe(way):
    return look(way) != "rock" and look(way) != "crater"

def ready():
    if gust_in() == 1:
        wait()
    if in_sun() and battery() < 30:
        while battery() < 80:
            wait()

while not at_beacon():
    ready()
    if x() < beacon_x() and safe("east"):
        east()
    elif y() < beacon_y() and safe("south"):
        south()
    elif x() > beacon_x() and safe("west"):
        west()
    elif y() > beacon_y() and safe("north"):
        north()
    elif safe("south"):
        south()
    else:
        north()
"""
PLANETS_PER_RUN = 5


def random_planet(rng):
    """Open ground with rock ridges, crater lines, ice and sunny patches. The
    lander and the beacon are in opposite corners (which corners changes).
    The lander sits in a patch of sun with too little battery to cross the
    planet, and a few craters lie round the beacon, where a gust that catches
    the rover can push it in. Craters keep away from ice, so a slide never
    ends in one."""
    rows, cols = rng.randint(9, 11), rng.randint(14, 18)
    grid = open_ground(rows, cols)
    start = (rng.randint(1, 3), rng.randint(1, 3))
    goal = (rng.randint(rows - 4, rows - 3), rng.randint(cols - 5, cols - 3))
    clear = {(p[0] + dr, p[1] + dc) for p in (start, goal)
             for dr in (-1, 0, 1) for dc in (-1, 0, 1)}

    def put(r, c, ch):
        if 0 < r < rows - 1 and 0 < c < cols - 1 and (r, c) not in clear \
                and grid[r][c] == ".":
            grid[r][c] = ch

    for _ in range(rng.randint(5, 8)):          # rock ridges, 2 to 4 long
        r, c = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        dr, dc = rng.choice(DIRS)
        for i in range(rng.randint(2, 4)):
            put(r + dr * i, c + dc * i, "#")
    for _ in range(rng.randint(1, 3)):          # ice patches
        r, c = rng.randrange(1, rows - 2), rng.randrange(1, cols - 3)
        for dr in range(2):
            for dc in range(rng.randint(2, 3)):
                put(r + dr, c + dc, "~")
    ice = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "~"]
    for _ in range(rng.randint(2, 4)):          # crater lines, north to south
        r, c = rng.randrange(1, rows - 1), rng.randrange(1, cols - 1)
        for i in range(rng.randint(2, 4)):
            if all(abs(r + i - a) + abs(c - b) > 2 for a, b in ice):
                put(r + i, c, "O")
    for _ in range(rng.randint(2, 4)):          # sunny ground
        put(rng.randrange(1, rows - 1), rng.randrange(1, cols - 1), "+")
    for dr in (-1, 0, 1):                       # sun round the lander
        for dc in (-1, 0, 1):
            if grid[start[0] + dr][start[1] + dc] == ".":
                grid[start[0] + dr][start[1] + dc] = "+"
    ring = [(goal[0] + dr, goal[1] + dc) for dr in range(-2, 3) for dc in range(-2, 3)
            if max(abs(dr), abs(dc)) == 2 or (dr == 0 and abs(dc) == 1)]
    for r, c in rng.sample(ring, 4):            # craters round the beacon
        if 0 < r < rows - 1 and 0 < c < cols - 1 and grid[r][c] == ".":
            grid[r][c] = "O"
    grid[start[0]][start[1]] = "S"
    grid[goal[0]][goal[1]] = "G"
    if rng.random() < .5:
        grid.reverse()
    if rng.random() < .5:
        grid = [row[::-1] for row in grid]
    return {"map": strings(grid), "wind": rng.randint(3, 6),
            "battery": rng.randint(8, 12)}


UNCHARTED_RULES = {"ice", "wind", "battery"}
UNCHARTED_ZONE = len(ZONES)


def uncharted_planets(seed):
    """PLANETS_PER_RUN random planets, each one checked: the reference rover
    can reach its beacon, so every planet in a run is fair."""
    rng = random.Random(seed)
    planets = []
    while len(planets) < PLANETS_PER_RUN:
        planet = random_planet(rng)
        if drive(UNCHARTED_REFERENCE, planet, UNCHARTED_RULES,
                 UNCHARTED_ZONE)["reached"]:
            planets.append(planet)
    return planets


# The planets every run lands on. They were random, new each run, but that
# was too hard for the class: the same five let students fix one thing at
# a time. Seed 2 is a set where 7C's program already reaches 2, and where
# leaving out any idea (sun, wind, craters, going round) loses one.
UNCHARTED_PLANETS = uncharted_planets(2)
# What Uncharted shows before the first run: the first of them.
UNCHARTED_SAMPLE = UNCHARTED_PLANETS[0]

ZONE_NAMES = [z["name"] for z in ZONES] + ["Uncharted"]


# ---- for the classroom side ------------------------------------------------------

UNCHARTED = {"key": "7", "name": "Uncharted",
             "brief": f"{PLANETS_PER_RUN} planets, the same {PLANETS_PER_RUN} "
                      f"every run. One program has to reach the beacon on all of them."}
ZONES.append({"key": "uncharted", "name": "Uncharted", "rules": UNCHARTED_RULES,
              "blurb": "Five planets, with ice, wind and sunshine too."
                       " A new sensor, gust_in(), says how many ticks "
                       "until the next gust.",
              "hints": [
                  "Compare where you are with where the beacon is. If x() is "
                  "smaller than beacon_x(), the beacon is to the east:\n\n"
                  "while not at_beacon():\n    if x() < beacon_x():\n"
                  "        east()\n    elif y() < beacon_y():\n        south()",
                  "Rocks and craters get in the way. Only drive a way that's "
                  "safe, and try another way (or jump) when it isn't:\n\n"
                  "def safe(way):\n    return look(way) != \"rock\" and "
                  "look(way) != \"crater\"",
                  "Everything from before still counts. Before each square:  "
                  "if gust_in() == 1: wait().  And when you're in the sun "
                  "with a low battery, charge up first.",
              ],
              "sites": [UNCHARTED]})
SITE_ORDER = [s["key"] for z in ZONES for s in z["sites"]]
# Sites added once classes were already playing. One counts as passed for a
# student who has solved a site after it, so nobody is sent back for it.
LATE_SITES = {s["key"] for s in MIX_SITES.values()} | {"16a", "16b", "16c", "16d", "3a1", "3a2", "1b1", "1b2"}

# Practice zones: very small first steps for a younger class, before the
# Landing Site. Only open when the teacher's easy mode is on, and not in
# SITE_ORDER, so they never stand in anyone else's way. They drive like the
# Landing Site (zone index 0).
PRACTICE_PARK = {"key": "practice", "name": "Practice Park", "rules": set(),
            "blurb": "Easy practice: drive the rover one square at a time.",
            "hints": [
                "east() moves the rover one square to the right. west() is "
                "left, north() is up and south() is down.",
                "Count the squares on the map first. Then write one line for "
                "each square, or put the number inside, like east(3).",
                "Write the lines in the same order the rover drives them: "
                "first the top of the path, then down.",
            ],
            "sites": [
                site("p1", "Hello Rover",
                     "Drive to the beacon 🛰. Use the arrow buttons on the map.\n"
                     "In code, east() moves the rover one square to the right. "
                     "Three of them get there:\n\n"
                     "east()\neast()\neast()",
                     [{"map": ["#######",
                               "#.....#",
                               "#S..G.#",
                               "#.....#",
                               "#######"]}],
                     reference="east()\neast()\neast()\n", compact=3),
                site("p2", "Downhill",
                     "Drive down to the beacon 🛰. south() moves the rover "
                     "one square down.",
                     [{"map": ["#####",
                               "#.S.#",
                               "#...#",
                               "#...#",
                               "#.G.#",
                               "#####"]}],
                     reference="south()\nsouth()\nsouth()\n", compact=3),
                site("p3", "Round the Corner",
                     "Drive to the beacon 🛰. Go east first, then south.",
                     [{"map": ["#######",
                               "#S...##",
                               "####.##",
                               "####.##",
                               "####G##",
                               "#######"]}],
                     reference="east()\neast()\neast()\nsouth()\nsouth()\nsouth()\n",
                     compact=6),
                site("p4", "Sample Hunt",
                     "Collect both samples 🧪. Drive over a sample to pick it up.",
                     [{"map": ["########",
                               "#S.*..*#",
                               "#......#",
                               "########"]}],
                     reference="east()\neast()\neast()\neast()\neast()\n",
                     compact=5),
                site("p5", "Long Road",
                     "Drive to the beacon 🛰. It's far! Put a number inside "
                     "the ( ) to drive many squares in one line. This drives "
                     "4 squares east:\n\neast(4)",
                     [{"map": ["############",
                               "#S........G#",
                               "############"]}],
                     reference="east(9)\n", compact=1),
                site("p6", "Up and Left",
                     "Drive to the beacon 🛰. north() goes up and west() goes "
                     "left. Count the squares!",
                     [{"map": ["#######",
                               "#G....#",
                               "#####.#",
                               "#####.#",
                               "#####S#",
                               "#######"]}],
                     reference="north(3)\nwest(4)\n", compact=2),
                site("p7", "Snake Path",
                     "Follow the path to the beacon 🛰. Use a number in each "
                     "line, like east(4).",
                     [{"map": ["#######",
                               "#S....#",
                               "#####.#",
                               "#.....#",
                               "#.#####",
                               "#....G#",
                               "#######"]}],
                     reference="east(4)\nsouth(2)\nwest(4)\nsouth(2)\neast(4)\n",
                     compact=5),
                site("p8", "Stairs",
                     "Collect the samples 🧪 on the stairs: one square east, "
                     "one square south, again and again.\n"
                     "A for loop does the lines pushed in under it again. "
                     "This does east() then south(), 4 times:\n\n"
                     "for i in range(4):\n    east()\n    south()",
                     [{"map": ["#######",
                               "#S....#",
                               "#.*...#",
                               "#..*..#",
                               "#...*.#",
                               "#....*#",
                               "#######"]}],
                     reference="for i in range(4):\n    east()\n    south()\n",
                     compact=3),
            ]}
LOOP_GARDEN = {"key": "garden", "name": "Loop Garden", "rules": set(),
               "blurb": "More driving, then patterns that repeat: a for loop "
                        "drives them for you.",
               "hints": [
                   "Say the route out loud first: \"east 2, south 2, east 2, "
                   "south 2...\" The part you say again and again goes in the loop.",
                   "Lines pushed in under  for i in range(3):  run 3 times. "
                   "Push them in with 4 spaces (or Tab).",
                   "Lines that are NOT pushed in run once, after the loop is "
                   "finished.",
               ],
               "sites": [
                   site("p9", "Corner Samples",
                        "Collect the 3 samples 🧪 in the corners. Go east, then "
                        "south, then west.",
                        [{"map": ["#######",
                                  "#S...*#",
                                  "#.###.#",
                                  "#.###.#",
                                  "#*...*#",
                                  "#######"]}],
                        reference="east(4)\nsouth(3)\nwest(4)\n", compact=3),
                   site("p10", "Rock in the Way",
                        "A rock is in the way! Drive round it to the beacon 🛰: "
                        "north, then east, then south. Don't bump the rock.",
                        [{"map": ["#########",
                                  "#.......#",
                                  "#S..#..G#",
                                  "#.......#",
                                  "#########"]}],
                        reference="north()\neast(6)\nsouth()\n", compact=3),
                   site("p11", "Sample Train",
                        "Collect all the samples 🧪. A number works for samples "
                        "too: one line can pick up a whole row.",
                        [{"map": ["#########",
                                  "#.......#",
                                  "#S******#",
                                  "#.......#",
                                  "#########"]}],
                        reference="east(6)\n", compact=1),
                   site("p12", "Up the Stairs",
                        "Collect the samples 🧪 going UP the stairs: north, then "
                        "east, 5 times. A for loop can do it:\n\n"
                        "for i in range(5):\n    north()\n    east()",
                        [{"map": ["########",
                                  "#.....*#",
                                  "#....*.#",
                                  "#...*..#",
                                  "#..*...#",
                                  "#.*....#",
                                  "#S.....#",
                                  "########"]}],
                        reference="for i in range(5):\n    north()\n    east()\n",
                        compact=3),
                   site("p13", "Giant Steps",
                        "Collect the samples 🧪 on the big steps: east 2, south 2, "
                        "3 times. Numbers work inside a loop too:\n\n"
                        "for i in range(3):\n    east(2)\n    south(2)",
                        [{"map": ["#########",
                                  "#S......#",
                                  "#.......#",
                                  "#..*....#",
                                  "#.......#",
                                  "#....*..#",
                                  "#.......#",
                                  "#......*#",
                                  "#########"]}],
                        reference="for i in range(3):\n    east(2)\n    south(2)\n",
                        compact=3),
                   site("p14", "Long Snake",
                        "Drive the snake path to the beacon 🛰. It's Snake Path "
                        "twice! Put the 4 drives in a for loop that goes 2 times.",
                        [{"map": ["#######",
                                  "#S....#",
                                  "#####.#",
                                  "#.....#",
                                  "#.#####",
                                  "#.....#",
                                  "#####.#",
                                  "#.....#",
                                  "#.#####",
                                  "#G....#",
                                  "#######"]}],
                        reference="for i in range(2):\n    east(4)\n    south(2)\n"
                                  "    west(4)\n    south(2)\n",
                        compact=5),
                   site("p15", "Sample Comb",
                        "Collect the samples 🧪 at the bottom of each gap: down 2, "
                        "up 2, then east 2. Do that 3 times with a loop.",
                        [{"map": ["#########",
                                  "#S......#",
                                  "#.#.#.#.#",
                                  "#*#*#*#.#",
                                  "#########"]}],
                        reference="for i in range(3):\n    south(2)\n    north(2)\n"
                                  "    east(2)\n",
                        compact=4),
                   site("p16", "Grand Finale",
                        "Down the steps, then along to the beacon 🛰. Use a loop "
                        "for the steps, then one more line after it (not pushed "
                        "in) for the last bit.",
                        [{"map": ["############",
                                  "#S..########",
                                  "###.########",
                                  "###...######",
                                  "#####.######",
                                  "#####...####",
                                  "#######.####",
                                  "#######...G#",
                                  "############"]}],
                        reference="for i in range(3):\n    east(2)\n    south(2)\n"
                                  "east(3)\n",
                        compact=4),
               ]}
ICE_RINK = {"key": "rink", "name": "Ice Rink", "rules": {"ice"},
            "blurb": "Shiny ice! One press and the rover slides until something "
                     "stops it.",
            "hints": [
                "On ice, ONE east() slides and slides. It only stops at a rock, "
                "or on a square that isn't ice: ground, a sample, the beacon.",
                "Look for what will stop you. Drive at a rock, and the rock is "
                "your brake.",
                "Got stuck? Press R while scouting to start again. Try going a "
                "different way first.",
            ],
            "sites": [
                site("p17", "Slippery!",
                     "Drive to the beacon 🛰. This is ice! Press → once and "
                     "watch: the rover slides all the way.",
                     [{"map": ["#########",
                               "#.......#",
                               "#S~~~~~G#",
                               "#.......#",
                               "#########"]}],
                     reference="east()\n", compact=1),
                site("p18", "Rock Brake",
                     "Drive to the beacon 🛰. Rocks stop a slide. Slide east to "
                     "the rock, then slide south.",
                     [{"map": ["#######",
                               "#S~~~~#",
                               "#####~#",
                               "#####~#",
                               "#####G#",
                               "#######"]}],
                     reference="east()\nsouth()\n", compact=2),
                site("p19", "Ground Stops",
                     "Collect both samples 🧪. A sample sits on ground, and "
                     "ground stops a slide too.",
                     [{"map": ["#########",
                               "#S~~*~~*#",
                               "#########"]}],
                     reference="east(2)\n", compact=1),
                site("p20", "Two Slides",
                     "Slide to the beacon 🛰. The beacon stops a slide. Can you "
                     "get there in only 2 slides?",
                     [{"map": ["########",
                               "#S~~~~~#",
                               "#~~~~~~#",
                               "#~~~G~~#",
                               "########"]}],
                     reference="south()\neast()\n", compact=2),
                site("p21", "Ice Samples",
                     "Collect both samples 🧪 in the corners. If you slide the "
                     "wrong way, slide back!",
                     [{"map": ["#######",
                               "#S~~~*#",
                               "#~###~#",
                               "#~###~#",
                               "#*~~~~#",
                               "#######"]}],
                     reference="east()\nsouth()\nwest()\n", compact=3),
                site("p22", "Ice Steps",
                     "Slide down the steps to the beacon 🛰: east, south, 3 "
                     "times. Your drive turns into a for loop!",
                     [{"map": ["#########",
                               "#S~.#####",
                               "###~#####",
                               "###.~.###",
                               "#####~###",
                               "#####.~.#",
                               "#######~#",
                               "#######G#",
                               "#########"]}],
                     reference="for i in range(3):\n    east()\n    south()\n",
                     compact=3),
                site("p23", "Sample Rink",
                     "Collect all 3 samples 🧪 on the big rink. Use the rocks "
                     "and the samples as brakes. Press R to try again.",
                     [{"map": ["#########",
                               "#S~~~~~*#",
                               "#~~~#~~~#",
                               "#*~~~~~~#",
                               "#~~~~~#~#",
                               "#~~*~~~~#",
                               "#########"]}],
                     reference="south()\nnorth()\neast()\nsouth()\nwest()\n",
                     compact=5),
                site("p24", "Ice Snake",
                     "Slide the snake path to the beacon 🛰: east, south, west, "
                     "south, and then the same again. A loop can do it twice!",
                     [{"map": ["#######",
                               "#S~~~~#",
                               "#####~#",
                               "#~~~~~#",
                               "#~#####",
                               "#~~~~~#",
                               "#####~#",
                               "#~~~~~#",
                               "#~#####",
                               "#G~~~~#",
                               "#######"]}],
                     reference="for i in range(2):\n    east()\n    south()\n"
                               "    west()\n    south()\n",
                     compact=5),
            ]}
PAD_PARK = {"key": "pads", "name": "Pad Park", "rules": set(),
            "blurb": "Magic pads! Drive onto one and you pop out of its partner.",
            "hints": [
                "Drive onto a pad ✨ and the rover pops out of the other pad. "
                "Then it keeps going the same way.",
                "Not sure where a pad goes? Scout it: drive onto it and watch "
                "where the rover comes out.",
                "Counting squares? The pad you land on counts as one square, "
                "and the pad you pop out of doesn't.",
            ],
            "sites": [
                site("p25", "Magic Pad",
                     "Drive to the beacon 🛰 behind the rock. Drive onto the pad "
                     "✨ and you pop out of the other pad!",
                     [{"map": ["##########",
                               "#S.P#P..G#",
                               "##########"],
                       "pairs": [[(1, 3), (1, 5)]]}],
                     reference="east(2)\neast(3)\n", compact=2),
                site("p26", "Down Under",
                     "Drive to the beacon 🛰 in the room below. A pad will take "
                     "you there.",
                     [{"map": ["#######",
                               "#S..P.#",
                               "#######",
                               "#.P..G#",
                               "#######"],
                       "pairs": [[(1, 4), (3, 2)]]}],
                     reference="east(3)\neast(3)\n", compact=2),
                site("p27", "Pad Chain",
                     "Drive to the beacon 🛰. It's two rocks away: hop through "
                     "two pads.",
                     [{"map": ["###########",
                               "#S.P#P.P#G#",
                               "###########"],
                       "pairs": [[(1, 3), (1, 5)], [(1, 7), (1, 9)]]}],
                     reference="east(2)\neast(2)\n", compact=2),
                site("p28", "Pad Samples",
                     "Collect both samples 🧪. One is in each room.",
                     [{"map": ["#######",
                               "#S.*P#",
                               "#######",
                               "#P..*#",
                               "#######"],
                       "pairs": [[(1, 4), (3, 1)]]}],
                     reference="east(3)\neast(3)\n", compact=2),
                site("p29", "Which Pad?",
                     "Drive to the beacon 🛰 in the room below. Three pads, and "
                     "only one goes there! Scout to find it.",
                     [{"map": ["########",
                               "#S.....#",
                               "#.P.P.P#",
                               "########",
                               "#.....G#",
                               "#..P...#",
                               "########"],
                       "pairs": [[(2, 4), (5, 3)], [(2, 2), (2, 6)]]}],
                     reference="east(3)\nsouth()\neast(3)\nnorth()\n", compact=5),
                # Each room needs a turn onto its pad, so the loop is the short
                # way. (It used to be one long row, and all 13 kids who cleared it
                # wrote east(8): one drive slid through every pad.)
                site("p30", "Pad Hopper",
                     "Drive to the beacon 🛰. Every room is the same: east, then "
                     "south onto the pad ✨, and you pop out in the next room. "
                     "A for loop can do it again and again!",
                     [{"map": ["#############",
                               "#S.#P.#P.#P.#",
                               "#.P#.P#.P#.G#",
                               "#############"],
                       "pairs": [[(2, 2), (1, 4)], [(2, 5), (1, 7)], [(2, 8), (1, 10)]]}],
                     reference="for i in range(4):\n    east()\n    south()\n", compact=3),
            ]}
# Jump Park drives like Crater Hops (zone index 7), so jump() works, but its
# command chips show only what little kids need.
JUMP_PARK = {"key": "bounce", "name": "Jump Park", "rules": set(),
             "zi": ZONE_ORDER.index("hops"), "sensors": ["look", "at_beacon", "jump"],
             "blurb": "Jump! The rover can leap over a crater ⚫ or a rock.",
             "hints": [
                 'jump("east") leaps two squares east: right over the square '
                 'next to the rover. The quotes " " go around the way.',
                 "A jump has to land on ground. It can't land on rock, and "
                 "landing in a crater ends the run.",
                 'While scouting, hold Shift and press an arrow to jump, or '
                 'use the 🦘 buttons.',
             ],
             "sites": [
                 site("p31", "First Jump",
                      "Get to the beacon 🛰. A crater ⚫ is in the way: jump over "
                      "it! This jumps east:\n\njump(\"east\")",
                      [{"map": ["#######",
                                "#S.O.G#",
                                "#######"]}],
                      reference="east()\njump(\"east\")\neast()\n", compact=3),
                 site("p32", "Over the Rock",
                      "Get to the beacon 🛰. A jump goes over a rock too!",
                      [{"map": ["#######",
                                "#S.#.G#",
                                "#######"]}],
                      reference="east()\njump(\"east\")\neast()\n", compact=3),
                 site("p33", "Hop Hop Hop",
                      "Jump over the three craters ⚫ to the beacon 🛰. Three "
                      "jumps the same: a for loop!",
                      [{"map": ["##########",
                                "#SO.O.O.G#",
                                "##########"]}],
                      reference="for i in range(3):\n    jump(\"east\")\neast()\n",
                      compact=3),
                 site("p34", "Jump Down",
                      "Jump down to the beacon 🛰. To jump down, the way is "
                      "\"south\".",
                      [{"map": ["#####",
                                "#.S.#",
                                "#.O.#",
                                "#...#",
                                "#.O.#",
                                "#.G.#",
                                "#####"]}],
                      reference="jump(\"south\")\njump(\"south\")\n", compact=2),
                 site("p35", "Jump Stairs",
                      "Jump down the stairs to the beacon 🛰: jump east, jump "
                      "south, and again.",
                      [{"map": ["#########",
                                "#SO.#####",
                                "###O#####",
                                "###.O.###",
                                "#####O###",
                                "#####G###",
                                "#########"]}],
                      reference="for i in range(2):\n    jump(\"east\")\n"
                                "    jump(\"south\")\n", compact=3),
                 site("p36", "Sample Jumps",
                      "Collect the 3 samples 🧪. Drive onto a sample, then jump the "
                      "crater after it.",
                      [{"map": ["##########",
                                "#S*O.*O.*#",
                                "##########"]}],
                      reference="east()\nfor i in range(2):\n    jump(\"east\")\n"
                                "    east()\n", compact=4),
                 site("p37", "Rock Hop",
                      "Get to the beacon 🛰 past the rocks and craters. Look at "
                      "each one: drive or jump?",
                      [{"map": ["#########",
                                "#S.#..O.#",
                                "#######.#",
                                "#######.#",
                                "#G.O.#..#",
                                "#########"]}],
                      reference="east()\njump(\"east\")\neast()\njump(\"east\")\n"
                                "south(3)\nwest()\njump(\"west\")\njump(\"west\")\n"
                                "west()\n", compact=9),
                 site("p38", "Jump Park Finale",
                      "The big course! Jump three craters, go down, and jump "
                      "three more to the beacon 🛰.",
                      [{"map": ["############",
                                "#S..O.O.O..#",
                                "##########.#",
                                "##########.#",
                                "#G.O.O.O...#",
                                "############"]}],
                      reference="east(2)\nfor i in range(3):\n    jump(\"east\")\n"
                                "east()\nsouth(3)\nwest(2)\nfor i in range(3):\n"
                                "    jump(\"west\")\nwest()\n", compact=10),
             ]}


def carve(legs, marks=None):
    """A one-square-wide path from S at (1, 1) along `legs` [(direction,
    squares)] to the beacon at its end, walled all round. `marks` puts other
    squares on it: {(row, col): "*"}."""
    r, c = 1, 1
    cells = [(r, c)]
    for way, n in legs:
        dr, dc = DIRS[COMPASS[way]]
        for _ in range(n):
            r, c = r + dr, c + dc
            cells.append((r, c))
    rows = [["#"] * (max(c for _, c in cells) + 2) for _ in range(max(r for r, _ in cells) + 2)]
    for cell in cells:
        rows[cell[0]][cell[1]] = "."
    rows[1][1], rows[r][c] = "S", "G"
    for (mr, mc), ch in (marks or {}).items():
        rows[mr][mc] = ch
    return ["".join(row) for row in rows]


def staircase(seed):
    """A path of east and south steps, different for every seed."""
    rng = random.Random(seed)
    legs, way = [], "east"
    while sum(n for _, n in legs) < 11:
        legs.append((way, rng.randint(1, 3)))
        way = "south" if way == "east" else "east"
    return carve(legs)


# More easy levels after Jump Park, for the youngest kids: route puzzles,
# loops and ice/pad/jump puzzles with only words they already know (no look,
# while or if). They sit before Look-Out Point, so "Play next" keeps a young
# kid on easy ground longer, and every level is still open to go ahead.
PATH_FINDER = {"key": "paths", "name": "Path Finder", "rules": set(),
               "blurb": "Find the way! Rocks and craters are in the road: plan a route round them.",
               "hints": [
                   "Look at the map before you drive. Put your finger on the rover "
                   "and trace a way to the end that misses every rock and crater ⚫.",
                   "A crater ⚫ ends the run if you drive into it. Go round it.",
                   "Scout first! Drive it with the arrows, then press 📋 Use as code.",
               ],
               "sites": [
                   site("p64", "Round the Wall",
                        "Drive to the beacon 🛰. A wall is in the way, but there's a "
                        "gap at the bottom. Go down, along, and up.",
                        [{"map": ["#########",
                                  "#...#...#",
                                  "#S..#..G#",
                                  "#.......#",
                                  "#########"]}],
                        reference="south()\neast(6)\nnorth()\n", compact=3),
                   site("p65", "Crater Crossing",
                        "Drive to the beacon 🛰. Don't fall in a crater ⚫! Find the "
                        "safe way between them.",
                        [{"map": ["#########",
                                  "#S.O....#",
                                  "#..O.O..#",
                                  "#....O.G#",
                                  "#########"]}],
                        reference="south(2)\neast(3)\nnorth(2)\neast(3)\nsouth(2)\n", compact=5),
                   site("p66", "Sample Pick",
                        "Collect all 3 samples 🧪. You choose which one to get first!",
                        [{"map": ["#########",
                                  "#S....*.#",
                                  "#.......#",
                                  "#.*.....#",
                                  "#.....*.#",
                                  "#########"]}],
                        reference="south(2)\neast()\nsouth()\neast(4)\nnorth(3)\n", compact=5),
                   site("p67", "Door in the Wall",
                        "Drive to the beacon 🛰. The wall has one door. Find it!",
                        [{"map": ["##########",
                                  "#S...#...#",
                                  "#....#...#",
                                  "#........#",
                                  "#....#..G#",
                                  "##########"]}],
                        reference="south(2)\neast(7)\nsouth()\n", compact=3),
                   site("p68", "Crater Stairs",
                        "Drive to the beacon 🛰 down the stairs between the craters ⚫. "
                        "The stairs go east, south, 3 times. Then look where to go!",
                        [{"map": ["##########",
                                  "#S.OOOOOO#",
                                  "#O..OOOOO#",
                                  "#OO..OO.G#",
                                  "#OOO....O#",
                                  "##########"]}],
                        reference="for i in range(3):\n    east()\n    south()\n"
                                  "east(3)\nnorth()\neast()\n", compact=6),
                   site("p69", "Treasure Room",
                        "Collect both samples 🧪 in the room. It has only one door!",
                        [{"map": ["###########",
                                  "#S........#",
                                  "#.######..#",
                                  "#.#*..*#..#",
                                  "#.#....#..#",
                                  "#.###.##..#",
                                  "#.........#",
                                  "###########"]}],
                        reference="south(5)\neast(4)\nnorth(3)\nwest(2)\neast(3)\n", compact=5),
                   site("p70", "Two Roads",
                        "Drive to the beacon 🛰. There are two roads. One has a crater "
                        "⚫ on it. Take the safe one!",
                        [{"map": ["###########",
                                  "#S..O....G#",
                                  "#.#######.#",
                                  "#.........#",
                                  "###########"]}],
                        reference="south(2)\neast(8)\nnorth(2)\n", compact=3),
                   site("p71", "Path Finder Finale",
                        "Collect all 3 samples 🧪. Rocks and craters ⚫ everywhere: "
                        "plan your way first!",
                        [{"map": ["############",
                                  "#S...#.....#",
                                  "#.O..#..O..#",
                                  "#....#.*...#",
                                  "#.*..O.....#",
                                  "#..........#",
                                  "############"]}],
                        reference="south(3)\neast()\nsouth()\neast(8)\nnorth(2)\nwest(3)\n",
                        compact=6),
               ]}
LOOP_HILLS = {"key": "hills", "name": "Loop Hills", "rules": set(),
              "blurb": "More loops! Find the part that happens again and again.",
              "hints": [
                  "Say the route out loud: \"east 2, east 2, east 2...\" The part "
                  "you say again goes inside the loop.",
                  "Lines pushed in under  for i in range(3):  happen 3 times. "
                  "Push them in with 4 spaces (or Tab).",
                  "A line NOT pushed in happens once: before the loop if it's "
                  "above it, after the loop if it's below.",
              ],
              "sites": [
                  site("p72", "Every Other",
                       "Collect the 4 samples 🧪. There's one every 2 squares. "
                       "east(2), 4 times:\n\nfor i in range(4):\n    east(2)",
                       [{"map": ["###########",
                                 "#.........#",
                                 "#S.*.*.*.*#",
                                 "#.........#",
                                 "###########"]}],
                       reference="for i in range(4):\n    east(2)\n", compact=2),
                  site("p73", "Long Stairs",
                       "Collect the 3 samples 🧪 on the long stairs: east 3, then "
                       "south 1, 3 times.",
                       [{"map": ["############",
                                 "#S..*......#",
                                 "#......*...#",
                                 "#.........*#",
                                 "#..........#",
                                 "############"]}],
                       reference="for i in range(3):\n    east(3)\n    south()\n", compact=3),
                  site("p74", "Tall Stairs",
                       "Collect the 3 samples 🧪 on the tall stairs: south 2, then "
                       "east 1, 3 times.",
                       [{"map": ["#######",
                                 "#S....#",
                                 "#.....#",
                                 "#.*...#",
                                 "#.....#",
                                 "#..*..#",
                                 "#.....#",
                                 "#...*.#",
                                 "#######"]}],
                       reference="for i in range(3):\n    south(2)\n    east()\n", compact=3),
                  site("p75", "Climb Up Left",
                       "Collect the 4 samples 🧪 going up and left: north, then "
                       "west, 4 times.",
                       [{"map": ["#######",
                                 "#*....#",
                                 "#.*...#",
                                 "#..*..#",
                                 "#...*.#",
                                 "#....S#",
                                 "#######"]}],
                       reference="for i in range(4):\n    north()\n    west()\n", compact=3),
                  site("p76", "Crater Steps",
                       "Drive to the beacon 🛰 down the steps: east 2, south 1, 3 "
                       "times. Watch out for the craters ⚫!",
                       [{"map": ["##########",
                                 "#S...O...#",
                                 "#......O.#",
                                 "#........#",
                                 "#......G.#",
                                 "##########"]}],
                       reference="for i in range(3):\n    east(2)\n    south()\n", compact=3),
                  site("p77", "Loop, then Go",
                       "Down the steps, then along to the beacon 🛰. The loop does "
                       "the steps. One more line after it (not pushed in) drives "
                       "the rest.",
                       [{"map": carve([("east", 1), ("south", 1)] * 3 + [("east", 4)])}],
                       reference="for i in range(3):\n    east()\n    south()\neast(4)\n",
                       compact=4),
                  site("p78", "Go, then Loop",
                       "Along first, then down the steps to the beacon 🛰. One line "
                       "before the loop, then the loop does the steps.",
                       [{"map": carve([("east", 3)] + [("south", 1), ("east", 1)] * 3)}],
                       reference="east(3)\nfor i in range(3):\n    south()\n    east()\n",
                       compact=4),
                  site("p79", "Over the Hills",
                       "Climb over the hills to the beacon 🛰 and grab the samples 🧪 "
                       "on top. Every hill is the same: north 2, east 2, south 2, "
                       "east 2. Loop it 3 times!",
                       [{"map": ["###############",
                                 "#.*.#.*.#.*.###",
                                 "#.#.#.#.#.#.###",
                                 "#S#...#...#..G#",
                                 "###############"]}],
                       reference="for i in range(3):\n    north(2)\n    east(2)\n"
                                 "    south(2)\n    east(2)\n", compact=5),
              ]}
PUZZLE_PLAYGROUND = {"key": "playground", "name": "Puzzle Playground", "rules": {"ice"},
                     "zi": ZONE_ORDER.index("hops"), "sensors": ["look", "at_beacon", "jump"],
                     "blurb": "Ice, magic pads and jumps, all mixed up. Can you solve them?",
                     "hints": [
                         "Ice slides until something stops it. A pad ✨ pops you out "
                         "of its partner. jump(\"east\") leaps over one square.",
                         "Scout first! Drive with the arrows, Shift + arrow jumps, and "
                         "R starts again.",
                         "Stuck? Try a different first move. There's often more than "
                         "one way.",
                     ],
                     "sites": [
                         site("p80", "Slide and Stop",
                              "Get to the beacon 🛰. Slide east: the sample 🧪 stops "
                              "you. Then slide south!",
                              [{"map": ["#########",
                                        "#S~~~*~~#",
                                        "#~~~~~~~#",
                                        "#~~~~G~~#",
                                        "#~~~~~~~#",
                                        "#########"]}],
                              reference="east()\nsouth()\n", compact=2),
                         site("p81", "Pad, then Jump",
                              "Get to the beacon 🛰. Take the pad ✨ through the rock, "
                              "then jump the crater ⚫.",
                              [{"map": ["###########",
                                        "#S.P#P.O.G#",
                                        "###########"],
                                "pairs": [[(1, 3), (1, 5)]]}],
                              reference="east(3)\njump(\"east\")\neast()\n", compact=3),
                         site("p82", "Sample Skate",
                              "Collect all 3 samples 🧪 on the ice. Samples stop a "
                              "slide, and so does the wall.",
                              [{"map": ["#########",
                                        "#S~~*~~~#",
                                        "#~~~~~~~#",
                                        "#~~~~~~*#",
                                        "#*~~~~~~#",
                                        "#########"]}],
                              reference="east()\neast()\nsouth()\nsouth()\nwest()\n", compact=5),
                         site("p83", "Over or Round?",
                              "Get to the beacon 🛰. Jump over the wall, or drive round "
                              "it. You choose!",
                              [{"map": ["##########",
                                        "#....#...#",
                                        "#S...#..G#",
                                        "#....#...#",
                                        "#........#",
                                        "##########"]}],
                              reference="east(3)\njump(\"east\")\neast(2)\n", compact=3),
                         site("p84", "Crater Slide",
                              "Get to the beacon 🛰. Careful: slide east from the start "
                              "and you slide into the crater ⚫! Find another way.",
                              [{"map": ["#########",
                                        "#S~~~~~O#",
                                        "#~~~#~~~#",
                                        "#~~~~~~~#",
                                        "#~~~~~~G#",
                                        "#########"]}],
                              reference="south()\neast()\n", compact=2),
                         site("p85", "Pad Rooms",
                              "Collect all 3 samples 🧪, one in each room. Pads ✨ take "
                              "you between rooms, and a crater ⚫ needs a jump.",
                              [{"map": ["###########",
                                        "#S*P#.O.*P#",
                                        "###########",
                                        "#P...*....#",
                                        "###########"],
                                "pairs": [[(1, 3), (1, 5)], [(1, 9), (3, 1)]]}],
                              reference="east(2)\njump(\"east\")\neast(2)\neast(4)\n", compact=4),
                         site("p86", "Hop Stairs",
                              "Hop down the stairs to the beacon 🛰: jump east, then "
                              "south, 3 times. A loop!",
                              [{"map": ["#########",
                                        "#SO.#####",
                                        "###.O.###",
                                        "#####.O.#",
                                        "#######G#",
                                        "#########"]}],
                              reference="for i in range(3):\n    jump(\"east\")\n    south()\n",
                              compact=3),
                         site("p87", "Playground Finale",
                              "Everything at once! Slide on the ice, take the pad ✨, "
                              "jump the crater ⚫, and get to the beacon 🛰.",
                              [{"map": ["############",
                                        "#S~~~~.#PO.#",
                                        "######P###.#",
                                        "##########G#",
                                        "############"],
                                "pairs": [[(2, 6), (1, 8)]]}],
                              reference="east()\nsouth()\njump(\"east\")\nsouth(2)\n", compact=4),
                     ]}


# Look-Out Point and Fork Road come after Jump Park: look() and while, then
# if, on paths of a different length for each student, so counting squares
# doesn't help and a sensor does. Landing Site rules (zone index 0).
LOOKOUT = {"key": "lookout", "name": "Look-Out Point", "rules": set(), "sensors": ["look", "at_beacon"],
           "typed": True,   # the lesson is the code, so no driving it by hand first
           "blurb": "look() tells the rover what's next to it, and a while loop "
                    "keeps driving until it's time to stop.",
           "hints": [
               'look("east") says what\'s on the next square east: "rock", '
               '"ground", "sample", "beacon"... It looks, it doesn\'t move.',
               'A while loop runs its lines again and again, as long as its check '
               'is True:\n\nwhile look("east") != "rock":\n    east()\n\n'
               '!= means "is not".',
               "🗺 Your code drives your map and a twin map that's longer, so a "
               "counted route can't win both. Let look() or at_beacon() tell the "
               "rover when to stop.",
           ],
           "sites": [
               site("p39", "Look Out!",
                    "Drive east to the beacon 🛰. 🗺 Two maps! Your code drives your map "
                    "and a twin map with a longer path. look(\"east\") says what's on the next square. "
                    "This keeps driving east until the next square is rock:\n\n"
                    "while look(\"east\") != \"rock\":\n    east()",
                    [{"map": carve([("east", n)])} for n in (3, 4, 5, 6, 7, 8)],
                    per_student=True,
                    reference='while look("east") != "rock":\n    east()\n', compact=2),
               site("p40", "Deep Well",
                    "Drive down to the beacon 🛰 at the bottom of the well. How deep "
                    "is yours? Let look(\"south\") find out.",
                    [{"map": carve([("south", n)])} for n in (3, 4, 5, 6)],
                    per_student=True,
                    reference='while look("south") != "rock":\n    south()\n', compact=2),
               site("p41", "Round the Bend",
                    "Drive east until the rock, then south until the rock: that's the "
                    "beacon 🛰. Two while loops, one after the other.",
                    [{"map": carve([("east", a), ("south", b)])}
                     for a, b in ((3, 2), (5, 3), (4, 4), (6, 2), (2, 5))],
                    per_student=True,
                    reference='while look("east") != "rock":\n    east()\n'
                              'while look("south") != "rock":\n    south()\n', compact=4),
               site("p42", "Sample Tunnel",
                    "Collect every sample 🧪 in the tunnel. The last one is at the end, "
                    "wherever your end is.",
                    [{"map": carve([("east", n)], {(1, c): "*" for c in cols})}
                     for n, cols in ((4, (2, 4)), (6, (3, 5, 6)), (5, (2, 3, 5)), (7, (4, 7)))],
                    per_student=True,
                    reference='while look("east") != "rock":\n    east()\n', compact=2),
               site("p43", "Beacon Hunt",
                    "The beacon 🛰 is somewhere east, and there's no rock to stop at. "
                    "at_beacon() is True when the rover is on it:\n\n"
                    "while not at_beacon():\n    east()",
                    [{"map": ["#############", "#...........#",
                              "#S" + "." * (k - 2) + "G" + "." * (10 - k) + "#",
                              "#...........#", "#############"]} for k in (4, 6, 7, 9, 10)],
                    per_student=True,
                    reference="while not at_beacon():\n    east()\n", compact=2),
               site("p44", "Zig Zag",
                    "East to the rock, down 2, west to the rock, down 2, and east to "
                    "the beacon 🛰. Mix while loops with ordinary lines!",
                    [{"map": carve([("east", a), ("south", 2), ("west", b), ("south", 2), ("east", c)])}
                     for a, b, c in ((4, 3, 5), (6, 6, 3), (5, 2, 4), (3, 3, 6))],
                    per_student=True,
                    reference='while look("east") != "rock":\n    east()\nsouth(2)\n'
                              'while look("west") != "rock":\n    west()\nsouth(2)\n'
                              'while look("east") != "rock":\n    east()\n', compact=8),
               site("p45", "Crater Stop",
                    "Drive east until the next square is a crater ⚫. Then go round it "
                    "the top way: the beacon 🛰 is just past it.",
                    [{"map": ["############", "#..........#",
                              "#S" + "." * (k - 2) + "OG" + "." * (8 - k) + "#",
                              "#..........#", "############"]} for k in (3, 5, 6, 8)],
                    per_student=True,
                    reference='while look("east") != "crater":\n    east()\n'
                              "north()\neast(2)\nsouth()\n", compact=5),
               site("p46", "Look-Out Tour",
                    "The big one! East to the rock, south to the rock, then west to "
                    "the rock: that's the beacon 🛰.",
                    [{"map": carve([("east", a), ("south", b), ("west", c)])}
                     for a, b, c in ((5, 3, 4), (7, 2, 7), (4, 4, 2), (6, 3, 5))],
                    per_student=True,
                    reference='while look("east") != "rock":\n    east()\n'
                              'while look("south") != "rock":\n    south()\n'
                              'while look("west") != "rock":\n    west()\n', compact=6),
           ]}
FORK_ROAD = {"key": "forks", "name": "Fork Road", "rules": set(), "sensors": ["look", "at_beacon"],
             "typed": True,
             "blurb": "if lets the rover decide: do this, or else do that.",
             "hints": [
                 'An if runs its lines only when its check is True. else runs '
                 'when it isn\'t:\n\nif look("north") == "crater":\n    south(2)\n'
                 'else:\n    north(2)',
                 '== means "is the same as" (two = signs). != means "is not".',
                 "🗺 Your code drives your map and a twin map where the rock is on "
                 "the other side. Write code that checks, so it works on both!",
             ],
             "sites": [
                 # The wrong way is a crater, not rock: with rock there, "try one
                 # way, then the other" (north(2) then south(2)) won both maps
                 # without an if. Look before you leap.
                 site("p47", "Which Way?",
                      "The beacon 🛰 is 2 squares up or 2 squares down, and a crater ⚫ "
                      "is the other way. 🗺 Your code drives your map and a twin where it's the "
                      "other way round, so check first:\n\nif look(\"north\") == \"crater\":\n    south(2)\n"
                      "else:\n    north(2)",
                      [{"map": ["#####", "#.G.#", "#...#", "#.S.#", "#.O.#", "#####"]},
                       {"map": ["#####", "#.O.#", "#.S.#", "#...#", "#.G.#", "#####"]}],
                      per_student=True,
                      reference='if look("north") == "crater":\n    south(2)\nelse:\n    north(2)\n',
                      compact=4),
                 site("p48", "Left or Right?",
                      "The beacon 🛰 is 3 squares east or 3 squares west. Which way "
                      "is the crater ⚫? Don't drive into it! Use if and else.",
                      [{"map": ["#######", "#OS..G#", "#######"]},
                       {"map": ["#######", "#G..SO#", "#######"]}],
                      per_student=True,
                      reference='if look("east") == "crater":\n    west(3)\nelse:\n    east(3)\n',
                      compact=4),
                 site("p49", "Sample Check",
                      "Drive east along the top. Under some squares there's a sample "
                      "🧪: when there is, pop down and back up to grab it.\n\n"
                      "for i in range(7):\n    east()\n    if look(\"south\") == \"sample\":\n"
                      "        south()\n        north()",
                      [{"map": ["##########", "#S.......#",
                                "#" + "".join("*" if c in cols else "#" for c in range(1, 9)) + "#",
                                "##########"]}
                       for cols in ((3, 5, 8), (2, 6, 7), (4, 8), (2, 3, 5, 8))],
                      per_student=True,
                      reference='for i in range(7):\n    east()\n    if look("south") == "sample":\n'
                                "        south()\n        north()\n", compact=6),
                 site("p50", "Look Up",
                      "The beacon 🛰 is in the row above, somewhere. Drive east until "
                      "the beacon is right above you, then go up.",
                      [{"map": ["#########", "#" + "#" * (k - 1) + "G" + "#" * (7 - k) + "#",
                                "#S......#", "#########"]} for k in (3, 5, 6, 7)],
                      per_student=True,
                      reference='while look("north") != "beacon":\n    east()\nnorth()\n',
                      compact=3),
                 site("p51", "Path Finder",
                      "Follow the path to the beacon 🛰. Everyone's path is different, "
                      "and this works on every one of them:\n\n"
                      "while not at_beacon():\n    if look(\"east\") != \"rock\":\n"
                      "        east()\n    else:\n        south()",
                      [{"map": staircase(seed)} for seed in range(6)],
                      per_student=True,
                      reference='while not at_beacon():\n    if look("east") != "rock":\n'
                                "        east()\n    else:\n        south()\n", compact=5),
             ]}
def sample_trail(legs, spare=0):
    """Open ground with a sample at the end of every leg of a route, from S.
    `legs` are [(direction, squares)]; the way between is left to the student.
    `spare` squares of ground past the far edges mean a number that's too big
    overshoots, where it would otherwise bump the rock in just the right place."""
    r = c = 0
    stops = []
    for way, n in legs:
        dr, dc = DIRS[COMPASS[way]]
        r, c = r + dr * n, c + dc * n
        stops.append((r, c))
    top, left = min(0, *(p[0] for p in stops)), min(0, *(p[1] for p in stops))
    grid = open_ground(max(0, *(p[0] for p in stops)) - top + 3 + spare,
                       max(0, *(p[1] for p in stops)) - left + 3 + spare)
    grid[1 - top][1 - left] = "S"
    for r, c in stops:
        grid[r - top + 1][c - left + 1] = "*"
    return strings(grid)


TRICK_SCHOOL = {"key": "tricks", "name": "Trick School", "rules": set(), "sensors": ["look", "at_beacon"],
                "typed": True,
                "blurb": "Teach your rover a trick: give some moves a name with def, "
                         "then just say the name.",
                "hints": [
                    "def step():  teaches the rover a trick. The lines pushed in "
                    "under it are the trick. Nothing happens until you say its name.",
                    "To do the trick, write its name with ( ) on its own line, not "
                    "pushed in:\n\nstep()\nstep()",
                    "A trick can go inside a loop, so a few lines can do a lot:\n\n"
                    "for i in range(4):\n    step()",
                ],
                "sites": [
                    site("p52", "Your First Trick",
                         "Teach your rover a trick! The lines pushed in under def are "
                         "the trick. Each step() does it once. Collect the samples 🧪 "
                         "with three steps:\n\n"
                         "def step():\n    east()\n    south()\n\nstep()\nstep()\nstep()",
                         [{"map": sample_trail([("east", 1), ("south", 1)] * 3)}],
                         reference="def step():\n    east()\n    south()\n\n"
                                   "step()\nstep()\nstep()\n",
                         bonus={"kind": "def"}, compact=6),
                    site("p53", "Name It Yourself",
                         "These stairs go the other way. Teach the rover a new trick "
                         "and pick its name yourself: hop, dive, or anything you like.",
                         [{"map": sample_trail([("west", 1), ("south", 1)] * 4)}],
                         reference="def dive():\n    west()\n    south()\n\n"
                                   "dive()\ndive()\ndive()\ndive()\n",
                         bonus={"kind": "def"}, compact=7),
                    site("p54", "Trick in a Loop",
                         "So many stairs! You don't want to say step() seven times. "
                         "Put it in a loop:\n\n"
                         "for i in range(7):\n    step()",
                         [{"map": sample_trail([("east", 1), ("south", 1)] * 7)}],
                         reference="def step():\n    east()\n    south()\n\n"
                                   "for i in range(7):\n    step()\n",
                         bonus={"kind": "def"}, compact=5),
                    site("p55", "Rock Hopper",
                         "A sample 🧪 hides behind every rock. Teach the rover to go "
                         "up, over and down, then do that trick four times.",
                         [{"map": ["###########",
                                   "#.........#",
                                   "#S#*#*#*#*#",
                                   "#.........#",
                                   "###########"]}],
                         reference="def hop():\n    north()\n    east(2)\n    south()\n\n"
                                   "for i in range(4):\n    hop()\n",
                         bonus={"kind": "def"}, compact=6),
                    site("p56", "Trick With a Number",
                         "A trick can take a number! Now stair(1) and stair(4) are "
                         "different stairs. Collect the samples 🧪:\n\n"
                         "def stair(n):\n    east(n)\n    south()\n\n"
                         "stair(1)\nstair(2)",
                         [{"map": sample_trail(stairs((1, 2, 3, 4)))}],
                         reference="def stair(n):\n    east(n)\n    south()\n\n"
                                   "stair(1)\nstair(2)\nstair(3)\nstair(4)\n",
                         bonus={"kind": "def"}, compact=7),
                    site("p57", "The Big Show",
                         "The rover's big show: there and back, wider each time! "
                         "Teach it one trick that takes a number, and use it three "
                         "times with 2, 4 and 6.",
                         [{"map": sample_trail([leg for n in (2, 4, 6) for leg in
                                                (("east", n), ("south", 1), ("west", n), ("south", 1))])}],
                         reference="def lap(n):\n    east(n)\n    south()\n    west(n)\n"
                                   "    south()\n\nlap(2)\nlap(4)\nlap(6)\n",
                         bonus={"kind": "def"}, compact=8),
                ]}

NUMBER_LAB = {"key": "numbers", "name": "Number Lab", "rules": set(), "sensors": ["look", "at_beacon"],
              "typed": True,
              "blurb": "Give a number a name. Change it once, and every line that "
                       "uses it changes too.",
              "hints": [
                  "n = 4  gives the number 4 a name. Now  east(n)  means  east(4) .",
                  "A name's number can change.  n = n + 1  makes n one bigger, so "
                  "the next  east(n)  goes further.",
                  "Pick any name you like, but not x or y: those are the rover's "
                  "own sensors. Try n, size or steps.",
              ],
              "sites": [
                  site("p58", "Name a Number",
                       "size is a name for the number 4. Every line that says size "
                       "means 4. Collect the samples 🧪:\n\n"
                       "size = 4\neast(size)\nsouth(size)\nwest(size)",
                       [{"map": sample_trail([("east", 4), ("south", 4), ("west", 4)])}],
                       reference="size = 4\neast(size)\nsouth(size)\nwest(size)\n",
                       bonus={"kind": "variable"}, compact=4),
                  site("p59", "Change One Number",
                       "Everyone's field is a different size! Start from your code "
                       "on the last level, count your squares, and change just one number.",
                       [{"map": sample_trail([("east", n), ("south", n), ("west", n)], spare=3), "size": n}
                        for n in (3, 5, 6, 7)],
                       per_student=True,
                       bonus={"kind": "variable"}, compact=4),
                  site("p60", "Growing Steps",
                       "Each stair is one wider than the last. Let n grow as you go. "
                       "Watch what  n = n + 1  does to each east(n):\n\n"
                       "n = 1\nfor i in range(5):\n    east(n)\n    south()\n"
                       "    n = n + 1",
                       [{"map": sample_trail(stairs(range(1, 6)))}],
                       reference="n = 1\nfor i in range(5):\n    east(n)\n    south()\n"
                                 "    n = n + 1\n",
                       bonus={"kind": "variable"}, compact=5),
                  site("p61", "Shrinking Steps",
                       "These stairs start wide and get narrower. Start n big, and "
                       "make it smaller each time.",
                       [{"map": sample_trail(stairs(range(5, 0, -1)))}],
                       reference="n = 5\nfor i in range(5):\n    east(n)\n    south()\n"
                                 "    n = n - 1\n",
                       bonus={"kind": "variable"}, compact=5),
                  site("p62", "Square Spiral",
                       "Spiral out from the middle: east, south, west, north, and "
                       "every two sides n grows by 1. Start with n = 2.",
                       [{"map": sample_trail([("east", 2), ("south", 2), ("west", 3), ("north", 3),
                                              ("east", 4), ("south", 4), ("west", 5), ("north", 5),
                                              ("east", 6), ("south", 6), ("west", 7), ("north", 7)])}],
                       reference="n = 2\nfor i in range(3):\n    east(n)\n    south(n)\n"
                                 "    n = n + 1\n    west(n)\n    north(n)\n    n = n + 1\n",
                       bonus={"kind": "variable"}, compact=8),
                  site("p63", "Snail Shell",
                       "Now spiral all the way in, like a snail's shell. It's your "
                       "spiral backwards: start big, and let n shrink every two sides.",
                       [{"map": sample_trail([("east", 7), ("south", 7), ("west", 6), ("north", 6),
                                              ("east", 5), ("south", 5), ("west", 4), ("north", 4),
                                              ("east", 3), ("south", 3), ("west", 2), ("north", 2)])}],
                       reference="n = 7\nfor i in range(3):\n    east(n)\n    south(n)\n"
                                 "    n = n - 1\n    west(n)\n    north(n)\n    n = n - 1\n",
                       bonus={"kind": "variable"}, compact=8),
              ]}

PRACTICE_ZONES = [PRACTICE_PARK, LOOP_GARDEN, ICE_RINK, PAD_PARK, JUMP_PARK,
                  PATH_FINDER, LOOP_HILLS, PUZZLE_PLAYGROUND, LOOKOUT, FORK_ROAD,
                  TRICK_SCHOOL, NUMBER_LAB]
# 🗺 Twin maps. On the look() and if levels a run drives the student's own
# map and a twin (the path a different length, or the rock on the other
# side), and the mission needs both. A route counted off the map can only win
# one of them, which is why the level has look(), while and if. (The class
# data: 1 of 49 wins on Look-Out Point used while, and 0 of 27 on Fork Road
# used if.) It does for them what the memory boxes do for loops.
for _z in (LOOKOUT, FORK_ROAD):
    for _s in _z["sites"]:
        _s["twin"] = True


# A route counted for a long path also wins a shorter one (the extra moves
# just bump the rock at the beacon), so the twin is always longer than the
# student's map. The longest map's twin is one of these, used only as a twin.
for _key, _map in (("p39", carve([("east", 10)])), ("p40", carve([("south", 8)])),
                   ("p41", carve([("east", 7), ("south", 6)])),
                   ("p42", carve([("east", 9)], {(1, c): "*" for c in (3, 6, 9)})),
                   ("p43", ["###############", "#.............#",
                            "#S" + "." * 10 + "G.#", "#.............#", "###############"])):
    next(x for z in (LOOKOUT, FORK_ROAD) for x in z["sites"] if x["key"] == _key)["twin_extra"] = [{"map": _map}]


_twins = {}


def twin_variant(s, own):
    """A student's twin map: the next longer one, by how long the level's
    answer drives there, or (where they're all as long, like a fork) the one
    as far round the list as it gets. (Worked out once: the maps don't change.)"""
    if (s["key"], own) not in _twins:
        _twins[s["key"], own] = _twin_variant(s, own)
    return _twins[s["key"], own]


def _twin_variant(s, own):
    zi, zone, _ = find_site(s["key"])
    length = lambda v: drive(s["reference"], v, zone["rules"], zi)["ticks"]
    mine = length(s["variants"][own])
    longer = sorted((v for v in s["variants"] + s.get("twin_extra", []) if length(v) > mine), key=length)
    if longer:
        return longer[0]
    n = len(s["variants"])
    return s["variants"][(own + max(1, n // 2)) % n]


def twin_loops(s):
    """For "Teach your rover to look" on a twin level: each way the answer
    drives with a one-line while loop, as {"east": 'while look("east") !=
    "rock":\n    east()'}. A way it also drives by hand (P45) is left out."""
    lines = s["reference"].rstrip("\n").split("\n")
    loops, plain = {}, set()
    for i, line in enumerate(lines):
        m = re.match(r"^(north|south|east|west)\(\d*\)$", line)
        if m:
            plain.add(m.group(1))
        body = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if line.startswith("while ") and line.endswith(":") and re.match(r"^(north|south|east|west)\(\)$", body) \
                and not (i + 2 < len(lines) and lines[i + 2].startswith(" ")):
            loops[body[:-2]] = f"{line}\n    {body}"
    return {way: loop for way, loop in loops.items() if way not in plain}


def twin_check(s):
    """For "Teach your rover to check" on an if level: the answer, when it is
    one if and one else with a single drive each (P47, P48), else None."""
    lines = s["reference"].rstrip("\n").split("\n")
    drive = r"^    (north|south|east|west)\(\d*\)$"
    if len(lines) == 4 and lines[0].startswith("if ") and lines[2] == "else:" \
            and re.match(drive, lines[1]) and re.match(drive, lines[3]):
        return s["reference"]
    return None


def kit_error(zone, error):
    """A level with its own short list of words (the practice parks, schools
    and Star Voyage): a word from elsewhere isn't "unlocked later". jump() is
    in Jump Park and not on Look-Out Point, and "it arrives in Crater Hops"
    made no sense to a kid who used it a minute before."""
    if error and zone.get("sensors") and "hasn't been unlocked yet" in error:
        return re.sub(r"(\w+)\(\) hasn't been unlocked yet: it arrives in [^.]*\.",
                      r"\1() isn't on this level. The words it has are the buttons under your code.",
                      error)
    return error


def twin_next(s):
    """One thing to try on a twin level: never "add a line like south(2)",
    which only fits one of the maps."""
    first = s["reference"].split("\n")[0]
    if first.startswith("while"):
        shape = "\n".join(s["reference"].split("\n")[:2])
        return ("Counting squares fits one map, never both. Let the rover look and "
                f"stop by itself, like this:\n\n{shape}")
    return ("Counting squares fits one map, never both. An if lets the rover look "
            f"first and pick the way. Start with:\n\n{first}")


def twin_explain(s, run):
    """The banner for code that won the student's own map but not the twin."""
    why = ENDED_WHY.get(run["end"], "missed")
    run["explain"] = {"what": f"🗺 Your code worked on your map! On the twin map it {why}.",
                      "next": twin_next(s), "say": "That only fits one map!"}
    return run


# Added once a younger class was already playing: nobody who has moved on
# to the main route is sent back for them (see the server's planet_state).
LATE_PRACTICE = {s["key"] for z in (PATH_FINDER, LOOP_HILLS, PUZZLE_PLAYGROUND, LOOKOUT, FORK_ROAD,
                                     TRICK_SCHOOL, NUMBER_LAB) for s in z["sites"]}
PRACTICE_ORDER = [s["key"] for z in PRACTICE_ZONES for s in z["sites"]]
# Practice sites are easy, so each gives one star: the mission. (Stars kids
# earned on them before stay counted.) Trick School and Number Lab keep all
# three: there the other stars are the lesson.
for _z in PRACTICE_ZONES:
    for _s in _z["sites"]:
        if _z not in (TRICK_SCHOOL, NUMBER_LAB):
            _s["stars_max"] = 1
STAR_TIPS.update({
    "1b1": {"compact": "The for line and the two moves inside it: 3 lines."},
    "1b2": {"compact": "One loop with four lines inside, then one last drive."},
    "3a1": {"compact": "The card's three lines are all it takes."},
    "3a2": {"compact": "A loop with the gust check and south() inside: 4 lines."},
    "p52": {"compact": "The code on the card is 6 lines: the def and three step()."},
    "p53": {"compact": "The def is 3 lines, then four calls."},
    "p54": {"compact": "3 lines of def, then a for loop that calls it."},
    "p55": {"compact": "A def with north(), east(2) and south(), then a loop of 4."},
    "p56": {"compact": "3 lines of def, then one call for each stair: 4 in all."},
    "p57": {"compact": "One def that takes n, then lap(2), lap(4) and lap(6)."},
    "p58": {"compact": "One line for the name, and one for each side."},
    "p59": {"compact": "One line for the name, and one for each side."},
    "p60": {"compact": "n = 1, then a loop of 4 lines with  n = n + 1  last."},
    "p61": {"compact": "n = 5, then a loop of 4 lines with  n = n - 1  last."},
    "p62": {"compact": "n = 2, then a loop of 3. Inside: two drives, n grows, two drives, n grows."},
    "p63": {"compact": "n = 7, then a loop of 3. Inside: two drives, n shrinks, two drives, n shrinks."},
    "p1": {"compact": "Take out any extra lines: three east() is all it needs."},
    "p2": {"compact": "Take out any extra lines: three south() is all it needs."},
    "p3": {"compact": "One line for each square: three east(), then three south()."},
    "p4": {"compact": "The samples are in one row. Just drive east, one line a square."},
    "p5": {"compact": "Count the squares to the beacon and put that number in "
                      "the ( ) of one east()."},
    "p6": {"compact": "Two lines: one north() with a number, one west() with a number."},
    "p7": {"compact": "One line for each straight bit of the path, with a number in it."},
    "p8": {"compact": "Use the for loop from the card: 3 lines in all."},
    "p9": {"compact": "Three lines, one for each side, with a number in each."},
    "p10": {"compact": "Three lines: north(), east() with a number, south()."},
    "p11": {"compact": "Count the samples and put that number in one east()."},
    "p12": {"compact": "Use the for loop from the card: 3 lines in all."},
    "p13": {"compact": "Use the for loop from the card: 3 lines in all."},
    "p14": {"compact": "The 4 drives go in a loop that runs 2 times: 5 lines in all."},
    "p15": {"compact": "Put south, north and east in a loop that runs 3 times."},
    "p16": {"compact": "A loop for the steps (3 lines), then one east() after it."},
    "p17": {"compact": "One east() is enough: the ice does the rest."},
    "p18": {"compact": "Two slides: one east(), one south()."},
    "p19": {"compact": "Two east() in a row can be one line: east(2)."},
    "p20": {"compact": "Slide down first, then east. The beacon stops you."},
    "p21": {"compact": "Three slides is the fewest: one to each corner sample, and one between."},
    "p22": {"compact": "east() and south() in a loop that runs 3 times: 3 lines."},
    "p23": {"compact": "5 slides is the fewest. Grab the sample below the start first."},
    "p24": {"compact": "The 4 slides go in a loop that runs 2 times: 5 lines in all."},
    "p25": {"compact": "Two lines: drive east to the pad, then east to the beacon."},
    "p26": {"compact": "Two lines: east to the pad, then east in the room below."},
    "p27": {"compact": "Two lines, both east with a number."},
    "p28": {"compact": "Two lines: east to the pad, then east to the last sample."},
    "p29": {"compact": "East, then south onto the middle pad. Then east and north to the beacon."},
    "p30": {"compact": "Every room is east(2). Put it in a for loop that runs 4 times."},
    "p31": {"compact": "Three lines: east(), jump(\"east\"), east()."},
    "p32": {"compact": "Three lines: east(), jump(\"east\"), east()."},
    "p33": {"compact": "Put the jump in a for loop that runs 3 times, then one east()."},
    "p34": {"compact": "Two jumps south is all it needs."},
    "p35": {"compact": "Jump east and jump south go in a loop that runs 2 times."},
    "p36": {"compact": "One east(), then a loop that runs 2 times: jump, then east."},
    "p37": {"compact": "One line for each drive or jump: 9 in all."},
    "p38": {"compact": "Use a for loop for each row of 3 jumps."},
    "p64": {"compact": "Down, along, up: 3 lines with numbers."},
    "p65": {"compact": "One line for each straight bit: 5 lines."},
    "p66": {"compact": "Put a number in each drive: 5 lines can get all 3."},
    "p67": {"compact": "Down to the door, through it, then down: 3 lines."},
    "p68": {"compact": "A loop for the stairs, then 3 more lines."},
    "p69": {"compact": "One line for each straight bit: 5 lines."},
    "p70": {"compact": "The safe road is 3 lines with numbers."},
    "p71": {"compact": "One line for each straight bit: 6 lines."},
    "p72": {"compact": "A loop with east(2) inside: 2 lines."},
    "p73": {"compact": "A loop with two lines inside: 3 lines."},
    "p74": {"compact": "A loop with two lines inside: 3 lines."},
    "p75": {"compact": "A loop with two lines inside: 3 lines."},
    "p76": {"compact": "A loop with two lines inside: 3 lines."},
    "p77": {"compact": "The loop is 3 lines, then 1 more after it."},
    "p78": {"compact": "1 line, then the loop of 3 lines."},
    "p79": {"compact": "A loop with four lines inside: 5 lines."},
    "p80": {"compact": "Two slides: 2 lines."},
    "p81": {"compact": "east(3), a jump, and one more drive."},
    "p82": {"compact": "One slide per line: 5 lines."},
    "p83": {"compact": "A jump makes it 3 lines."},
    "p84": {"compact": "Two slides: 2 lines."},
    "p85": {"compact": "4 lines: drive, jump, drive, drive."},
    "p86": {"compact": "A loop with a jump and south() inside: 3 lines."},
    "p87": {"compact": "Slide, pad, jump, drive: 4 lines."},
    "p39": {"compact": "The while loop from the card: 2 lines."},
    "p40": {"compact": "The same as Look Out!, but south: 2 lines."},
    "p41": {"compact": "Two while loops, 2 lines each."},
    "p42": {"compact": "One while loop drives to the end of the tunnel."},
    "p43": {"compact": "The while not at_beacon() loop from the card."},
    "p44": {"compact": "Three while loops with a south(2) between them."},
    "p45": {"compact": "A while loop to the crater, then north, east and south."},
    "p46": {"compact": "Three while loops, one for each way."},
    "p47": {"compact": "The if and else from the card: 4 lines."},
    "p48": {"compact": "An if and an else, with west(3) and east(3)."},
    "p49": {"compact": "A for loop with an if inside it."},
    "p50": {"compact": "A while loop, then one north()."},
    "p51": {"compact": "The while loop with an if and else inside, from the card."},
})


# ---- Builder's Yard: bigger programs ---------------------------------------------
# Side missions whose programs are longer than the main route's: a route typed
# out by hand is 12 to 20 lines, so loops, if and def are how to tame them.
# Each opens once the student is past the main site that teaches its idea
# (BUILD_AFTER), and none is in SITE_ORDER, so they never stand in the way.

def comb_map(teeth, depth=3):
    """A road along the top with teeth hanging down, a sample at each foot."""
    g = [["#"] * (2 * teeth + 3) for _ in range(depth + 3)]
    for c in range(1, 2 * teeth + 2):
        g[1][c] = "."
    for t in range(teeth):
        for r in range(2, depth + 2):
            g[r][1 + 2 * t] = "."
        g[depth + 1][1 + 2 * t] = "*"
    g[1][1] = "S"
    return strings(g)


def snake_map(lanes, width, nook):
    """Lanes of samples joined at alternate ends, and a nook above the first."""
    g = [["#"] * (width + 2) for _ in range(2 * lanes + 2)]
    for k in range(lanes):
        for c in range(1, width + 1):
            g[2 + 2 * k][c] = "*"
        if k < lanes - 1:
            g[3 + 2 * k][width if k % 2 == 0 else 1] = "."
    g[2][1], g[1][nook] = "S", "."
    return strings(g)


def spiral_map(rows, cols):
    """One corridor that winds inward, east first, to the beacon in the middle."""
    g = [["#"] * cols for _ in range(rows)]
    r, c, d = 1, 1, 0
    top, left, bottom, right = 1, 1, rows - 2, cols - 2
    g[r][c] = "S"
    while True:
        dr, dc = ((0, 1), (1, 0), (0, -1), (-1, 0))[d]
        moved = False
        while (c < right, r < bottom, c > left, r > top)[d]:
            r, c, moved = r + dr, c + dc, True
            g[r][c] = "."
        if not moved:
            break
        if d == 0:
            top += 2
        elif d == 1:
            right -= 2
        elif d == 2:
            bottom -= 2
        else:
            left += 2
        d = (d + 1) % 4
    g[r][c] = "G"
    return strings(g)


def hurdle_road(hurdles, length=18):
    """A road east to the beacon. Each hurdle is a rock on it with the way
    round over the top ("n") or underneath ("s"), and rock on the other side."""
    g = [["#"] * (length + 2) for _ in range(5)]
    for c in range(1, length + 1):
        g[2][c] = "."
    for c, side in hurdles:
        g[2][c] = "#"
        for cc in (c - 1, c, c + 1):
            g[1 if side == "n" else 3][cc] = "."
    g[2][1], g[2][length] = "S", "G"
    return strings(g)


def box_map(sizes, nook):
    """Square loops of track, each n squares a side, joined along the top.
    Samples on three corners of each; a nook below the first join."""
    g = [["#"] * (sum(n + 2 for n in sizes) + 2) for _ in range(max(sizes) + 3)]
    left = 1
    for n in sizes:
        for k in range(n + 1):
            for r, c in ((1, left + k), (1 + n, left + k), (1 + k, left), (1 + k, left + n)):
                g[r][c] = "."
        for r, c in ((1, left + n), (1 + n, left + n), (1 + n, left)):
            g[r][c] = "*"
        left += n + 2
    for c in range(1, len(g[0]) - 3):
        if g[1][c] == "#":
            g[1][c] = "."
    g[1][1], g[nook[0]][nook[1]] = "S", "."
    return strings(g)


BUILDERS_YARD = {
    "key": "yard", "name": "Builder's Yard", "rules": set(),
    "blurb": "Big missions that need big programs. Loops, if and def keep them short.",
    "hints": [
        "Say the route out loud first. Which part do you say again and again? "
        "That part goes inside a loop, or inside a def.",
        "Build it a bit at a time: type the first part, press Transmit, watch "
        "it, then add the next part. Big programs are lots of small ones.",
        "A def with a number in its ( ) can do different sizes:\n\n"
        "def box(n):\n    east(n)\n    south(n)\n\nbox(2)\nbox(5)",
    ],
    "sites": [
        site("b1", "The Comb",
             "Collect the sample at the bottom of every tooth 🧪. Each tooth is "
             "the same: down 3, back up 3, then 2 east to the next one.\n"
             "Typed out, that's 15 lines. A for loop types it once:\n\n"
             "for i in range(5):\n    south(3)\n    ...",
             [{"map": comb_map(5)}],
             reference="for i in range(5):\n    south(3)\n    north(3)\n    east(2)\n",
             bonus={"kind": "def"}, compact=4),
        site("b2", "Snake Field",
             "Collect every sample 🧪. The rows wind back and forth like a snake: "
             "east along one row, down 2, west along the next, down 2.\n"
             "💎 A crystal hides in the nook above the first row. Can you grab "
             "it and still use a loop for the rest?",
             [{"map": snake_map(4, 9, 5), "crystals": [(1, 5)]}],
             reference="for i in range(2):\n    east(8)\n    south(2)\n"
                       "    west(8)\n    south(2)\n",
             bonus={"kind": "crystals"}, compact=6),
        site("b3", "The Spiral",
             "Drive to the beacon 🛰 in the middle of the spiral. Every spiral "
             "is a different size, so counting squares won't work on anyone "
             "else's.\n"
             "Each side is a while loop that drives until the rock:\n\n"
             "while look(\"east\") != \"rock\":\n    east()\n\n"
             "Then south, then west, then north… and again, until at_beacon().",
             [{"map": spiral_map(r, c)} for r, c in
              ((9, 13), (11, 11), (9, 15), (11, 13), (13, 13), (9, 11), (11, 15), (13, 11))],
             per_student=True,
             reference='while not at_beacon():\n'
                       '    while look("east") != "rock":\n        east()\n'
                       '    while look("south") != "rock":\n        south()\n'
                       '    while look("west") != "rock":\n        west()\n'
                       '    while look("north") != "rock":\n        north()\n',
             bonus={"kind": "everywhere", "of": "spiral"}, compact=9),
        site("b4", "Hurdles",
             "Drive east to the beacon 🛰. Rocks block the road, and the way "
             "round is over the top or underneath. Yours aren't where anyone "
             "else's are.\n"
             "Your program decides at every square: is the way east clear? If "
             "not, is the way north clear? Use if, elif and else:\n\n"
             "if look(\"east\") != \"rock\":\n    east()\n"
             "elif look(\"north\") != \"rock\":\n    north()\n    ...",
             [{"map": hurdle_road(h)} for h in (
                 [(4, "n"), (8, "s"), (11, "s"), (15, "n")],
                 [(3, "s"), (7, "n"), (12, "n"), (15, "s")],
                 [(5, "n"), (8, "n"), (12, "s"), (16, "s")],
                 [(4, "s"), (9, "s"), (12, "n"), (16, "n")],
                 [(3, "n"), (6, "s"), (10, "n"), (14, "s")],
                 [(5, "s"), (9, "n"), (13, "s"), (16, "n")],
                 [(4, "n"), (7, "s"), (11, "n"), (15, "s")],
                 [(3, "s"), (8, "n"), (11, "s"), (14, "n")])],
             per_student=True,
             reference='while not at_beacon():\n'
                       '    if look("east") != "rock":\n        east()\n'
                       '    elif look("north") != "rock":\n'
                       '        north()\n        east(2)\n        south()\n'
                       '    else:\n        south()\n        east(2)\n        north()\n',
             bonus={"kind": "everywhere", "of": "road"}, compact=11),
        site("b5", "Box Builder",
             "Collect the samples 🧪 on the corners of the three boxes. The "
             "boxes are 2, 3 and 4 squares a side.\n"
             "Make one def that drives a box of any size, and call it three "
             "times with a different number:\n\n"
             "def box(n):\n    east(n)\n    south(n)\n    ...\n\nbox(2)",
             [{"map": box_map((2, 3, 4), (2, 4)), "crystals": [(2, 4)]}],
             reference="def box(n):\n    east(n)\n    south(n)\n    west(n)\n    north(n)\n\n"
                       "box(2)\neast(4)\nbox(3)\neast(5)\nbox(4)\n",
             bonus={"kind": "crystals"}, compact=10),
    ]}
BUILD_ZONES = [BUILDERS_YARD]
BUILD_ORDER = [s["key"] for z in BUILD_ZONES for s in z["sites"]]
# The main site each one waits for: the one that teaches its idea.
BUILD_AFTER = {"b1": "1b", "b2": "1b", "b3": "1c", "b4": "3b", "b5": "4b"}
STAR_TIPS.update({
    "b1": {"bonus": "🧩 Put the three lines of one tooth under  def tooth():  "
                    "and call tooth() in the loop.",
           "compact": "One for loop that runs 5 times, with the 3 lines of a tooth inside."},
    "b2": {"bonus": "💎 Do the first row by hand: east(4), north(), south(), "
                    "east(4). Then a loop for the rest.",
           "compact": "One loop that runs 2 times: east, south, west, south."},
    "b3": {"compact": "One while not at_beacon() loop with four while loops "
                      "inside it, one for each way."},
    "b4": {"compact": "One while loop with an if, an elif and an else inside."},
    "b5": {"bonus": "💎 After the first box, drive east(3), dip south() and "
                    "north() for the crystal, then east() once more.",
           "compact": "def box(n): with four drives in it, then three box() "
                      "calls with an east() between each."},
})


# ---- Halloween night: a limited-time event ----------------------------------------
# Two zones the teacher opens for the students they pick (see the server's
# planet_halloween). The rover goes trick-or-treating: knock("north") on the
# door of a lit house next to it fills its bag with candy (candy() counts it),
# a haunted house says BOO and ends the run, and ghosts float to and fro: they
# drift through a rover that waits, but driving into one is a BOO too. Same
# Python as the main route (loops, if, while, def), new things to point it at.
# Not in SITE_ORDER, so nothing here stands in anyone's way.

def lane(length, north=None, south=None):
    """A street: S at the west end of a road `length` squares long (row 2),
    with what's along its north side (row 1) and south side (row 3) by
    column, rock everywhere else. A "c" is candy, a "." an open nook."""
    rows = [["#"] * (length + 2) for _ in range(5)]
    for c in range(1, length + 1):
        rows[2][c] = "."
    rows[2][1] = "S"
    for row, side in ((1, north or {}), (3, south or {})):
        for c, ch in side.items():
            rows[row][c] = ch
    return ["".join(row) for row in rows]


def crossing(cols, starts, top=0, bottom=4):
    """Ghosts that float north and south across the road, one in each column,
    from row `top` to row `bottom` and back."""
    return [{"path": [[r, c] for r in range(top, bottom + 1)], "start": s}
            for c, s in zip(cols, starts)]


def long_street(seed):
    """A street of a different length for every seed, with lit houses,
    haunted ones and gaps along the north side, and candy in a few nooks on
    the south side before the last lit house."""
    rng = random.Random(f"long street {seed}")
    length = 8 + seed % 6
    while True:
        north = {c: rng.choice("hhhhzz##") for c in range(2, length + 1)}
        lit = [c for c, ch in north.items() if ch == "h"]
        if len(lit) >= 3 and "z" in north.values() and max(lit) >= 5:
            break
    nooks = rng.sample(range(2, max(lit)), 2)
    return lane(length, north, {c: "c" for c in nooks})


def two_sides(seed):
    """Five stops two squares apart, a house (lit or haunted) or rock on each
    side of every stop, and a nook by the start."""
    rng = random.Random(f"two sides {seed}")
    while True:
        north = {c: rng.choice("hhhz#") for c in (3, 5, 7, 9, 11)}
        south = {c: rng.choice("hhhz#") for c in (3, 5, 7, 9, 11)}
        sides = list(north.values()) + list(south.values())
        if sides.count("h") >= 5 and sides.count("z") >= 2:
            break
    north[2] = "."   # where the mystery gift waits
    return lane(11, north, south)


def parade(seed):
    """A row of houses right along the north side, and ghosts rising out of
    the graves on the south side to float across the road."""
    rng = random.Random(f"parade {seed}")
    while True:
        north = {c: rng.choice("hhhzz#") for c in range(2, 12)}
        if list(north.values()).count("h") < 4 or "z" not in north.values():
            continue
        cols = sorted(rng.sample(range(3, 11), 3))
        v = {"map": lane(11, north, {c: "g" for c in cols}),
             "ghosts": crossing(cols, [rng.randrange(4) for _ in cols], top=2, bottom=4)}
        # Somewhere on the way a ghost has to be waited for.
        if drive(PARADE_RUSH, v, {"spooky"}, 0)["end"] == "spooked":
            return v


PARADE_RUSH = 'for i in range(10):\n    east()\n    if look("north") == "house":\n        knock("north")\n'


def mansion():
    """The streets round the haunted mansion: east along the top, south down
    the side, west along the bottom to the beacon, every house a mystery."""
    rows = [list("#" * 15) for _ in range(11)]
    for c in range(1, 13):
        rows[2][c] = rows[8][c] = "."
    for r in range(2, 9):
        rows[r][12] = "."
    for c in range(2, 13, 2):
        rows[1][c] = "m"
    for r in (3, 5, 7):
        rows[r][13] = "m"
    for c in range(1, 12, 2):
        rows[9][c] = "m"
    rows[2][1], rows[8][1] = "S", "G"
    return ["".join(row) for row in rows]


VISIT = 'def visit(way):\n    if look(way) == "house":\n        knock(way)\n'
HALLOWEEN_SENSORS = ["look", "at_beacon", "knock", "candy", "report"]
TRICK_STREET = {
    "key": "street", "name": "Trick-or-Treat Street", "rules": {"spooky"},
    "sensors": HALLOWEEN_SENSORS, "halloween": True,
    "blurb": "Halloween night! 🎃 Drive next to a lit house and knock() on its "
             "door: candy goes in your bag. Don't knock on a haunted one…",
    "new": {"icon": "🚪", "what": "knock(way) knocks on the door of the house next "
                                  "to the rover, that way. candy() says how much candy is in the bag.",
            "example": 'knock("north")'},
    "hints": [
        'knock("north") knocks on the door of the house just north of the rover '
        "(above it on the map). The rover has to be right next to the house.",
        "A street of houses repeats: drive, knock, drive, knock. Put one drive "
        'and one knock in a for loop:\n\nfor i in range(5):\n    east(2)\n    knock("north")',
        'look("north") says "house" for a lit house and "haunted" for a haunted '
        'one, and look("east") says "ghost" when a ghost is in the way. Check first:'
        '\n\nif look("north") == "house":\n    knock("north")\n'
        'while look("east") == "ghost":\n    wait()',
    ],
    "sites": [
        site("h1", "Knock Knock",
             "It's Halloween night! 🎃 Drive along the road until the lit house is "
             "right above the rover, then knock on its door. Up on the map is north:\n\n"
             'knock("north")',
             # A full-size bar from the first door, to start the night well.
             [{"map": lane(7, {5: "h"}), "crystals": [(2, 7)], "treats": {"1,5": 5}}],
             reference='east(4)\nknock("north")\n', bonus={"kind": "pumpkin"}, compact=2),
        site("h2", "Candy Lane",
             "Five lit houses in a row, two squares apart. Knock on every door! "
             "Drive two, knock, drive two, knock… a for loop can do that for you.",
             [{"map": lane(11, {c: "h" for c in (3, 5, 7, 9, 11)},
                           {c: "c" for c in (3, 5, 7, 9, 11)})}],
             reference='for i in range(5):\n    east(2)\n    knock("north")\n',
             bonus={"kind": "candy"}, compact=3),
        site("h3", "Both Sides",
             "Houses on both sides of the street! At every stop, knock north and "
             'knock south: knock("south") knocks on the house below the rover.',
             [{"map": lane(13, {2: ".", 4: "h", 7: "h", 10: "h", 13: "h"},
                           {4: "h", 7: "h", 10: "h", 13: "h"})}],
             reference='for i in range(4):\n    east(3)\n    knock("north")\n    knock("south")\n',
             bonus={"kind": "def"}, compact=4),
        site("h4", "Spooky House",
             "One of these houses is haunted 👻, and knocking on it ends the night! "
             "Your street isn't the same as your neighbour's. look() tells them apart:\n\n"
             'if look("north") == "house":\n    knock("north")',
             [{"map": lane(13, {c: "z" if c in haunted else "h" for c in (3, 5, 7, 9, 11, 13)})}
              for haunted in ((5,), (9,), (3, 11), (7,), (5, 13), (11,))],
             per_student=True,
             reference='for i in range(6):\n    east(2)\n    if look("north") == "house":\n'
                       '        knock("north")\n',
             bonus={"kind": "everywhere", "of": "street"}, compact=4),
        site("h5", "Ghost Crossing",
             "Ghosts float across the road 👻. They drift right through a rover "
             "that waits, but drive into one and BOO! Get to the house at the end "
             "and knock. look(\"east\") says \"ghost\" when one is in the way, so "
             "before every square east, wait while there's a ghost there:\n\n"
             'while look("east") == "ghost":\n    wait()\neast()',
             # Ghost timings where driving straight through always meets one,
             # and the waits that fit one street fit no other.
             [{"map": lane(13, {13: "h"}), "ghosts": crossing((4, 7, 10), starts, top=1, bottom=3)}
              for starts in ((1, 3, 0), (3, 1, 3), (0, 0, 0), (3, 0, 2), (3, 2, 1), (0, 1, 1))],
             per_student=True,
             reference='for i in range(12):\n    while look("east") == "ghost":\n        wait()\n'
                       '    east()\nknock("north")\n',
             bonus={"kind": "everywhere", "of": "street"}, compact=5),
    ]}
HAUNTED_HOLLOW = {
    "key": "hollow", "name": "Haunted Hollow", "rules": {"spooky"},
    "sensors": HALLOWEEN_SENSORS, "halloween": True,
    "blurb": "Deeper into the night: a field of candy, streets of every length, "
             "a ghost parade, and the Haunted Mansion.",
    "hints": [
        'Ghosts drift through a rover that waits, but never drive into one. '
        'look("east") says "ghost" when one is there:\n\nwhile look("east") == "ghost":\n'
        "    wait()\neast()",
        "Everyone's street is a different length. Let look() find the end:\n\n"
        'while look("east") != "rock":\n    east()',
        "A function can take the way to look and knock:\n\n" + VISIT +
        '\nThen visit("north") checks and knocks north, visit("south") south.',
    ],
    "sites": [
        site("h6", "Pumpkin Patch",
             "A whole field of candy! 🍬 Pick up every piece by driving over it. "
             "Sweep it row by row: east to the end, down one, west to the end, "
             "down one… and that repeats.",
             [{"map": ["##########", "#S" + "c" * 7 + "#", "#" + "c" * 8 + "#",
                       "#" + "c" * 8 + "#", "#" + "c" * 8 + "#", "##########"]}],
             reference="for i in range(2):\n    east(7)\n    south()\n    west(7)\n    south()\n",
             bonus={"kind": "ticks", "max": 31}, compact=5),
        site("h7", "Long Street",
             "Your street is longer or shorter than anyone else's, with lit houses, "
             "haunted ones and gaps. Drive to the very end, knocking on every lit "
             "door on the way. A while loop drives until the rock:\n\n"
             'while look("east") != "rock":\n    east()',
             [{"map": long_street(seed)} for seed in range(6)],
             per_student=True,
             reference='while look("east") != "rock":\n    east()\n'
                       '    if look("north") == "house":\n        knock("north")\n',
             bonus={"kind": "everywhere", "of": "street"}, compact=4),
        site("h8", "Trick or Trick",
             "Houses on both sides again, and some are haunted. At every stop, "
             "check north and check south before you knock.",
             [{"map": two_sides(seed)} for seed in range(6)],
             per_student=True,
             reference='for i in range(5):\n    east(2)\n'
                       '    if look("north") == "house":\n        knock("north")\n'
                       '    if look("south") == "house":\n        knock("south")\n',
             bonus={"kind": "def"}, compact=7),
        site("h9", "Ghost Parade",
             "A row of houses, and ghosts rising out of the graveyard across the "
             "road. Wait for each ghost, drive on, and knock on every lit door.",
             [parade(seed) for seed in range(6)],
             per_student=True,
             reference='for i in range(10):\n    while look("east") == "ghost":\n        wait()\n'
                       '    east()\n    if look("north") == "house":\n        knock("north")\n',
             bonus={"kind": "everywhere", "of": "street"}, compact=6),
        site("h10", "Haunted Mansion",
             "The big one! 🏚 Every house round the mansion is a mystery: the ghosts "
             "pick 4 new ones to haunt every night (every run). Go round the "
             "streets, knock on every lit door, and finish at the beacon 🛰. "
             "Only code that checks every house can do it.",
             [{"map": mansion(), "haunts": 4}],
             reference=VISIT + 'while look("east") != "rock":\n    east()\n    visit("north")\n'
                       'while look("south") != "rock":\n    south()\n    visit("east")\n'
                       'while look("west") != "rock":\n    west()\n    visit("south")\n',
             bonus={"kind": "def"}, compact=12),
    ]}


def candy_count(seed):
    """Five lit houses north of the road, giving amounts of candy picked for
    each seed, and the total for the witch: a different total for each."""
    rng = random.Random(f"candy count {seed}")
    while True:
        treats_ = {f"1,{c}": rng.randint(2, 6) for c in (3, 5, 7, 9, 11)}
        if sum(treats_.values()) == 14 + 2 * seed:
            return {"map": lane(11, {c: "h" for c in (3, 5, 7, 9, 11)}), "treats": treats_,
                    "answer": sum(treats_.values())}


def witch_path(seed):
    """A winding path down through the woods, east and south, different for
    every seed, with houses just above its eastward stretches (never above a
    corner, so the path stays easy to follow) and one of them haunted."""
    rng = random.Random(f"witch path {seed}")
    legs, way = [], "east"
    while sum(n for _, n in legs) < 13:
        legs.append((way, rng.randint(3, 4) if way == "east" else rng.randint(2, 3)))
        way = "south" if way == "east" else "east"
    if legs[-1][0] == "south":
        legs.append(("east", 3))
    rows = [list("#" * len(carve(legs)[0]))] + [list(row) for row in carve(legs)]
    r, c, spots = 2, 1, []
    for way, n in legs:
        for k in range(n):
            if way == "east":
                c += 1
                if k and k < n - 1:   # not the leg's first square, nor its corner
                    spots.append((r - 1, c))
            else:
                r += 1
    spots = [p for p in spots if p[1] != c]   # nothing above the beacon's leg end
    picks = rng.sample(spots, min(5, len(spots)))
    for i, (hr, hc) in enumerate(picks):
        rows[hr][hc] = "z" if i == 0 else "h"
    return ["".join(row) for row in rows]


def ghost_walk(seed):
    """A street where ghosts float along the road itself, east and west,
    with lit houses, haunted ones and gaps along the north side."""
    rng = random.Random(f"ghost walk {seed}")
    while True:
        north = {c: rng.choice("hhhz#") for c in range(2, 13)}
        if list(north.values()).count("h") < 5 or "z" not in north.values():
            continue
        v = {"map": lane(12, north),
             "ghosts": [{"path": [[2, c] for c in range(a, a + 4)], "start": rng.randrange(6)}
                        for a in (3, 8)]}
        # Rushing down the street, knocking as it goes, meets a ghost.
        if drive(GHOST_WALK_RUSH, v, {"spooky"}, 0)["end"] == "spooked":
            return v


GHOST_WALK_RUSH = 'for i in range(11):\n    east()\n    if look("north") == "house":\n        knock("north")\n'


def party():
    """Both sides of a street, every house a mystery, for the witch's party."""
    side = {c: "m" for c in (3, 5, 7, 9, 11, 13)}
    return lane(13, side, side)


WITCH_WOODS = {
    "key": "woods", "name": "Witch's Woods", "rules": {"spooky"},
    "sensors": HALLOWEEN_SENSORS, "halloween": True,
    "blurb": "Bonus levels for the bravest trick-or-treaters: the witch wants "
             "her candy counted, her woods have paths of their own, and her "
             "ghosts walk the streets.",
    "hints": [
        "candy() is how much candy is in the bag right now. Knock on every lit "
        "house first, then tell the witch:\n\nreport(candy())",
        "To follow a path, check before every step: east while east is open, "
        "else south:\n\nwhile not at_beacon():\n    if look(\"east\") != \"rock\":\n"
        "        east()\n    else:\n        south()",
        "Ghosts on the road can be coming either way. Before every square, wait "
        "while one is in the way:\n\nwhile look(\"east\") == \"ghost\":\n    wait()",
    ],
    "sites": [
        site("h11", "Candy Count",
             "The witch 🧙 wants to know exactly how much candy you get on this "
             "street, and every street gives a different amount. Knock on every "
             "door, then tell her with report(). candy() counts the bag for you:\n\n"
             "report(candy())",
             [candy_count(seed) for seed in range(6)],
             per_student=True,
             reference='for i in range(5):\n    east(2)\n    knock("north")\nreport(candy())\n',
             bonus={"kind": "computed"}, compact=4),
        site("h12", "Witch's Path",
             "A path winds down through the woods to the beacon 🛰, with houses "
             "along it. Everyone's path is different. Follow it, and knock on "
             "every lit door you pass (one house is haunted).",
             [{"map": witch_path(seed)} for seed in range(6)],
             per_student=True,
             reference='while not at_beacon():\n    if look("north") == "house":\n'
                       '        knock("north")\n    if look("east") != "rock":\n'
                       '        east()\n    else:\n        south()\n',
             bonus={"kind": "everywhere", "of": "path"}, compact=7),
        site("h13", "Ghost Walk",
             "Two ghosts walk up and down the road itself, coming straight at you "
             "or floating away. Wait whenever one is right in front of the rover, "
             "and knock on every lit door.",
             [ghost_walk(seed) for seed in range(6)],
             per_student=True,
             reference='for i in range(11):\n    while look("east") == "ghost":\n        wait()\n'
                       '    east()\n    if look("north") == "house":\n        knock("north")\n',
             bonus={"kind": "everywhere", "of": "street"}, compact=6),
        site("h14", "Witch's Party",
             "The witch's party! 🧙 Houses on both sides, every one a mystery, and "
             "3 of them haunted: new ones every run. Visit every lit house, then "
             "tell the witch how much candy you brought.",
             [{"map": party(), "haunts": 3, "answer": "lit"}],
             reference=VISIT + 'for i in range(6):\n    east(2)\n    visit("north")\n'
                       '    visit("south")\nreport(candy())\n',
             bonus={"kind": "def"}, compact=8),
    ]}
HALLOWEEN_ZONES = [TRICK_STREET, HAUNTED_HOLLOW, WITCH_WOODS]
HALLOWEEN_ORDER = [s["key"] for z in HALLOWEEN_ZONES for s in z["sites"]]
# Sites whose houses are picked afresh for every run: the server gives each
# run a seed of its own.
NIGHTLY = {"h10", "h14"}
GIFT_SQUARES.update({"h3": (1, 2), "h8": (1, 2)})
STAR_TIPS.update({
    "h1": {"compact": "Two lines: one east() with a number, then the knock."},
    "h2": {"compact": "A for loop that runs 5 times, with east(2) and the knock in it: 3 lines."},
    "h3": {"bonus": "🧩 Put the two knocks in a function:  def both():  then call both() "
                    "at every stop.",
           "compact": "A for loop that runs 4 times: east(3), then a knock each way."},
    "h4": {"compact": "A for loop with east(2) and an if inside it."},
    "h5": {"compact": "A for loop of 12 squares: wait while there's a ghost, then east(). "
                      "Then one knock."},
    "h6": {"compact": "Four drives repeat twice: east(7), south(), west(7), south()."},
    "h7": {"compact": "The while loop from the card, with east() and an if in it."},
    "h8": {"bonus": "🧩 One function for both sides:  def visit(way):  that checks "
                    "look(way) and knocks that way. Then visit(\"north\") and visit(\"south\").",
           "compact": "Two ifs, or one visit() function called twice."},
    "h9": {"compact": "A for loop: wait for ghosts, east(), then an if to knock."},
    "h10": {"compact": "A visit(way) function, then three while loops: east, south, west."},
    "h11": {"compact": "A for loop of 5 knocks, then report(candy())."},
    "h12": {"compact": "One while loop: knock if there's a house above, then east or else south."},
    "h13": {"compact": "A for loop: wait for ghosts, east(), then an if to knock."},
    "h14": {"compact": "visit(way), a for loop that visits both sides, then report(candy())."},
})


# ---- 🚀 Star Voyage: new levels for everyone ---------------------------------------
# A chapter that's open to every student wherever they are on the planet, so a
# class that has played everything else has somewhere new to go. It's off the
# main route (no site here is in SITE_ORDER), so it never holds anyone up.

# 🎨 Paint Planet: dots of paint laid out as a picture. Every dot the rover
# drives over turns into paint, so the picture appears as it goes.
PAINT_COLOURS = "roygbpkwnc"   # red orange yellow green blue purple pink white brown cyan


def picture(art, start=(0, 0)):
    """A Paint Planet map from a picture: every letter in `art` is a dot of
    paint in that colour, and '.' is bare ground. A square of ground goes
    round the picture, then rock. The rover starts at `start`, counted on that
    ground (0, 0 is its top left corner). "paint" says each dot's colour."""
    h, w = len(art), len(art[0])
    rows = [["."] * (w + 2) for _ in range(h + 2)]
    paint = [["."] * (w + 2) for _ in range(h + 2)]
    for r, line in enumerate(art):
        for c, ch in enumerate(line):
            if ch != ".":
                rows[r + 1][c + 1], paint[r + 1][c + 1] = "*", ch
    rows[start[0]][start[1]] = "S"
    wall = "#" * (w + 4)
    return {"map": [wall] + ["#" + "".join(r) + "#" for r in rows] + [wall],
            "paint": ["." * (w + 4)] + ["." + "".join(r) + "." for r in paint] + ["." * (w + 4)]}


def sweep(rows, width):
    """A snake over a picture from the corner above its top left: across, down
    one, back, down one. It paints any picture `rows` tall and `width` wide."""
    code = f"south()\nfor i in range({rows // 2}):\n    east({width})\n    south()\n    west({width})\n    south()\n"
    return code + (f"east({width})\n" if rows % 2 else "")


PAINT_PLANET = {
    "key": "paint", "name": "Paint Planet", "rules": set(), "sensors": ["look", "at_beacon"], "kids": True,
    "blurb": "Every dot the rover drives over turns into paint. Paint them all to finish the picture!",
    "new": {"icon": "🎨", "what": "Drive over a dot of paint and it paints the ground. Paint every dot "
                                 "and the picture is done.", "example": "east(6)"},
    "hints": [
        "Drive the rover over a dot 🎨 and that square turns into paint. Paint every dot to win. "
        "You can drive over bare ground too: it doesn't spoil the picture.",
        "Drive with the arrows first, then press 📋 Use as code. Your drive turns into code.",
        "A big picture? Drive in a snake: all the way across, down one, all the way back, down "
        "one. A for loop can do the snake for you:\n\nfor i in range(3):\n    east(5)\n    south()\n"
        "    west(5)\n    south()",
    ],
    "sites": [
        site("v1", "Rainbow Road",
             "Welcome to Paint Planet! 🎨 Drive over the dots and they turn into paint. "
             "Paint the whole rainbow:\n\neast(6)",
             [picture(["roygbp"], start=(1, 0))],
             reference="east(6)\n", compact=1),
        site("v2", "Big Blue Box",
             "Paint a blue box! Go right along the top, down the side, back along the "
             "bottom, and up the last side.",
             [picture(["bbbb", "b..b", "b..b", "bbbb"], start=(1, 0))],
             reference="east(4)\nsouth(3)\nwest(3)\nnorth(2)\n", compact=4),
        site("v3", "Smiley Face",
             "Two eyes and a big smile 😊. Paint every yellow dot. You can drive over the "
             "empty squares in between.",
             [picture([".y...y.", ".......", "y.....y", ".yyyyy."])],
             reference="south()\neast(6)\nsouth(2)\neast()\nsouth()\nwest(6)\nnorth()\n", compact=7),
        site("v4", "Love Heart",
             "A big red heart ❤️. Try a snake: all the way across, down one, all the way "
             "back, down one. Can a for loop do it?",
             [picture([".rr.rr.", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."])],
             reference=sweep(6, 7), compact=6),
        site("v5", "Rocket Ship",
             "Paint a rocket 🚀 with a blue window and orange flames!",
             [picture(["..r..", ".www.", ".wbw.", ".www.", ".www.", "rwwwr", "o.o.o"])],
             reference=sweep(7, 5), compact=7),
        site("v6", "Space Cat",
             "The last picture: a space cat 🐱 with green eyes and a pink nose. "
             "It's big, so a loop will save you lots of driving!",
             [picture(["n.....n", "nn...nn", "nnnnnnn", "ngnnngn", "nnnknnn", ".nnnnn.", "..w.w.."])],
             reference=sweep(7, 7), compact=7),
    ]}
for _s in PAINT_PLANET["sites"]:
    _s["stars_max"] = 1          # like a practice park: painting it is the star
STAR_TIPS.update({k: {"compact": "Paint every dot."} for k in ("v1", "v2", "v3", "v4", "v5", "v6")})



def trail_art(legs, colours):
    """A picture of the path some drives take from a start square, each
    drive painted the next colour in `colours`. Returns the art and where the
    start is in it, for picture(). The start isn't painted."""
    r = c = 0
    spots = []
    for k, (way, n) in enumerate(legs):
        dr, dc = DIRS[COMPASS[way]]
        for _ in range(n):
            r, c = r + dr, c + dc
            spots.append((r, c, colours[k % len(colours)]))
    top, left = min(min(r for r, c, _ in spots), 0), min(min(c for r, c, _ in spots), 0)
    h = max(max(r for r, c, _ in spots), 0) - top + 1
    w = max(max(c for r, c, _ in spots), 0) - left + 1
    art = [["."] * w for _ in range(h)]
    for r, c, colour in spots:
        art[r - top][c - left] = colour
    return ["".join(row) for row in art], (1 - top, 1 - left)


SPIRAL_ART, SPIRAL_START = trail_art([(way, n) for n in (2, 4, 6, 8) for way in
                                      (("east", "south") if n % 4 == 2 else ("west", "north"))], "cpkwcpkw")

PATTERN_STUDIO = {
    "key": "studio", "name": "Pattern Studio", "rules": set(), "sensors": ["look", "at_beacon"],
    "blurb": "Bigger pictures, made of patterns. A loop, a def or a number with a name paints them fast.",
    "hints": [
        "Look for the part of the picture that repeats. Paint it once, then put those lines in a for loop.",
        "A shape that comes again and again, like a heart? Teach the rover the shape:\n\n"
        "def heart():\n    south(2)\n    ...\n\nThen say heart() for each one.",
        "Things that grow, like a tower or a spiral: give the size a name, and make it bigger each time:"
        "\n\nn = 1\nfor i in range(5):\n    north(n)\n    n = n + 1",
    ],
    "sites": [
        site("v7", "Stripes",
             "Four stripes, with a gap between each one. Paint a stripe going right, drop down "
             "two, paint the next one coming back. That's a pattern a for loop can repeat!",
             [picture(["rrrrrrrr", "........", "wwwwwwww", "........", "rrrrrrrr", "........",
                       "wwwwwwww", "........"])],
             reference="south()\nfor i in range(2):\n    east(8)\n    south(2)\n    west(8)\n    south(2)\n",
             compact=6),
        site("v8", "Rainbow Flag",
             "A flag with every colour of the rainbow 🌈. It's 8 squares wide: give that number a "
             "name, like  wide = 8 , and use the name in your loop.",
             [picture(["rrrrrrrr", "oooooooo", "yyyyyyyy", "gggggggg", "bbbbbbbb", "pppppppp"])],
             reference="wide = 8\n" + sweep(6, 8).replace("(8)", "(wide)"),
             bonus={"kind": "variable"}, compact=7),
        site("v9", "Three Little Hearts",
             "Three hearts in a row ❤️❤️❤️. Teach the rover to paint one heart, ending above where "
             "the next one starts. Then say heart() three times, or in a loop.",
             [picture(["r.r.r.r.r.r.", "rrr.rrr.rrr.", ".r...r...r.."], start=(0, 1))],
             reference="def heart():\n    south(2)\n    east()\n    south()\n    north()\n    east()\n"
                       "    north(2)\n    east(2)\n\nfor i in range(3):\n    heart()\n",
             bonus={"kind": "def"}, compact=10),
        site("v10", "Rainbow Towers",
             "Five towers, each one taller than the last. Go up a tower, back down, and two "
             "squares right to the next. Let a number n grow by one each time:\n\n"
             "n = 1\nfor i in range(5):\n    north(n)\n    ...",
             [picture(["........b.", "......g.b.", "....y.g.b.", "..o.y.g.b.", "r.o.y.g.b."], start=(6, 1))],
             reference="n = 1\nfor i in range(5):\n    north(n)\n    south(n)\n    east(2)\n    n = n + 1\n",
             bonus={"kind": "variable"}, compact=6),
        site("v11", "Spiral Galaxy",
             "A galaxy 🌌 that spirals out from the middle, where the rover starts. Every two arms "
             "get two longer: east 2, south 2, west 4, north 4, east 6…",
             [picture(SPIRAL_ART, start=SPIRAL_START)],
             reference="n = 2\nfor i in range(2):\n    east(n)\n    south(n)\n    n = n + 2\n"
                       "    west(n)\n    north(n)\n    n = n + 2\n",
             bonus={"kind": "variable"}, compact=8),
        site("v12", "Ringed Planet",
             "The studio's biggest picture: a planet 🪐 with a golden ring. Paint all 59 dots! "
             "A snake in a loop gets you there.",
             [picture(["....ppp....", "..ppppppp..", ".ppppppppp.", "yyyyyyyyyyy", ".ppppppppp.",
                       "..ppppppp..", "....ppp...."])],
             reference=sweep(7, 11), compact=7),
    ]}
STAR_TIPS.update({
    "v7": {"compact": "south(), then a loop that runs 2 times: east(8), south(2), west(8), south(2)."},
    "v8": {"bonus": "Put  wide = 8  at the top, then write east(wide) and west(wide).",
           "compact": "wide = 8, south(), then a loop of 3 with four lines in it."},
    "v9": {"bonus": "Put the moves for one heart under  def heart():  and call heart().",
           "compact": "A def heart() of 7 lines, then a for loop that calls it 3 times."},
    "v10": {"bonus": "n = 1 at the top, north(n) and south(n) in the loop, and  n = n + 1  last.",
            "compact": "n = 1, then a loop of 5 with four lines in it."},
    "v11": {"bonus": "n = 2, then east(n), south(n), and make n two bigger before west(n) and north(n).",
            "compact": "n = 2, then a loop of 2 with six lines in it."},
    "v12": {"compact": "south(), then a loop of 3: east(11), south(), west(11), south(). Then one east(11)."},
})



# 🔍 Mystery Murals: pictures that are different for every student, so a
# program can't count squares off its own map: it has to look() for paint.
MURAL_SEEDS = range(6)


def rainbow(n, offset=0):
    return "".join("roygbp"[(k + offset) % 6] for k in range(n))


def mural_line(n):
    return picture([rainbow(n)], start=(1, 0))


def mural_tower(n):
    return picture([c for c in rainbow(n)], start=(n + 1, 1))


def mural_corner(a, b):
    art = [rainbow(a)] + ["." * (a - 1) + "b" for _ in range(b)]
    return picture(art, start=(1, 0))


def mural_stairs(widths):
    """Steps going down to the right, each `widths[k]` dots wide."""
    w = sum(widths)
    art, c = [], 0
    for k, width in enumerate(widths):
        row = ["."] * w
        for i in range(width):
            row[c + i] = "kyc"[k % 3]
        c += width - 1
        art.append("".join(row))
    return picture(art, start=(1, 0))


def mural_box(n):
    art = ["g" * n] + ["g" + "." * (n - 2) + "g" for _ in range(n - 2)] + ["g" * n]
    return picture(art, start=(1, 0))


def winding(seed, length=18, rows=7, cols=11):
    """A path that winds about without touching itself, so from any square
    on it the only paint next to the rover is the next square along. It
    starts on the left edge, just right of the rover."""
    rng = random.Random(f"winding {seed}")
    start = (rng.randrange(1, rows - 1), 0)

    def ok(path, spot):
        r, c = spot
        return 0 <= r < rows and 0 <= c < cols and spot not in path \
            and all(abs(r - pr) + abs(c - pc) > 1 for pr, pc in path[:-1])

    def grow(path):
        if len(path) == length:
            return path
        r, c = path[-1]
        steps = [(r + dr, c + dc) for dr, dc in DIRS]
        rng.shuffle(steps)
        for spot in steps:
            if ok(path, spot):
                found = grow(path + [spot])
                if found:
                    return found
        return None

    path = grow([start])
    art = [["."] * cols for _ in range(rows)]
    for k, (r, c) in enumerate(path):
        art[r][c] = "pkc"[k * 3 // length]
    return picture(["".join(row) for row in art], start=(start[0] + 1, 0))


FOLLOW = ('while True:\n    if look("east") == "paint":\n        east()\n'
          '    elif look("south") == "paint":\n        south()\n'
          '    elif look("west") == "paint":\n        west()\n    else:\n        north()\n')
MURAL = {"kind": "everywhere", "of": "mural"}
MYSTERY_MURALS = {
    "key": "murals", "name": "Mystery Murals", "rules": set(), "sensors": ["look", "at_beacon"],
    "blurb": "Everyone's picture is different! Count the dots on yours and it won't work on a "
             "friend's. Let the rover look for the paint instead.",
    "new": {"icon": "🔍", "what": 'look("east") says "paint" when there\'s a dot of paint '
                                 "next to the rover that way.", "example": 'look("east") == "paint"'},
    "hints": [
        'look("east") says "paint" when the square to the east has a dot on it. Once the rover '
        'has painted it, it says "ground".',
        "Keep going while there's paint:\n\nwhile look(\"east\") == \"paint\":\n    east()",
        "A picture that turns corners? Check every way, and go where the paint is:\n\n"
        "if look(\"east\") == \"paint\":\n    east()\nelif look(\"south\") == \"paint\":\n    south()",
    ],
    "sites": [
        site("v13", "Paint Trail",
             "A line of paint, and everybody's is a different length! Don't count: keep "
             "driving east while there's paint there.\n\n"
             'while look("east") == "paint":\n    east()',
             [mural_line(n) for n in (4, 6, 7, 9, 10, 12)], per_student=True,
             reference='while look("east") == "paint":\n    east()\n', bonus=MURAL, compact=2),
        site("v14", "Paint Tower",
             "A tower of paint going up. How tall? Yours isn't the same as your friend's. "
             'Look north for the paint.',
             [mural_tower(n) for n in (3, 4, 5, 6, 7, 8)], per_student=True,
             reference='while look("north") == "paint":\n    north()\n', bonus=MURAL, compact=2),
        site("v15", "Round the Corner",
             "This line goes east, then turns south. Two while loops: one for each way.",
             [mural_corner(a, b) for a, b in ((4, 3), (6, 2), (3, 5), (7, 4), (5, 5), (8, 3))], per_student=True,
             reference='while look("east") == "paint":\n    east()\nwhile look("south") == "paint":\n    south()\n',
             bonus=MURAL, compact=4),
        site("v16", "Mystery Box",
             "A box of paint, and nobody knows how big yours is! Go round it: east, south, "
             "west, then north, each one while there's paint.",
             [mural_box(n) for n in (3, 4, 5, 6, 7, 8)], per_student=True,
             reference="".join(f'while look("{w}") == "paint":\n    {w}()\n' for w in ("east", "south", "west", "north")),
             bonus=MURAL, compact=8),
        site("v17", "Paint Stairs",
             "Stairs of paint, every step a different size. At each square: if there's paint "
             "east, go east. If not, go south.\n\n"
             'while True:\n    if look("east") == "paint":\n        east()\n    else:\n        south()',
             [mural_stairs(w) for w in ((2, 3, 2, 4), (3, 1, 2, 3, 2), (4, 2, 3), (1, 3, 1, 3, 2), (2, 2, 2, 2, 2), (3, 4, 2, 2))],
             per_student=True,
             reference='while True:\n    if look("east") == "paint":\n        east()\n    else:\n        south()\n',
             bonus=MURAL, compact=5),
        site("v18", "The Winding Mural",
             "The last mystery: paint that winds all over, a different way for everyone. Check "
             "east, south, west and north, and go wherever the paint is.",
             [winding(seed) for seed in MURAL_SEEDS], per_student=True,
             reference=FOLLOW, bonus=MURAL, compact=9),
    ]}
STAR_TIPS.update({
    "v13": {"bonus": "Use the while loop from the card: it fits any length.", "compact": "The while loop from the card: 2 lines."},
    "v14": {"bonus": 'while look("north") == "paint": then north().', "compact": "One while loop: 2 lines."},
    "v15": {"bonus": "A while loop east, then a while loop south.", "compact": "Two while loops, 2 lines each."},
    "v16": {"bonus": "Four while loops: east, south, west, north.", "compact": "Four while loops, 2 lines each."},
    "v17": {"bonus": "The while True loop from the card, with if and else.", "compact": "The loop from the card: 5 lines."},
    "v18": {"bonus": "while True, then if, elif, elif and else: one for each way.",
            "compact": "while True, then if / elif / elif / else, each with its move: 9 lines."},
})


# 🦋 Picture Zoo: more pictures to paint by hand, for the youngest. Animals.
ZOO = (("v19", "Goldfish", "A goldfish 🐟 with a big white eye.",
        ["..ooo.o", ".oooooo", "owooooo", ".oooooo", "..ooo.o"]),
       ("v20", "Butterfly", "A purple butterfly 🦋 with a brown body down the middle.",
        ["pp...pp", "pppnppp", ".ppnpp.", "pppnppp", "pp...pp"]),
       ("v21", "Happy Frog", "A frog 🐸 with white eyes and a pink smile.",
        [".w...w.", "ggg.ggg", "ggggggg", "gkkkkkg", "ggggggg", "g.g.g.g"]),
       ("v22", "Night Owl", "An owl 🦉 with big yellow eyes and an orange beak.",
        ["n...n", "nnnnn", "nynyn", "nnonn", "nnnnn", ".n.n."]),
       ("v23", "Octopus", "An octopus 🐙 waving its legs.",
        ["..ppp..", ".ppppp.", ".pwpwp.", ".ppppp.", "p.p.p.p", "p.p.p.p"]),
       ("v24", "Dinosaur", "The biggest animal in the zoo: a dinosaur 🦕!",
        [".....ggg", ".....gwg", "g...gggg", "gg.gggg.", ".ggggg..", ".g...g.."]))
PICTURE_ZOO = {
    "key": "zoo", "name": "Picture Zoo", "rules": set(), "sensors": ["look", "at_beacon"], "kids": True,
    "blurb": "Paint the animals! Drive over every dot and the animal appears.",
    "hints": PAINT_PLANET["hints"],
    "sites": [site(key, name, brief + " Paint every dot. Try a snake: across, down one, back, down one.",
                   [picture(art)], reference=sweep(len(art), len(art[0])), compact=len(sweep(len(art), len(art[0])).splitlines()))
              for key, name, brief, art in ZOO]}
for _s in PICTURE_ZOO["sites"]:
    _s["stars_max"] = 1
STAR_TIPS.update({key: {"compact": "Paint every dot."} for key, *_ in ZOO})

VOYAGE_ZONES = [PAINT_PLANET, PICTURE_ZOO, PATTERN_STUDIO, MYSTERY_MURALS]
VOYAGE_ORDER = [s["key"] for z in VOYAGE_ZONES for s in z["sites"]]


# Levels the class draws for each other. They're ordinary sites, in a zone with
# no strange rules, added while the server runs. A student's drawing is the
# middle of the map: the rock wall round it comes with every level.
# Schools come right before the zone they get a class ready for, for everyone
# (easy mode or not). They aren't in SITE_ORDER, so they move nobody's save and
# never stand in the way: the way on from the zone before goes through them, and
# they open with the zone they're for.
def asks(ask, short, *steps, watch=None):
    """The coach for a report() level: see site()."""
    return {"ask": ask, "short": short, "steps": list(steps), "intro": "", "watch": watch}


def crater_field(n, seed):
    """Open ground with `n` craters, none of them touching."""
    rng, grid, spots = random.Random(seed), open_ground(7, 13), []
    grid[3][1] = "S"
    while len(spots) < n:
        r, c = rng.randrange(1, 6), rng.randrange(3, 12)
        if all(max(abs(r - a), abs(c - b)) > 1 for a, b in spots):
            spots.append((r, c))
            grid[r][c] = "O"
    return strings(grid)


RADIO_SCHOOL = {"key": "radio", "name": "Radio School", "rules": set(), "zi": 1, "typed": True, "before": "ice",
                "sensors": ["look", "at_beacon", "x", "y", "report"],
                "blurb": "Learn to send numbers to mission control with report().",
                "hints": [
                    "report(3) sends the number 3 by radio 📡. It doesn't move the "
                    "rover. Put your own number inside the brackets.",
                    "The numbers along the top of the map are called x. The square "
                    "under 5 is on x 5. The numbers down the side are called y.",
                    "How far? Where it stopped, take away where it started. From "
                    "x 2 to x 9 is 9 - 2 = 7 squares. The rover can work it out:\n\n"
                    "before = x()\neast(3)\nreport(x() - before)",
                ],
                "sites": [
                    site("r1", "Radio Check",
                         "📡 report() sends a number to mission control by radio. "
                         "report(3) sends the number 3. It doesn't move the rover.\n"
                         "Your job: send them the number 7.",
                         [{"map": ["#########", "#.......#", "#...S...#", "#.......#", "#########"],
                           "answer": 7}],
                         reference="report(7)\n",
                         coach=asks("Can you hear us? Send us the number 7!",
                                    "Nothing was sent. Type  report(7)  and press Transmit.",
                                    "We wanted a 7. Put 7 inside the brackets:  report(7)")),
                    site("r2", "Count the Craters",
                         "📡 Your job: count the black craters on your map, then send "
                         "that number to mission control. If you counted 2, you would "
                         "write report(2).",
                         [{"map": crater_field(n, n), "answer": n} for n in (4, 5, 6, 7)],
                         per_student=True,
                         coach=asks("How many craters are on your map?",
                                    "No number was sent. Write  report( )  with how many "
                                    "craters you counted inside the brackets.",
                                    "Count again. Put your finger on each crater so you "
                                    "don't miss one.",
                                    "Count one row at a time, from the top row to the "
                                    "bottom row, and add them up.")),
                    site("r3", "Which x?",
                         "📡 Your job: find which x the beacon 🛰 is on, then send that "
                         "number. Put your finger on the beacon and go straight up: the "
                         "number at the top of the map is its x.",
                         [{"map": ["#############", "#...........#",
                                   "#S" + "." * (n - 2) + "G" + "." * (11 - n) + "#",
                                   "#...........#", "#############"], "answer": n}
                          for n in (5, 6, 8, 10)],
                         per_student=True,
                         coach=asks("Which x is the beacon on?",
                                    "No number was sent. Write  report( )  with the beacon's "
                                    "x inside the brackets.",
                                    "Find the beacon 🛰 and go straight up to the numbers "
                                    "along the top. Which number is right above it?")),
                    site("r4", "How Far?",
                         "📡 Your job: find how many squares the rover has to drive to the "
                         "beacon 🛰, then send that number. Where it ends, take away where "
                         "it starts: from x 2 to x 9 is 9 - 2 = 7 squares.",
                         [{"map": ["###############", "#.............#",
                                   "#.." + "S" + "." * (n - 1) + "G" + "." * (10 - n) + "#",
                                   "#.............#", "###############"], "answer": n}
                          for n in (4, 6, 7, 8)],
                         per_student=True,
                         coach=asks("How many squares is it from the rover to the beacon?",
                                    "No number was sent. Write  report( )  with how many "
                                    "squares it is.",
                                    "Find the rover's x and the beacon's x along the top of "
                                    "the map. Then do: beacon's x take away rover's x.",
                                    "Don't count the square the rover is on. Count only the "
                                    "squares it drives onto, up to the beacon.")),
                    site("r5", "Ask the Rover",
                         "📡 The rover knows its own x! x() is the number of the column it's "
                         "on. Drive to the rock, then send x(). You don't type a number, so "
                         "you can't count wrong:\n\n"
                         "while look(\"east\") != \"rock\":\n    east()\nreport(x())",
                         [{"map": carve([("east", n)]), "answer": n + 1} for n in (4, 6, 7, 9)],
                         per_student=True,
                         reference="while look(\"east\") != \"rock\":\n    east()\nreport(x())\n",
                         coach=asks("Which x is the rover on at the end of the tunnel?",
                                    "No number was sent. Make  report(x())  the last line, and "
                                    "don't push it in.",
                                    "Drive all the way first. report(x()) goes last, at the very "
                                    "left, so it waits until the loop is done.",
                                    watch="x")),
                    site("r6", "Before and After",
                         "📡 Your job: how many squares does the rover drive? Remember x() "
                         "before, drive, then take it away:\n\n"
                         "before = x()\nwhile look(\"east\") != \"rock\":\n    east()\n"
                         "report(x() - before)",
                         [{"map": ["#" * (a + n + 2), "#" * a + "S" + "." * n + "#",
                                   "#" * (a + n + 2)], "answer": n}
                          for a, n in ((3, 4), (2, 6), (5, 7), (4, 5))],
                         per_student=True,
                         reference="before = x()\nwhile look(\"east\") != \"rock\":\n    east()\n"
                                   "report(x() - before)\n",
                         coach=asks("How many squares did the rover drive?",
                                    "No number was sent. Make  report(x() - before)  the last "
                                    "line, and don't push it in.",
                                    "Where it stopped, take away where it started.",
                                    "before = x()  has to come first, before the rover moves. "
                                    "Then drive, then  report(x() - before) .",
                                    watch="x")),
                ]}


def breezy(legs, wind):
    """A ledge with the wind clock on show."""
    return {"map": windy_ledge(legs), "dir": legs[0][0], "wind": wind, "forecast": True, "legs": legs}


BREEZY_PARK = {"key": "breezy", "name": "Breezy Park", "rules": {"wind"}, "zi": 2, "kids": True, "before": "wind",
               "sensors": ["look", "at_beacon"],
               "blurb": "Meet the wind! The wind clock shows when it will blow.",
               "hints": [
                   "Look at the wind clock 💨 on the map. Every move fills one dot. "
                   "When the last one fills, the wind blows!",
                   "The wind only pushes a rover that is driving. Press ⏳ wait on the "
                   "last dot, and the rover holds on.",
                   "Every move is one tick: one square, or one wait. Drive until only "
                   "the 💨 dot is left, wait once, then drive on.",
               ],
               "sites": [
                   site("w1", "First Breeze",
                        "Press ↓ 4 times. Watch the wind clock 💨 fill up! On the 4th "
                        "press the wind blows, and pushes the rover one square right, "
                        "onto the beacon 🛰.",
                        [{"map": ["#######", "#.S...#", "#.....#", "#.....#", "#.....#", "#..G..#",
                                  "#.....#", "#######"], "dir": 2, "wind": 4, "forecast": True}],
                        reference="south(4)\n"),
                   site("w2", "Blown Twice",
                        "This wind blows every 3 moves. Drive down 6 squares and let it "
                        "push you right twice, onto the beacon 🛰.",
                        [{"map": ["########", "#.S....#", "#......#", "#......#", "#......#", "#......#",
                                  "#......#", "#...G..#", "########"], "dir": 2, "wind": 3, "forecast": True}],
                        reference="south(6)\n"),
                   site("w3", "Hold On Tight",
                        "Careful: the wind can blow you into the craters! A rover that "
                        "waits can't be blown. Drive down 3, press ⏳ wait when only the 💨 "
                        "dot is left, then drive on to the beacon 🛰.",
                        [breezy([(2, 6)], 4)], reference="south(3)\nwait()\nsouth(3)\n"),
                   site("w4", "Two Gusts",
                        "A longer ledge, so the wind blows twice. Wait ⏳ each time only the "
                        "💨 dot is left.",
                        [breezy([(2, 8)], 4)], reference="south(3)\nwait()\nsouth(3)\nwait()\nsouth(2)\n"),
                   site("w5", "Quick Wind",
                        "This wind is quick: it blows every 3 moves. Drive 2, wait, drive 2, "
                        "wait. Your drive turns into a loop!",
                        [breezy([(2, 8)], 3)],
                        reference="for i in range(3):\n    south(2)\n    wait()\nsouth(2)\n"),
                   site("w6", "Windy Corner",
                        "The ledge turns a corner. The wind can push you off the end, so keep "
                        "watching the clock 💨, and wait ⏳ in time.",
                        [breezy([(2, 3), (1, 4)], 4)],
                        reference="south(3)\nwait()\neast(3)\nwait()\neast()\n"),
                   site("w7", "Free Ride",
                        "Now the wind is your friend! It blows the way you're going, so every "
                        "gust gives you one square for free. Drive right → to the beacon 🛰.",
                        [{"map": carve([("east", 10)]), "wind": 4, "forecast": True}],
                        reference="east(8)\n"),
                   site("w8", "Park Tour",
                        "The big one! Down, right, and down again to the beacon 🛰. Watch the "
                        "clock 💨 all the way.",
                        [breezy([(2, 3), (1, 3), (2, 5)], 4)],
                        reference="south(3)\nwait()\neast(3)\nwait()\nsouth(3)\nwait()\nsouth(2)\n"),
               ]}

KITE_SCHOOL = {"key": "kite", "name": "Kite School", "rules": {"wind"}, "zi": 2, "typed": True, "before": "wind",
               "sensors": ["look", "at_beacon", "x", "y", "report", "tick"],
               "blurb": "Write code that watches the wind for you, one small step at a time.",
               "hints": [
                   "The wind clock 💨 shows when the wind blows. wait() on the 💨 dot and "
                   "the rover holds on. Every square and every wait() is one tick.",
                   "tick() is the number of ticks so far. tick() % 5 counts 0, 1, 2, 3, 4 "
                   "and starts again. When it says 4, the next tick is the gust.",
                   "Check before every square, inside the loop:\n\n"
                   "for i in range(8):\n    if tick() % 5 == 4:\n        wait()\n    south()",
               ],
               "sites": [
                   site("w9", "Type the Wait",
                        "Now you write the code. The wind blows every 6 ticks, so drive 5, "
                        "wait for the gust to pass, and drive 5 more:\n\n"
                        "south(5)\nwait()\nsouth(5)",
                        [breezy([(2, 10)], 6)], reference="south(5)\nwait()\nsouth(5)\n",
                        bonus={"kind": "no_push"}, compact=3),
                   site("w10", "Wait in a Loop",
                        "The wind blows every 4 ticks: drive 3, wait, again and again. Put "
                        "them in a loop:\n\nfor i in range(4):\n    south(3)\n    wait()",
                        [breezy([(2, 12)], 4)], reference="for i in range(4):\n    south(3)\n    wait()\n",
                        bonus={"kind": "no_push"}, compact=3),
                   site("w11", "Read the Clock",
                        "tick() tells your code what time it is. The gust comes on tick 5. "
                        "So when tick() is 4, the gust is next: wait!\n\n"
                        "for i in range(7):\n    if tick() == 4:\n        wait()\n    south()",
                        [breezy([(2, 7)], 5)],
                        reference="for i in range(7):\n    if tick() == 4:\n        wait()\n    south()\n",
                        bonus={"kind": "no_push"}, compact=4),
                   site("w12", "Two Times to Wait",
                        "Now there are two gusts: on tick 5 and on tick 10. Wait when tick() "
                        "is 4, or when it is 9. Start from your last code and make the check:\n\n"
                        "if tick() == 4 or tick() == 9:",
                        [breezy([(2, 10)], 5)],
                        reference="for i in range(10):\n    if tick() == 4 or tick() == 9:\n"
                                  "        wait()\n    south()\n",
                        bonus={"kind": "no_push"}, compact=4),
                   site("w13", "The % Trick",
                        "Too many gusts to list! tick() % 5 counts 0 1 2 3 4, then starts "
                        "again at 0. Watch it next to the wind clock: it's 4 just before "
                        "every gust.\n\n"
                        "for i in range(14):\n    if tick() % 5 == 4:\n        wait()\n    south()",
                        [breezy([(2, 14)], 5)],
                        reference="for i in range(14):\n    if tick() % 5 == 4:\n        wait()\n    south()\n",
                        bonus={"kind": "no_push"}, compact=4),
                   site("w14", "Change the Number",
                        "This wind blows every 3 ticks, and the ledge is 12 squares. Use "
                        "your last code, with the numbers changed. The wind's number goes "
                        "after the % sign. One less goes after the == sign.",
                        [breezy([(2, 12)], 3)],
                        reference="for i in range(12):\n    if tick() % 3 == 2:\n        wait()\n    south()\n",
                        bonus={"kind": "no_push"}, compact=4),
                   site("w15", "Your Own Wind",
                        "Everyone's wind is different now! Count the dots on your wind clock "
                        "💨 to find your number. The ledge is 13 squares.",
                        [breezy([(2, 13)], n) for n in (3, 4, 6, 7)],
                        per_student=True, bonus={"kind": "no_push"}, compact=4),
                   site("w16", "Name Your Guard",
                        "Give your check a name with def, at the top. Then make a loop of 10, "
                        "with two lines inside: guard() and south(). guard() does the check, "
                        "so the loop stays short:\n\n"
                        "def guard():\n    if tick() % 5 == 4:\n        wait()",
                        [breezy([(2, 10)], 5)],
                        reference="def guard():\n    if tick() % 5 == 4:\n        wait()\n\n"
                                  "for i in range(10):\n    guard()\n    south()\n",
                        bonus={"kind": "def"}, compact=6),
                   site("w17", "Guard the Corner",
                        "Down 5, then right 4. Keep your guard() from the last level. You need "
                        "two loops now: one with south(), then this one with east():\n\n"
                        "for i in range(4):\n    guard()\n    east()",
                        [breezy([(2, 5), (1, 4)], 5)],
                        reference="def guard():\n    if tick() % 5 == 4:\n        wait()\n\n"
                                  "for i in range(5):\n    guard()\n    south()\n"
                                  "for i in range(4):\n    guard()\n    east()\n",
                        bonus={"kind": "def"}, compact=9),
                   site("w18", "Guard Dog",
                        "Your turn: down 4, right 3, down 5. The wind blows every 4 ticks, so "
                        "change the numbers in guard(). Use three loops.",
                        [breezy([(2, 4), (1, 3), (2, 5)], 4)],
                        reference="def guard():\n    if tick() % 4 == 3:\n        wait()\n\n"
                                  "for i in range(4):\n    guard()\n    south()\n"
                                  "for i in range(3):\n    guard()\n    east()\n"
                                  "for i in range(5):\n    guard()\n    south()\n",
                        bonus={"kind": "def"}, compact=12),
                   site("w19", "Listen for the Wind",
                        "📡 The wind clock is gone! Your job: find out which tick the first "
                        "gust blows on, then send that number to mission control.\n"
                        "1. Write south(8) and press Transmit.\n"
                        "2. Find the first 💨 in the list of what the rover did. The number "
                        "at the start of its line is the tick.\n"
                        "3. Under south(8), add a line:  report( )  with that number inside "
                        "the brackets. Transmit again.",
                        [{"map": ["########", "#.S....#"] + ["#......#"] * 8 + ["########"],
                          "dir": 2, "wind": n, "answer": n} for n in (3, 5, 6, 7)],
                        per_student=True, reference="while x() == 2:\n    south()\nreport(tick())\n",
                        bonus={"kind": "computed"}, compact=3,
                        coach=asks("Which tick does the first 💨 gust blow on?",
                                   "No number was sent. Under south(8), add  report( )  with the "
                                   "tick of the first 💨 inside the brackets.",
                                   "Look at the list of what the rover did. Find the first line "
                                   "with 💨. Which number does the line start with?",
                                   "Press ⏭ to go one step at a time, and watch the tick number "
                                   "at the top left. What does it say when the rover gets pushed?",
                                   "Let the rover find it: drive until it isn't on x 2 any more, "
                                   "then send the tick.\n\nwhile x() == 2:\n    south()\nreport(tick())",
                                   watch="listen")),
               ]}

MEMORY_LANE = {"key": "lane", "name": "Memory Lane", "rules": set(), "zi": 0, "kids": True,
               # Before 1B1, which is in the middle of a zone: listed after that zone.
               "before": "ice", "at": "1b1", "sensors": ["look", "at_beacon"],
               "blurb": "A rover's memory only holds a few lines. Loops fold a long drive up small.",
               "hints": [
                   "Say the drive out loud: \"east 2, south, east 2, south...\" The part you "
                   "say again and again is what goes inside the loop.",
                   "How many times? Count how often you said that part. That number goes in "
                   "range( ). How far? Count the squares the rover drives onto, not the one "
                   "it's standing on.",
                   "The lines in the loop are pushed in under the  for  line: click at the "
                   "start of the line and press Tab.\n\nfor i in range(4):\n    east(2)\n    south()",
               ],
               "sites": [
                   site("k1", "Memory Boxes",
                        "See the boxes 🧠 above the code? Each line of code fills one, and this "
                        "rover has 4. Drive to the beacon 🛰, and watch the boxes fill up.",
                        [{"map": corridor([("east", 3), ("south", 2), ("east", 2)]), "memory": 4}],
                        reference="east(3)\nsouth(2)\neast(2)\n"),
                   site("k2", "Fold It Up",
                        "Only 3 boxes 🧠 now! Drive down the steps: east, south, 3 times. That's 6 "
                        "moves, but press 📋 Use as code and a loop folds them up into 3 lines.",
                        [{"map": corridor(stairs([1] * 3)), "memory": 3}],
                        reference="for i in range(3):\n    east()\n    south()\n"),
                   site("k3", "Bigger Steps",
                        "Bigger steps, still 3 boxes 🧠. Drive east 2, south 1, all the way down. "
                        "Look how small the loop makes it!",
                        [{"map": corridor(stairs([2] * 4)), "memory": 3}],
                        reference="for i in range(4):\n    east(2)\n    south()\n"),
                   site("k4", "Snake in a Box",
                        "A snake this time: east 4, south 2, west 4, south 2, and then the same "
                        "again. The loop has 4 moves inside, so it fits in 5 boxes 🧠.",
                        [{"map": corridor([("east", 4), ("south", 2), ("west", 4), ("south", 2)] * 2), "memory": 5}],
                        reference="for i in range(2):\n    east(4)\n    south(2)\n    west(4)\n    south(2)\n"),
                   site("k5", "Type the Loop",
                        "Now you type it! Here's all the code. The two lines under  for  are pushed "
                        "in with Tab. Each one fills a box 🧠.\n\n"
                        "for i in range(3):\n    east(2)\n    south()",
                        [{"map": corridor(stairs([2] * 3)), "memory": 4}],
                        reference="for i in range(3):\n    east(2)\n    south()\n"),
                   site("k6", "How Many Times?",
                        "The same steps, but more of them. Keep your code and change one number: "
                        "how many steps are there now? That number goes in range( ).",
                        [{"map": corridor(stairs([2] * 5)), "memory": 4}],
                        reference="for i in range(5):\n    east(2)\n    south()\n"),
                   site("k7", "Wide Steps",
                        "4 wide steps. Change the number in east( ) too. Count only the squares the "
                        "rover drives onto, not the one it's standing on.",
                        [{"map": corridor(stairs([3] * 4)), "memory": 4}],
                        reference="for i in range(4):\n    east(3)\n    south()\n"),
                   site("k8", "Down First",
                        "These steps start with south! Say it out loud: south 2, east 1, south 2, "
                        "east 1. Put those two moves in the loop, 4 times.",
                        [{"map": corridor([("south", 2), ("east", 1)] * 4), "memory": 4}],
                        reference="for i in range(4):\n    south(2)\n    east()\n"),
                   site("k9", "One More Line",
                        "3 steps, then a long straight bit. After the loop, add one more line that is "
                        "NOT pushed in. It runs once, when the loop is done:\n\n"
                        "for i in range(3):\n    east(2)\n    south()\neast(4)",
                        [{"map": corridor(stairs([2] * 3) + [("east", 4)]), "memory": 5}],
                        reference="for i in range(3):\n    east(2)\n    south()\neast(4)\n"),
                   site("k10", "Four Moves",
                        "The snake again, but you type it. It goes east 3, south 2, west 3, south 2, "
                        "and does that 2 times. All 4 moves go in the loop:\n\n"
                        "for i in range(2):\n    east(3)\n    south(2)\n    west(3)",
                        [{"map": corridor([("east", 3), ("south", 2), ("west", 3), ("south", 2)] * 2), "memory": 6}],
                        reference="for i in range(2):\n    east(3)\n    south(2)\n    west(3)\n    south(2)\n"),
                   site("k11", "Snake Tail",
                        "Almost the same snake, 2 times, but 5 squares wide and with a tail: one more "
                        "drive east at the very end. Change your numbers, then add the last line, not "
                        "pushed in.",
                        [{"map": corridor([("east", 5), ("south", 2), ("west", 5), ("south", 2)] * 2 + [("east", 5)]),
                          "memory": 7}],
                        reference="for i in range(2):\n    east(5)\n    south(2)\n    west(5)\n    south(2)\neast(5)\n"),
               ]}
for _s in MEMORY_LANE["sites"][4:]:   # the first four are driven by hand, the rest are typed
    _s["typed"] = True

SCHOOLS = [MEMORY_LANE, RADIO_SCHOOL, BREEZY_PARK, KITE_SCHOOL]
SCHOOL_ORDER = [s["key"] for z in SCHOOLS for s in z["sites"]]
for _z in (MEMORY_LANE, RADIO_SCHOOL, BREEZY_PARK):   # easy, so the mission is the star
    for _s in _z["sites"]:
        _s["stars_max"] = 1
STAR_TIPS.update({k: {"compact": "Take out any lines you don't need."} for k in SCHOOL_ORDER})
STAR_TIPS.update({
    "w9": {"compact": "The card's three lines are all it takes."},
    "w10": {"compact": "A for loop with south(3) and wait() inside: 3 lines."},
    "w15": {"compact": "One loop of 13 with the check and south() inside: 4 lines."},
    "w17": {"compact": "3 lines for guard(), then two loops of 3 lines."},
    "w18": {"compact": "3 lines for guard(), then three loops of 3 lines."},
    "w19": {"compact": "Let a while loop drive south until the push moves the rover off "
                       "its column, then report the tick."},
})


# ---- 📖 Lessons -------------------------------------------------------------
# Before a level first asks a student to write a new piece of code, a few
# small levels show what each part of it does. The code is already in the box
# (`start`): the student presses Transmit and watches, or watches and then
# changes one thing. A lesson leads into the level in its "at": the first of
# those that's on the class's route (the practice parks are only on it in easy
# mode). Like Memory Lane, nothing on the main route moves.

def lesson(key, name, brief, legs, start, answer=None, fix=None):
    """One lesson level. With no `answer` the start code already wins: it's
    there to be watched. `legs` is a corridor's legs, or a drawn map. `fix`
    is what a miss says to do: the one change, not the usual advice."""
    drawn = isinstance(legs[0], str)
    s = site(key, name, brief, [{"map": legs if drawn else corridor(legs)}],
             reference=answer or start)
    s.update(start=start, watch=answer is None, stars_max=1, fix=fix)
    return s


LOOP_LESSONS = {
    "key": "loopy", "zi": 0, "name": "Loop Lessons", "at": ["p8", "1b"], "sensors": [],
    "blurb": "What every part of  for i in range(3):  does, one part at a time.",
    "hints": [
        "Press Transmit ▶ first and just watch. The 🔁 over the map counts each time "
        "the loop goes round.",
        "The number in range( ) is how many times. Count the squares on the map.",
        "Lines pushed in under  for  go round again and again. A line that is NOT "
        "pushed in runs once, after the loop.",
    ],
    "sites": [
        lesson("lo1", "Watch a Loop",
               "This is a for loop. It does the line pushed in under it again and again. "
               "Press Transmit ▶ and watch: east() happens 5 times, because of the 5 in  "
               "range(5). The 🔁 over the map counts each time round.",
               [("east", 5)], "for i in range(5):\n    east()\n"),
        lesson("lo2", "How Many Times?",
               "The number in  range( )  says how many times. Press Transmit ▶: the rover "
               "goes round 3 times and stops too soon. Count the squares to the beacon 🛰. "
               "Then change the 3 to that number.",
               [("east", 7)], "for i in range(3):\n    east()\n", "for i in range(7):\n    east()\n"),
        lesson("lo3", "Two Lines Inside",
               "Now two lines are pushed in. Each time round, the rover does both, in order: "
               "east, then south. Then east, south again. Press Transmit ▶ and say it out "
               "loud as it goes.",
               stairs([1] * 4), "for i in range(4):\n    east()\n    south()\n"),
        lesson("lo4", "Push It In",
               "Only lines pushed in under  for  go round again. Here  south()  is NOT pushed "
               "in, so it runs just once, after the loop. Press Transmit ▶ and watch. Then "
               "click just before the s of south() and press Tab to push it in.",
               stairs([1] * 3), "for i in range(3):\n    east()\nsouth()\n",
               "for i in range(3):\n    east()\n    south()\n"),
        lesson("lo5", "Once at the End",
               "Now the other way round!  east(3)  should happen once, at the end, but it is "
               "pushed in, so it runs every time. Press Transmit ▶ and watch it go much too far. "
               "Then click on the east(3) line, hold Shift and press Tab, so it lines up with for.",
               ["###############", "#S............#", "#.............#", "#.............#",
                "#......G......#", "###############"], "for i in range(3):\n    east()\n    south()\n    east(3)\n",
               "for i in range(3):\n    east()\n    south()\neast(3)\n"),
        lesson("lo6", "The Words in a Loop",
               "Every loop starts the same way.  for ... in range(3)  means \"do this 3 times\". "
               "i counts the times for the rover: you never need to change it. The  :  at the "
               "end means \"the lines pushed in under me are mine\". This one forgot its  :  "
               "so press Transmit ▶ and read what the rover says. Then add the  :  at the end "
               "of line 1 (hold Shift and press ;).",
               stairs([2] * 3), "for i in range(3)\n    east(2)\n    south()\n",
               "for i in range(3):\n    east(2)\n    south()\n"),
    ]}

LOOK_LESSONS = {
    "key": "looky", "zi": 0, "name": "Look Lessons", "at": ["p39", "1c"], "sensors": ["look", "at_beacon"],
    "blurb": "look(), while, != and not: what each one does, one at a time.",
    "hints": [
        "look(\"east\") is the rover's eye: it says what's on the very next square east, "
        "like \"ground\" or \"rock\".",
        "while keeps going round as long as its check is true. != means \"is not\".",
        "Words like \"rock\" need a \" at both ends.",
    ],
    "sites": [
        lesson("lk1", "What's Next to Me?",
               "look(\"east\")  tells the rover what is on the square right next to it, to the "
               "east.  print( )  writes the answer in the list on the right. Press Transmit ▶ "
               "and read the list: \"ground\" at the start, and \"rock\" at the end.",
               [("east", 3)], 'print(look("east"))\neast(3)\nprint(look("east"))\n'),
        lesson("lk2", "Keep Going While",
               "while is a loop too. It keeps going round as long as its check is true.  !=  "
               "means \"is not\". So this says: while the next square east is not rock, drive "
               "east. Press Transmit ▶. It stops by itself at the rock, and you never counted!",
               [("east", 6)], 'while look("east") != "rock":\n    east()\n'),
        lesson("lk3", "Look Down",
               "This beacon 🛰 is down. Press Transmit ▶: the rover doesn't move at all, because "
               "the square east is already rock! Change both words  east  to  south  and try "
               "again.",
               [("south", 5)], 'while look("east") != "rock":\n    east()\n',
               'while look("south") != "rock":\n    south()\n'),
        lesson("lk4", "Words Need Quotes",
               "\"rock\" is a word, so it needs a  \"  at both ends. Without them, the rover "
               "thinks rock is a command it doesn't know. Press Transmit ▶ to see, then put a  "
               "\"  before and after rock.",
               [("east", 4)], 'while look("east") != rock:\n    east()\n',
               'while look("east") != "rock":\n    east()\n'),
        lesson("lk5", "Are We There Yet?",
               "at_beacon()  is True when the rover is on the beacon 🛰.  not  flips it round. "
               "So this says: while the rover is not on the beacon, drive east. Press "
               "Transmit ▶ and watch it stop right on the beacon.",
               [("east", 5)], "while not at_beacon():\n    east()\n"),
    ]}

LOOP_IN_LOOP_LESSONS = {
    "key": "nesty", "zi": 0, "name": "Loops in Loops", "at": ["1c"], "sensors": ["look", "at_beacon"],
    "blurb": "A loop can go inside another loop.",
    "hints": [
        "The while loop is pushed in under for, so the whole while loop runs each time "
        "the for loop goes round.",
        "Count the steps on the map: that number goes in range( ).",
    ],
    "sites": [
        lesson("ne1", "A Loop Inside",
               "A loop can go inside another loop! The for loop goes round 3 times. Each time, "
               "the while loop inside drives east until rock, then  south()  goes down one. "
               "Press Transmit ▶ and watch the steps: short, long, then middle.",
               stairs([2, 4, 3]),
               'for i in range(3):\n    while look("east") != "rock":\n        east()\n    south()\n'),
        lesson("ne2", "How Many Steps?",
               "Same code, more steps, and every step is a different size. The while loop "
               "finds each size by itself. You only change one number: how many steps are "
               "there? Press Transmit ▶ first and watch where it stops.",
               stairs([3, 1, 2, 4, 2]),
               'for i in range(3):\n    while look("east") != "rock":\n        east()\n    south()\n',
               'for i in range(5):\n    while look("east") != "rock":\n        east()\n    south()\n'),
    ]}

IF_LESSONS = {
    "key": "iffy", "zi": 0, "name": "If Lessons", "at": ["p47", "w9"], "sensors": ["look", "at_beacon"],
    "blurb": "if, else and ==: the rover checks first, then picks one way.",
    "hints": [
        "if asks a question. == means \"is the same as\".",
        "When the answer is yes, the lines under if run. When it's no, the lines under "
        "else run. Never both.",
    ],
    "sites": [
        lesson("if1", "Check First",
               "if  asks a question.  ==  means \"is the same as\". When the answer is yes, the "
               "line pushed in under  if  runs. When it's no, the line under  else  runs "
               "instead. Only one of them ever happens! Press Transmit ▶: is the square north "
               "a crater ⚫?",
               ["#####", "##O##", "##S##", "##.##", "##G##", "#####"],
               'if look("north") == "crater":\n    south(2)\nelse:\n    north(2)\n'),
        lesson("if2", "The Other Map",
               "The same code, but now the crater ⚫ is down here and the beacon 🛰 is up. Press "
               "Transmit ▶: this time the answer is no, so the line under  else  runs. The "
               "code checked first, so it works both ways!",
               ["#####", "##G##", "##.##", "##S##", "##O##", "#####"],
               'if look("north") == "crater":\n    south(2)\nelse:\n    north(2)\n'),
        lesson("if3", "Fix the Else",
               "Press Transmit ▶ and watch where the rover goes. Is the square east a crater ⚫? "
               "No! So the line under  else  runs, and it drives the wrong way. Change  west  "
               "under  else  to  east.",
               ["#######", "#OS..G#", "#######"],
               'if look("east") == "crater":\n    west(3)\nelse:\n    west(3)\n',
               'if look("east") == "crater":\n    west(3)\nelse:\n    east(3)\n'),
    ]}

TRICK_LESSONS = {
    "key": "tricky", "zi": 0, "name": "Trick Lessons", "at": ["p52", "w9"], "sensors": ["look", "at_beacon"],
    "blurb": "def teaches the rover a trick. Then one line does the whole trick.",
    "hints": [
        "def only teaches the trick. To do it, write its name with brackets, like  step()",
        "Each  step()  does the whole trick once.",
    ],
    "sites": [
        lesson("de1", "Teaching Isn't Doing",
               "def  teaches the rover a trick called step. The lines pushed in under it are "
               "the trick. But teaching isn't doing! Press Transmit ▶: nothing happens. Then "
               "add a new line at the bottom, NOT pushed in:  step()  It tells the rover: do "
               "the trick now.",
               stairs([1]), "def step():\n    east()\n    south()\n",
               "def step():\n    east()\n    south()\n\nstep()\n"),
        lesson("de2", "Do It Again",
               "Each  step()  does the whole trick once: east, then south. There are 3 stairs "
               "here, so one step() isn't enough. Press Transmit ▶ and watch, then add more  "
               "step()  lines at the bottom.",
               stairs([1] * 3), "def step():\n    east()\n    south()\n\nstep()\n",
               "def step():\n    east()\n    south()\n\nstep()\nstep()\nstep()\n"),
        lesson("de3", "Change the Trick",
               "These stairs are 2 wide. Change  east()  inside the trick to  east(2). You "
               "change it in one place, and every step() changes with it!",
               stairs([2] * 3), "def step():\n    east()\n    south()\n\nstep()\nstep()\nstep()\n",
               "def step():\n    east(2)\n    south()\n\nstep()\nstep()\nstep()\n"),
    ]}

NAME_LESSONS = {
    "key": "namey", "zi": 0, "name": "Name Lessons", "at": ["p58", "r1"], "sensors": ["look", "at_beacon"],
    "blurb": "Give a number a name, and change it in one place.",
    "hints": [
        "size = 3  gives the number 3 a name. Every line that says size means 3.",
        "n = n + 1  means: the new n is the old n, plus 1.",
    ],
    "sites": [
        lesson("va1", "A Name for a Number",
               "size = 3  gives the number 3 a name. Now everywhere the code says  size, the "
               "rover reads 3. Press Transmit ▶ and watch: east 3, then south 3.",
               [("east", 3), ("south", 3)], "size = 3\neast(size)\nsouth(size)\n"),
        lesson("va2", "Change It Once",
               "This field is bigger: 5 squares each way. Change only the 3 in  size = 3. All "
               "three lines that say size change with it!",
               [("east", 5), ("south", 5), ("west", 5)], "size = 3\neast(size)\nsouth(size)\nwest(size)\n",
               "size = 5\neast(size)\nsouth(size)\nwest(size)\n"),
        lesson("va3", "Watch It Grow",
               "n = n + 1  means: the new n is the old n, plus 1. So each time the loop goes "
               "round, n gets bigger: 1, then 2, then 3. Press Transmit ▶ and watch each step "
               "get wider.",
               stairs([1, 2, 3]), "n = 1\nfor i in range(3):\n    east(n)\n    south()\n    n = n + 1\n"),
        lesson("va4", "Start Bigger",
               "These steps are 2 wide, then 3, then 4. Press Transmit ▶: the first step is "
               "too short. Change only  n = 1  so n starts at the right number.",
               stairs([2, 3, 4]), "n = 1\nfor i in range(3):\n    east(n)\n    south()\n    n = n + 1\n",
               "n = 2\nfor i in range(3):\n    east(n)\n    south()\n    n = n + 1\n"),
    ]}

NUMBER_TRICK_LESSONS = {
    "key": "argy", "zi": 2, "name": "Tricks with a Number", "at": ["3b"], "sensors": ["look", "at_beacon"],
    "blurb": "A trick can take a number in its brackets.",
    "hints": [
        "def hop(n):  makes a trick that takes a number. Inside it, n is that number.",
        "hop(4)  makes n be 4 for that one time.",
    ],
    "sites": [
        lesson("ar1", "A Trick Gets a Number",
               "A trick can take a number!  def hop(n):  means: when you use hop, put a number "
               "in the brackets, and call it n. So  hop(2)  makes n be 2, and east(n) drives 2. "
               "hop(4)  makes it 4. Press Transmit ▶ and watch.",
               stairs([2, 4, 1]), "def hop(n):\n    east(n)\n    south()\n\nhop(2)\nhop(4)\nhop(1)\n"),
        lesson("ar2", "Your Numbers",
               "New stairs: 3 wide, then 1, then 5. Press Transmit ▶ and watch it go wrong. "
               "Don't touch the trick! Only change the numbers in the last three lines.",
               stairs([3, 1, 5]), "def hop(n):\n    east(n)\n    south()\n\nhop(2)\nhop(4)\nhop(1)\n",
               "def hop(n):\n    east(n)\n    south()\n\nhop(3)\nhop(1)\nhop(5)\n"),
        lesson("ar3", "A Loop in a Trick",
               "n can go anywhere a number goes, even in  range(n). Then the loop inside the "
               "trick goes round n times.  go_south(3)  drives south 3 times. Press Transmit ▶ "
               "and watch.",
               [("south", 3), ("east", 2), ("south", 4)],
               "def go_south(n):\n    for i in range(n):\n        south()\n\ngo_south(3)\neast(2)\ngo_south(4)\n"),
    ]}

COMPARE_LESSONS = {
    "key": "comp", "zi": 3, "name": "Bigger and Smaller", "at": ["4c"], "sensors": ["look", "at_beacon", "x", "y", "samples_left"],
    "blurb": "> means bigger than, < means smaller than.",
    "hints": [
        ">  means \"is bigger than\".  <  means \"is smaller than\". The open side faces the "
        "bigger number.",
        "x()  is the column the rover is on. The numbers along the top of the map are the "
        "columns.",
    ],
    "sites": [
        lesson("cm1", "Bigger Than",
               ">  means \"is bigger than\".  n > 0  asks: is n bigger than 0? Each time round, "
               "the rover drives east and n gets 1 smaller: 5, 4, 3, 2, 1, 0. At 0 the answer "
               "is no, so the loop stops. Press Transmit ▶ and watch.",
               [("east", 5)], "n = 5\nwhile n > 0:\n    east()\n    n = n - 1\n"),
        lesson("cm2", "Smaller Than",
               "<  means \"is smaller than\". x() is the column the rover is on. Press "
               "Transmit ▶: it drives while x() is smaller than 6, so it stops on column 6. "
               "Which column is the beacon 🛰 on? Change the 6 to that number.",
               [("east", 7)], "while x() < 6:\n    east()\n", "while x() < 8:\n    east()\n"),
        lesson("cm3", "Samples Left",
               "samples_left()  says how many samples 🧪 are still out on the ground. While "
               "it's bigger than 0, there are more to get, so keep driving. Press Transmit ▶ "
               "and watch it stop after the last one.",
               ["#######", "#S****#", "#######"], "while samples_left() > 0:\n    east()\n"),
    ]}

ELIF_LESSONS = {
    "key": "elfy", "zi": 6, "name": "More Questions", "at": ["7c"],
    "sensors": ["look", "at_beacon", "x", "y", "samples_left", "beacon_x", "beacon_y"],
    "blurb": "elif asks another question, return hands an answer back, and True is always true.",
    "hints": [
        "elif  means \"else, if\": when the first answer is no, ask the next question.",
        "return  hands an answer back to the line that used the trick.",
    ],
    "sites": [
        lesson("el1", "Ask Another",
               "elif  means \"else, if\". When the first answer is no, it asks another question. "
               "Each time round, the rover asks: is east open? If not: is south open? Only one "
               "line runs. Press Transmit ▶ and watch it find the way.",
               [("east", 3), ("south", 2), ("east", 2), ("south", 3), ("east", 1)],
               'while not at_beacon():\n    if look("east") != "rock":\n        east()\n'
               '    elif look("south") != "rock":\n        south()\n'),
        lesson("el2", "Up Instead",
               "This path goes east and UP. Press Transmit ▶: the rover gets stuck, because "
               "it only asks about east and south. Change both words  south  to  north.",
               ["########", "######G#", "######.#", "###....#", "###.####", "#S..####", "########"],
               'while not at_beacon():\n    if look("east") != "rock":\n        east()\n'
               '    elif look("south") != "rock":\n        south()\n',
               'while not at_beacon():\n    if look("east") != "rock":\n        east()\n'
               '    elif look("north") != "rock":\n        north()\n'),
        lesson("el3", "Hand It Back",
               "return  hands an answer back to the line that used the trick.  open_way(\"east\")  "
               "looks east and hands back True if it isn't rock. So  if open_way(\"east\"):  "
               "means: if east is open. Press Transmit ▶ and watch.",
               [("east", 2), ("south", 2), ("east", 3), ("south", 1)],
               'def open_way(way):\n    return look(way) != "rock"\n\nwhile not at_beacon():\n'
               '    if open_way("east"):\n        east()\n    elif open_way("south"):\n        south()\n'),
        lesson("el4", "Forever",
               "True  is always true, so  while True:  goes round forever. That's fine: the run "
               "ends when the rover reaches the beacon 🛰. Press Transmit ▶ and watch.",
               [("east", 2), ("south", 2), ("east", 2), ("south", 2)],
               'while True:\n    if look("east") != "rock":\n        east()\n    else:\n        south()\n'),
    ]}

I_LESSONS = {
    "key": "eye", "zi": 14, "name": "The Loop's i", "at": ["15c"], "sensors": ["look", "at_beacon"],
    "blurb": "i counts the times round a loop: 0, 1, 2, 3...",
    "hints": [
        "i starts at 0, not 1. The first time round it is 0.",
        "east(i)  drives i squares, so it goes further each time.",
    ],
    "sites": [
        lesson("i1", "Watch i Count",
               "i  counts the times round the loop. The first time it is 0, then 1, then 2, "
               "then 3. It starts at 0, not 1! Press Transmit ▶ and read the list on the "
               "right.",
               [("east", 4)], "for i in range(4):\n    print(i)\n    east()\n"),
        lesson("i2", "Steps That Grow",
               "east(i)  drives i squares, so each step is wider: 0, then 1, 2, 3. Press "
               "Transmit ▶ and watch.",
               stairs([0, 1, 2, 3]), "for i in range(4):\n    east(i)\n    south()\n"),
        lesson("i3", "Start at 1",
               "These steps are 1, 2, 3 and 4 wide. But i starts at 0! Press Transmit ▶ and "
               "watch the first step. Then change  east(i)  to  east(i + 1).",
               stairs([1, 2, 3, 4]), "for i in range(4):\n    east(i)\n    south()\n",
               "for i in range(4):\n    east(i + 1)\n    south()\n"),
    ]}

LESSONS = [LOOP_LESSONS, LOOK_LESSONS, LOOP_IN_LOOP_LESSONS, IF_LESSONS, TRICK_LESSONS,
           NAME_LESSONS, NUMBER_TRICK_LESSONS, COMPARE_LESSONS, ELIF_LESSONS, I_LESSONS]
LESSON_ORDER = [s["key"] for z in LESSONS for s in z["sites"]]
for _z in LESSONS:
    _z.update(lesson=True, rules=set())
STAR_TIPS.update({k: {"compact": "Take out any lines you don't need."} for k in LESSON_ORDER})
# What a miss on a "change one thing" lesson says: that one change again.
LESSON_FIXES = {
    "lo2": "Count the squares from the rover to the beacon 🛰. Put that number in  range( )  where the 3 is.",
    "lo4": "Click just before the s of  south()  and press Tab, so it's pushed in under for.",
    "lo5": "Click on the  east(3)  line, hold Shift and press Tab. Then it lines up with for, and runs once at the end.",
    "lk3": "Change both words  east  to  south: the one in look( ), and the one on the line under it.",
    "ne2": "Count the steps on the map. Put that number in  range( )  where the 3 is.",
    "if3": "Change  west  to  east  on the line under  else.",
    "de1": "Add  step()  on a new line at the very bottom, NOT pushed in.",
    "de2": "There are 3 stairs, so add  step()  lines at the bottom until there are 3.",
    "de3": "Inside the trick, change  east()  to  east(2).",
    "va2": "Change  size = 3  to  size = 5.",
    "va4": "The first step is 2 wide, so n should start at 2. Change  n = 1  to  n = 2.",
    "ar2": "Count each stair on the map, top to bottom. Put those numbers in the three  hop( )  lines.",
    "cm2": "Look at the numbers along the top of the map: which column is the beacon 🛰 on? Put it where the 6 is.",
    "el2": "Change both words  south  to  north: the one on the elif line, and the one under it.",
    "i3": "Change  east(i)  to  east(i + 1).",
}
for _z in LESSONS:
    for _s in _z["sites"]:
        _s["fix"] = LESSON_FIXES.get(_s["key"])


def lesson_at(zone, easy):
    """The level a lesson (or Memory Lane) leads into on this class's route:
    the first of its "at" that's on it. The practice parks are only on an
    easy class's route."""
    at = zone.get("at")
    if not isinstance(at, list):
        return at
    return next((k for k in at if easy or k not in PRACTICE_ORDER), None)


def lessons_at(key, easy):
    """The lessons that lead into level `key`, in order."""
    return [z for z in LESSONS if lesson_at(z, easy) == key]


def schools_for(zone):
    """The schools that come right before a zone of the main route."""
    return [z for z in SCHOOLS if z["before"] == zone["key"]]


def road():
    """The main route's zones with the schools in their places."""
    return [z for zone in ZONES for z in schools_for(zone) + [zone]]


def zone_after(zone, easy=False):
    """Where the main route goes on from a zone. Memory Lane and the lessons
    lead back to the level they're for, and nothing but that level's way in
    leads to them."""
    if zone.get("at"):
        at = lesson_at(zone, easy)
        return at and find_site(at)[1]
    route = [z for z in road() if not z.get("at")]
    return next(iter(route[route.index(zone) + 1:]), None)


def saw(s, run):
    """What a run on a report() level showed, in a sentence: the reading, and
    the student does the sum. "" when there's nothing to say."""
    watch, frames = (s.get("coach") or {}).get("watch"), run["frames"]
    if watch == "x":
        start, stop = frames[0]["c"], frames[-1]["c"]
        return (f"The rover started on x {start} and stopped on x {stop}." if start != stop
                else "The rover is still where it started. Make it drive east first.")
    if watch in ("gusts", "listen"):
        ticks = [f["t"] for f in frames if f.get("e") == "gust"]
        if not ticks:
            return "No 💨 push yet. Drive further, so the wind has time to blow."
        if watch == "listen":   # the tick is the answer, so they find it
            return "The wind blew! Find the first 💨 in the list of what the rover did."
        if len(ticks) == 1:
            return f"The wind 💨 pushed the rover on tick {ticks[0]}."
        return f"The wind 💨 pushed the rover on tick {ticks[0]}, and then on tick {ticks[1]}."
    if watch == "wait":
        for a, b in zip(frames, frames[1:]):
            if b.get("e") == "wait" and b["b"] > a["b"]:
                return f"On the wait(), the 🔋 battery went from {a['b']} to {b['b']}."
        return "No wait() in the sun yet. Drive onto the bright ground, then wait()."
    return ""


WORKSHOP = {"key": "workshop", "name": "Class Workshop", "rules": set(), "zi": 3,
            "blurb": "Levels made by your class.", "hints": [], "sites": []}
CLASS_LEVELS = {}
MAKER_ROWS, MAKER_COLS, MAKER_SAMPLES = 8, 12, 12


def class_map(rows):
    """A drawing as a playable map, or None and what's still needed."""
    if not (isinstance(rows, list) and len(rows) == MAKER_ROWS
            and all(isinstance(r, str) and len(r) == MAKER_COLS and set(r) <= set(".#O*GS") for r in rows)):
        return None, "That drawing didn't arrive properly. Try again."
    tiles = "".join(rows)
    if tiles.count("S") != 1:
        return None, "Your level needs one 🚙 start."
    if tiles.count("G") > 1:
        return None, "One 🛰 beacon is enough."
    if not (tiles.count("G") or tiles.count("*")):
        return None, "Your level needs a 🛰 beacon or a 🧪 sample to reach."
    if tiles.count("*") > MAKER_SAMPLES:
        return None, f"{MAKER_SAMPLES} 🧪 samples at most."
    wall = "#" * (MAKER_COLS + 2)
    return [wall, *(f"#{r}#" for r in rows), wall], ""


def class_cut_off(rows):
    """What the rover can't reach from the start on a class drawing (no jumping
    on class levels): (samples it can't reach, True if it can't reach the beacon).
    A level like that can never be beaten, so it could never be published."""
    seen, todo = set(), [(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "S"]
    while todo:
        r, c = todo.pop()
        if (r, c) in seen or not (0 <= r < len(rows) and 0 <= c < len(rows[0])) or rows[r][c] in "#O":
            continue
        seen.add((r, c))
        todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    cut = [(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in "*G" and (r, c) not in seen]
    return sum(rows[r][c] == "*" for r, c in cut), any(rows[r][c] == "G" for r, c in cut)


def add_class_level(key, name, by, rows):
    """Make (or remake) a class level's site. `rows` is the drawing, already checked."""
    s = site(key, name, f"Made by {by}.", [{"map": class_map(rows)[0]}])
    s["stars_max"] = 1
    CLASS_LEVELS[key] = s
    WORKSHOP["sites"] = list(CLASS_LEVELS.values())


def drop_class_level(key):
    CLASS_LEVELS.pop(key, None)
    WORKSHOP["sites"] = list(CLASS_LEVELS.values())


def find_site(key):
    """(zone index, zone, site) for a site key, or None."""
    if key in CLASS_LEVELS:
        return WORKSHOP["zi"], WORKSHOP, CLASS_LEVELS[key]
    for zi, zone in enumerate(ZONES):
        for s in zone["sites"]:
            if s["key"] == key:
                return zi, zone, s
    for zone in PRACTICE_ZONES + BUILD_ZONES + HALLOWEEN_ZONES + VOYAGE_ZONES + SCHOOLS + LESSONS:
        for s in zone["sites"]:
            if s["key"] == key:
                return zone.get("zi", 0), zone, s
    return None


def variant_index(student, s):
    """Which variant a student gets: their own, the same every time."""
    if not s.get("per_student"):
        return 0
    return zlib.crc32(f"{student}:{s['key']}".encode()) % len(s["variants"])


def type_yourself(zi):
    """The typing help that's off for a student who has reached zone zi."""
    return [t for t in TYPE_YOURSELF if ZONE_ORDER.index(t["zone"]) <= zi]


def sensors_for(zi):
    return [name for name, z in SENSOR_ZONE.items() if z <= zi]


# ---- 🙌 Build it together -----------------------------------------------------
# The last rung of the help ladder. A student who keeps missing a site can
# build its answer with the rover: the site's own reference program, a line at
# a time, each line with what it does in plain words, typed in through the
# page's typing coach. Every site has an answer (answer_for), so no site can
# hold anyone for good. It earns the mission star only (see server.py).

SENSOR_SAYS = {
    "x": "the rover's x", "y": "the rover's y", "tick": "the planet's clock",
    "battery": "the battery level", "beacon_x": "the beacon's x", "beacon_y": "the beacon's y",
    "samples_left": "the number of samples still out", "cargo": "the number of samples on board",
    "candy": "the candy in the bag", "drills_left": "the drills left",
    "flags_left": "the flags left", "gust_in": "the ticks until the next gust",
    "key_x": "the key's x", "key_y": "the key's y",
    "next_x": "the next flag's x", "next_y": "the next flag's y",
    "home_x": "home's x", "home_y": "home's y",
    "sample_x": "the nearest sample's x", "sample_y": "the nearest sample's y",
}
COMPARE_SAYS = {ast.Eq: "is", ast.NotEq: "is not", ast.Lt: "is less than",
                ast.Gt: "is more than", ast.LtE: "is at most", ast.GtE: "is at least"}
MATH_SAYS = {ast.Add: "plus", ast.Sub: "minus", ast.Mult: "times"}
TOGETHER_KEYS = 70   # characters a student types in one build: the rest is given


def _called(node):
    """The name a call calls, or None."""
    return node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else None


def _way(node):
    """A direction argument in words: "to the east", or "that way" for a name."""
    if isinstance(node, ast.Constant) and node.value in COMPASS:
        return f"to the {node.value}"
    return "that way"


def _value(node):
    """A number in a program, in words a beginner would use."""
    name = _called(node)
    if isinstance(node, ast.Constant):
        return f'"{node.value}"' if isinstance(node.value, str) else str(node.value)
    if isinstance(node, ast.Name):
        return node.id
    if name in SENSOR_SAYS:
        return SENSOR_SAYS[name]
    if name == "distance" and node.args:
        return f"the free squares {_way(node.args[0])}"
    if isinstance(node, ast.BinOp) and type(node.op) in MATH_SAYS:
        return f"{_value(node.left)} {MATH_SAYS[type(node.op)]} {_value(node.right)}"
    return ast.unparse(node)


def _check(node):
    """A test (after if or while) as words that can follow "while" or "if"."""
    name = _called(node)
    if isinstance(node, ast.BoolOp):
        return (" and " if isinstance(node.op, ast.And) else " or ").join(_check(v) for v in node.values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        if _called(node.operand) == "at_beacon":
            return "the rover is not on the beacon yet"
        return f"it is not true that {_check(node.operand)}"
    if name == "at_beacon":
        return "the rover is on the beacon"
    if name == "in_sun":
        return "the rover is in the sun"
    if name == "has_key":
        return "the rover holds a key"
    if name:   # a check the student made with def
        with_ = f" {_way(node.args[0])}" if node.args else ""
        return f"{name}() says yes{with_}"
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in COMPARE_SAYS:
        left, right, how = node.left, node.comparators[0], COMPARE_SAYS[type(node.ops[0])]
        if _called(left) == "look" and left.args and isinstance(right, ast.Constant):
            thing = {"paint": "a paint dot", "sample": "a sample", "house": "a lit house",
                     "ghost": "a ghost", "beacon": "the beacon", "crater": "a crater",
                     "belt": "a belt"}.get(right.value, right.value)
            return f"the square {_way(left.args[0])} {how} {thing}"
        if isinstance(left, ast.BinOp) and isinstance(left.op, ast.Mod) and isinstance(node.ops[0], ast.Eq):
            return f"{_value(left.left)} divided by {_value(left.right)} leaves {_value(right)} over"
        return f"{_value(left)} {how} {_value(right)}"
    if isinstance(node, ast.Constant) and node.value is True:
        return "forever"
    return f"{ast.unparse(node)} is true"


def _squares(node):
    """How far a drive goes, to follow "Drive east"."""
    if not node:
        return " 1 square"
    if isinstance(node, ast.Constant):
        return f" {node.value} square{'' if node.value == 1 else 's'}"
    if isinstance(node, ast.Name):
        return f" {node.id} squares"
    return f", as many squares as {_value(node)}"


def _statement(node, defs):
    """One statement in a sentence."""
    if isinstance(node, ast.FunctionDef):
        takes = [a.arg for a in node.args.args]
        gets = f" It is given {' and '.join(takes)}." if takes else ""
        return (f"Teach the rover a new word, {node.name}.{gets} "
                f"The pushed-in lines under it are what {node.name} does.")
    if isinstance(node, ast.For):
        times = node.iter.args[0] if _called(node.iter) == "range" and node.iter.args else None
        many = (f"{times.value} time{'' if times.value == 1 else 's'}" if isinstance(times, ast.Constant)
                else f"{_value(times)} times" if times else "again and again")
        counts = any(isinstance(n, ast.Name) and n.id == node.target.id
                     for b in node.body for n in ast.walk(b)) if isinstance(node.target, ast.Name) else False
        extra = f" {node.target.id} counts the turns: 0, 1, 2 and up." if counts else ""
        return f"A loop: do the pushed-in lines under it {many}.{extra}"
    if isinstance(node, ast.While):
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            return ("A loop that never stops by itself: do the pushed-in lines again "
                    "and again. The run ends when the mission is done.")
        if isinstance(node.test, ast.UnaryOp) and _called(node.test.operand) == "at_beacon":
            return "A loop: keep doing the pushed-in lines until the rover is on the beacon."
        return f"A loop: keep doing the pushed-in lines while {_check(node.test)}."
    if isinstance(node, ast.If):
        return f"A check: only if {_check(node.test)}, do the pushed-in lines under it."
    if isinstance(node, ast.Return):
        return f"Give back the answer: yes if {_check(node.value)}, and no if not."
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        name, value = node.targets[0].id, node.value
        if isinstance(value, ast.BinOp) and isinstance(value.left, ast.Name) and value.left.id == name \
                and type(value.op) in (ast.Add, ast.Sub):
            return (f"Make {name} {'bigger' if isinstance(value.op, ast.Add) else 'smaller'} "
                    f"by {_value(value.right)}.")
        return f"Remember {_value(value)}, and call it {name}."
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        call, name = node.value, _called(node.value)
        arg = call.args[0] if call.args else None
        if name in COMPASS:
            if _called(arg) == "distance":
                return f"Drive {name} as far as the way is clear: distance() measures it."
            return f"Drive {name}{_squares(arg)}."
        if name == "wait":
            one = not arg or isinstance(arg, ast.Constant) and arg.value == 1
            return f"Wait {1 if one else _value(arg)} tick{'' if one else 's'}, without moving."
        if name == "jump":
            return f"Jump 2 squares {_way(arg)}, over whatever is in between."
        if name == "drill":
            return f"Drill the rock {_way(arg)}, so it turns into ground."
        if name == "knock":
            return f"Knock on the house {_way(arg)}."
        if name == "report":
            return f"Report a number: {_value(arg)}."
        if name in defs:
            given = f", with {', '.join(_value(a) for a in call.args)}" if call.args else ""
            return f"Use your new word {name}{given}. The rover does every line inside it."
    return ""


def line_notes(code):
    """What each line of a program does, in plain words: a list as long as
    the program's lines ("" for a blank line, or one there are no words for)."""
    lines = str(code).split("\n")
    notes = [""] * len(lines)
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return notes
    defs = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not notes[node.lineno - 1]:
            notes[node.lineno - 1] = _statement(node, defs)
    for i, line in enumerate(lines):
        word = line.strip()
        if word.startswith("elif "):
            notes[i] = "If not, another check: " + notes[i][len("A check: "):] if notes[i].startswith("A check: ") else notes[i]
        elif word == "else:":
            notes[i] = "If none of the checks above were true, do these pushed-in lines."
    return notes


def together_mask(code, keys=TOGETHER_KEYS):
    """The program with the characters a student types turned into _ (one
    each, so it's as long as the program). Spaces and line breaks stay, and so
    does a real _ in a name like beacon_x. The lines that start a block and
    the first of each kind of command come first, up to about `keys`
    characters: long programs give the rest, so the build stays short."""
    lines = str(code).split("\n")
    seen, order = set(), []
    for i, line in enumerate(lines):
        word = line.strip()
        if not word or word.startswith("#"):
            continue
        kind = word.split("(")[0].split(" ")[0]
        order.append((0 if word.endswith(":") else 1 if kind not in seen else 2, i))
        seen.add(kind)
    budget, picked = keys, set()
    for _, i in sorted(order):
        cost = sum(1 for ch in lines[i] if not ch.isspace() and ch != "_")
        if picked and cost > budget:
            continue
        picked.add(i)
        budget -= cost
    return "\n".join("".join(ch if ch.isspace() or ch == "_" else "_" for ch in line)
                     if i in picked else line for i, line in enumerate(lines))


def wind_answer(gust, legs):
    """A ridge walked with a wait before every gust: the answer to a site
    whose variants give their gust number and their ridge's legs."""
    calls = "".join(f"{'go_south' if d == 2 else 'go_east'}({n})\n" for d, n in legs)
    return (f"gust = {gust}\n\ndef guard():\n    if tick() % gust == gust - 1:\n"
            f"        wait()\n\ndef go_south(n):\n    for i in range(n):\n"
            f"        guard()\n        south()\n\ndef go_east(n):\n"
            f"    for i in range(n):\n        guard()\n        east()\n\n" + calls)


def find_route(variant, rules, zi, limit=6000):
    """The shortest program of plain compass drives that completes a small
    site, found breadth first by driving every route (None if `limit` drives
    don't find one). For the route puzzles that have no reference."""
    samples = {(r, c) for r, row in enumerate(variant["map"])
               for c, ch in enumerate(row) if ch == "*"}
    queue, seen, drives = [[]], set(), 0
    while queue:
        route = queue.pop(0)
        for way in COMPASS:
            drives += 1
            if drives > limit:
                return None
            out = drive("".join(f"{w}()\n" for w in route + [way]), variant, rules, zi)
            if out["reached"]:
                return route + [way]
            last = out["frames"][-1]
            state = (last["r"], last["c"],
                     frozenset(samples & {(f["r"], f["c"]) for f in out["frames"]}),
                     out["ticks"] % variant["wind"] if variant.get("wind") else 0)
            if out["end"] == "stopped" and state not in seen:
                seen.add(state)
                queue.append(route + [way])
    return None


_ANSWERS = {}   # (site key, variant index) -> a program, for sites with no reference


def answer_for(key, vi):
    """A program that completes site `key` on its variant `vi`, or None. The
    site's reference when it has one; a worked-out answer for the few whose
    planets differ too much for one program."""
    found = find_site(key)
    if not found or "variants" not in found[2] or key in CLASS_LEVELS:
        return None
    zi, zone, s = found
    if s.get("reference"):
        return s["reference"]
    if (key, vi) not in _ANSWERS:
        v = s["variants"][vi]
        if "size" in v:
            code = f"size = {v['size']}\neast(size)\nsouth(size)\nwest(size)\n"
        elif "answer" in v:
            code = f"report({v['answer']})\n"
        elif v.get("wind") and len(v.get("legs", ())) == 1:   # straight: no def needed yet
            code = (f"for i in range({v['legs'][0][1]}):\n    if tick() % {v['wind']} == {v['wind'] - 1}:\n"
                    f"        wait()\n    south()\n")
        elif v.get("wind") and v.get("legs"):
            code = wind_answer(v["wind"], v["legs"])
        else:
            route, legs = find_route(v, zone["rules"], zi), []
            for way in route or ():
                if legs and legs[-1][0] == way:
                    legs[-1][1] += 1
                else:
                    legs.append([way, 1])
            code = "".join(f"{way}({n if n > 1 else ''})\n" for way, n in legs) if route else None
        if code and not drive(code, v, zone["rules"], zi)["reached"]:
            code = None
        _ANSWERS[key, vi] = code
    return _ANSWERS[key, vi]


def together(key, vi):
    """What the page needs to build a site's answer with the student: the
    program, the same program with the typed characters as _, and a note for
    each line. None for a site with no answer to build."""
    code = answer_for(key, vi)
    if not code or not code.isascii():
        return None
    code = code.strip("\n") + "\n"
    return {"code": code, "mask": together_mask(code), "notes": line_notes(code)}
