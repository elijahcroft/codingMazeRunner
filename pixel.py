"""Pixel Pals: students draw characters, then bring them to life with Python.

The Studio at /pixel is the drawing app. A drawing is a palette and a list of
frames, and a frame is a string with one letter per square, left to right and
top to bottom: "." is an empty square and any other letter is a place in the
palette. Frames can have a name, so code can say  pose("happy").

The Stage is where a program runs. Like Cake Shop, a program runs once on the
server inside the whitelist interpreter, and its commands build a list of steps
that the browser plays back. Pets and mini games need clicks and keys, which
can come in any order, so those work by replaying: each new click runs the
program again with every click so far, and sends back only the newest answer.
Nothing is kept running between clicks, so the server has nothing to clean up.
"""

import ast
import difflib
import functools
import random
import re
from collections import Counter

from cycles import Brain, BotError, _Break, _Continue, _Frame, _TooLong, _function_names, syntax_message
import pixel_items

SIZES = (16, 24, 32, 48, 64)
SPEEDS = (3, 6, 10)         # frames a second: slow, medium, fast
MAX_DRAWINGS = 12
MAX_FRAMES = 12
TITLE_MAX = 24
POSE_NAMES = ("happy", "sad", "wave", "cool", "surprised", "sleepy", "angry", "silly",
              "walk", "jump", "dance", "hello")
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_COLOURS = len(LETTERS)
MARK_LETTERS = ".aletwomb"

_KEY = re.compile(r"[a-z0-9]{1,12}\Z")
_COLOUR = re.compile(r"#[0-9a-f]{6}\Z")


def clean_drawing(raw):
    """A drawing that's safe to keep, or None if this one isn't."""
    if not isinstance(raw, dict):
        return None
    key, size, speed = raw.get("key"), raw.get("size"), raw.get("speed")
    palette, frames = raw.get("palette"), raw.get("frames")
    if not isinstance(key, str) or not _KEY.match(key):
        return None
    if size not in SIZES or speed not in SPEEDS:
        return None
    if not isinstance(palette, list) or not 1 <= len(palette) <= MAX_COLOURS:
        return None
    if not all(isinstance(c, str) and _COLOUR.match(c) for c in palette):
        return None
    if not isinstance(frames, list) or not 1 <= len(frames) <= MAX_FRAMES:
        return None
    allowed = set(LETTERS[:len(palette)]) | {"."}
    for frame in frames:
        if not isinstance(frame, str) or len(frame) != size * size or set(frame) - allowed:
            return None
    title = raw.get("title")
    title = title.strip()[:TITLE_MAX] if isinstance(title, str) else ""
    # One name per frame, or "" for none. Older drawings have no names at all.
    names = raw.get("names")
    if not isinstance(names, list) or len(names) != len(frames):
        names = [""] * len(frames)
    names = [n if n in POSE_NAMES else "" for n in names]
    # Which squares the student marked as arms, legs and so on. Empty means the
    # computer works it all out by itself.
    marks = raw.get("marks")
    if not isinstance(marks, str) or len(marks) != size * size or set(marks) - set(MARK_LETTERS):
        marks = ""
    # The finished picture, for a colour-by-numbers that's still being coloured.
    guide = raw.get("guide")
    if not isinstance(guide, str) or len(guide) != size * size or set(guide) - allowed:
        guide = ""
    return {"key": key, "title": title, "size": size, "speed": speed, "palette": palette,
            "frames": frames, "names": names, "marks": marks, "guide": guide}


def save_drawing(drawings, raw):
    """Keep a drawing, newest first. Returns an error word, or None if it went in."""
    drawing = clean_drawing(raw)
    if not drawing:
        return "bad"
    rest = [d for d in drawings if d["key"] != drawing["key"]]
    if len(rest) >= MAX_DRAWINGS:
        return "full"
    drawings[:] = [drawing] + rest
    return None


def delete_drawing(drawings, key):
    drawings[:] = [d for d in drawings if d["key"] != key]


# ---- Pip: the pal everyone starts with, until they've drawn their own ---------

def _pip_rows(eyes="kwwwkwwwwkwwwk", mouth=".kwwwwkkkkwwwwk.", cheek=".kwwwkwwwwkwwwk."):
    return ["................", ".....kkkkkk.....", "...kkwwwwwwkk...", "..kwwwwwwwwwwk..",
            "..kwwwwwwwwwwk..", "." + eyes + ".", "." + eyes + ".", ".kwwwwwwwwwwwwk.",
            cheek, mouth, ".kwwwwwwwwwwwwk.", ".kwwwwwwwwwwwwk.", "..kwwwwwwwwwwk..",
            "...kkkwwwwkkk...", "..kwwk.kk.kwwk..", "...kk......kk..."]


def _pip_frame(rows):
    return "".join(rows).replace("k", "0").replace("w", "1")


_PIP_SAD = _pip_rows(mouth=".kwwwkwwwwkwwwk.", cheek=".kwwwwkkkkwwwwk.")
_PIP_WAVE = _pip_rows()
_PIP_WAVE[6:9] = [".kwwwkwwwwkwwwkk", ".kwwwwwwwwwwwkwk", ".kwwwkwwwwkwwwk."]
PIP = {"key": "pip", "title": "Pip", "size": 16, "speed": 6,
       "palette": ["#1b1530", "#ff8fc7"],
       "frames": [_pip_frame(_pip_rows()), _pip_frame(_pip_rows(mouth=".kwwwwkkkkwwwwk.", eyes="kwwwwwwwwwwwwk")),
                  _pip_frame(_PIP_SAD), _pip_frame(_PIP_WAVE)],
       "names": ["", "happy", "sad", "wave"]}


# ---- The stage ----------------------------------------------------------------

PROGRAM_BUDGET = 60_000    # interpreter operations for one whole run
MAX_CODE = 4000
MAX_STEPS = 400            # things that happen between one click and the next
MAX_EVENTS = 200           # clicks and keys in one show before it asks to start again
MAX_SAY = 60
MAX_TEXT = 200
MAX_LIST = 100
SPOTS = 11                 # the stage is 11 spots wide: 0 on the left to 10 on the right
START = 2

SCENES = ("stage", "wedding", "park", "beach", "night", "snowy", "candy", "space", "castle")
SOUNDS = ("ding", "boing", "pop", "tada", "meow", "drum", "whoosh", "yay")
NOTES = ("C", "D", "E", "F", "G", "A", "B", "C2", "rest")     # C2 is the next C up
NOTE_MS = 400             # one beat of a note, in a show or in the Hang out
FRIENDS = ("cat", "bunny", "kid", "bean")
PROPS = ("star", "gem", "cake", "ball")
EVENTS = ("click", "feed", "play", "sleep", "key")
KEYS = ("left", "right", "up", "down", "space")
FEELINGS = ("happy", "sad", "surprised", "angry", "sleepy", "silly", "cool", "calm")
CHECKIN_FEELS = ("happy", "calm", "silly", "sleepy", "sad", "angry")      # 💛 the daily check-in (pixel_checkin.js)
LOOKS = ("left", "right", "up", "down", "front")
EVERYONE = ("dance", "wave", "cheer", "jump")
MAX_CREW = 3

# Each command: what it needs, in words a child can copy. None in `numbers`
# means the command takes no number.
USAGE = {
    "say": 'say("Hello")', "right": "right(3)", "left": "left(3)", "jump": "jump()",
    "spin": "spin()", "shake": "shake()", "grow": "grow()", "shrink": "shrink()",
    "hide": "hide()", "appear": "appear()", "pose": 'pose("happy")', "play": "play()",
    "wait": "wait(2)", "hearts": "hearts()", "stars": "stars()", "confetti": "confetti()",
    "rain": "rain()", "snow": "snow()", "sound": 'sound("ding")', "note": 'note("C", 2)',
    "wear": 'wear("crown")', "pet": 'pet("puppy")', "pet_trick": 'pet_trick("hop")',
    "scene": 'scene("park")', "friend": 'friend("cat")', "friend_say": 'friend_say("Hi!")',
    "friend_jump": "friend_jump()", "bye": "bye()", "eat": "eat()", "nap": "nap()",
    "put": 'put("star", 7)', "take": 'take("star")', "point": "point()", "wave": "wave()", "dance": "dance()",
    "cheer": "cheer()", "look": 'look("left")', "feel": 'feel("happy")', "everyone": 'everyone("dance")',
}
COMMANDS = tuple(USAGE)
SENSORS = {"x": "x()", "clicks": "clicks()", "hungry": "hungry()", "sleepy": "sleepy()",
           "touching": 'touching("star")', "score": "score()", "weather": "weather()"}
USAGE.update(SENSORS)
EVERYTHING = COMMANDS + tuple(SENSORS)
HELPERS = ("len", "str", "int", "choice", "randint", "abs", "max", "min")
NO_ARGS = {"jump", "spin", "shake", "grow", "shrink", "hide", "appear", "play", "hearts",
           "stars", "confetti", "rain", "snow", "eat", "nap", "point",
           "wave", "dance", "cheer"}


def word_list(words):
    return ", ".join(f'"{w}"' for w in words)


def pick_one(name, args, choices, ask, list_is):
    """The message for a word that isn't one of the choices: what they probably meant, or what to
    pick, then all the choices."""
    word = args[0].strip() if len(args) == 1 and isinstance(args[0], str) else ""
    near = difflib.get_close_matches(word.lower(), choices, 1, 0.6)
    if near:
        small = " Use small letters." if word.lower() == near[0] and word != near[0] else ""
        write = re.sub(r'"[^"]*"', f'"{near[0]}"', USAGE[name])       # put("star", 7) keeps its spot
        ask = f"Did you mean  {write}  ?{small}"
    return f"{ask} {list_is}: {word_list(choices)}."


class Show:
    """What happens on stage. Every command is a step the browser plays back."""

    def __init__(self, pal, seed):
        self.pal = pal
        self.rng = random.Random(seed)
        self.steps = []
        self.mark = 0                # where the steps for this click start
        self.line = None
        self.x = START
        self.visible = True
        self.size = 1
        self.scene = "stage"
        self.crew = []               # friends on stage, newest last
        self.pet = None              # 🐾 the pet on stage with the pal (pretend, like wear)
        self.props = {}              # spot -> what's there
        self.points = 0
        self.click_count = 0
        self.since_food = 3          # a new pet is hungry
        self.since_nap = 0
        self.forecast = None
        self.posed = set()           # faces and moves shown with pose(), not frames
        self.wear = {}               # what the pal is wearing on this stage, by slot
        self.log = []                # (command, arguments) in order, for judging
        self.fired = []              # where in the log each click starts
        self.stars = None            # on the Free stage: the student's stars, which open more places

    def step(self, do, **arg):
        if len(self.steps) - self.mark >= MAX_STEPS:
            raise BotError(f"That's a very long show! It stops at {MAX_STEPS} moves. "
                           f"Is a loop going round too many times?")
        if self.line:
            arg["line"] = self.line
        self.steps.append(dict(arg, do=do))

    def do(self, name, args):
        if name in NO_ARGS and args:
            extra = " To do it more than once, use a loop." if name in ("jump", "spin", "shake") else ""
            raise BotError(f"{name}() doesn't need anything in its brackets. "
                           f"Write  {name}()  with nothing in between.{extra}")
        self.log.append((name, tuple(a for a in args if isinstance(a, (str, int)))))
        method = getattr(self, "c_" + name, None)
        if name not in NO_ARGS:
            method(name, *args)
        elif method:
            method()
        else:
            self.step(name)

    @staticmethod
    def text(value):
        words = show_value(value)
        return words if len(words) <= MAX_SAY else words[:MAX_SAY - 1].rstrip() + "…"   # the … shows there was more

    def walk_to(self, spot):
        spot = max(0, min(SPOTS - 1, spot))
        self.step("walk", to=spot, by=abs(spot - self.x))
        self.x = spot

    def count_of(self, name, args, default=1):
        if len(args) > 1:
            raise BotError(f"{name}() takes just one number, like  {USAGE[name]}")
        n = args[0] if args else default
        if isinstance(n, bool) or not isinstance(n, int):
            raise BotError(f"{name}() needs a whole number, like  {USAGE[name]}  "
                           f"Numbers don't have quotes round them.")
        return n

    def c_say(self, name, *args):
        if len(args) != 1:
            raise BotError('say() needs one thing to say, like  say("Hello")')
        self.step("say", text=self.text(args[0]))

    def on_stage(self, word):
        who = str(word).strip().lower()
        if who not in self.crew:
            raise BotError(f"{word} isn't on stage. Bring them on first, like  friend(\"{word}\")")
        return who

    def named_friend(self, args, what):
        """The friend a command is for: the one named, or the newest."""
        if not self.crew:
            raise BotError('There\'s no friend on stage yet. Bring one on first, like  friend("cat")')
        return self.on_stage(args[0]) if args else self.crew[-1]

    def c_friend_say(self, name, *args):
        if len(args) not in (1, 2):
            raise BotError('friend_say() needs one thing to say, like  friend_say("Hi!")  or  friend_say("cat", "Hi!")')
        who = self.named_friend(args[:-1], "say")
        self.step("friend_say", text=self.text(args[-1]), who=who)

    def c_friend_jump(self, name, *args):
        if len(args) > 1:
            raise BotError('friend_jump() can take one name, like  friend_jump("cat")')
        self.step("friend_jump", who=self.named_friend(args, "jump"))

    def c_everyone(self, name, *args):
        if len(args) != 1 or args[0] not in EVERYONE:
            raise BotError(pick_one(name, args, EVERYONE, 'Pick a move for everyone, like  everyone("dance").', "The moves are"))
        self.step("everyone", move=args[0])

    def c_right(self, name, *args):
        self.walk_to(self.x + self.count_of(name, args))

    def c_left(self, name, *args):
        self.walk_to(self.x - self.count_of(name, args))

    def c_wait(self, name, *args):
        n = self.count_of(name, args)
        if not 1 <= n <= 5:
            raise BotError("wait() takes a number from 1 to 5, like  wait(2)")
        self.step("wait", beats=n)

    def c_grow(self):
        self.size = min(3, self.size + 1)
        self.step("size", to=self.size)

    def c_shrink(self):
        self.size = max(1, self.size - 1)
        self.step("size", to=self.size)

    def c_hide(self):
        self.visible = False
        self.step("hide")

    def c_appear(self):
        self.visible = True
        self.step("appear")

    def c_pose(self, name, *args):
        if len(args) != 1:
            raise BotError('pose() needs the name of a frame, like  pose("happy")')
        which = args[0]
        names, count = self.pal.get("names") or [], len(self.pal["frames"])
        if isinstance(which, bool) or not isinstance(which, (str, int)):
            raise BotError('pose() needs the name of a frame, like  pose("happy")')
        if isinstance(which, int):
            if not 1 <= which <= count:
                raise BotError(f"Your pal has {count} frame{'' if count == 1 else 's'}, so "
                               f"pose({which}) can't work. Try a number from 1 to {count}.")
            frame = which - 1
        elif which in names:
            frame = names.index(which)
        elif which in FEELINGS:              # no frame drawn? The rig can make that face.
            self.step("feel", mood=which)
            self.posed.add(which)
            return
        elif which in ("wave", "hello", "dance", "jump"):
            self.step("wave" if which == "hello" else which)
            self.posed.add(which)
            return
        else:
            have = [n for n in names if n]
            also = f" Your pal's frames are called: {word_list(have)}." if have else ""
            raise BotError(f'Your pal has no "{which}" frame yet.{also} To make one, go to '
                           f"🎨 Draw, press + Copy frame, change it, then press ⋯ and name it {which}.")
        self.step("pose", frame=frame)

    def c_play(self):
        self.step("play")

    def c_look(self, name, *args):
        if len(args) != 1 or args[0] not in LOOKS:
            raise BotError(pick_one(name, args, LOOKS, 'Pick a way to look, like  look("left").', "The ways are"))
        self.step("look", way=args[0])

    def c_feel(self, name, *args):
        if len(args) == 1 and args[0] is None:
            raise BotError("feel() got nothing back. If a def should hand back a feeling, "
                           "check it has a return.")
        if len(args) != 1 or args[0] not in FEELINGS:
            raise BotError(pick_one(name, args, FEELINGS, 'Pick a feeling, like  feel("happy").', "The feelings are"))
        self.step("feel", mood=args[0])

    def c_sound(self, name, *args):
        if len(args) != 1 or args[0] not in SOUNDS:
            raise BotError(pick_one(name, args, SOUNDS, 'Pick a sound, like  sound("ding").', "The sounds are"))
        self.step("sound", name=args[0])

    def c_note(self, name, *args):
        if not args or len(args) > 2:
            raise BotError(f'Pick a note, like  note("C"). The notes are: {word_list(NOTES)}.')
        note = args[0].strip() if isinstance(args[0], str) else ""
        note = {n.lower(): n for n in NOTES}.get(note.lower())
        if note is None:
            raise BotError(f'Pick a note, like  note("C"). The notes are: {word_list(NOTES)}.')
        beats = args[1] if len(args) == 2 else 1
        if isinstance(beats, bool) or not isinstance(beats, int) or not 1 <= beats <= 8:
            raise BotError('note() takes a length from 1 to 8 beats, like  note("E", 2)')
        self.step("note", name=note, beats=beats)

    def c_wear(self, name, *args):
        # On stage, dressing up is free and pretend: no need to own the thing, and
        # it never changes what the pal wears in the Hang out.
        if len(args) > 2:
            raise BotError('wear() takes one thing to wear, like  wear("crown").')
        word = args[0].strip() if len(args) >= 1 and isinstance(args[0], str) else ""
        if not args or word.lower() == "none":
            slot = None
            if len(args) == 2:
                slot = args[1].strip().lower() if isinstance(args[1], str) else ""
                if slot not in WEAR_SLOTS:
                    raise BotError(f'Pick a place to take it off, like  wear("none", "hat"). '
                                   f'The places are: {word_list(WEAR_SLOTS)}.')
            if slot:
                self.wear.pop(slot, None)
            else:
                self.wear.clear()
            self.step("wear", key="none", slot=slot)
            return
        if len(args) != 1 or not word:
            raise BotError('wear() takes one thing to wear, like  wear("crown").')
        key = WEAR_ALIASES.get(word.lower(), word.lower())
        gift = GIFTS.get(key)
        if not gift or gift.get("slot") not in WEAR_SLOTS:
            close = difflib.get_close_matches(word.lower(), WEAR_KEYS, n=2, cutoff=.6)[:1]
            picks = list(dict.fromkeys(close + [k for k in ("crown", "tiara", "sunhat", "party", "shades", "goldspark")
                                                if k in GIFTS]))[:3]
            shown = word_list(picks[:-1]) + " or " + f'"{picks[-1]}"' if len(picks) > 1 else word_list(picks)
            raise BotError(f'I don\'t know a "{word}". Try {shown}.')
        self.wear[gift["slot"]] = key
        self.step("wear", key=key, slot=gift["slot"])

    def c_scene(self, name, *args):
        if len(args) != 1 or args[0] not in SCENES:
            raise BotError(pick_one(name, args, SCENES, 'Pick a place, like  scene("park").', "The places are"))
        need = SCENE_STARS.get(args[0], 0)
        if self.stars is not None and self.stars < need:
            raise BotError(f"🔒 {args[0]} opens at {need} ★, and you have {self.stars}. Missions give stars! "
                           f"Open now: {word_list([p for p in SCENES if SCENE_STARS.get(p, 0) <= self.stars])}.")
        self.scene = args[0]
        self.step("scene", name=args[0])

    def bring(self, who, **extra):
        if who in self.crew:
            return
        if len(self.crew) >= MAX_CREW:
            raise BotError(f"There's only room for {MAX_CREW} friends on stage. Use  bye()  to send one off first.")
        self.crew.append(who)
        self.step("friend", kind=who, **extra)

    def c_friend(self, name, *args):
        who = args[0].strip().lower() if len(args) == 1 and isinstance(args[0], str) else ""
        if who in FRIENDS:
            self.bring(who)
        else:
            raise BotError(pick_one(name, args, FRIENDS, 'Pick a friend, like  friend("cat").', "The friends are"))

    def c_bye(self, name, *args):
        if len(args) > 1:
            raise BotError('bye() can take one name, like  bye("cat")')
        if not self.crew:
            return
        who = self.on_stage(args[0]) if args else self.crew[-1]
        self.crew.remove(who)
        self.step("bye", who=who)

    # 🐾 A pet on stage: pretend, like wear(). Any of the Hang out's pets, and a few friendly words.
    def c_pet(self, name, *args):
        if len(args) > 1:
            raise BotError('pet() takes one pet, like  pet("puppy") . To swap pets, write pet() again on a new line.')
        word = args[0].strip().lower() if len(args) == 1 and isinstance(args[0], str) else None
        if not args or word == "none":
            if self.pet:
                self.pet = None
                self.step("pet", kind="none")
            return
        kind = PET_ALIASES.get(word, word)
        if kind not in PETS:
            close = difflib.get_close_matches(word or "", list(PETS) + list(PET_ALIASES), n=1, cutoff=.6)
            pick = PET_ALIASES.get(close[0], close[0]) if close else "puppy"
            raise BotError(f'I don\'t know a "{args[0] if args else ""}" pet. Try  pet("{pick}") . '
                           f'Some more: {word_list(["kitten", "bunny", "frog", "panda", "unicorn", "dragon"])}.')
        self.pet = kind
        self.step("pet", kind=kind)

    def c_pet_trick(self, name, *args):
        word = args[0].strip().lower() if len(args) == 1 and isinstance(args[0], str) else ""
        word = {"hug": "love"}.get(word, word)        # the jobs say "hug", so pet_trick("hug") works too
        if not self.pet:
            raise BotError('There\'s no pet on stage yet. Bring one first, like  pet("puppy")')
        if word not in PET_TRICKS:
            raise BotError(pick_one(name, args, PET_TRICKS, 'Pick a trick, like  pet_trick("hop").', "The tricks are"))
        self.step("pet_trick", name=word)

    def c_eat(self):
        self.since_food = 0
        self.step("eat")

    def c_nap(self):
        self.since_nap = 0
        self.step("nap")

    def prop_word(self, name, args):
        if not args or args[0] not in PROPS:
            raise BotError(pick_one(name, args[:1], PROPS, f"Pick a thing, like  {USAGE[name]}.", "The things are"))
        return args[0]

    def c_put(self, name, *args):
        prop = self.prop_word(name, args)
        if len(args) != 2 or isinstance(args[1], bool) or not isinstance(args[1], int):
            raise BotError('put() needs a thing and a spot, like  put("star", 7)')
        if not 0 <= args[1] < SPOTS:
            raise BotError(f"The stage has spots 0 to {SPOTS - 1}, so spot {args[1]} is off the edge.")
        self.props[args[1]] = prop
        self.step("put", prop=prop, at=args[1])

    def c_take(self, name, *args):
        prop = self.prop_word(name, args)
        if self.props.get(self.x) != prop:
            raise BotError(f'There\'s no {prop} where your pal is standing. Check first with  '
                           f'if touching("{prop}"):')
        del self.props[self.x]
        self.step("take", at=self.x)

    def c_point(self):
        self.points += 1
        self.step("point", score=self.points)


class Oops(BotError):
    """🛟 A mistake  try: / except:  can catch: a word that isn't a number (ValueError), a fact a card
    doesn't have (KeyError), a position past the end of a list (IndexError), dividing by 0
    (ZeroDivisionError) or a fact a thing doesn't have (AttributeError). Not caught, it reads like
    any other mistake. Running too long is never an Oops, so  try:  can't hide a stuck loop."""
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


CATCHES = ("ValueError", "KeyError", "IndexError", "ZeroDivisionError", "AttributeError", "Exception")
MAX_THINGS = 50             # 🐣 things made from classes in one show
MAX_FACTS = 20              # facts on one thing (self.name, self.points, ...)


class Thing:
    """🐣 One thing made from a class the student wrote: which class, and its own facts (self.name = ...)."""
    __slots__ = ("kind", "facts")

    def __init__(self, kind):
        self.kind = kind
        self.facts = {}


def show_value(value):
    if isinstance(value, Thing):          # say(rex) says what it is: "a Pet"
        return f"a {value.kind.name}"
    if value is True:
        return "True"
    if value is False:
        return "False"
    if value is None:
        return "nothing"
    if isinstance(value, list):
        return "[" + ", ".join(show_value(v) for v in value[:20]) + "]"
    if isinstance(value, dict):         # a card: {name: Rex, food: bone}
        return "{" + ", ".join(f"{show_value(k)}: {show_value(v)}" for k, v in list(value.items())[:20]) + "}"
    return str(value)


def round_brackets(name, inside):
    """The message for say["Hi"]: with their own words in it when that would work, or the command's example."""
    write = USAGE[name]
    try:
        v = ast.parse(inside.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        v = None
    if "()" not in write and name != "put":            # it takes something, and only one thing
        if isinstance(v, ast.Constant) and isinstance(v.value, str) and '"' not in v.value:
            write = f'{name}("{v.value}")'
        elif isinstance(v, (ast.Constant, ast.Name)):
            write = f"{name}({inside.strip()})"
    return f"Commands need round brackets  ( )  : hold Shift and press 9 or 0. Write  {write}"


def glued_words(code):
    """Two words in quotes side by side, like  ["cake", "apple" "pie"] : Python quietly glues
    them into one ("applepie"), which a beginner never means. (line, message) or None."""
    import io
    import tokenize
    try:
        tokens = [t for t in tokenize.generate_tokens(io.StringIO(code).readline)
                  if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT)]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return None
    depth = []
    for at, (one, two) in enumerate(zip(tokens, tokens[1:])):
        if one.type == tokenize.OP and one.string in "([{":
            depth.append(one.string)
        elif one.type == tokenize.OP and one.string in ")]}" and depth:
            depth.pop()
        if one.type == tokenize.STRING and two.type == tokenize.STRING:
            if depth and depth[-1] == "[":
                return one.start[0], f"Put a comma between  {one.string}  and  {two.string}  . Each thing in a list needs a comma after it."
            if depth and depth[-1] == "{" and at and tokens[at - 1].string in "{,":       # {"mood" "happy"}: a fact name, then its value
                return one.start[0], f"Put a colon  :  between  {one.string}  and  {two.string}  . The fact name goes first, then  :  then its value."
            if depth and depth[-1] == "{":
                return one.start[0], f"Put a comma between  {one.string}  and  {two.string}  . Each fact needs a comma after it."
            return one.start[0], f"Put a  +  between  {one.string}  and  {two.string}  to join them, or a comma if they are two things."
    return None


def card_syntax(line, code_only, code=""):
    """🗂️ A card line that can't be read: card = {"kind": "puppy", "name": "Rex"}  or  card["kind"] ."""
    if line.count('"') % 2 or line.count("'") % 2:
        return None                  # a missing quote: the quote message says it better
    glued = re.search(r"([A-Za-z_]\w*)(\{[^}\]]*\]|\[[^\]}]*\})", code_only)
    if glued and glued[1] not in ("in", "return", "and", "or", "not", "if", "elif", "while"):       # card{"kind"]  card["kind"}
        name = re.search(r"([A-Za-z_]\w*)[\[{]", line)
        fact = re.search(r'[A-Za-z_]\w*[\[{]\s*("[^"]*"|\w+)', line)
        card, key = name[1] if name else "card", fact[1] if fact else '"name"'
        if re.search(r"=\s*\{[^}]*:", code):           # this program has a card in it
            return (f"To read a fact, use square brackets on both sides, like  {card}[{key}]  . "
                    "Curly brackets are for making the card")
        return f"Use square brackets on both sides, like  {card}[{key}]"
    if not re.match(r"[A-Za-z_]\w*\s*=[^=]", code_only) or ("{" not in code_only and "}" not in code_only):
        return None
    opens, shuts = code_only.count("{"), code_only.count("}")
    rhs = code_only.split("=", 1)[1]
    starts, ends = rhs.strip()[:1], code_only.rstrip()[-1:]
    if ":" not in rhs and "=" not in rhs:              # no  "name": value  (or  "name" = value ): they meant a list
        if "{" in rhs or "}" in rhs:
            return "A list starts with  [  and ends with  ]  . Make both ends square: the [ and ] keys are next to P"
        return None
    if (starts, ends) in (("[", "}"), ("{", "]")):
        return "A card starts with  {  and ends with  }  . Make both ends curly: hold Shift and press the [ or ] key"
    if opens > shuts:
        return "This card opens with  {  but never closes it. Add a  }  after the last fact: hold Shift and press the ] key"
    if shuts > opens:
        return "This card has a  }  at the end but no  {  at the start. Add a  {  before the first fact: hold Shift and press the [ key"
    inside = line[line.find("{") + 1:line.rfind("}")]
    tokens = re.findall(r'"[^"]*"|\'[^\']*\'|-?\d+|[A-Za-z_]\w*|\S', inside)
    want = "name"                    # name, then :, then value, then a comma
    for i, t in enumerate(tokens):
        thing = not re.fullmatch(r"[:,=]", t)
        if want == "colon" and t == "=":
            after = tokens[i + 1] if i + 1 < len(tokens) else "..."
            return f"Between a fact name and its value goes a colon  :  not  =  . Write  {tokens[i - 1]}: {after}"
        if want == "colon" and thing:
            return f"Put a colon  :  between  {tokens[i - 1]}  and  {t}  . The fact name goes first, then  :  then its value"
        if want == "comma" and thing:
            return f"Put a comma between  {tokens[i - 1]}  and  {t}  . Each fact needs a comma after it"
        if want == "name" and not thing:
            return None
        want = {"name": "colon", "colon": "value", "value": "comma", "comma": "name"}[want]
    return None


def card_glue(line, code):
    """A card read with its  [  left out:  votes"cake"]  or  scoresname] ."""
    if line.count("]") <= line.count("["):
        return None
    cards = sorted(re.findall(r"^\s*([A-Za-z_]\w*)\s*=\s*\{", code, re.M), key=len, reverse=True)
    quoted = re.search(r'\b([A-Za-z_]\w*)\s*("[^"]*")\s*\]', line)
    if quoted and quoted[1] in cards:
        return f"Put a  [  between  {quoted[1]}  and  {quoted[2]}  , like  {quoted[1]}[{quoted[2]}]"
    named = re.search(r"([A-Za-z_]\w*)\]", line)
    card = named and next((c for c in cards if named[1].startswith(c) and len(named[1]) > len(c)), None)
    if card:
        rest = named[1][len(card):]
        return f"Put a  [  between  {card}  and  {rest}  , like  {card}[{rest}]"
    return None


def plain_syntax(code, e):
    """Why a line can't be read and what to press, for a child who has never
    met a syntax error."""
    lines = code.split("\n")
    n = e.lineno or 1
    line = lines[n - 1].strip() if n <= len(lines) else ""
    msg = e.msg or ""
    if "f-string" in msg:
        if "expecting '}'" in msg or "unterminated" in msg:
            return 'An f-string needs a  }  to close the  {  around a name. Write  say(f"Hi {name}")'
        if "single '}'" in msg:
            return 'There is an extra  }  in this f-string. Every  {  needs one  } , like  say(f"Hi {name}")'
        if "valid expression required" in msg or "empty expression" in msg:
            return 'Put something inside the curly brackets of the f-string, like  say(f"Hi {name}")'
    if re.search(r"U\+20(1C|1D|18|19)", msg):        # “ ” from a phone, a tablet or a copied page
        return 'This line has curly quotes  “ ”  . Delete them and type plain ones: hold Shift and press the  "  key'
    code_only = re.sub(r'"[^"]*"|\'[^\']*\'', '""', line)
    if "=!" in code_only:                            # if mood =! "sad":
        return f"Not the same is  !=  with the  !  first. Write  {line.replace('=!', '!=')}"
    if "<>" in code_only:                            # if mood <> "sad":  from other languages
        return f"Python writes  !=  for not the same. Write  {line.replace('<>', '!=')}"
    if re.match(r"(if|elif|while)\b", line) and re.search(r"!(?!=)", code_only):      # if !x:  from other languages
        fixed = re.sub(r"!(?!=)\s*", "not ", line)
        return f"Python writes the word  not  instead of  !  . Write  {fixed}"
    half = re.search(r"([A-Za-z_]\w*)\s*(==|!=|<=|>=|<|>)\s*(\S+?)\s+(and|or)\s+(==|!=|<=|>=|<|>)\s*([^\s:]+)", line)
    if half:                                         # if n > 3 and < 7:
        return (f"After  {half[4]}  ask the whole question again, with the name in it:  "
                f"{half[1]} {half[2]} {half[3]} {half[4]} {half[1]} {half[5]} {half[6]}")
    braced = re.fullmatch(r"(if|elif|while|for)\s*\((.*)\)\s*\{", line) or re.fullmatch(r"(if|elif|while|for)\s+(.*?)\s*\{", line)
    if braced:
        return (f"Python doesn't use  {{ }}  . End the line with a  :  and push the lines under it in, "
                f"like  {braced[1]} {braced[2].strip()}:")
    made = re.fullmatch(r"function\s+(\w+)\s*\(([^)]*)\)\s*\{?", line)
    if made:
        return f"To make a new command in Python, write  def {made[1]}({made[2]}):  and push its lines in under it"
    if line in ("{", "}"):
        return "Python doesn't use  { }  . Delete it: the lines pushed in under the  :  line are the inside"
    card = card_syntax(line, code_only, code)
    if card:
        return card
    declared = re.fullmatch(r"(let|var|const)\s+(\w+\s*=.*)", line)
    if declared:
        return f"Python doesn't need  {declared[1]}  . Just write  {declared[2]}"
    if re.match(r"(for|if|elif|else|while|def)\b", line) and line.endswith(";"):      # same words as the loop agent's rule (round 6)
        return "The last thing on this line should be a  :  not a  ;  . Hold Shift and press the ; key"
    if re.match(r"print\b", line) and not re.match(r"print\s*=", line):
        return 'Your pal talks with say(), not print(). Try  say("Hello")'
    if re.match(r"(for|if|elif|else|while|def)\b.*;$", line):
        return "The last thing on this line should be a  :  not a  ;  . Hold Shift and press the ; key"
    bare = re.fullmatch(r"([A-Za-z_]+)\s+(\w+)", line)
    known = list(COMMANDS) + list(SENSORS)
    first = re.match(r"([A-Za-z_]\w*)([\[{\"'])", line)
    if first and first[1] in known:
        if first[2] in "[{":
            return round_brackets(first[1], line[first.end():].rstrip(" ]})"))
        return f"Put a  (  straight after {first[1]}. Write  {USAGE[first[1]]}"
    if re.search(r'\(f?""[\w{]|\w""\)', line):
        return 'Just one  "  at each end of the words. Delete the extra one'
    outside = re.search(r'"\s*([!?.]+)\s*\)', line)
    if outside:
        return f'Put the  {outside[1]}  inside the  "  marks, like  say("Hello{outside[1]}")'
    if re.match(r'\w+\(\s*"[^"]*"[A-Za-z]+\s*"', line):
        return 'The  "  marks go at the two ends of the words, so there can\'t be more in the middle. Delete the ones in the middle'
    near = bare and difflib.get_close_matches(bare[1].lower(), known, 1, 0.7)
    if near:
        return f"Commands have brackets. Write  {USAGE.get(near[0], near[0] + '()')}"
    said = re.fullmatch(r"say\s+(.+)", line)
    if said:
        return 'Words go inside brackets and quotes. Write  say("Hello")'
    unquoted = re.fullmatch(r"(\w+)\((.+)\)", line)
    if unquoted and not re.search("[\"']", line) and line.count("(") == line.count(")") and line.count("[") == line.count("]") \
            and not isinstance(e, IndentationError) and not re.search(r"[*/%-]", unquoted[2]) \
            and (unquoted[1] == "say" or '"' in USAGE.get(unquoted[1], "")):
        cmd, inner = unquoted[1], unquoted[2].strip()
        if re.match(r"f\{", inner):
            return f'An f-string needs quotes too, right after the f. Write  {cmd}(f"{inner[1:]}")'
        parts = re.split(r"\s*\+\s*", inner)
        fixed = [part if re.fullmatch(r"\d+|[A-Za-z_][\w.]*(\(.*\)|\[.*\])?", part)
                 else '"' + part + (" " if i < len(parts) - 1 else "") + '"' for i, part in enumerate(parts)]
        if fixed != parts:
            return f'Words need a  "  at both ends. Write  {cmd}({" + ".join(fixed)})'
    if re.match(r"say\([^\"']*\"?[^\"']*$", line) and line.count('"') == 1:
        return 'Words need a  "  at both ends. Add the missing one. Hold Shift and press the  "  key.'
    if re.search(r"""["']["']\s+[A-Za-z_]\w*\s*\)|[A-Za-z_]\w*\s+["']""", re.sub(r'"[^"]*"|\'[^\']*\'', '""', line)) and "(" in line:
        return 'To join words and a name, put a  +  between them, like  say("I am " + name)'
    twice = re.fullmatch(r"([A-Za-z_]\w*)\s*(--|\+\+)", line)
    if twice:
        sign = "-" if twice[2] == "--" else "+"
        return f"Python doesn't have  {twice[2]}  . Write  {twice[1]} = {twice[1]} {sign} 1"
    if line.count("[") > line.count("]"):
        return "This line opens a list with  [  but never closes it. Add a  ]  after the last thing in the list"
    flipped = re.fullmatch(r"""(".*"|'.*'|\d+)\s*=\s*([A-Za-z_]\w*)""", line)
    if flipped:
        return f"The name goes first, then the  =  then what to keep in it. Write  {flipped[2]} = {flipped[1]}"
    if re.fullmatch(r"[A-Za-z_]\w*\(\s*\w*\s*\):", line) and not re.match(r"(if|elif|while|for)\b", line):
        return f"To make a new command, start the line with  def  , like  def {line}"
    if re.match(r"for\s+in\b", line):
        return "A for loop needs a name to count with. Write it like this:  " + re.sub(r"^for\s+in\b", "for i in", line)
    if line.endswith(":") and not any(l.strip() for l in lines[n:]):
        return ("This line ends with a  :  so it needs a line under it, pushed in. "
                "Press Enter, then Tab, and add a command like  jump()")
    if re.match(r"(repeat|loop)\b", line) or (re.match(r"for\b", line) and " in " not in line):
        return "To repeat lines, write it like this:  for i in range(3):"
    if re.match(r"[A-Za-z_]\w*\s*=\s*\(", code_only) and code_only.rstrip().endswith("]"):      # snacks = ("cake", "pie"]
        return "A list starts with  [  and ends with  ]  . Make both ends square: the [ and ] keys are next to P"
    stray = re.search(r"([/\\?\]}>|])\s*$", line)
    if stray and line.count("(") > line.count(")"):       # say("Hi"/ : the key next to the bracket
        return (f"This line ends with  {stray[1]}  but it still needs a  )  to close the bracket. "
                f"Change the  {stray[1]}  to  )  : hold Shift and press 0")
    if re.search(r"(?:[+\-*/%]|(?<![=!<>])=(?!=))\s*\)*\s*$", line):
        if line.rstrip().endswith("="):
            return ('After the  =  put what to keep: a number like  3 , '
                    'or words in quotes like  name = "Luna"')
        return ('Something is missing after the sign at the end. Put a number or words there, '
                'like  say("Hi " + name)')
    hint = re.sub(r"^Syntax error on line \S+: ", "", syntax_message(e, "def my_move():")).rstrip(".")
    plainer = {
        "a bracket  (  is never closed with  )":
            "This line opens a bracket  (  but never closes it. Add a  )  at the end: hold Shift and press 0",
        "a line that starts with def, if, elif, else, while or for has to end with a  :":
            "Add a  :  at the very end of this line (hold Shift and press the ; key). It "
            "means more lines are coming under this one",
        "the lines inside it need pushing in (indenting) with spaces":
            "The line above ends with a  :  so this line has to be pushed in. Click at the "
            "start of this line and press Tab",
        "this line is pushed in further than the line above it":
            "This line starts too far to the right. Click at the start of it and press "
            "Backspace until it lines up with the line above",
        "this line doesn't line up with the lines above it — check its spaces":
            "This line doesn't line up with the lines above it. Click at the start of it "
            "and use Tab or Backspace to move it",
        'some text is missing its closing quote  "':
            'Words need a  "  at both ends. Add the missing  "  at the end of the words',
        "there's a  )  with no  (  before it":
            "This line has a  )  with no  (  to match it. Add the  (  or delete the  )",
        "put each command on its own line":
            "Only one command fits on a line. Press Enter to start a new line for the next one",
    }
    hint = plainer.get(hint, hint)
    if "wall_ahead" in hint:
        hint = ("Write the word  not  instead of the  !" if re.match(r"(if|elif|while)\b", line) else
                "Delete the  !  that isn't inside the  \"  marks")
    if "rover" in hint or "compass" in hint or hint.startswith("Python couldn't read it"):
        word = re.match(r"([A-Za-z_]+)\s", line)
        typo = word and difflib.get_close_matches(word[1], ["for", "def", "if", "elif", "else", "while", "return"], 1, 0.6)
        if word and not typo and len(word[1]) == 2 and line.endswith(":") and re.search(r"==|!=|<|>", line):
            typo = ["if"]                          # ig roll == 6:
        if typo and word[1] != typo[0]:            # fpr i in range(4):  eef boogie():
            return f"Did you mean  {typo[0]}  ? Check the spelling at the start of this line: {typo[0]}{line[len(word[1]):]}"
        pair = re.search(r"(\w+)\(\s*(\d+)\s+(\d+)\s*\)", code_only)
        if pair:                                   # range(1 6)
            return f"Put a comma between the two numbers:  {pair[1]}({pair[2]}, {pair[3]})"
        if re.search(r"\d\s+\d", code_only):
            return "Put a comma between the two numbers, like  range(1, 6)"
        words_then = re.search(r'("[^"]*")\s+(\d+)', line)
        if words_then:                             # note("C" 2)
            return f"Put a comma between  {words_then[1]}  and  {words_then[2]}  , like  note(\"C\", 2)"
        glued = card_glue(line, code)
        if glued:
            return glued
        if line.count("]") > line.count("[") and (re.search(r'"\s*\]', line) or re.search(r"\d\s*,.*\d\s*\]", line)):     # for name in "Ana", "Ben"]:
            return "This list has a  ]  at the end but no  [  at the start. Add a  [  before the first thing in the list"
        if line.count("[") != line.count("]"):     # feel(moods0])
            named = re.search(r"([A-Za-z_]+)\d*\]", line)
            return f"The  [ ]  brackets don't match on this line. A position in a list goes in both of them, like  {named[1] if named else 'moods'}[0]"
        hint = (f"Your pal doesn't understand  {line}  . Commands look like  jump()  or  "
                f"right(3) : a word with brackets straight after it. Check the spelling")
    hint = hint[:1].upper() + hint[1:]          # Light Cycles' rules start small: "write  >=  (not  =>)"
    return hint + ("" if hint[-1] in ':)"' else ".")


class Director(Brain):
    """One student's program running one show, from top to bottom. Their defs
    called on_click and so on run later, when a click comes in."""

    def __init__(self, code, show, commands):
        self.show = show
        self.commands = set(commands)
        self.sensors = {n: None for n in COMMANDS + tuple(SENSORS) + HELPERS}
        self.prints = []
        self.globals = _Frame(module=True)
        self.funcs = {}
        self.ops = 0
        self.budget = PROGRAM_BUDGET
        self.steering = False
        self.depth = 0
        self.own_calls = Counter()
        self.classes = {}            # 🐣 class Pet: ... by name
        self.things = 0              # how many things the classes made
        self.caught = []             # 🛟 the mistakes  except:  caught, by kind
        if len(code) > MAX_CODE:
            raise BotError(f"Your program is too long: {MAX_CODE} letters is the most "
                           f"(about 100 lines). Delete some lines you don't need.")
        code = code.replace(" ", " ").replace("​", "").replace("﻿", "")
        try:
            self.tree = ast.parse(code)
        except SyntaxError as e:
            raise_at(e.lineno or 1, plain_syntax(code, e))
        except (UnicodeError, ValueError):
            bad = next((i for i, text in enumerate(code.split("\n"), 1)
                        if "\x00" in text or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)), 1)
            raise_at(bad, "Some letters or an invisible character in your code can't be read here. "
                          "Delete the odd character and type that line again with the keyboard.")
        glued = glued_words(code)
        if glued:
            raise_at(*glued)
        self.named = {n.id for n in ast.walk(self.tree)
                      if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        self.named |= {n.name for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)}
        self.loop_names = {n.target.id for n in ast.walk(self.tree) if isinstance(n, ast.For) and isinstance(n.target, ast.Name)}
        self.named |= {a.arg for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)
                       for a in n.args.args}
        # Where each name sits, so a mistake with it can be told in its own words.
        self.parent = {id(child): n for n in ast.walk(self.tree) for child in ast.iter_child_nodes(n)}
        self.at_name = None
        for fn in ast.walk(self.tree):
            if isinstance(fn, ast.FunctionDef) and fn.name.startswith("on_") \
                    and fn.name[3:] not in EVENTS:
                near = difflib.get_close_matches(fn.name[3:], EVENTS, 1, 0.5)
                tip = f" Did you mean  def on_{near[0]}():  ?" if near else ""
                raise_at(fn.lineno, f"{fn.name} isn't an event your pal can hear.{tip}")

    def run(self):
        self.run_block(self.tree.body, self.globals)

    def tick(self):
        self.ops += 1
        if self.ops > self.budget:
            raise _TooLong("Your program went round and round and never finished")

    def fire(self, event, key=None):
        """A click or a key arrives. It runs that def, if there is one."""
        show = self.show
        show.mark = len(show.steps)
        show.fired.append(len(show.log))
        show.step("event", name=event, key=key)
        if event == "click":
            show.click_count += 1
        show.since_food += 1
        show.since_nap += 1
        fn = self.funcs.get("on_" + event)
        if fn is None:
            return
        wants = len(fn.args.args)
        if event == "key":
            if wants != 1:
                raise_at(fn.lineno, "on_key needs a name in its brackets for the key, like  def on_key(key):")
            self.call_user(fn, [key])
        else:
            if wants:
                raise_at(fn.lineno, f"on_{event} doesn't need anything in its brackets. "
                                    f"Write  def on_{event}():")
            self.call_user(fn, [])

    # ---- words ---------------------------------------------------------------

    def lookup(self, name, frame):
        if name in ("True", "False", "None"):
            return {"True": True, "False": False, "None": None}[name]
        try:
            return super().lookup(name, frame)
        except BotError as err:
            text = str(err)
            mine = difflib.get_close_matches(name, [n for n in self.named if n not in self.funcs and n != name], 1, 0.8)
            if "is a command" in text and mine:      # f"{jump} jumps!" when the variable is jumps
                raise BotError(f"{name} is a command, not one of your variables. Did you mean  {mine[0]}  ?")
            if "is a command" in text and name in self.funcs and self.funcs[name].args.args:      # say(double): it needs its number too
                inside = ", ".join("3" for _ in self.funcs[name].args.args)
                raise BotError(f"{name} is your own command. Put  ( )  after it with {'a number' if inside == '3' else 'its numbers'} inside, like  {name}({inside})")
            up = self.parent.get(id(self.at_name)) if self.at_name is not None and self.at_name.id == name else None
            if name not in self.named and isinstance(up, ast.Call) and isinstance(up.func, ast.Name) \
                    and up.func.id != "say" and '"' in USAGE.get(up.func.id, ""):
                raise BotError(f'Words need quotes round them, like  {up.func.id}("{name}")')
            if "command" in text or "global" in text or "before giving" in text:
                raise
            if name in self.named and "Did you mean" in text:
                raise
            if name not in self.named:
                raise BotError(self.unknown_word(name))
            raise BotError(f"I don't know '{name}' yet. Set it on a line above this one, "
                           f"like  {name} = 3")

    def unknown_word(self, name):
        """A bare word that isn't a variable: say what the line probably meant."""
        if name == "range":
            return "range needs round brackets  ( )  : hold Shift and press 9 or 0. Write  range(5)"
        same = [n for n in self.named if n.lower() == name.lower()]
        if same:
            return f"Capital letters matter in names. You made  {same[0]}  , so write  {same[0]}  here, not  {name}"
        typo = difflib.get_close_matches(name, [n for n in self.named if n not in self.funcs], 1, 0.75)
        if typo:
            return f"I don't know  {name}  . Did you mean  {typo[0]}  ? Check the spelling: it has to match exactly."
        node = self.at_name if self.at_name is not None and self.at_name.id == name else None
        up = self.parent.get(id(node))
        if isinstance(up, ast.List):
            items = [f'"{e.id}"' if isinstance(e, ast.Name) else f'"{e.value}"' if isinstance(e, ast.Constant) and isinstance(e.value, str)
                     else ast.unparse(e) for e in up.elts[:4]]
            return f'Words in a list need quotes round each one, like  [{", ".join(items)}{", ..." if len(up.elts) > 4 else ""}]'

        if isinstance(up, ast.Dict):
            if node in up.keys:
                return f'A fact name needs quotes round it, like  {{"{name}": ...}}'
            return f'Words need quotes round them, like  "{name}"  . For a number, leave the quotes off.'
        if isinstance(up, ast.Call) and isinstance(up.func, ast.Attribute) and node in up.args:
            return f'Words need quotes round them, like  {ast.unparse(up.func)}("{name}")'
        if isinstance(up, ast.Call) and isinstance(up.func, ast.Name) and up.func.id in USAGE \
                and up.func.id != "say":
            command = up.func.id
            if command in ("right", "left", "wait"):
                return f"{command}() needs a number in its brackets, like  {USAGE[command]}"
            return f'Words need quotes round them, like  {command}("{name}")'
        if isinstance(up, ast.Assign) and up.value is node and len(up.targets) == 1 \
                and isinstance(up.targets[0], ast.Name):
            return (f'Words need quotes round them, like  {up.targets[0].id} = "{name}"  '
                    f'For a number, leave the quotes off, like  {up.targets[0].id} = 3')
        return (f'Words need quotes round them, like  say("{name}")  '
                f'If {name} is meant to be a variable, set it first, like  {name} = 3')

    def assign(self, name, value, frame):
        if name in self.sensors:
            raise BotError(f"{name} is already a command, so pick another name for your variable.")
        super().assign(name, value, frame)

    def math(self, op, a, b):
        if isinstance(op, (ast.FloorDiv, ast.Mod)) and b == 0 and isinstance(b, int) and isinstance(a, int):
            raise Oops("ZeroDivisionError", "You can't divide by zero.")
        if isinstance(op, ast.Add) and isinstance(a, str) and isinstance(b, str):
            if len(a) + len(b) > MAX_TEXT:
                raise BotError("That text got too long.")
            return a + b
        if isinstance(op, ast.Add) and isinstance(a, list) and isinstance(b, list):
            return self.fits(a + b)
        if isinstance(a, dict) or isinstance(b, dict):
            raise BotError('That\'s a whole card, and a whole card can\'t go in a sum or be joined with +. '
                           'Pick one fact from it, like  pet["name"]')
        if isinstance(op, ast.Add) and {type(a), type(b)} == {list, str}:
            raise BotError("That's a whole list, and a list can't be joined to words with +. "
                           "In a for loop, use the loop's own name for one thing at a time, "
                           'like  for snack in snacks:  then  say("Yum, " + snack)')
        if isinstance(op, ast.Add) and (isinstance(a, str) or isinstance(b, str)):
            raise BotError('Words and numbers can\'t be joined with +. Put an f in front of '
                           'the quotes and the name in curly brackets, like  say(f"I am {age}")')
        if isinstance(op, ast.Mult) and isinstance(a, (str, list)) != isinstance(b, (str, list)):
            seq, n = (a, b) if isinstance(a, (str, list)) else (b, a)
            n = self.number(n, "Repeating with *")
            if len(seq) * max(n, 0) > (MAX_TEXT if isinstance(seq, str) else MAX_LIST):
                raise BotError("That got too long.")
            return seq * n
        if isinstance(a, (str, list)) or isinstance(b, (str, list)):
            raise BotError("You can only do sums with numbers, not with words or lists.")
        return super().math(op, a, b)

    def compare(self, op, a, b):
        if isinstance(op, (ast.In, ast.NotIn)) and isinstance(b, dict):
            found = a in b             # is there a fact with this name on the card?
            return found if isinstance(op, ast.In) else not found
        if isinstance(op, (ast.In, ast.NotIn)):
            if not isinstance(b, (str, list)) or (isinstance(b, str) and not isinstance(a, str)):
                raise BotError('in needs a list on its right, like  if mood in ["happy", "silly"]:')
            found = a in b
            return found if isinstance(op, ast.In) else not found
        return super().compare(op, a, b)

    def fits(self, items):
        if len(items) > MAX_LIST:
            raise BotError(f"That list got too long: {MAX_LIST} things is the most.")
        return items

    def eval(self, node, frame):
        if isinstance(node, ast.Name):
            self.at_name = node
        if isinstance(node, ast.List):
            self.tick()
            return self.fits([self.eval(e, frame) for e in node.elts])
        if isinstance(node, ast.Subscript):
            self.tick()
            target = self.eval(node.value, frame)
            if isinstance(target, dict) and not isinstance(node.slice, ast.Slice):
                return target[self.card_key(target, node.slice, frame, name=getattr(node.value, "id", "card"))]
            if isinstance(target, str) and isinstance(node.value, ast.Name) and node.value.id in self.loop_names \
                    and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                raise BotError(f'{node.value.id} is the word "{target[:20]}" here, not a card. If the list has the cards '
                               f'in quotes, like  ["ana", "ben"]  , take the quotes off:  [ana, ben]')      # 👥 a list of names, not cards
            return self.item(target, node.slice, frame)
        if isinstance(node, ast.JoinedStr):
            self.tick()
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(str(v.value))
                elif isinstance(v, ast.FormattedValue) and v.format_spec is None:
                    parts.append(show_value(self.eval(v.value, frame)))
                    self.ops += len(parts[-1])
                else:
                    raise BotError('Keep f-strings simple, like  f"Hi {name}"')
            text = "".join(parts)
            if len(text) > MAX_TEXT:
                raise BotError("That text got too long.")
            return text
        if isinstance(node, ast.Dict):
            self.tick()
            card = {}
            for k, v in zip(node.keys, node.values):
                if k is None:
                    raise BotError("** isn't part of Pixel Pals. Write each fact out, like  {\"name\": \"Rex\"}")
                key = self.eval(k, frame)
                if isinstance(key, bool) or not isinstance(key, (str, int)):
                    raise BotError('Each fact on a card needs a name in quotes, then a colon, like  {"food": "bone"}')
                card[key] = self.eval(v, frame)
                self.fits(card)
            return card
        if isinstance(node, ast.Set) and node.elts and all(isinstance(e, ast.Constant) for e in node.elts):
            raise BotError('On a card, each fact needs a name, a colon and a value, like  {"food": "bone"}  '
                           'For a list, use square brackets:  ["red", "blue"]')
        if isinstance(node, (ast.Tuple, ast.Set)):
            raise BotError('Use a list in square brackets, like  ["red", "blue"]')
        if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp, ast.Lambda)):
            raise BotError("That shortcut isn't part of Pixel Pals. Use a for loop instead.")
        if isinstance(node, ast.Attribute) and self.classes and (not isinstance(node.value, ast.Name)
                                                                 or node.value.id in frame.vars or node.value.id in self.globals.vars):
            thing = self.eval(node.value, frame)
            if isinstance(thing, Thing):          # 🐣 rex.name, self.points
                self.tick()
                if node.attr not in thing.facts:
                    have = ", ".join(thing.facts) or "nothing yet"
                    raise Oops("AttributeError", f"This {thing.kind.name} has no  {node.attr}  . It has: {have}. "
                                                 f"Give it one in  __init__  , like  self.{node.attr} = 0")
                return thing.facts[node.attr]
        if isinstance(node, ast.Attribute):
            held = self.globals.vars.get(node.value.id) if isinstance(node.value, ast.Name) else None
            if isinstance(frame.vars.get(getattr(node.value, "id", None)), dict) or isinstance(held, dict):
                raise BotError(f'To read a fact from a card, use square brackets:  {node.value.id}["{node.attr}"]')
            raise BotError("Dots aren't part of Pixel Pals, except  name.upper()  ,  .replace()  ,  .split()  , "
                           "and the facts of things made from your own class, like  rex.name")
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise BotError("Use whole numbers here, like 3 (not 3.5).")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) > MAX_TEXT:
            raise BotError(f"That's a lot of words! Keep each one under {MAX_TEXT} letters, "
                           f"or split them into two  say()  lines.")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "input" \
                and "input" not in self.funcs:
            raise BotError('Your pal can\'t ask questions with input(). Put the words in a variable '
                           'instead, like  name = "Luna"')
        if type(node).__name__ in ("TemplateStr", "NamedExpr", "Await", "Yield", "YieldFrom", "Starred"):
            raise BotError("That isn't part of Pixel Pals.")
        return super().eval(node, frame)

    def item(self, target, index, frame):
        if isinstance(index, ast.Slice) or not isinstance(target, (list, str)):
            raise BotError('[ ] picks one thing from a list, like  names[0]  (the first one is 0)')
        key = self.eval(index, frame)
        if isinstance(key, str) and isinstance(target, str):
            raise BotError(f'That holds words now, not a card, so it has no  "{key}"  fact. '
                           f'To change one fact on a card, write  card["{key}"] = ...  not  card = ...')
        if isinstance(key, str):
            raise BotError(f'A list uses position numbers, like  names[0]  . Only a card in {{ }} has fact names, like  ["{key}"]')
        if isinstance(key, bool) or not isinstance(key, int):
            raise BotError("Use a whole number in the [ ], like  names[0]  (the first one is 0)")
        if -len(target) <= key < len(target):
            return target[key]
        if not target:
            raise Oops("IndexError", f"[{key}] can't work because it's empty.")
        raise Oops("IndexError", f"There's nothing at position {key}. It has {len(target)} "
                       f"thing{'s' if len(target) != 1 else ''}, so the positions go from "
                       f"0 to {len(target) - 1}.")

    def card_key(self, card, index, frame, new=False, name="card"):
        """The fact name in  pet["food"] , checked: it has to be on the card, unless it's being set."""
        key = self.eval(index, frame)
        if isinstance(key, bool) or not isinstance(key, (str, int)):
            raise BotError('Put a fact name in the [ ], in quotes, like  pet["food"]')
        if new or key in card:
            return key
        if isinstance(key, str) and isinstance(index, ast.Constant) and (key in frame.vars or key in self.globals.vars):
            raise BotError(f'This card has no  "{key}"  . With quotes, "{key}" is just the word {key}. '
                           f'Take the quotes off to use your variable:  {name}[{key}]')
        names = [k for k in card if isinstance(k, str)]
        shown = ", ".join(f'"{k}"' for k in names[:6]) or "nothing yet"
        if isinstance(key, int) and names:
            raise BotError(f'A card has no positions, so [{key}] can\'t work. Use a fact name in quotes, like  ["{names[0]}"]  '
                           f'This card has: {shown}')
        near = [k for k in names if isinstance(key, str) and k.lower() == key.lower()] or \
            difflib.get_close_matches(str(key), names, 1, 0.7)
        if near:
            raise Oops("KeyError", f'This card has no  "{key}"  . Did you mean  "{near[0]}"  ? It has to match exactly.')
        raise Oops("KeyError", f'This card has no  "{key}"  on it. It has: {shown}.  To add one, write  {name}["{key}"] = ...  on its own line first.')

    def number(self, value, what):
        if value is None:
            raise BotError(f"{what} needs a number, but it got nothing back. "
                           f"If a def should hand back a number, check it has a return.")
        if isinstance(value, str) and value.strip().isdigit():
            raise BotError(f'{what} got  "{value}"  which is a word, not a number. Take the quotes off:  {value.strip()}')
        return super().number(value, what)

    def call_user(self, fn, args):
        need, spare = len(fn.args.args), getattr(fn, "_defaults", [])
        if spare and need - len(spare) <= len(args) < need:       # 🎛️ def wave(times=2): the missing ones take their defaults
            args = list(args) + spare[len(spare) - (need - len(args)):]
        if spare and len(args) != need:
            least = need - len(spare)
            raise BotError(f"{fn.name}() takes {least} to {need} things in its ( ). You gave it {len(args) or 'nothing'}.")
        if len(args) != need:          # plainer than "expected 1 thing(s) but got 0"
            if not need:
                raise BotError(f"{fn.name}() doesn't take anything in its ( ). Try  {fn.name}()")
            raise BotError(f"{fn.name}() needs {need} thing{'s' if need != 1 else ''} in its ( ), like  "
                           f"{fn.name}({', '.join(['3'] * need)})  . You gave it {len(args) or 'nothing'}.")
        return super().call_user(fn, args)

    def call(self, node, frame):
        if node.keywords:
            raise BotError("Commands don't take name=value here. Just put the value in the brackets.")
        if any(isinstance(a, ast.Starred) for a in node.args):
            raise BotError("* in a command isn't part of Pixel Pals.")
        if isinstance(node.func, ast.Attribute):
            return self.method(node, frame)
        if not isinstance(node.func, ast.Name):
            raise BotError('I can only run plain commands, like  jump()')
        name = node.func.id
        if name in self.funcs:
            self.own_calls[name] += 1
            return self.call_user(self.funcs[name], [self.eval(a, frame) for a in node.args])
        if name in self.classes:
            return self.make_thing(self.classes[name], [self.eval(a, frame) for a in node.args])
        args = [self.eval(a, frame) for a in node.args]
        if name in COMMANDS or name in SENSORS:
            if name not in self.commands:
                raise BotError(f"{name}() isn't open yet. You'll get it in a later chapter.")
            self.show.line = node.lineno
            if name in COMMANDS:
                self.show.do(name, args)
                return None
            return self.sensor(name, args)
        return self.helper(name, args, node, frame)

    def sensor(self, name, args):
        show = self.show
        if name == "touching":
            if len(args) != 1 or args[0] not in PROPS:
                raise BotError(f'touching() needs a thing, like  touching("star"). '
                               f"The things are: {word_list(PROPS)}.")
            show.log.append(("touching", (args[0],)))
            return show.props.get(show.x) == args[0]
        if args:
            raise BotError(f"{name}() doesn't need anything in its brackets.")
        show.log.append((name, ()))
        if name == "x":
            return show.x
        if name == "clicks":
            return show.click_count
        if name == "score":
            return show.points
        if name == "hungry":
            return show.since_food >= 3
        if name == "sleepy":
            return show.since_nap >= 4
        if not show.forecast:           # weather()
            show.forecast = show.rng.choice(["sun", "rain", "snow"])
            show.step("weather", kind=show.forecast)
        return show.forecast

    def helper(self, name, args, node, frame):
        if name == "len":
            if len(args) != 1 or not isinstance(args[0], (list, str, dict)):
                raise BotError('len() counts a list or some words, like  len(names)')
            return len(args[0])
        if name == "str":
            if len(args) != 1:
                raise BotError("str() takes one thing, like  str(8)")
            return show_value(args[0])
        if name == "int":
            if len(args) != 1:
                raise BotError('int() takes one thing, like  int("8")')
            if isinstance(args[0], str) and re.fullmatch(r"\s*-?\d{1,9}\s*", args[0]):
                return int(args[0])
            try:
                return self.number(args[0], "int()")
            except _TooLong:
                raise
            except BotError as e:
                raise Oops("ValueError", str(e)) from None      # 🛟  try: / except ValueError:  can catch it
        if name == "choice":
            if len(args) != 1 or not isinstance(args[0], (list, str)) or not args[0]:
                raise BotError('choice() picks from a list, like  choice(["happy", "silly"])')
            return self.show.rng.choice(args[0])
        if name == "randint":
            if len(args) != 2:
                raise BotError("randint() takes two numbers, like  randint(1, 6)")
            lo, hi = (self.number(a, "randint()") for a in args)
            if lo > hi:
                raise BotError("randint(a, b) needs a to be no bigger than b.")
            return self.show.rng.randint(lo, hi)
        if name in ("max", "min") and len(args) == 1 and isinstance(args[0], list):     # 🧺 max(scores)
            return self.pick_from(name, args[0])
        if name in ("max", "min"):
            if len(args) < 2:
                raise BotError(f"{name}() needs at least two numbers, like  {name}(2, 5)  , or a list, like  {name}(scores)")
            nums = [self.number(a, f"{name}()") for a in args]
            return max(nums) if name == "max" else min(nums)
        if name == "sum" and name not in self.funcs:          # 🧺 sum(scores)
            if len(args) != 1 or not isinstance(args[0], list):
                raise BotError("sum() adds up a list of numbers, like  sum(scores)")
            self.ops += len(args[0])
            return self.number(sum(self.number(n, "sum()") for n in args[0]), "sum()")
        if name == "sorted" and name not in self.funcs:       # 🧺 sorted(names)
            if len(args) != 1 or not isinstance(args[0], list):
                raise BotError("sorted() puts a list in order, like  sorted(names)")
            self.ops += len(args[0])
            return sorted(args[0], key=self.order_key(args[0], "sorted()"))
        if name == "abs":
            if len(args) != 1:
                raise BotError("abs() takes one number, like  abs(-3)")
            return abs(self.number(args[0], "abs()"))
        if name == "print":
            raise BotError('Your pal talks with say(), not print(). Try  say("Hello")')
        if name == "open":
            raise BotError('You don\'t need open() here. Your pal can use the commands in All words, '
                           'like  say("Hello")')
        if name == "range":
            raise BotError("range() goes in a for loop, like  for i in range(4):")
        held = frame.vars.get(name, self.globals.vars.get(name)) if name not in self.funcs else None
        if isinstance(held, dict):
            first = next((k for k in held if isinstance(k, str)), "name")
            raise BotError(f'{name} is a card, not a command. To get one fact from it, use square brackets:  {name}["{first}"]')
        if isinstance(held, list):
            raise BotError(f"{name} is a list, not a command. To get one thing from it, use square brackets:  {name}[0]")
        if isinstance(held, (str, int)) and not isinstance(held, bool):
            raise BotError(f"{name} holds {'words' if isinstance(held, str) else 'a number'}, not a command, so it can't have  ( )  after it. "
                           f"To show it, write  say({name})")
        if name in ("random", "rand", "dice") and name not in self.funcs:
            raise BotError("For a surprise number, use  randint(1, 6)  : the two numbers are the smallest and biggest it can be.")
        if name in ("walk", "move", "go"):
            raise BotError(f"There's no {name}(). Your pal walks with  right(3)  or  left(3)")
        known = [c for c in COMMANDS + tuple(SENSORS) if c in self.commands] + list(self.funcs) + list(HELPERS) + ["range"]
        near = difflib.get_close_matches(name.lower(), known, 1, 0.65)
        if near:
            shown = "range(5)" if near[0] == "range" else USAGE.get(near[0], near[0] + "()")
            raise BotError(f"I don't know '{name}'. Did you mean  {shown}  ?")
        if name in self.named:
            raise BotError(f"Your new command {name} is made further down. Python reads from the top, "
                           f"so move the  def {name}():  lines up above the line that uses it.")
        raise BotError(f"I don't know the command '{name}'. Check the spelling, or make it "
                       f"yourself with  def {name}():")

    def order_key(self, items, what):
        """sorted() and max() of a list: all numbers or all words, not both."""
        if all(isinstance(v, int) and not isinstance(v, bool) for v in items):
            return None
        if all(isinstance(v, str) for v in items):
            return str.lower
        raise BotError(f"{what} needs a list that's all numbers or all words, not both.")

    def pick_from(self, name, items):
        if not items:
            raise Oops("ValueError", f"{name}() can't pick from an empty list.")
        self.ops += len(items)
        key = self.order_key(items, f"{name}()")
        return (max if name == "max" else min)(items, key=key)

    def make_thing(self, cls, args):
        """🐣 Pet("Rex"): a new thing from the class, with __init__ run on it."""
        self.tick()
        self.things += 1
        if self.things > MAX_THINGS:
            raise BotError(f"That's a lot of things! Make fewer than {MAX_THINGS}.")
        thing, init = Thing(cls), cls.methods.get("__init__")
        if init is None:
            if args:
                raise BotError(f"{cls.name}() doesn't take anything in its ( ) yet. To give it something, "
                               f"add  def __init__(self, name):  to the class.")
            return thing
        need = len(init.args.args) - 1
        if len(args) != need:
            raise BotError(f"{cls.name}() needs {need} thing{'s' if need != 1 else ''} in its ( ), one for each name "
                           f"after self in  def __init__  . You gave it {len(args) or 'nothing'}.")
        self.call_user(init, [thing] + list(args))
        return thing

    def method(self, node, frame):
        name = node.func.attr
        target = self.eval(node.func.value, frame)
        if isinstance(target, Thing):               # 🐣 rex.hello()
            fn = target.kind.methods.get(name)
            if fn is None or name == "__init__":
                have = ", ".join(f"{m}()" for m in target.kind.methods if m != "__init__") or "none yet"
                raise Oops("AttributeError", f"A {target.kind.name} can't  .{name}()  . Its own commands are: {have}.")
            args = [self.eval(a, frame) for a in node.args]
            need = len(fn.args.args) - 1
            if len(args) != need:
                raise BotError(f".{name}() needs {need} thing{'s' if need != 1 else ''} in its ( ) (self is filled in "
                               f"by itself). You gave it {len(args) or 'nothing'}.")
            self.own_calls[name] += 1
            return self.call_user(fn, [target] + args)
        if isinstance(target, str) and name == "replace":      # 🔠 "I like cats".replace("cats", "dogs")
            args = [self.eval(a, frame) for a in node.args]
            if len(args) != 2 or not all(isinstance(a, str) for a in args):
                raise BotError('.replace() takes two words: the old one and the new one, like  .replace("cats", "dogs")')
            self.ops += len(target)
            out = target.replace(*args)
            if len(out) > MAX_TEXT:
                raise BotError("That text got too long.")
            return out
        if isinstance(target, str) and name == "split":        # 🔠 "red blue green".split()
            args = [self.eval(a, frame) for a in node.args]
            if len(args) > 1 or (args and (not isinstance(args[0], str) or not args[0])):
                raise BotError('.split() cuts words apart at the spaces. To cut at something else, give it one thing, like  .split(",")')
            self.ops += len(target)
            return self.fits(target.split(*args))
        if name in ("len", "length", "size", "count") and isinstance(target, (str, list)) and isinstance(node.func.value, ast.Name):
            raise BotError(f"To count, put it inside  len( )  like this:  len({node.func.value.id})")
        if isinstance(target, str) and name in ("upper", "lower") and not node.args:
            self.tick()
            return getattr(target, name)()
        if isinstance(target, dict):
            first = next((k for k in target if isinstance(k, str)), "name")
            card = getattr(node.func.value, "id", "card")
            raise BotError(f'.{name}() isn\'t part of Pixel Pals. On a card, use square brackets, like  {card}["{first}"]  '
                           f'To go through every fact name, use  for key in {card}:')
        if isinstance(target, list) and name == "append" and len(node.args) == 1:
            target.append(self.eval(node.args[0], frame))
            self.fits(target)
            return None
        raise BotError(f".{name}() isn't part of Pixel Pals. You can use .upper(), .lower(), .replace(), .split() "
                       f"and, on a list, .append()")

    def run_try(self, node, frame):
        """🛟 try: ... except: ... runs the except part when the try part makes a mistake it can catch."""
        if node.orelse or node.finalbody:
            raise BotError("Keep it to  try:  and  except:  here (no else: or finally:).")
        for h in node.handlers:
            if h.name:
                raise_at(h.lineno, "Write just  except:  or  except ValueError:  here, without  as  .")
            if h.type is not None and not (isinstance(h.type, ast.Name) and h.type.id in CATCHES):
                raise_at(h.lineno, f"except can catch {', '.join(CATCHES[:-1])}. Or write just  except:  for any of them.")
        self.tick()
        try:
            self.run_block(node.body, frame)
        except Oops as oops:
            h = next((h for h in node.handlers if h.type is None or h.type.id in ("Exception", oops.kind)), None)
            if h is None:
                raise
            self.caught.append(oops.kind)
            self.run_block(h.body, frame)

    def make_class(self, node, frame):
        """🐣 class Pet: with defs inside, each starting with self."""
        if not frame.module:
            raise BotError("Make each class at the top of your code, not inside a def or a loop.")
        if node.bases or node.keywords or node.decorator_list:
            raise BotError(f"Keep classes simple:  class {node.name}:  with nothing in brackets.")
        if node.name in self.sensors or node.name in self.funcs:
            raise BotError(f"{node.name} is already a command, so give your class another name.")
        methods = {}
        for item in node.body:
            if isinstance(item, ast.Pass) or (isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant)
                                              and isinstance(item.value.value, str)):
                continue
            if not isinstance(item, ast.FunctionDef):
                raise_at(item.lineno, f"Inside a class, each part is a def, like  def hello(self):")
            a = item.args
            if not a.args or a.args[0].arg != "self":
                raise_at(item.lineno, f"Each def in a class starts with self, like  def {item.name}(self):")
            if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs or a.defaults or item.decorator_list:
                raise_at(item.lineno, f"Keep it simple, like  def {item.name}(self, n):")
            item._names = _function_names(item)
            methods[item.name] = item
        node.methods = methods
        self.classes[node.name] = node

    def make_def_with_defaults(self, node, frame):
        """🎛️ def wave(times=2): a default is a number, words, True or False, written right there."""
        a = node.args
        if not frame.module:
            raise BotError("Make each def at the top level, not inside another function.")
        if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs or node.decorator_list:
            raise BotError("Keep functions simple, like  def wave(times=2):")
        spare = []
        for d in a.defaults:
            if not (isinstance(d, ast.Constant) and isinstance(d.value, (int, str, bool)) and not isinstance(d.value, float)):
                raise_at(node.lineno, "A default is a number or words written right there, like  times=2  or  word=\"Hi\"")
            spare.append(d.value)
        if node.name in self.funcs and self.funcs[node.name] is not node:
            raise BotError(f"There are two  def {node.name}():  — keep just one.")
        node._names = _function_names(node)
        node._defaults = spare
        self.funcs[node.name] = node

    def set_fact(self, node, frame):
        """🐣 self.name = name, self.points += 1"""
        spot = node.target if isinstance(node, ast.AugAssign) else node.targets[0]
        self.tick()
        thing = self.eval(spot.value, frame)
        if not isinstance(thing, Thing):
            raise BotError("Only things made from your own class keep facts with a dot, like  self.name = name")
        value = self.eval(node.value, frame)
        if isinstance(node, ast.AugAssign):
            if spot.attr not in thing.facts:
                raise Oops("AttributeError", f"This {thing.kind.name} has no  {spot.attr}  yet, so there's nothing to add to. "
                                             f"Start it in  __init__  , like  self.{spot.attr} = 0")
            value = self.math(node.op, thing.facts[spot.attr], value)
        thing.facts[spot.attr] = value
        if len(thing.facts) > MAX_FACTS:
            raise BotError(f"A thing can keep {MAX_FACTS} facts at most.")

    def run_statement(self, node, frame):
        if isinstance(node, ast.Try):
            return self.run_try(node, frame)
        if isinstance(node, ast.ClassDef):
            return self.make_class(node, frame)
        if isinstance(node, ast.FunctionDef) and node.args.defaults and node.name not in self.sensors:
            return self.make_def_with_defaults(node, frame)
        if isinstance(node, (ast.Assign, ast.AugAssign)) and isinstance(node.target if isinstance(node, ast.AugAssign) else node.targets[0], ast.Attribute):
            if isinstance(node, ast.Assign) and len(node.targets) != 1:
                raise BotError("Give each one its own line, like  self.name = name")
            return self.set_fact(node, frame)
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and frame.module \
                and node.target.id not in self.globals.vars and node.target.id not in self.sensors and node.target.id not in self.funcs:
            name = node.target.id
            raise BotError(f"{name} has nothing in it yet. Start it on a line above this one, like  {name} = 0")
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.BinOp) and not frame.module:
            raise BotError(f"This line works out  {ast.unparse(node.value)}  and then forgets it. "
                           f"To hand the answer back from your def, write  return {ast.unparse(node.value)}")
        if isinstance(node, ast.Return) and frame.module:
            raise_at(node.lineno, "return only works inside a def. Put the def line above it, "
                                  "then push the return in under the def.")
        if isinstance(node, (ast.If, ast.While)):
            self.whole_questions(node.test, node.lineno)
        if isinstance(node, ast.For):
            self.tick()
            if not isinstance(node.target, ast.Name):
                raise BotError("A for loop needs one simple name, like  for name in names:")
            if node.orelse:
                raise BotError("for ... else isn't part of Pixel Pals.")
            it = node.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
                nums = [self.number(self.eval(a, frame), "range()") for a in it.args]
                if it.keywords or not 1 <= len(nums) <= 3 or (len(nums) == 3 and nums[2] == 0):
                    raise BotError("range() takes 1 to 3 numbers, and the step can't be 0.")
                values = range(*nums)
            else:
                seq = self.eval(it, frame)
                if isinstance(seq, int) and not isinstance(seq, bool):
                    raise BotError(f"To repeat {seq} times write  for i in range({seq}):")
                if not isinstance(seq, (list, str, dict)):
                    raise BotError("A for loop goes through a list or range(), like  for i in range(4):")
                values = list(seq)       # a card gives its fact names
            for value in values:
                self.tick()
                self.assign(node.target.id, value, frame)
                if not self.run_loop_body(node.body, frame):
                    break
            return
        if isinstance(node, ast.While) and node.orelse:
            raise BotError("while ... else isn't part of Pixel Pals.")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise BotError("You don't need import here. choice() and randint() are already ready to use.")
        if isinstance(node, (ast.Assign, ast.AugAssign)) and isinstance(getattr(node, "target", None) or node.targets[0], ast.Subscript) \
                and (isinstance(node, ast.AugAssign) or len(node.targets) == 1):
            spot = node.target if isinstance(node, ast.AugAssign) else node.targets[0]
            self.tick()
            card = self.eval(spot.value, frame)
            if isinstance(card, dict) and not isinstance(spot.slice, ast.Slice):
                key = self.card_key(card, spot.slice, frame, new=isinstance(node, ast.Assign), name=getattr(spot.value, "id", "card"))
                value = self.eval(node.value, frame)
                card[key] = self.math(node.op, card[key], value) if isinstance(node, ast.AugAssign) else value
                self.fits(card)
                return
            raise BotError("Changing one thing in a list isn't part of Pixel Pals. Make a new variable instead.")
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Subscript) for t in node.targets):
            raise BotError("Changing one thing in a list isn't part of Pixel Pals. Make a new variable instead.")
        if isinstance(node, ast.Assign) and any(isinstance(t, (ast.Tuple, ast.List)) for t in node.targets):
            raise BotError("Give each variable its own line, like  a = 1")
        if isinstance(node, ast.FunctionDef) and node.name in self.sensors:
            raise BotError(f"{node.name}() is already a command, so give your move another "
                           f"name, like  def my_{node.name}():")
        if isinstance(node, ast.Expr) and not isinstance(node.value, ast.Call) and not (
                isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            v = node.value
            if isinstance(v, ast.Name) and (v.id in self.sensors or v.id in self.funcs):
                raise BotError(f"To use {v.id}, add brackets:  {v.id}()")
            if isinstance(v, ast.Subscript) and isinstance(v.value, ast.Name) and v.value.id in COMMANDS + tuple(SENSORS):
                raise BotError(round_brackets(v.value.id, ast.unparse(v.slice)))
            if isinstance(v, ast.BinOp) and isinstance(v.left, ast.Name) and isinstance(v.op, (ast.Add, ast.Sub)):
                raise BotError(f"To change {v.left.id}, keep the answer in it:  {v.left.id} = {ast.unparse(v)}")
            if isinstance(v, ast.Compare) and isinstance(v.left, ast.Name) and len(v.ops) == 1 \
                    and isinstance(v.ops[0], ast.Eq):
                right = v.comparators[0]
                shown = f'"{right.value}"' if isinstance(right, ast.Constant) and isinstance(right.value, str) else ast.unparse(right)
                raise BotError(f"To keep something in  {v.left.id}  use one  =  like  "
                               f"{v.left.id} = {shown}   Two  ==  is for asking if two things are the same.")
            raise BotError('That line doesn\'t do anything on its own. Words need  say("...")  '
                           'and commands need brackets, like  jump()')
        if isinstance(node, (ast.With, ast.Delete, ast.Raise,
                             ast.Assert, ast.Nonlocal, ast.AsyncFunctionDef)) or \
                type(node).__name__ in ("Match", "TypeAlias", "TryStar"):
            raise BotError("That kind of line isn't part of Pixel Pals.")
        try:
            super().run_statement(node, frame)
        except (_Break, _Continue):
            if not self.outside_loop(node):
                raise                  # a real loop takes it, or the function call explains it
            raise_at(node.lineno, "break and continue only work inside a loop. "
                                  "Put the line under a  for  or  while  loop.")

    def whole_questions(self, test, line):
        """if pet == "cat" or "dog":  is always yes in Python. Each side of and / or has to be a whole question."""
        for n in ast.walk(test):
            if not isinstance(n, ast.BoolOp):
                continue
            bare = next((v for v in n.values if isinstance(v, ast.Constant) and not isinstance(v.value, bool)), None)
            if bare is None:
                continue
            word = "and" if isinstance(n.op, ast.And) else "or"
            asked = next((v for v in n.values if isinstance(v, ast.Compare) and len(v.ops) == 1), None)
            if asked is not None:
                shown = lambda node: re.sub(r"'([^'\"]*)'", r'"\1"', ast.unparse(node))      # the quotes they type
                whole = f"{shown(asked.left)} {shown(asked).split(' ', 2)[1]} {shown(bare)}"
                raise_at(line, f"Each side of  {word}  needs a whole question. Write  {shown(asked)} {word} {whole}")
            raise_at(line, f"Each side of  {word}  needs a whole question, like  animal == \"cat\" {word} animal == \"dog\"")

    def outside_loop(self, node):
        """Whether a break or continue has no loop in the function around it to belong to."""
        while id(node) in self.parent:
            node = self.parent[id(node)]
            if isinstance(node, (ast.For, ast.While)):
                return False
            if isinstance(node, ast.FunctionDef):
                return True
        return True


def raise_at(line, text):
    error = BotError(text)
    error.line = line
    raise error


# ---- Running a show ---------------------------------------------------------------

class Report:
    """What happened in one run, in the terms a mission's stars ask about."""

    def __init__(self, show, tree, director, code=""):
        self.log = show.log
        self.counts = Counter(name for name, _ in show.log)
        self.said = [str(s["text"]) for s in show.steps if s["do"] == "say"]
        self.notes = [(s["name"], s["beats"]) for s in show.steps if s["do"] == "note"]
        self.wears = [s["key"] for s in show.steps if s["do"] == "wear"]
        self.worn = dict(show.wear)
        self.walks = [s["by"] for s in show.steps if s["do"] == "walk"]
        self.poses = {s["frame"] for s in show.steps if s["do"] == "pose"} | show.posed
        self.x = show.x
        self.score = show.points
        self.forecast = show.forecast
        self.friend_said = [str(s["text"]) for s in show.steps if s["do"] == "friend_say"]
        self.reacts = [show.log[a:b] for a, b in zip(show.fired, show.fired[1:] + [len(show.log)])]
        self.others = [self]
        self.own_calls = director.own_calls if director else Counter()
        self.values = dict(director.globals.vars) if director else {}
        nodes = list(ast.walk(tree)) if tree else []
        count = lambda kind: sum(isinstance(n, kind) for n in nodes)
        self.fors, self.whiles, self.ifs = count(ast.For), count(ast.While), count(ast.If)
        self.elses = sum(1 for n in nodes if isinstance(n, ast.If) and n.orelse)
        defs = [n for n in nodes if isinstance(n, ast.FunctionDef)]
        self.defs = [d.name for d in defs if not d.name.startswith("on_")]
        self.events = sorted(d.name[3:] for d in defs if d.name.startswith("on_"))
        self.params = sum(len(d.args.args) for d in defs if not d.name.startswith("on_"))
        self.fstrings = sum(1 for n in nodes if isinstance(n, ast.JoinedStr)
                            and any(isinstance(v, ast.FormattedValue) for v in n.values))      # f"jumps jumps!" fills nothing in
        self.lists = count(ast.List)
        self.changes = count(ast.AugAssign) + sum(
            1 for n in nodes if isinstance(n, ast.Assign) and any(
                isinstance(m, ast.Name) and m.id in [getattr(t, "id", "") for t in n.targets]
                for m in ast.walk(n.value)))
        self.range_name = any(
            isinstance(n, ast.For) and isinstance(n.iter, ast.Call)
            and any(isinstance(a, ast.Name) for a in n.iter.args) for n in nodes)
        self.range_len = any(                    # for i in range(len(word)):
            isinstance(n, ast.For) and isinstance(n.iter, ast.Call)
            and isinstance(n.iter.func, ast.Name) and n.iter.func.id == "range"
            and any(isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id == "len"
                    for a in n.iter.args) for n in nodes)
        self.returns = count(ast.Return)         # return lines, with or without a value
        self.return_values = sum(1 for n in nodes
                                 if isinstance(n, ast.Return) and n.value is not None)
        self.return_calls = Counter(             # commands used inside  return ...
            call.func.id for ret in nodes if isinstance(ret, ast.Return) and ret.value is not None
            for call in ast.walk(ret.value)
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name))
        self.return_names = {                   # the variables  return  hands back
            name.id for ret in nodes if isinstance(ret, ast.Return) and ret.value is not None
            for name in ast.walk(ret.value) if isinstance(name, ast.Name)}
        self.call_in_call = Counter()            # double() in say(double(3)), jumps_for() in range(...)
        for call in nodes:
            if isinstance(call, ast.Call):
                for arg in call.args:
                    for inner in ast.walk(arg):
                        if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
                            self.call_in_call[inner.func.id] += 1
        self.range_funcs = tuple(                # the defs called inside range( ... )
            a.func.id for n in nodes if isinstance(n, ast.For)
            and isinstance(n.iter, ast.Call) and isinstance(n.iter.func, ast.Name)
            and n.iter.func.id == "range"
            for a in n.iter.args if isinstance(a, ast.Call) and isinstance(a.func, ast.Name))
        self.upper = sum(1 for n in nodes if isinstance(n, ast.Attribute) and n.attr in ("upper", "lower"))
        self.randoms = sum(1 for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                           and n.func.id in ("choice", "randint"))
        self.calls = Counter(n.func.id for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name))
        self.methods = Counter(n.func.attr for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute))
        self.adds = count(ast.AugAssign)
        self.elifs = sum(1 for n in nodes if isinstance(n, ast.If) and len(n.orelse) == 1
                         and isinstance(n.orelse[0], ast.If) and n.orelse[0].col_offset == n.col_offset)
        self.positions = set()          # numbers used in [ ], like the 0 in moods[0]
        for n in nodes:
            if isinstance(n, ast.Subscript):
                try:
                    self.positions.add(ast.literal_eval(n.slice))
                except (ValueError, TypeError, SyntaxError):
                    pass
        self.loops_over = [n.iter.id for n in nodes if isinstance(n, ast.For) and isinstance(n.iter, ast.Name)]
        # 🗂️ Fact cards: { } cards, facts read with card["name"], set with card["name"] = ..., looked up with card[sky]
        # 🔍 Find It: the loop patterns. In a for loop, an if that keeps the biggest (best = s), adds to a
        # new list (big.append(s)) or remembers it found something (found = True); and what starts above the loop.
        loop_ifs = [(f, i) for f in nodes if isinstance(f, ast.For) for i in ast.walk(f) if isinstance(i, ast.If)]
        tested = lambda i: {m.id for m in ast.walk(i.test) if isinstance(m, ast.Name)}
        self.keeps = {a.targets[0].id for f, i in loop_ifs for a in i.body if isinstance(a, ast.Assign)
                      and isinstance(a.targets[0], ast.Name) and isinstance(a.value, ast.Name)
                      and a.targets[0].id in tested(i) and isinstance(f.target, ast.Name) and a.value.id == f.target.id}
        self.filters = {c.value.func.value.id for f, i in loop_ifs for c in i.body if isinstance(c, ast.Expr)
                        and isinstance(c.value, ast.Call) and isinstance(c.value.func, ast.Attribute) and c.value.func.attr == "append"
                        and isinstance(c.value.func.value, ast.Name)}
        self.flags = {a.targets[0].id for f, i in loop_ifs for a in i.body if isinstance(a, ast.Assign)
                      and isinstance(a.targets[0], ast.Name) and isinstance(a.value, ast.Constant) and a.value.value is True}
        top = tree.body if tree else []
        first_loop = next((n for n, s in enumerate(top) if isinstance(s, ast.For)), len(top))
        self.starts = {s.targets[0].id: s.value for s in top[:first_loop] if isinstance(s, ast.Assign) and len(s.targets) == 1
                       and isinstance(s.targets[0], ast.Name)}
        self.starts_empty = {k for k, v in self.starts.items() if isinstance(v, ast.List) and not v.elts}
        self.after_ifs = {n.id for s in top[first_loop + 1:] if isinstance(s, ast.If) for n in ast.walk(s.test) if isinstance(n, ast.Name)}
        self.ands = sum(1 for n in nodes if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.And))
        self.ors = sum(1 for n in nodes if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or))
        self.not_sames = sum(1 for n in nodes if isinstance(n, ast.Compare) for op in n.ops if isinstance(op, ast.NotEq))
        self.cards = count(ast.Dict)
        word_key = lambda n: isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)
        held_card = lambda n: isinstance(n.value, ast.Name) and isinstance(self.values.get(n.value.id), dict)
        sets = {id(t) for n in nodes if isinstance(n, (ast.Assign, ast.AugAssign))
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Subscript)}
        reads = [n for n in nodes if isinstance(n, ast.Subscript) and id(n) not in sets and held_card(n)]
        self.card_reads = sum(1 for n in reads if word_key(n))
        self.card_keys_read = {n.slice.value for n in reads if word_key(n)}
        self.card_lookups = sum(1 for n in reads if isinstance(n.slice, ast.Name))
        self.card_sets = sum(1 for n in nodes if isinstance(n, ast.Subscript) and id(n) in sets and held_card(n))
        self.read_in = Counter(n.func.id for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                               and any(isinstance(a, ast.Subscript) and held_card(a) for a in n.args))
        self.biggest_card = max((len(v) for v in self.values.values() if isinstance(v, dict)), default=0)
        self.card_counts = sum(1 for n in nodes if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Subscript)
                               and isinstance(n.target.slice, ast.Name) and held_card(n.target))      # votes[snack] += 1
        self.card_loops = sum(1 for n in nodes if isinstance(n, ast.For) and isinstance(n.iter, ast.Name)
                              and isinstance(self.values.get(n.iter.id), dict))                         # for key in card:
        self.lookup_ifs = sum(1 for n in nodes if isinstance(n, ast.If) and any(
            isinstance(m, ast.Subscript) and isinstance(m.slice, ast.Name) and held_card(m) for m in ast.walk(n.test)))
        # ⏩ Shortcuts: in asks if something is in a list, break stops a loop, range(2, 11, 2) counts by twos.
        self.ins = sum(1 for n in nodes if isinstance(n, ast.If) for m in ast.walk(n.test)
                       if isinstance(m, ast.Compare) and any(isinstance(o, ast.In) for o in m.ops))
        self.breaks = sum(1 for f, i in loop_ifs for b in i.body if isinstance(b, ast.Break))
        self.range_steps = sum(1 for n in nodes if isinstance(n, ast.For) and isinstance(n.iter, ast.Call)
                               and isinstance(n.iter.func, ast.Name) and n.iter.func.id == "range" and len(n.iter.args) == 3)
        # 👥 Team Cards: a loop through a list of cards, like  for friend in team:  or  for friend in [ana, ben]:
        teams = [t for n in nodes if isinstance(n, ast.For) for t in [self.held_list(n.iter)]
                 if len(t) >= 2 and all(isinstance(c, dict) for c in t)]
        self.team = teams[0] if teams else []
        self.card_lists = len(teams)
        self.adds_to = {n.target.id for n in nodes if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
        self.card_adds = sum(1 for n in nodes if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)
                             and isinstance(n.value, ast.Subscript) and held_card(n.value))      # total += friend["stars"]
        # The chapters after 🏁 Big Challenge: word tricks, helpers, defaults, grids, try, while True, classes.
        self.caught = list(director.caught) if director else []        # 🛟 the kinds of mistake except: caught
        self.made = director.things if director else 0                  # 🐣 things made from a class
        self.tries = count(ast.Try)
        self.classes = [n.name for n in nodes if isinstance(n, ast.ClassDef)]
        self.methods_made = [f.name for c in nodes if isinstance(c, ast.ClassDef) for f in c.body if isinstance(f, ast.FunctionDef)]
        self.self_facts = {t.attr for n in nodes if isinstance(n, (ast.Assign, ast.AugAssign))
                           for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Attribute)}
        self.fact_adds = sum(1 for n in nodes if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Attribute))
        self.defaults = sum(len(d.args.defaults) for d in defs)
        spare = {d.name: (len(d.args.args), len(d.args.defaults)) for d in defs if d.args.defaults}
        self.default_calls = sum(1 for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                 and n.func.id in spare and len(n.args) < spare[n.func.id][0])      # wave_hi() leaves times to its default
        self.while_trues = sum(1 for n in nodes if isinstance(n, ast.While) and isinstance(n.test, ast.Constant) and n.test.value is True)
        self.loop_breaks = sum(1 for w in nodes if isinstance(w, (ast.While, ast.For)) for b in ast.walk(w) if isinstance(b, ast.Break))
        self.grid_reads = sum(1 for n in nodes if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Subscript))
        self.grids = [v for v in self.values.values() if isinstance(v, list) and v and all(isinstance(x, list) for x in v)]
        self.lines = len(tree.body) if tree else 0
        self.code_lines = sum(1 for line in code.split("\n")
                              if line.strip() and not line.strip().startswith("#"))

        def depth(node):
            """How deep the loops go: 1 for a plain loop, 2 for a loop inside one.
            Walked with a stack, because student code can stack things very deep."""
            deepest, stack = 0, [(node, 0)]
            while stack:
                node, deep = stack.pop()
                deep = deep + 1 if isinstance(node, (ast.For, ast.While)) else deep
                deepest = max(deepest, deep)
                stack.extend((child, deep) for child in ast.iter_child_nodes(node))
            return deepest
        self.loop_depth = depth(tree) if tree else 0

    def held_list(self, node):
        """The list a for loop goes through, as it was at the end, or []."""
        if isinstance(node, ast.Name):
            held = self.values.get(node.id)
            return held if isinstance(held, list) else []
        if not isinstance(node, ast.List):
            return []
        out = []
        for e in node.elts:
            if isinstance(e, ast.Name):
                out.append(self.values.get(e.id))
                continue
            try:
                out.append(ast.literal_eval(e))
            except (ValueError, TypeError, SyntaxError, RecursionError):
                return []
        return out

    def n(self, name):
        return self.counts[name]

    def said_var(self):
        words = [v for v in self.values.values() if isinstance(v, str) and v]
        return sum(1 for s in self.said for w in words if w in s or w.upper() in s or w.lower() in s)

    def did(self, event_number, name):
        return event_number < len(self.reacts) and \
            any(n == name for n, _ in self.reacts[event_number])

    def first(self, *names):
        """True if these commands happened, in this order."""
        at = 0
        for name, _ in self.log:
            if at < len(names) and name == names[at]:
                at += 1
        return at == len(names)


def perform(code, pal=PIP, events=(), seed=0, commands=EVERYTHING, setup=None):
    """Run a program. `events` are clicks, like "click", "feed" or "key:left"."""
    show = Show(pal, seed)
    error, line, director = None, None, None
    if setup:
        setup(show)
    try:
        director = Director(code, show, commands)
        director.run()
        for event in list(events)[:MAX_EVENTS]:
            kind, _, key = str(event).partition(":")
            if kind not in EVENTS or (kind == "key" and key not in KEYS):
                continue
            director.fire(kind, key or None)
    except _TooLong as e:
        error, line = str(e), e.line
    except BotError as e:
        error, line = str(e), e.line
        if "That's a very long show" in error and director and any(isinstance(n, ast.While) for n in ast.walk(director.tree)):
            why = ("Your pal got to the edge and can't walk any further, so the loop's question stays yes. "
                   "Check which way it walks, and the number and the  <  or  >  in the while line." if "x()" in code and show.x in (0, SPOTS - 1)
                   else "Something pushed in under the  while  has to change each time round, so its question ends up no.")
            error = re.sub(r"That's a very long show!.*", "Your while loop never stopped! " + why, error)
    except RecursionError:
        error = ("Your code has too many things stacked on one line. Split it into smaller "
                 "lines, and check that a list doesn't have itself inside it.")
    return {"steps": show.steps, "after": show.steps[show.mark:], "error": error, "line": line,
            "events": sorted(f[3:] for f in (director.funcs if director else {}) if f[3:] in EVENTS
                             and f.startswith("on_")),
            "report": Report(show, getattr(director, "tree", None), director, code)}


def public(result):
    """What the browser gets of a run."""
    return {k: result[k] for k in ("steps", "error", "line", "events")}


# ---- Missions ------------------------------------------------------------------

def _mark(spot):
    def setup(show):
        show.step("mark", at=spot)
    return setup


# What counts as one action in a My Move.
MOVE_ACTIONS = ("say", "jump", "right", "left", "wave", "dance", "cheer", "spin", "hearts", "stars", "confetti", "feel")
MOVE_BIG = 8               # this many actions earns a big finish


def _actions(r):
    return sum(r.n(name) for name in MOVE_ACTIONS)


def _pets_on(r):
    """The pets brought on stage, in order."""
    return [args[0] for name, args in r.log if name == "pet" and args and str(args[0]).lower() != "none"]


def _tricks(r):
    return [str(args[0]).lower() for name, args in r.log if name == "pet_trick" and args]


def _outfits(r):
    """The real things a show put on, leaving out wear("none")."""
    return [key for key in r.wears if key != "none"]


def _moves_between_wears(r):
    """How many outfit changes had a move shown off before the next one."""
    shown, changes = False, 0
    for name, _ in r.log:
        if name == "wear":
            if shown:
                changes += 1
            shown = False
        elif name in MOVE_ACTIONS:
            shown = True
    return changes


CHAPTERS = [
    {"key": "a", "name": "Opening Night", "icon": "🎭"},
    {"key": "h", "name": "Come Alive", "icon": "✨"},
    {"key": "b", "name": "Again! Again!", "icon": "🔁"},
    {"key": "m", "name": "My Move", "icon": "🌟"},
    {"key": "d", "name": "Dress Up", "icon": "👗"},
    {"key": "e", "name": "Pet Tricks", "icon": "🐾"},
    {"key": "t", "name": "Encore!", "icon": "🎪"},
    {"key": "l", "name": "Count on Me", "icon": "🔢"},
    {"key": "v", "name": "Name Tags", "icon": "🏷️"},
    {"key": "w", "name": "Smart Pal", "icon": "🧠"},
    {"key": "r", "name": "Surprise!", "icon": "🎲"},
    {"key": "k", "name": "Click Me!", "icon": "🖱️"},
    {"key": "c", "name": "Keep Going", "icon": "⏳"},
    {"key": "j", "name": "My List", "icon": "📋"},
    {"key": "s", "name": "Keep Score", "icon": "🏆"},
    {"key": "n", "name": "Loop in a Loop", "icon": "🪆"},
    {"key": "u", "name": "Make Music", "icon": "🎵"},
    {"key": "p", "name": "Word Play", "icon": "🔤"},
    {"key": "g", "name": "Give It Back", "icon": "📦"},
    {"key": "o", "name": "And, Or, Not", "icon": "🔀"},
    {"key": "f", "name": "Fact Cards", "icon": "🗂️"},
    {"key": "y", "name": "Count It Up", "icon": "🧮"},
    {"key": "z", "name": "Find It", "icon": "🔍"},
    {"key": "q", "name": "Shortcuts", "icon": "⏩"},
    {"key": "i", "name": "Team Cards", "icon": "👥"},
    {"key": "x", "name": "Big Challenge", "icon": "🏁"},
    # After 🏁 Big Challenge (Dec 7): the bridge to the 🕹️ Arcade's real Python. Every letter was
    # taken, so these keys have two letters.
    {"key": "wt", "name": "Word Tricks", "icon": "🔠"},
    {"key": "hp", "name": "Python's Helpers", "icon": "🧺"},
    {"key": "df", "name": "Handy Defaults", "icon": "🎛️"},
    {"key": "gr", "name": "Grid World", "icon": "🟩"},
    {"key": "op", "name": "Oops-proof", "icon": "🛟"},
    {"key": "gl", "name": "Game Loop", "icon": "🔄"},
    {"key": "cl", "name": "My Own Kind of Thing", "icon": "🐣"},
    {"key": "pp", "name": "Python Pro", "icon": "🎓"},
]

# The teacher page's "Where the class is" strip has one tile per chapter, so
# these are the names for a tile that has to stay small on a projector.
CHAPTER_SHORT = {
    "a": "Opening Night", "h": "Come Alive", "b": "Again!", "m": "My Move",
    "d": "Dress Up", "e": "Pet Tricks",
    "t": "Encore!", "l": "Count on Me", "v": "Name Tags", "w": "Smart Pal",
    "r": "Surprise!", "k": "Click Me!", "c": "Keep Going", "j": "My List",
    "s": "Keep Score", "n": "Loop in Loop", "u": "Music", "p": "Word Play",
    "g": "Give Back", "o": "And Or Not", "f": "Fact Cards", "y": "Count It Up", "z": "Find It",
    "q": "Shortcuts", "i": "Team Cards", "x": "Challenge",
    "wt": "Word Tricks", "hp": "Helpers", "df": "Defaults", "gr": "Grid World",
    "op": "Oops-proof", "gl": "Game Loop", "cl": "Classes", "pp": "Python Pro",
}

# The projector says what each chapter teaches in Python's own words, so a visitor
# can see it's a coding class. Short: it sits under a small chapter tile.
CHAPTER_PY = {
    "a": "functions", "h": "functions", "b": "for loops", "m": "for loops",
    "d": "for loops", "e": "for loops", "t": "arguments", "l": "lists",
    "v": "variables", "w": "if", "r": "random", "k": "if / else", "c": "while loops",
    "j": "lists", "s": "elif", "n": "nested loops", "u": "def", "p": "strings",
    "g": "return", "o": "and / or / not", "f": "dictionaries", "y": "counting", "z": "searching",
    "q": "in / break", "i": "lists of dicts", "x": "challenges",
    "wt": ".replace / .split", "hp": "sum / sorted", "df": "default values", "gr": "lists of lists",
    "op": "try / except", "gl": "while True", "cl": "classes", "pp": "challenges",
}

# 🗺️ The Missions map says what each chapter teaches, in a kid's words.
CHAPTER_LEARN = {
    "a": "Give your pal its first commands.", "h": "Make your pal wave, feel and dance.",
    "b": "Make your pal do things again and again.", "m": "Put it all together in your own move.",
    "d": "Dress your pal up with a loop.", "e": "Get a pet and teach it tricks.",
    "t": "Put numbers and words inside the ( ).", "l": "Go through a list, one thing at a time.",
    "v": "Keep a word or a number with a name.", "w": "Make your pal decide with if.",
    "r": "Let the computer pick by surprise.", "k": "Make your pal do things when you click.",
    "c": "Keep going until something changes.", "j": "Keep a list and add to it.",
    "s": "Count points and ask more questions.", "n": "Put a loop inside a loop.",
    "u": "Play notes and make your own tunes.", "p": "Play with words and letters.",
    "g": "Make commands that give an answer back.", "o": "Ask two questions at once.",
    "f": "Keep facts on a card with names.", "y": "Count up facts and votes.",
    "z": "Find the biggest, or find just some.", "q": "Quick ways to check and stop.",
    "i": "Keep a whole team of cards in a list.", "x": "Show what you know, with the guide off.",
    "wt": "Swap words and cut a sentence into words.", "hp": "Let Python add up and sort for you.",
    "df": "Give your commands a usual number.", "gr": "Make a grid, like pixels in a drawing.",
    "op": "Catch a mistake before it stops your show.", "gl": "Loop for ever, until something happens.",
    "cl": "Invent your own kind of thing.", "pp": "Show what you know, with the guide off.",
}

# 🏗️ Show it off: after a chapter, an open build on the Free stage with no right answer. Pip only
# checks the chapter's idea is in it. An extra: nothing waits for it.
SHOW_OFF = {
    "a": ("Make your pal put on a little show: 5 commands or more.", lambda r: len(r.log) >= 5),
    "h": ("Make your pal feel 3 different ways in one show.", lambda r: len({a for c, a in r.log if c == "feel"}) >= 3),
    "b": ("Make a dance with 2 loops.", lambda r: r.fors >= 2),
    "m": ("Make a new move: a loop with 3 or more lines in it.", lambda r: r.fors >= 1 and len(r.log) >= 6),
    "d": ("Have a fashion show: wear 3 things, with a loop.", lambda r: len(set(r.wears)) >= 3 and r.fors >= 1),
    "e": ("Show off your pet: 4 tricks or more.", lambda r: r.n("pet_trick") >= 4),
    "t": ("Use numbers in ( ) to make your pal grow, walk and wait.", lambda r: r.n("grow") + r.n("right") + r.n("left") + r.n("wait") >= 3),
    "l": ("Make a list of 4 friends and greet each one.", lambda r: r.fors >= 1 and len(r.said) >= 4),
    "v": ("Keep your pal's name in a variable and use it twice.", lambda r: bool(r.values) and len(r.said) >= 2),
    "w": ("Use if to make your pal do something only sometimes.", lambda r: r.ifs >= 1),
    "r": ("Make a show that's different every time, with choice() or randint().", lambda r: r.randoms >= 1),
    "k": ("Make your pal do a trick when it's clicked.", lambda r: bool(r.events)),
    "c": ("Use a while loop in your show.", lambda r: r.whiles >= 1),
    "j": ("Make a list and add to it with .append().", lambda r: r.methods["append"] >= 1),
    "s": ("Keep score with += and say it at the end.", lambda r: r.adds >= 1 and bool(r.said)),
    "n": ("Make a pattern with a loop inside a loop.", lambda r: r.loop_depth >= 2),
    "u": ("Write your own tune with 6 notes or more.", lambda r: len(r.notes) >= 6),
    "p": ("Play with a word: say it, say how long it is, and say its first letter.", lambda r: r.calls["len"] >= 1 and bool(r.positions)),
    "g": ("Make a def that returns something, and use it.", lambda r: r.return_values >= 1),
    "o": ("Ask two questions at once with and, or, or !=.", lambda r: r.ands + r.ors + r.not_sames >= 1),
    "f": ("Make a card about your favourite animal, and say 2 facts.", lambda r: r.cards >= 1 and r.card_reads >= 2),
    "y": ("Count something with a card: votes, snacks, anything.", lambda r: r.card_counts >= 1),
    "z": ("Find the biggest, or keep only some, in a list of your own.", lambda r: bool(r.keeps or r.filters)),
    "q": ("Use in or break in your own show.", lambda r: r.ins + r.breaks >= 1),
    "i": ("Make a team of 3 cards and show each one.", lambda r: r.cards >= 3 and r.fors >= 1),
    "x": ("Make the longest show you can: 20 steps or more.", lambda r: len(r.log) >= 20),
    "wt": ("Cut a sentence into words with .split() and do something for each.", lambda r: r.methods["split"] >= 1 and r.fors >= 1),
    "hp": ("Use sum(), sorted(), max() or min() on a list of your own.", lambda r: r.calls["sum"] + r.calls["sorted"] + r.calls["max"] + r.calls["min"] >= 1),
    "df": ("Make a def with a default, and use it with and without a number.", lambda r: r.defaults >= 1 and r.default_calls >= 1),
    "gr": ("Make a grid picture and go through it with two loops.", lambda r: bool(r.grids) and r.loop_depth >= 2),
    "op": ("Use try and except so a mistake doesn't stop your show.", lambda r: r.tries >= 1),
    "gl": ("Make a game loop: while True, with a break when something happens.", lambda r: r.while_trues >= 1 and r.loop_breaks >= 1),
    "cl": ("Invent a class of your own and make 2 things from it.", lambda r: r.made >= 2),
    "pp": ("Make anything you like with a class, a loop and an if.", lambda r: r.made >= 1 and r.fors + r.whiles >= 1 and r.ifs >= 1),
}
SHOW_OFF_COINS = 20        # once per chapter

# `adds` opens commands, and `python` opens the shapes of Python on the chips.
# A goal is (what it asks, check, and what Pip says when it's missing).
# The last hint is always a program that does the job.
# `coach` is that program again, one line at a time with what each line does, and
# the page walks a student through typing it. `build` missions start with buttons instead.
LEVELS = [
    {"key": "a1", "chapter": 0, "name": "Say hello", "adds": ["say"], "python": [],
     "pip": "Hi, I'm Pip! The crowd is here, and your pal goes first. "
            "Make your pal say hello!",
     "job": "Make your pal say two things.",
     "coach": [
               ('say("Hello")', "Your pal says Hello."),
               ('say("I am so happy to be here")', "Your pal says more words."),
     ],
     "goals": [("Your pal says something", lambda r: r.n("say") >= 1, "Your pal didn't say anything yet. Type  say(\"Hello\")"),
               ("Your pal says two things", lambda r: r.n("say") >= 2, None),
               ("One of them has 3 words or more", lambda r: any(len(s.split()) >= 3 for s in r.said), None)],
     "hints": ['Commands have brackets. Words go inside the brackets, with  "  at both ends.',
               'say("Hello")\nsay("I am so happy to be here")'],
     "reference": 'say("Hello")\nsay("I am so happy to be here")'},

    {"key": "a2", "chapter": 0, "name": "Jump for joy", "adds": ["jump"], "python": [],
     "pip": "The crowd loves a jump! Each line runs one after the other, from top to bottom.",
     "job": "Make your pal jump, say something, then jump again.",
     "coach": [
               ('jump()', "Your pal jumps."),
               ('say("Wheee!")', "Then your pal talks."),
               ('jump()', "Then it jumps again."),
     ],
     "goals": [("Your pal jumps two times", lambda r: r.n("jump") >= 2, lambda r: f"I counted {r.n('jump')} jump{'' if r.n('jump') == 1 else 's'}. I need 2."),
               ("Your pal says something too", lambda r: r.n("say") >= 1, None),
               ("Your pal talks between the two jumps", lambda r: r.first("jump", "say", "jump"), None)],
     "hints": ["Put  jump()  on one line, then  jump()  again on the next line.",
               'jump()\nsay("Wheee!")\njump()'],
     "reference": 'jump()\nsay("Wheee!")\njump()'},

    {"key": "a3", "chapter": 0, "name": "Find the spotlight", "adds": ["right", "left"], "python": [],
     "setup": _mark(7),
     "pip": "See the spotlight? Your pal is on spot 2 and the light is on spot 7. The number says how far to walk.",
     "job": "Walk to the spotlight, say something, then walk back.",
     "coach": [
               ('right(5)', "Walk right. 5 steps."),
               ('say("Here I am!")', "Your pal talks."),
               ('left(5)', "Walk left. 5 steps."),
     ],
     "goals": [("Your pal goes to spot 7", lambda r: 7 in _visited(r), lambda r: f"Your pal stopped on spot {r.x}. The light is on spot 7. How many steps is that from spot 2?"),
               ("Your pal says something there", lambda r: r.first("right", "say"), None),
               ("Then your pal walks back to spot 2", lambda r: r.x == 2 and r.n("left") >= 1, None)],
     "hints": ["From 2 to 7 is 5 steps, so try  right(5)", 'right(5)\nsay("Here I am!")\nleft(5)'],
     "reference": 'right(5)\nsay("Here I am!")\nleft(5)'},

    {"key": "h1", "chapter": 1, "name": "Big wave", "adds": ["wave"], "python": [],
     "pip": "Your pal has real arms now! The computer found them when you drew it. If you drew no arms, it wiggles instead.",
     "job": "Say hello, then wave two times.",
     "coach": [
               ('say("Hello!")', "Your pal says hello."),
               ('wave()', "Your pal waves."),
               ('wave()', "It waves again."),
     ],
     "goals": [("Your pal waves", lambda r: r.n("wave") >= 1, "Type  wave()  on a line of its own."),
               ("Your pal says something first", lambda r: r.first("say", "wave"), "Put  say()  on the line above  wave()"),
               ("Your pal waves two times", lambda r: r.n("wave") >= 2, None)],
     "hints": ["Type  say(\"Hello!\")  and then  wave()  on the next line.", 'say("Hello!")\nwave()\nwave()'],
     "reference": 'say("Hello!")\nwave()\nwave()'},

    {"key": "h3", "chapter": 1, "name": "How do you feel?", "adds": ["feel", "wait"], "python": [],
     "pip": "Faces change too! feel() changes your pal's eyes and mouth. Watch them: it's your own drawing, moving.",
     "job": "Make your pal sad, then surprised, then happy.",
     "coach": [
               ('feel("sad")', "Make a sad face."),
               ('wait(1)', "Wait, so we can see it."),
               ('feel("surprised")', "Make a surprised face."),
               ('wait(1)', "Wait again."),
               ('feel("happy")', "Make a happy face."),
     ],
     "goals": [("Your pal feels sad", lambda r: ("feel", ("sad",)) in r.log, 'Type  feel("sad")'),
               ("Then your pal feels happy", lambda r: ("feel", ("happy",)) in r.log and r.log.index(("feel", ("happy",))) > (r.log.index(("feel", ("sad",))) if ("feel", ("sad",)) in r.log else 10**6), 'Put  feel("happy")  after  feel("sad")'),
               ("Three feelings or more", lambda r: len({a for c, a in r.log if c == "feel"}) >= 3, None)],
     "hints": ["The feelings are happy, sad, surprised, angry, sleepy, silly, cool and calm.",
               'feel("sad")\nwait(1)\nfeel("surprised")\nwait(1)\nfeel("happy")'],
     "reference": 'feel("sad")\nwait(1)\nfeel("surprised")\nwait(1)\nfeel("happy")'},

    {"key": "h4", "chapter": 1, "name": "Dance floor", "adds": ["dance", "cheer", "hearts"], "python": [],
     "pip": "Time to move! dance() uses every part your pal has: arms, legs, ears and tail. cheer() throws its arms up.",
     "job": "Dance, then cheer, then fill the stage with hearts.",
     "coach": [
               ('dance()', "Your pal dances."),
               ('cheer()', "Your pal cheers."),
               ('hearts()', "Hearts fill the stage."),
     ],
     "goals": [("Your pal dances", lambda r: r.n("dance") >= 1, "Type  dance()"),
               ("Then your pal cheers", lambda r: r.first("dance", "cheer"), "Add  cheer()  on the line after  dance()"),
               ("Hearts or stars at the end", lambda r: bool(r.log) and r.log[-1][0] in ("hearts", "stars"), None)],
     "hints": ["Type  dance()  then  cheer()  then  hearts()", "dance()\ncheer()\nhearts()"],
     "reference": "dance()\ncheer()\nhearts()"},

    {"key": "b1", "chapter": 2, "name": "Bounce!", "adds": [], "python": ["for"],
     "pip": "Five jumps would take five lines. A loop says it in two! The line under it is pushed in, and it repeats.",
     "job": "Make your pal jump 5 times with a loop.",
     "coach": [
               ('for i in range(5):', "🔁 Do this 5 times:"),
               ('    jump()', "⬆️ Jump. It is inside the loop."),
     ],
     "goals": [("Your pal jumps 5 times", lambda r: r.n("jump") >= 5, lambda r: f"I counted {r.n('jump')} jumps. I need 5."),
               ("You use a for loop", lambda r: r.fors >= 1, "Try  for i in range(5):  and push  jump()  in under it."),
               ("Your whole program is 2 lines", lambda r: r.fors >= 1 and r.code_lines <= 2, None)],
     "hints": ["The number in  range(5)  is how many times it repeats.", "Press Tab to push a line in.",
               "for i in range(5):\n    jump()"],
     "reference": "for i in range(5):\n    jump()"},

    {"key": "b2", "chapter": 2, "name": "Side step", "adds": ["confetti"], "python": ["for"],
     "pip": "A loop can repeat lots of lines. Everything pushed in goes round together. A line that isn't pushed in runs once, after the loop.",
     "job": "Step right and left 4 times with a loop, then throw confetti.",
     "coach": [
               ('for i in range(4):', "🔁 Do this 4 times:"),
               ('    right(1)', "➡️ Step right. Inside the loop."),
               ('    left(1)', "⬅️ Step left. Inside the loop."),
               ('confetti()', "🎉 Confetti, one time. After the loop."),
     ],
     "goals": [("Right and left, 4 times over", lambda r: r.n("right") >= 4 and r.n("left") >= 4, lambda r: f"I saw {r.n('right')} right and {r.n('left')} left. I need 4 of each."),
               ("Confetti comes once, at the end", lambda r: r.n("confetti") == 1 and r.log[-1][0] == "confetti", "Confetti should run once. Don't push it in. Line it up with the word for."),
               ("You use a for loop", lambda r: r.fors >= 1, None)],
     "hints": ["Push in  right(1)  and  left(1)  under the for line.", "for i in range(4):\n    right(1)\n    left(1)\nconfetti()"],
     "reference": "for i in range(4):\n    right(1)\n    left(1)\nconfetti()"},

    {"key": "m1", "chapter": 3, "name": "My Move", "adds": ["spin", "stars"], "python": ["for"],
     "pip": "This one is all yours! Code your own routine. It becomes a big button in the Hang out, and when you press it, "
            "everyone sees your pal do it. A loop gives it a sparkle trail, and a long routine gets a big finish.",
     "job": "Make up your own move. Use 3 actions or more.",
     "coach": [
               ('spin()', "Your pal spins."),
               ('for i in range(3):', "🔁 Do this 3 times:"),
               ('    jump()', "Jump. Inside the loop."),
               ('    hearts()', "Hearts. Inside the loop."),
               ('dance()', "Dance, one time. After the loop."),
               ('cheer()', "Your pal cheers."),
     ],
     "build": True,
     "goals": [("Your move has 3 actions or more", lambda r: _actions(r) >= 3, lambda r: f"I counted {_actions(r)} action{'' if _actions(r) == 1 else 's'}. I need 3. Try  jump()  spin()  dance()"),
               ("It uses a for loop: sparkle trail!", lambda r: r.fors >= 1, None),
               (f"It has {MOVE_BIG} actions or more: big finish!", lambda r: _actions(r) >= MOVE_BIG, None)],
     "hints": ["Pick three things your pal can do, and put each on its own line.",
               "A loop repeats the lines pushed in under it. Try  for i in range(3):  and push  jump()  in under it.",
               "spin()\nfor i in range(3):\n    jump()\n    hearts()\ndance()\ncheer()"],
     "reference": "spin()\nfor i in range(3):\n    jump()\n    hearts()\ndance()\ncheer()"},

    # 👗 Dress Up: the show can borrow any wearable for free. It never changes the
    # Hang out's look, so a fashion show is pretend play with code.
    {"key": "d1", "chapter": 4, "name": "Fancy hat", "adds": ["wear"], "python": [],
     "pip": 'Time to dress up! wear("crown") puts a crown on your pal for the show. '
            "It is pretend, so you do not need to own it.",
     "job": "Wear something fancy, spin, then say how it looks.",
     "coach": [
               ('wear("crown")', "Put on a crown."),
               ('spin()', "Your pal spins."),
               ('say("Fancy!")', "Your pal says Fancy!"),
     ],
     "goals": [("Your pal wears something fancy", lambda r: len(_outfits(r)) >= 1, 'Try  wear("crown")  to put something on.'),
               ("It spins to show it off", lambda r: r.first("wear", "spin"), "Put  spin()  on the line under  wear(...)  ."),
               ("Then it says something", lambda r: r.first("wear", "spin", "say"), 'Add  say("Fancy!")  after the spin.')],
     "hints": ['The thing\'s name goes in the brackets and inside " marks:  wear("crown")',
               'wear("crown")\nspin()\nsay("Fancy!")'],
     "reference": 'wear("crown")\nspin()\nsay("Fancy!")'},

    {"key": "d2", "chapter": 4, "name": "Quick change", "adds": [], "python": [],
     "pip": "A quick change means changing outfits fast! Put on one thing, do a move, then change.",
     "job": "Show three outfits in a row. Do a move between each one.",
     "coach": [
               ('wear("party")', "Put on a party hat."),
               ('spin()', "Spin."),
               ('wear("shades")', "Put on shades."),
               ('wave()', "Wave."),
               ('wear("sunhat")', "Put on a sun hat."),
               ('dance()', "Dance."),
     ],
     "goals": [("Your pal tries three things on", lambda r: len(_outfits(r)) >= 3, "Add three  wear(...)  lines with different things."),
               ("It moves between the outfits", lambda r: _moves_between_wears(r) >= 2, "Add a move like  spin()  before the next outfit."),
               ("It ends with a hat on", lambda r: bool(r.worn.get("hat")), 'Put a hat on last, like  wear("sunhat")  .')],
     "hints": ["Put a move before each new outfit.",
               'wear("party")\nspin()\nwear("shades")\nwave()\nwear("sunhat")\ndance()'],
     "reference": 'wear("party")\nspin()\nwear("shades")\nwave()\nwear("sunhat")\ndance()'},

    {"key": "d3", "chapter": 4, "name": "Twirl time", "adds": [], "python": ["for"],
     "pip": "Twirl time! A loop can spin your pal more than once. Finish with a happy pose.",
     "job": "Wear something, spin in a loop, then look happy.",
     "coach": [
               ('wear("tiara")', "Put on a tiara."),
               ('for i in range(3):', "🔁 Do this 3 times:"),
               ('    spin()', "Spin. Inside the loop."),
               ('feel("happy")', "Happy face, one time. After the loop."),
     ],
     "goals": [("Your pal wears something for the twirl", lambda r: len(_outfits(r)) >= 1, 'Try  wear("tiara")  first.'),
               ("It spins 3 times or more in a loop", lambda r: r.fors >= 1 and r.n("spin") >= 3, "Put  spin()  inside  for i in range(3):  ."),
               ("It ends with a happy pose", lambda r: bool(r.log) and r.log[-1][0] == "feel" and r.log[-1][1] == ("happy",),
                'Add  feel("happy")  at the bottom, not pushed in.')],
     "hints": ["Push  spin()  in under the for line.", 'wear("tiara")\nfor i in range(3):\n    spin()\nfeel("happy")'],
     "reference": 'wear("tiara")\nfor i in range(3):\n    spin()\nfeel("happy")'},

    # 🐾 Pet Tricks: pet("puppy") brings a pet on stage (pretend, like wear), and pet_trick("hop") makes it do a trick.
    {"key": "e1", "chapter": 5, "name": "Meet my pet", "adds": ["pet", "pet_trick"], "python": [],
     "pip": 'Pets! pet("puppy") brings a puppy on stage with your pal. It is pretend, so any pet works. '
            'pet_trick("hop") makes your pet do a trick.',
     "job": "Bring a pet on stage, say hello to it, then make it hop.",
     "coach": [
               ('pet("puppy")', "A puppy comes."),
               ('say("Hi, puppy!")', "Say hi to the puppy."),
               ('pet_trick("hop")', "The puppy hops."),
     ],
     "goals": [("A pet comes on stage", lambda r: len(_pets_on(r)) >= 1, 'Try  pet("puppy")  to bring a puppy.'),
               ("Your pal says hello to it", lambda r: r.first("pet", "say"), 'Put  say("Hi, puppy!")  under the pet line.'),
               ("Then the pet does a trick", lambda r: r.first("pet", "say", "pet_trick"), 'Add  pet_trick("hop")  at the bottom.')],
     "hints": ['The pet goes in the brackets and inside " marks:  pet("puppy")',
               'pet("puppy")\nsay("Hi, puppy!")\npet_trick("hop")'],
     "reference": 'pet("puppy")\nsay("Hi, puppy!")\npet_trick("hop")'},

    {"key": "e2", "chapter": 5, "name": "Fetch!", "adds": [], "python": ["for"],
     "pip": "Pets love fetch! A loop can play it again and again. Then tell your pet it did well.",
     "job": "Play fetch 3 times with a loop, then say well done.",
     "coach": [
               ('pet("kitten")', "A kitten comes."),
               ('for i in range(3):', "🔁 Do this 3 times:"),
               ('    pet_trick("fetch")', "Play fetch. Inside the loop."),
               ('say("Good kitty!")', "Say it one time. After the loop."),
     ],
     "goals": [("A pet comes on stage", lambda r: len(_pets_on(r)) >= 1, 'Start with  pet("kitten")  .'),
               ("It fetches 3 times in a loop", lambda r: r.fors >= 1 and _tricks(r).count("fetch") >= 3,
                'Put  pet_trick("fetch")  inside  for i in range(3):  .'),
               ("Then your pal says well done", lambda r: bool(r.log) and r.log[-1][0] == "say",
                'Add  say("Good kitty!")  at the bottom, not pushed in.')],
     "hints": ['Push  pet_trick("fetch")  in under the for line.',
               'pet("kitten")\nfor i in range(3):\n    pet_trick("fetch")\nsay("Good kitty!")'],
     "reference": 'pet("kitten")\nfor i in range(3):\n    pet_trick("fetch")\nsay("Good kitty!")'},

    {"key": "e3", "chapter": 5, "name": "Pet show", "adds": [], "python": ["for"],
     "pip": "Showtime for your pet! Two lines inside a loop happen one after the other, again and again.",
     "job": "Do a hop and a spin, twice, in one loop. Then end with a hug.",
     "coach": [
               ('pet("bunny")', "A bunny comes."),
               ('for i in range(2):', "🔁 Do this 2 times:"),
               ('    pet_trick("hop")', "Hop. Inside the loop."),
               ('    pet_trick("spin")', "Spin. Inside the loop too."),
               ('pet_trick("love")', "Hug, one time. After the loop."),
     ],
     "goals": [("Your pet hops and spins in a loop", lambda r: r.fors >= 1 and _tricks(r).count("hop") >= 2 and _tricks(r).count("spin") >= 2,
                'Put  pet_trick("hop")  and  pet_trick("spin")  both inside  for i in range(2):  .'),
               ("Hop, spin, hop, spin", lambda r: _tricks(r)[:4] == ["hop", "spin", "hop", "spin"], "Hop first, then spin, both pushed in."),
               ("It ends with a hug", lambda r: bool(r.log) and r.log[-1] == ("pet_trick", ("love",)),
                'Add  pet_trick("love")  at the bottom, not pushed in.')],
     "hints": ["Both trick lines go inside the loop, pushed in the same amount.",
               'pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")\npet_trick("love")'],
     "reference": 'pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")\npet_trick("love")'},

    # After My Move: more to code for students who have finished it. Easy first, then harder.
    {"key": "t1", "chapter": 6, "name": "Grow big", "adds": ["grow", "shrink", "shake"], "python": [],
     "pip": "Encore! The crowd wants more. Your pal can change size: grow() makes it bigger and shrink() makes it small again. shake() gives it the wobbles.",
     "job": "Grow big, shake, then shrink back and say something.",
     "coach": [
               ('grow()', "Your pal gets big."),
               ('shake()', "Your pal shakes."),
               ('shrink()', "Your pal gets small."),
               ('say("Ta-da!")', "Your pal says Ta-da!"),
     ],
     "goals": [("Your pal grows", lambda r: r.n("grow") >= 1, "Type  grow()"),
               ("Then it shakes", lambda r: r.first("grow", "shake"), "Put  shake()  on the line after  grow()"),
               ("Then it shrinks back and says something", lambda r: r.first("grow", "shake", "shrink", "say"), None)],
     "hints": ["grow() makes your pal bigger, and shrink() makes it smaller.", 'grow()\nshake()\nshrink()\nsay("Ta-da!")'],
     "reference": 'grow()\nshake()\nshrink()\nsay("Ta-da!")'},

    {"key": "t2", "chapter": 6, "name": "Who's there?", "adds": ["look"], "python": [],
     "pip": 'Your pal can move its eyes! look("left") makes them look left. The ways are left, right, up, down and front.',
     "job": "Look left, then right, then look at us and say hello.",
     "coach": [
               ('look("left")', "Eyes look left."),
               ('wait(1)', "Wait, so we can see it."),
               ('look("right")', "Eyes look right."),
               ('wait(1)', "Wait again."),
               ('look("front")', "Eyes look at us."),
               ('say("Oh, hello!")', "Your pal says hello."),
     ],
     "goals": [("Your pal looks left", lambda r: ("look", ("left",)) in r.log, 'Type  look("left")'),
               ("Then it looks right", lambda r: _in_order(r, ("look", ("left",)), ("look", ("right",))), 'Add  look("right")  after  look("left")'),
               ("Then it looks at us and talks", lambda r: _in_order(r, ("look", ("right",)), ("look", ("front",))) and r.first("look", "look", "look", "say"), None)],
     "hints": ['The ways are "left", "right", "up", "down" and "front".',
               'look("left")\nwait(1)\nlook("right")\nwait(1)\nlook("front")\nsay("Oh, hello!")'],
     "reference": 'look("left")\nwait(1)\nlook("right")\nwait(1)\nlook("front")\nsay("Oh, hello!")'},

    {"key": "l1", "chapter": 7, "name": "Count with me", "adds": [], "python": ["for"],
     "pip": "A loop has a secret: i is a number that changes each time round. It starts at 0, so i + 1 starts at 1.",
     "job": "Make your pal count out loud from 1 to 5, and jump on every number.",
     "coach": [
               ('for i in range(5):', "🔁 Do this 5 times. i counts from 0."),
               ('    say(i + 1)', "Say i plus 1."),
               ('    jump()', "Jump. Inside the loop."),
     ],
     "goals": [("Your pal says 1, 2, 3, 4, 5", lambda r: all(str(n) in r.said for n in range(1, 6)), lambda r: f"I heard: {', '.join(r.said[:6]) or 'nothing'}. I need 1 to 5."),
               ("You use a for loop", lambda r: r.fors >= 1, "Try  for i in range(5):  and push  say(i + 1)  in under it."),
               ("Your pal jumps on every number", lambda r: r.n("jump") >= 5, None)],
     "hints": ["Inside the loop, try  say(i + 1)", "for i in range(5):\n    say(i + 1)\n    jump()"],
     "reference": "for i in range(5):\n    say(i + 1)\n    jump()"},

    {"key": "l2", "chapter": 7, "name": "Hello, everyone", "adds": [], "python": ["for", "list"],
     "pip": "Three friends came to see you! A list keeps them together in [ ] brackets, and a loop can visit each one.",
     "job": 'Say hi to three names from a list, like  ["Ana", "Ben", "Cy"]',
     "coach": [
               ('for name in ["Ana", "Ben", "Cy"]:', "🔁 Do this for each name."),
               ('    say("Hi " + name)', "Say Hi, then the name."),
               ('    jump()', "Jump. Inside the loop."),
     ],
     "goals": [("Your pal greets three different names", lambda r: len(set(r.said)) >= 3, "I need three different hellos."),
               ("You use a list and a for loop", lambda r: r.lists >= 1 and r.fors >= 1, 'Try  for name in ["Ana", "Ben", "Cy"]:'),
               ("A jump for each one too", lambda r: r.n("jump") >= 3, None)],
     "hints": ['for name in ["Ana", "Ben", "Cy"]:   then push in  say("Hi " + name)',
               'for name in ["Ana", "Ben", "Cy"]:\n    say("Hi " + name)\n    jump()'],
     "reference": 'for name in ["Ana", "Ben", "Cy"]:\n    say("Hi " + name)\n    jump()'},

    {"key": "v1", "chapter": 8, "name": "Name tag", "adds": [], "python": ["variable"],
     "pip": "A variable is a name tag for something you want to keep. Give it a name once at the top, then use it anywhere.",
     "job": 'Keep your pal\'s name in a variable, like  name = "Luna"  , and use it in a say.',
     "coach": [
               ('name = "Luna"', "name keeps the word Luna."),
               ('say("I am " + name)', "Say I am, then Luna."),
               ('say(name.upper() + " IS HERE")', "Say it in BIG letters."),
     ],
     "goals": [("Your pal says its name from a variable", lambda r: r.said_var() >= 1, 'Try  name = "Luna"  and then  say("I am " + name)'),
               ("Your pal says it twice", lambda r: r.said_var() >= 2, None),
               ("One time it SHOUTS with .upper()", lambda r: r.upper >= 1, None)],
     "hints": ['name = "Luna"\nsay("I am " + name)', 'name = "Luna"\nsay("I am " + name)\nsay(name.upper() + " IS HERE")'],
     "reference": 'name = "Luna"\nsay("I am " + name)\nsay(name.upper() + " IS HERE")'},

    {"key": "v2", "chapter": 8, "name": "How many?", "adds": [], "python": ["for", "variable", "fstring"],
     "pip": "If a number lives in a variable, you can change the whole show by changing one line. And an f in front of the quotes lets you put it inside words!",
     "job": "Keep a number in a variable, and jump that many times.",
     "coach": [
               ('jumps = 4', "jumps keeps the number 4."),
               ('for i in range(jumps):', "🔁 Do this 4 times:"),
               ('    jump()', "Jump. Inside the loop."),
               ('grow()', "Grow, one time. After the loop."),
               ('say(f"{jumps} jumps!")', "Say the number, then the word jumps."),
     ],
     "goals": [("A variable sets how many times the loop goes", lambda r: r.range_name and r.n("jump") >= 1, "Try  jumps = 4  and then  for i in range(jumps):"),
               ("Your pal says the number with an f-string", lambda r: r.fstrings >= 1, 'Try  say(f"{jumps} jumps!")'),
               ("Your pal grows bigger too", lambda r: r.n("grow") >= 1, None)],
     "hints": ["jumps = 4\nfor i in range(jumps):\n    jump()", 'jumps = 4\nfor i in range(jumps):\n    jump()\ngrow()\nsay(f"{jumps} jumps!")'],
     "reference": 'jumps = 4\nfor i in range(jumps):\n    jump()\ngrow()\nsay(f"{jumps} jumps!")'},

    {"key": "w1", "chapter": 9, "name": "Make a move", "adds": [], "python": ["def"],
     "pip": "You can make your own commands! def teaches your pal a new word, like boogie. The lines pushed in under it are what the word does.",
     "job": "Teach your pal a move with def, then use it twice.",
     "coach": [
               ('def boogie():', "Make a new move. Its name is boogie."),
               ('    jump()', "First, jump."),
               ('    spin()', "Then spin."),
               ('    jump()', "Then jump again."),
               ('boogie()', "Now do boogie!"),
               ('boogie()', "Do boogie again."),
     ],
     "goals": [("You make your own move and use it", lambda r: len(r.defs) >= 1 and sum(r.own_calls.values()) >= 1, "Try  def boogie():  with moves pushed in, then  boogie()  with no push."),
               ("You use it twice", lambda r: sum(r.own_calls.values()) >= 2, None),
               ("Your move has 3 lines or more", lambda r: r.n("jump") + r.n("spin") + r.n("right") + r.n("left") >= 6, None)],
     "hints": ["Lines pushed in under def don't run until you use the new word.", "def boogie():\n    jump()\n    spin()\n    jump()\nboogie()\nboogie()"],
     "reference": "def boogie():\n    jump()\n    spin()\n    jump()\nboogie()\nboogie()"},

    {"key": "w2", "chapter": 9, "name": "Number three", "adds": [], "python": ["for", "if"],
     "pip": "An if asks a question. Inside a loop, it asks every time round. Count to 5, but jump only on 3!",
     "job": "Count to 5 out loud and jump only on 3.",
     "coach": [
               ('for i in range(1, 6):', "🔁 i counts 1, 2, 3, 4, 5."),
               ('    say(i)', "Say the number."),
               ('    if i == 3:', "Is i the same as 3?"),
               ('        jump()', "Yes? Jump!"),
     ],
     "goals": [("Your pal counts to 5", lambda r: all(str(n) in r.said for n in range(1, 6)),
                lambda r: (f"Your pal said {', '.join(r.said[:7])}. I want 1, 2, 3, 4, 5. " if r.said else "") + "Try  for i in range(1, 6):  and  say(i)  pushed in."),
               ("It jumps only once, right after saying 3", lambda r: r.n("jump") == 1 and _after_three(r), "Try  if i == 3:  with  jump()  pushed in under it."),
               ("You use if in a loop", lambda r: r.ifs >= 1 and r.fors >= 1, None)],
     "hints": ["range(1, 6) counts 1, 2, 3, 4, 5.", "for i in range(1, 6):\n    say(i)\n    if i == 3:\n        jump()"],
     "reference": "for i in range(1, 6):\n    say(i)\n    if i == 3:\n        jump()"},

    # Surprise! Each run can be different. The stars are checked on many runs (`seeds`),
    # so they mean the code works every time, and the student watches one more, picked at random.
    {"key": "r1", "chapter": 10, "name": "Surprise mood", "adds": [], "python": ["random"], "seeds": range(12),
     "pip": "Surprise! choice() picks one thing from a list, and you never know which. Press Show time! again and you might get a different one.",
     "job": "Let choice() pick your pal's mood, then say which one it got.",
     "coach": [
               ('mood = choice(["happy", "silly", "cool"])', "Pick a surprise mood. mood keeps it."),
               ('feel(mood)', "Make that face."),
               ('say("I feel " + mood)', "Say the mood."),
     ],
     "goals": [("choice() picks your pal's mood", lambda r: r.randoms >= 1 and r.n("feel") >= 1, 'Try  mood = choice(["happy", "silly", "cool"])  and then  feel(mood)'),
               ("Your pal says the mood it got", lambda r: all(any(o.log[i][1][0] in s for s in o.said for i in range(len(o.log)) if o.log[i][0] == "feel") for o in r.others), 'Add  say("I feel " + mood)'),
               ("It can pick 3 different moods", lambda r: len(_moods(r)) >= 3, None)],
     "hints": ['choice() needs a list in [ ] brackets:  choice(["happy", "silly", "cool"])',
               'mood = choice(["happy", "silly", "cool"])\nfeel(mood)\nsay("I feel " + mood)'],
     "reference": 'mood = choice(["happy", "silly", "cool"])\nfeel(mood)\nsay("I feel " + mood)'},

    {"key": "r2", "chapter": 10, "name": "Roll the dice", "adds": [], "python": ["random", "if"], "seeds": range(30),
     "pip": "randint(1, 6) picks a whole number from 1 to 6, like rolling a dice. Then an if can ask what you rolled!",
     "job": "Roll a dice, say the number, and cheer only on a 6.",
     "coach": [
               ('roll = randint(1, 6)', "Roll a dice. roll keeps the number."),
               ('say(roll)', "Say the number."),
               ('if roll == 6:', "Is it a 6?"),
               ('    cheer()', "Yes? Cheer!"),
     ],
     "goals": [("Your pal says a dice number from randint()", lambda r: r.randoms >= 1 and all(o.said and o.said[0] in "123456" for o in r.others), "Try  roll = randint(1, 6)  and then  say(roll)"),
               ("It cheers on a 6, and only on a 6", lambda r: r.randoms >= 1 and all((o.n("cheer") > 0) == (o.said[:1] == ["6"]) for o in r.others), "Try  if roll == 6:  with  cheer()  pushed in under it."),
               ("You use if", lambda r: r.ifs >= 1, None)],
     "hints": ["randint(1, 6) gives 1, 2, 3, 4, 5 or 6.", "roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()"],
     "reference": "roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()"},

    {"key": "r3", "chapter": 10, "name": "Lucky jumps", "adds": [], "python": ["random", "for", "variable", "fstring"], "seeds": range(12),
     "pip": "A surprise number can go in a loop too! Then nobody knows how many jumps are coming, not even you.",
     "job": "Jump a surprise number of times, from 2 to 5, then say how many.",
     "coach": [
               ('jumps = randint(2, 5)', "Pick a surprise number, 2 to 5."),
               ('for i in range(jumps):', "🔁 Do this that many times:"),
               ('    jump()', "Jump. Inside the loop."),
               ('say(f"{jumps} lucky jumps!")', "Say how many, one time. After the loop."),
     ],
     "goals": [("A surprise number of jumps", lambda r: r.randoms >= 1 and r.range_name and r.n("jump") >= 1, "Try  jumps = randint(2, 5)  and then  for i in range(jumps):"),
               ("Your pal says how many, once, at the end", lambda r: all(o.said and o.n("say") == 1 and o.log[-1][0] == "say" and o.said[-1].split()[0] == str(o.n("jump")) for o in r.others),
                'After the loop, not pushed in:  say(f"{jumps} lucky jumps!")'),
               ("Different runs jump a different number of times", lambda r: len({o.n("jump") for o in r.others}) >= 2, None)],
     "hints": ["jumps = randint(2, 5)\nfor i in range(jumps):\n    jump()", 'jumps = randint(2, 5)\nfor i in range(jumps):\n    jump()\nsay(f"{jumps} lucky jumps!")'],
     "reference": 'jumps = randint(2, 5)\nfor i in range(jumps):\n    jump()\nsay(f"{jumps} lucky jumps!")'},

    # Click Me!: events. Lines under def on_click(): wait for a click. Pip clicks to test the
    # stars (the "rehearse" clicks), and after the show the student can click their pal too.
    {"key": "k1", "chapter": 11, "name": "Poke me!", "adds": [], "python": ["click"],
     "rehearse": ("click", "click", "click"),
     "pip": "Your pal can wait for a click! Lines pushed in under  def on_click():  don't run straight away. "
            "They run every time someone clicks your pal. I'll click it 3 times to test it, then you try!",
     "job": "Make your pal jump and say something every time it's clicked.",
     "coach": [
               ('def on_click():', "👆 When someone clicks, do this:"),
               ('    jump()', "Jump."),
               ('    say("Hee hee!")', "Giggle."),
     ],
     "goals": [("Your pal does something when it's clicked", lambda r: _click_moves(r, 0) >= 1,
                lambda r: _click_name_slip(r) or "Nothing happens when I click your pal. Put  def on_click():  on its own line, and push in the lines under it."
                          if "click" not in r.events else "I clicked, but your pal didn't do anything. Push some lines in under  def on_click():"),
               ("It says something on every click", lambda r: len(r.reacts) >= 3 and all(r.did(i, "say") for i in range(3)), None),
               ("It does 2 things or more on every click", lambda r: len(r.reacts) >= 3 and all(_click_moves(r, i) >= 2 for i in range(3)), None)],
     "hints": ["Put  def on_click():  on a line of its own. The lines under it, pushed in, run on every click.",
               'def on_click():\n    jump()\n    say("Hee hee!")'],
     "reference": 'def on_click():\n    jump()\n    say("Hee hee!")'},

    {"key": "k2", "chapter": 11, "name": "Count the pokes", "adds": ["clicks"], "python": ["else"],
     "rehearse": ("click", "click", "click", "click"),
     "pip": "clicks() is how many times your pal has been clicked so far. And here's  else:  . "
            "The lines under  else:  run when the  if  isn't true. I'll click 4 times to test it.",
     "job": "Say how many clicks. Cheer on the 3rd click, and jump on every other one.",
     "coach": [
               ('def on_click():', "👆 When someone clicks, do this:"),
               ('    say(clicks())', "Say how many clicks so far."),
               ('    if clicks() == 3:', "Is this click number 3?"),
               ('        cheer()', "Yes? Cheer!"),
               ('    else:', "If not:"),
               ('        jump()', "Jump."),
     ],
     "goals": [("Your pal cheers on the 3rd click, and only then", lambda r: len(r.reacts) >= 4 and [r.did(i, "cheer") for i in range(4)] == [False, False, True, False],
                "I clicked 4 times. Your pal should cheer on click 3, and not on the others. Try  if clicks() == 3:"),
               ("It jumps on the other clicks, with else", lambda r: r.elses >= 1 and len(r.reacts) >= 4 and all(r.did(i, "jump") for i in (0, 1, 3)), None),
               ("It says how many clicks, every time", lambda r: len(r.reacts) >= 4 and all(_click_said(r, i, i + 1) for i in range(4)), None)],
     "hints": ["clicks() is a number. Ask  if clicks() == 3:  then put  else:  under it, lined up with the if.",
               'def on_click():\n    say(clicks())\n    if clicks() == 3:\n        cheer()\n    else:\n        jump()'],
     "reference": 'def on_click():\n    say(clicks())\n    if clicks() == 3:\n        cheer()\n    else:\n        jump()'},

    # Keep Going: while loops, which go round as long as their question is yes.
    {"key": "c1", "chapter": 12, "name": "Walk to the edge", "adds": ["x"], "python": ["while"],
     "pip": "A while loop keeps going round as long as its question is yes. x() is the spot your pal is on. "
            "It starts on spot 2, and the edge of the stage is spot 10.",
     "job": "Walk right until you get to the edge, then say something.",
     "coach": [
               ('while x() < 10:', "🔁 Keep going while x() is less than 10."),
               ('    right(1)', "Step right."),
               ('say("The edge!")', "Talk, one time. After the loop."),
     ],
     "goals": [("Your pal gets to the edge, spot 10", lambda r: 10 in _visited(r),
                lambda r: f"Your pal stopped on spot {r.x}. The edge is spot 10."),
               ("It uses a while loop", lambda r: r.whiles >= 1, None),
               ("It says something when it gets there", lambda r: r.x == 10 and bool(r.log) and r.log[-1][0] == "say", None)],
     "hints": ["Try  while x() < 10:  and push  right(1)  in under it.",
               'while x() < 10:\n    right(1)\nsay("The edge!")'],
     "reference": 'while x() < 10:\n    right(1)\nsay("The edge!")'},

    {"key": "c2", "chapter": 12, "name": "Countdown", "adds": [], "python": [],
     "pip": "A countdown! Each time round, n gets 1 smaller. When n gets to 0, the question  n > 0  is no, "
            "and the loop stops.",
     "job": "Count down from 5 to 1, then cheer.",
     "coach": [
               ('n = 5', "n keeps the number 5."),
               ('while n > 0:', "🔁 Keep going while n is more than 0."),
               ('    say(n)', "Say the number."),
               ('    n = n - 1', "Make n 1 smaller."),
               ('cheer()', "Cheer, one time. After the loop."),
     ],
     "goals": [("Your pal counts down to 1, from 5 or more", lambda r: _countdown(r) >= 5,
                lambda r: f"Your pal said {', '.join(r.said[:6]) or 'nothing'}. I want 5, 4, 3, 2, 1."),
               ("It uses a while loop", lambda r: r.whiles >= 1, None),
               ("It cheers once, at the very end", lambda r: r.n("cheer") == 1 and r.log[-1][0] == "cheer", None)],
     "hints": ["Start with  n = 5  . Under  while n > 0:  say n, then make it smaller with  n = n - 1",
               'n = 5\nwhile n > 0:\n    say(n)\n    n = n - 1\ncheer()'],
     "reference": 'n = 5\nwhile n > 0:\n    say(n)\n    n = n - 1\ncheer()'},

    # My List: a list kept in a variable, gone through, added to, and looked into by position.
    {"key": "j1", "chapter": 13, "name": "Snack list", "adds": [], "python": ["list", "len"],
     "pip": "A list can have a name, like any variable. Then a for loop can visit each thing on it, "
            "and len() tells you how many things are on it.",
     "job": "Say yum for every snack on your list, then say how many snacks there are.",
     "coach": [
               ('snacks = ["cake", "apple", "pie"]', "Make a list of 3 snacks."),
               ('for snack in snacks:', "🔁 Do this for each snack."),
               ('    say("Yum, " + snack)', "Say Yum, then the snack."),
               ('say(len(snacks))', "Say how many snacks there are."),
     ],
     "goals": [("Your pal says yum for every snack on the list", lambda r: len(_the_list(r)) >= 2 and _says_each(r),
                'Try  for snack in snacks:  and push  say("Yum, " + snack)  in under it.'),
               ("It goes through the list with a for loop", lambda r: any(isinstance(r.values.get(name), list) for name in r.loops_over),
                "Give the list a name first, like  snacks = [...]  , then  for snack in snacks:"),
               ("It says how many snacks with len()", lambda r: r.calls["len"] >= 1 and bool(r.said) and r.said[-1] == str(len(_the_list(r))),
                "After the loop, not pushed in:  say(len(snacks))")],
     "hints": ["Make the list first:  snacks = [\"cake\", \"apple\", \"pie\"]  . Then  for snack in snacks:",
               'snacks = ["cake", "apple", "pie"]\nfor snack in snacks:\n    say("Yum, " + snack)\nsay(len(snacks))'],
     "reference": 'snacks = ["cake", "apple", "pie"]\nfor snack in snacks:\n    say("Yum, " + snack)\nsay(len(snacks))'},

    {"key": "j2", "chapter": 13, "name": "Who's coming?", "adds": [], "python": ["append"],
     "pip": "A list can grow! .append() adds one more thing to the end of a list. "
            "Start a party list with one friend, then add more.",
     "job": "Start a list with one friend, add 2 more with .append(), say hi to everyone, then wave.",
     "coach": [
               ('guests = ["Ana"]', "Make a list. Ana is on it."),
               ('guests.append("Ben")', "Add Ben to the list."),
               ('guests.append("Cy")', "Add Cy to the list."),
               ('for guest in guests:', "🔁 Do this for each guest."),
               ('    say("Hi " + guest)', "Say Hi, then the name."),
               ('wave()', "Wave, one time. After the loop."),
     ],
     "goals": [("You add to the list with .append()", lambda r: r.methods["append"] >= 1, 'Try  guests.append("Ben")  under the first line.'),
               ("Your pal says hi to everyone on the list, added ones too", lambda r: len(_the_list(r)) >= 3 and _says_each(r),
                lambda r: f"Your list ended up as {show_value(_the_list(r))}. Add 2 friends, then say hi to each one in a for loop."),
               ("It waves once, after all the hellos", lambda r: r.n("wave") == 1 and r.log[-1][0] == "wave", "Put  wave()  at the bottom, not pushed in.")],
     "hints": ['.append() goes after the list\'s name and a dot:  guests.append("Ben")',
               'guests = ["Ana"]\nguests.append("Ben")\nguests.append("Cy")\nfor guest in guests:\n    say("Hi " + guest)\nwave()'],
     "reference": 'guests = ["Ana"]\nguests.append("Ben")\nguests.append("Cy")\nfor guest in guests:\n    say("Hi " + guest)\nwave()'},

    {"key": "j3", "chapter": 13, "name": "First and last", "adds": [], "python": ["index"],
     "pip": "Every thing on a list has a position. The first is [0], not [1]! And [-1] is always the last one, "
            "however long the list is.",
     "job": "Feel the first mood on the list and say it. Then feel the last one and say it.",
     "coach": [
               ('moods = ["happy", "sad", "silly"]', "Make a list of 3 moods."),
               ('feel(moods[0])', "[0] is the first one. Make that face."),
               ('say("First: " + moods[0])', "Say the first one."),
               ('feel(moods[-1])', "[-1] is the last one. Make that face."),
               ('say("Last: " + moods[-1])', "Say the last one."),
     ],
     "goals": [("Your pal feels the first mood on the list, with [0]", lambda r: 0 in r.positions and bool(_the_list(r)) and _feels(r)[:1] == _the_list(r)[:1],
                "Try  feel(moods[0])  . Position 0 is the first thing on a list."),
               ("Then the last mood, with [-1]", lambda r: -1 in r.positions and len(_the_list(r)) >= 2 and _feels(r)[-1:] == _the_list(r)[-1:],
                "Try  feel(moods[-1])  . -1 means the last thing, however long the list is."),
               ("It says the first and last moods out loud", lambda r: len(_the_list(r)) >= 2 and all(any(str(m) in s for s in r.said) for m in (_the_list(r)[0], _the_list(r)[-1])), None)],
     "hints": ["moods[0] is the first mood, and moods[-1] is the last.",
               'moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[-1])\nsay("Last: " + moods[-1])'],
     "reference": 'moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[-1])\nsay("Last: " + moods[-1])'},

    # Keep Score: a number that changes as the show goes, choices with elif, and a def that takes a number.
    {"key": "s1", "chapter": 14, "name": "Rack up points", "adds": [], "python": ["change"],
     "pip": "A variable can change while the show runs. points += 2 means: add 2 to points. "
            "(score is already a word your pal knows, so call it points.)",
     "job": "Start at 0 points. Jump 5 times, get 2 points each jump, and say the points. Then cheer.",
     "coach": [
               ('points = 0', "points starts at 0."),
               ('for i in range(5):', "🔁 Do this 5 times:"),
               ('    jump()', "Jump."),
               ('    points += 2', "Add 2 to points."),
               ('    say(points)', "Say the points."),
               ('cheer()', "Cheer, one time. After the loop."),
     ],
     "goals": [("Your pal counts up its points: 2, 4, 6...", lambda r: _counts_up(r) >= 5,
                lambda r: f"Your pal said {', '.join(r.said[:6]) or 'nothing'}. The points should go up after every jump."),
               ("Points go up with +=", lambda r: r.adds >= 1, "Try  points += 2  inside the loop. It means: add 2 to points."),
               ("It cheers once, at the very end", lambda r: r.n("cheer") == 1 and r.log[-1][0] == "cheer", None)],
     "hints": ["points = 0  goes before the loop. Inside the loop:  points += 2  and then  say(points)",
               'points = 0\nfor i in range(5):\n    jump()\n    points += 2\n    say(points)\ncheer()'],
     "reference": 'points = 0\nfor i in range(5):\n    jump()\n    points += 2\n    say(points)\ncheer()'},

    {"key": "s2", "chapter": 14, "name": "Big, middle, small", "adds": [], "python": ["elif"], "seeds": range(30),
     "pip": "elif means: else, if. It asks a second question, only when the first answer was no. "
            "So your pal can do 3 different things!",
     "job": "Roll a dice and say it. Cheer on a 6, jump on a 4 or 5, and feel sad on 1, 2 or 3.",
     "coach": [
               ('roll = randint(1, 6)', "Roll a dice. roll keeps the number."),
               ('say(roll)', "Say the number."),
               ('if roll == 6:', "Is it a 6?"),
               ('    cheer()', "Yes? Cheer!"),
               ('elif roll >= 4:', "If not: is it 4 or more?"),
               ('    jump()', "Yes? Jump!"),
               ('else:', "If it is none of those:"),
               ('    feel("sad")', "Make a sad face."),
     ],
     "goals": [("It cheers on a 6, and only on a 6", lambda r: r.randoms >= 1 and all((o.n("cheer") > 0) == (_roll(o) == 6) for o in r.others),
                "Try  if roll == 6:  with  cheer()  pushed in under it."),
               ("It jumps on a 4 or 5, with elif", lambda r: r.elifs >= 1 and all((o.n("jump") > 0) == (_roll(o) in (4, 5)) for o in r.others),
                "Under the if, lined up with it:  elif roll >= 4:  and push  jump()  in under it."),
               ("It does something else on 1, 2 or 3, with else", lambda r: r.elses >= 1 and all(
                   _roll(o) > 3 or (o.n("cheer") == 0 and o.n("jump") == 0 and len(o.log) >= 2) for o in r.others), None)],
     "hints": ["if roll == 6:  then  elif roll >= 4:  then  else:  . All three line up, and the moves are pushed in under them.",
               'roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nelif roll >= 4:\n    jump()\nelse:\n    feel("sad")'],
     "reference": 'roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nelif roll >= 4:\n    jump()\nelse:\n    feel("sad")'},

    {"key": "s3", "chapter": 14, "name": "Hop how many?", "adds": [], "python": ["param"],
     "pip": "A def can take a number! In  def hop(n):  , n is whatever number you put in the ( ). "
            "So hop(2) hops 2 times, and hop(4) hops 4.",
     "job": "Make hop(n) jump n times and say how many. Then use it with 2, and with 4.",
     "coach": [
               ('def hop(n):', "Make a new move. n is a number."),
               ('    for i in range(n):', "🔁 Do this n times:"),
               ('        jump()', "Jump. Inside the loop."),
               ('    say(f"{n} hops!")', "Say how many hops."),
               ('hop(2)', "Do hop. n is 2."),
               ('hop(4)', "Do hop. n is 4."),
     ],
     "goals": [("You make a command with a number in its ( )", lambda r: r.params >= 1, "Try  def hop(n):  . n is a name for the number you give it."),
               ("You use it 2 times, with different numbers", lambda r: sum(r.own_calls.values()) >= 2 and len({c for c, _ in _hops(r)}) >= 2,
                "Under the def, not pushed in:  hop(2)  and then  hop(4)"),
               ("Your pal says how many hops after each one", lambda r: len(_hops(r)) >= 2 and all(c > 0 and str(t).split()[:1] == [str(c)] for c, t in _hops(r)),
                'Inside the def, after the loop:  say(f"{n} hops!")')],
     "hints": ["Inside the def, use n where the number goes:  for i in range(n):",
               'def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop(4)'],
     "reference": 'def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop(4)'},

    # Loop in a Loop: a for loop inside a for loop.
    {"key": "n1", "chapter": 15, "name": "Clap clap, jump", "adds": [], "python": ["nested"],
     "pip": "A loop can go inside another loop! The inside loop runs all the way through. Then the outside loop goes round again.",
     "job": "Wave 2 times, then jump. Do that 3 times, with a loop inside a loop.",
     "coach": [
               ('for round in range(3):', "🔁 Do it all 3 times:"),
               ('    for i in range(2):', "🔁 Each time, do this 2 times:"),
               ('        wave()', "Wave."),
               ('    jump()', "Then jump one time."),
     ],
     "goals": [("Your pal waves 6 times or more", lambda r: r.n("wave") >= 6,
                lambda r: f"Your pal waved {r.n('wave')} times. 2 waves in each of 3 rounds is 6. Check the number in the inside range( )."),
               ("One loop is inside the other", lambda r: r.loop_depth >= 2,
                "Push a for loop in under the outside loop. The lines inside it go further in."),
               ("Your pal jumps after each pair of waves", lambda r: r.n("jump") >= 3 and r.first("wave", "wave", "jump"),
                "Put jump() back out one step, so it runs after the inside loop.")],
     "hints": ["The inside loop's line needs 8 spaces in front of it. The jump needs 4.",
               'for round in range(3):\n    for i in range(2):\n        wave()\n    jump()'],
     "reference": 'for round in range(3):\n    for i in range(2):\n        wave()\n    jump()'},

    {"key": "n2", "chapter": 15, "name": "Times table", "adds": [], "python": ["nested"],
     "pip": "The outside loop picks a row. The inside loop says every fact in that row. That's a times table!",
     "job": "Say the whole 3 by 3 times table. Start at 1 x 1 = 1. Stop at 3 x 3 = 9.",
     "coach": [
               ('for i in range(1, 4):', "🔁 i counts 1, 2, 3."),
               ('    for j in range(1, 4):', "🔁 Each time, j counts 1, 2, 3."),
               ('        say(f"{i} x {j} = {i * j}")', "Say i times j, and the answer."),
     ],
     "goals": [("Your pal says 9 facts", lambda r: len(r.said) >= 9,
                lambda r: f"Your pal said {len(r.said)} things. I want 9 facts, from 1 x 1 = 1 to 3 x 3 = 9. Both loops count 1, 2, 3."),
               ("One loop is inside the other", lambda r: r.loop_depth >= 2,
                "Push the j loop in under the i loop. Then push say() in under the j loop."),
               ("Every fact is right, all the way to 3 x 3 = 9", lambda r: _table(r) >= 9,
                "Check the f-string. Use i, j and i * j in the right places.")],
     "hints": ["The outside loop is the rows. The inside loop is the facts in each row.",
               'for i in range(1, 4):\n    for j in range(1, 4):\n        say(f"{i} x {j} = {i * j}")'],
     "reference": 'for i in range(1, 4):\n    for j in range(1, 4):\n        say(f"{i} x {j} = {i * j}")'},

    {"key": "n3", "chapter": 15, "name": "Stairs", "adds": [], "python": ["nested"],
     "pip": "Each stair is a little bigger! The inside loop walks right once for the first stair. It walks twice for the second, and so on.",
     "job": "Climb 3 stairs. Walk 1 step right and jump. Then walk 2 steps and jump. Then walk 3 steps and jump.",
     "coach": [
               ('for step in range(3):', "🔁 Do this 3 times. step counts from 0."),
               ('    for i in range(step + 1):', "🔁 Walk this many times:"),
               ('        right(1)', "Step right."),
               ('    jump()', "Then jump one time."),
     ],
     "goals": [("Your pal takes 6 steps right or more", lambda r: r.n("right") >= 6,
                lambda r: f"Your pal took {r.n('right')} steps right. 1 + 2 + 3 is 6. Check the number in the inside range( )."),
               ("One loop is inside the other", lambda r: r.loop_depth >= 2,
                "Push the i loop in under the step loop. Then push right(1) in under the i loop."),
               ("The stairs get bigger: 1 step, then 2, then 3", lambda r: _stair_runs(r)[:3] == [1, 2, 3] and r.log[-1][0] == "jump",
                "The first jump needs 1 step before it, the second 2, the third 3. Use step + 1 in the inside range.")],
     "hints": ["The inside loop's range uses the stair number:  range(step + 1)",
               'for step in range(3):\n    for i in range(step + 1):\n        right(1)\n    jump()'],
     "reference": 'for step in range(3):\n    for i in range(step + 1):\n        right(1)\n    jump()'},

    # Make Music: note() sings one note, a tune in a list, and a beat made with a def.
    {"key": "u1", "chapter": 16, "name": "First notes", "adds": ["note"], "python": [],
     "pip": "Your pal can sing! note() sings one note. Try C, D and E: that is the start of lots of tunes.",
     "job": "Make your pal sing C, then D, then E, then cheer.",
     "coach": [
               ('note("C")', "🎵 Sing C."),
               ('note("D")', "🎵 Sing D."),
               ('note("E")', "🎵 Sing E."),
               ('cheer()', "Your pal cheers."),
     ],
     "goals": [("Your pal sings 3 notes", lambda r: len(_notes(r)) >= 3,
                lambda r: f"I heard {len(_notes(r))} note{'' if len(_notes(r)) == 1 else 's'}. I need 3: C, D and E. Add the missing notes."),
               ("Your pal sings C, then D, then E", lambda r: [n for n, _ in _notes(r)][:3] == ["C", "D", "E"],
                'Try  note("C")  then  note("D")  then  note("E")'),
               ("Your pal cheers at the end", lambda r: bool(r.log) and r.n("cheer") == 1 and r.log[-1][0] == "cheer", None)],
     "hints": ['Put each note on its own line. The note name goes inside  "  marks, like  note("C")',
               'note("C")\nnote("D")\nnote("E")\ncheer()'],
     "reference": 'note("C")\nnote("D")\nnote("E")\ncheer()'},

    {"key": "u2", "chapter": 16, "name": "Twinkle", "adds": [], "python": ["for", "list"],
     "pip": "A tune can be a list of notes! Put the tune in a list. Then a for loop sings each note on it.",
     "job": "Put the start of Twinkle Twinkle in a list. Sing it with a loop, then hold a long G.",
     "coach": [
               ('tune = ["C", "C", "G", "G", "A", "A"]', "Make a list of notes. tune keeps it."),
               ('for n in tune:', "🔁 Do this for each note."),
               ('    note(n)', "🎵 Sing it."),
               ('note("G", 2)', "🎵 Sing a long G. After the loop."),
     ],
     "goals": [("Your pal sings the whole tune", lambda r: len(_notes(r)) >= 7,
                lambda r: f"I heard {len(_notes(r))} notes. The tune has 6 notes, plus 1 long note at the end. Put them in a list and sing them with a for loop."),
               ("A for loop sings each note on the list", lambda r: r.fors >= 1 and any(isinstance(r.values.get(name), list) for name in r.loops_over),
                "Give the list a name first, like  tune = [...]  . Then  for n in tune:"),
               ("The tune is C C G G A A, then a long G", lambda r: [n for n, _ in _notes(r)] == ["C", "C", "G", "G", "A", "A", "G"] and _notes(r)[-1] == ("G", 2),
                "Check the order in the list: C C G G A A. Then  note(\"G\", 2)  holds the last G for 2 beats.")],
     "hints": ['Make the list first:  tune = ["C", "C", "G", "G", "A", "A"]  . Then  for n in tune:',
               'tune = ["C", "C", "G", "G", "A", "A"]\nfor n in tune:\n    note(n)\nnote("G", 2)'],
     "reference": 'tune = ["C", "C", "G", "G", "A", "A"]\nfor n in tune:\n    note(n)\nnote("G", 2)'},

    {"key": "u3", "chapter": 16, "name": "Make a beat", "adds": [], "python": ["def"],
     "pip": "A def can be a little tune! Make a beat once, then use it again and again in a loop.",
     "job": "Make a beat with C, rest and G in a def. Play it 3 times, then hold a long C.",
     "coach": [
               ('def beat():', "Make a new move. Its name is beat."),
               ('    note("C")', "🎵 Sing C."),
               ('    note("rest")', "🤫 Rest."),
               ('    note("G")', "🎵 Sing G."),
               ('for i in range(3):', "🔁 Do this 3 times:"),
               ('    beat()', "Play the beat."),
               ('note("C", 2)', "🎵 Sing a long C. After the loop."),
     ],
     "goals": [("Your pal plays the beat 3 times", lambda r: sum(r.own_calls.values()) >= 3,
                lambda r: (f"I heard the beat {sum(r.own_calls.values())} time{'' if sum(r.own_calls.values()) == 1 else 's'}. I need 3. "
                           if r.own_calls else "") + "Put  for i in range(3):  after the def, not pushed in. Then push  beat()  in under it."),
               ("You make a beat with def", lambda r: len(r.defs) >= 1,
                "Start with  def beat():  and push C, rest and G in under it."),
               ("It plays C, rest, G three times, then a long C", lambda r: [n for n, _ in _notes(r)] == ["C", "rest", "G"] * 3 + ["C"] and _notes(r)[-1] == ("C", 2),
                "The beat is C, rest, G. Play it 3 times, then  note(\"C\", 2)  for a long finish.")],
     "hints": ['Under  def beat():  push in  note("C")  ,  note("rest")  and  note("G")  . Then call  beat()  inside a for loop.',
               'def beat():\n    note("C")\n    note("rest")\n    note("G")\nfor i in range(3):\n    beat()\nnote("C", 2)'],
     "reference": 'def beat():\n    note("C")\n    note("rest")\n    note("G")\nfor i in range(3):\n    beat()\nnote("C", 2)'},

    # Word Play: words kept in variables, repeating with *, len() on a word,
    # and a for loop that visits each letter.
    {"key": "p1", "chapter": 17, "name": "Big name", "adds": [], "python": ["word"],
     "pip": "A word can be kept in a variable. The * sign repeats it! Keep the name. Say it 3 times, then cheer.",
     "job": "Keep a name in a variable. Say it 3 times in one bubble, then cheer.",
     "coach": [
               ('name = "Luna"', "name keeps the word Luna."),
               ('say(name * 3)', "Say the name 3 times."),
               ('cheer()', "Your pal cheers."),
     ],
     "goals": [("Your pal says the name 3 times", lambda r: bool(_word(r)) and r.said[:1] == [_word(r) * 3],
                lambda r: (f"Your pal said {r.said[0]}. I want the name 3 times, all in one go. " if r.said and _word(r) and r.said[0] != _word(r) * 3 else "")
                + "Keep the name in a variable, then  say(name * 3)  . That says the name 3 times."),
               ("The name comes in one speech bubble", lambda r: r.n("say") == 1,
                "One say() line makes one bubble. Try  say(name * 3)  instead of 3 say lines."),
               ("Your pal cheers at the end", lambda r: bool(r.log) and r.n("cheer") == 1 and r.log[-1][0] == "cheer", None)],
     "hints": ['Put the name in a variable first:  name = "Luna"  . Then  say(name * 3)  repeats it 3 times.',
               'name = "Luna"\nsay(name * 3)\ncheer()'],
     "reference": 'name = "Luna"\nsay(name * 3)\ncheer()'},

    {"key": "p2", "chapter": 17, "name": "How long?", "adds": [], "python": ["word", "len"],
     "pip": "len() counts the letters in a word. Say the number, then jump that many times with a loop.",
     "job": "Say how many letters the word Luna has, then jump that many times.",
     "coach": [
               ('word = "Luna"', "word keeps the word Luna."),
               ('say(len(word))', "Say how many letters: 4."),
               ('for i in range(len(word)):', "🔁 Do this 4 times:"),
               ('    jump()', "Jump. Inside the loop."),
     ],
     "goals": [("Your pal says how many letters Luna has", lambda r: bool(_word(r)) and r.said[:1] == [str(len(_word(r)))],
                "len(word) counts the letters. Say it with  say(len(word))  ."),
               ("Your pal jumps that many times", lambda r: bool(_word(r)) and r.n("jump") == len(_word(r)),
                lambda r: f"Your pal jumped {r.n('jump')} times. The word has {len(_word(r))} letters. Make the loop go round once for each letter."),
               ("You use len() in a loop", lambda r: r.range_len,
                "Put len(word) inside range( ), like  for i in range(len(word)):")],
     "hints": ["Count the letters with  len(word)  . Then put it inside range( ):  for i in range(len(word)):",
               'word = "Luna"\nsay(len(word))\nfor i in range(len(word)):\n    jump()'],
     "reference": 'word = "Luna"\nsay(len(word))\nfor i in range(len(word)):\n    jump()'},

    {"key": "p3", "chapter": 17, "name": "First letter", "adds": [], "python": ["word", "index", "letters"],
     "pip": "word[0] is the first letter. A for loop can visit every letter in a word, one at a time.",
     "job": "Say the first letter of Luna. Then say each letter with a loop, then cheer.",
     "coach": [
               ('word = "Luna"', "word keeps the word Luna."),
               ('say(word[0])', "[0] is the first letter: L."),
               ('for letter in word:', "🔁 Do this for each letter."),
               ('    say(letter)', "Say the letter. L is said twice."),
               ('cheer()', "Cheer, one time. After the loop."),
     ],
     "goals": [("Your pal says the first letter", lambda r: bool(_word(r)) and r.said[:1] == [_word(r)[0]],
                "The first letter is at position 0:  say(word[0])"),
               ("A loop says every letter of the word", lambda r: r.fors >= 1 and bool(_word(r))
                and any(isinstance(r.values.get(name), str) for name in r.loops_over)
                and r.said[1:1 + len(_word(r))] == list(_word(r)),
                "Use  for letter in word:  with  say(letter)  pushed in under it."),
               ("Your pal cheers at the end", lambda r: bool(r.log) and r.n("cheer") == 1 and r.log[-1][0] == "cheer", None)],
     "hints": ["The first letter is  word[0]  . Then  for letter in word:  with  say(letter)  pushed in.",
               'word = "Luna"\nsay(word[0])\nfor letter in word:\n    say(letter)\ncheer()'],
     "reference": 'word = "Luna"\nsay(word[0])\nfor letter in word:\n    say(letter)\ncheer()'},

    # Give It Back: a def hands a value back with return, and the value can go
    # inside say( ) or range( ).
    {"key": "g1", "chapter": 18, "name": "Double it", "adds": [], "python": ["def", "param", "return"],
     "pip": "A def can hand an answer back with return. Then say() can use that answer.",
     "job": "Make double() hand back n * 2, then say double(3) and double(5).",
     "coach": [
               ('def double(n):', "Make double. n is a number."),
               ('    return n * 2', "Give back 2 times n."),
               ('say(double(3))', "Say double of 3. That is 6."),
               ('say(double(5))', "Say double of 5. That is 10."),
     ],
     "goals": [("Your pal says 6, then 10", lambda r: r.said[:2] == ["6", "10"] and r.return_values >= 1,
                lambda r: f"Your pal said {', '.join(r.said[:2]) or 'nothing'}. Say  double(3)  then  double(5)  : that says 6, then 10."),
               ("You use double() inside say() twice", lambda r: r.call_in_call["double"] >= 2,
                "Put double( ) inside say( ), like  say(double(3))  and  say(double(5))  ."),
               ("double() hands the answer back with return", lambda r: r.return_values >= 1 and "double" in r.defs
                and "n" in r.return_names,
                "Inside the def, write  return n * 2  . return hands the answer back to say().")],
     "hints": ["Under  def double(n):  push in  return n * 2  . Then  say(double(3))  and  say(double(5))  .",
               'def double(n):\n    return n * 2\nsay(double(3))\nsay(double(5))'],
     "reference": 'def double(n):\n    return n * 2\nsay(double(3))\nsay(double(5))'},

    {"key": "g2", "chapter": 18, "name": "How many jumps?", "adds": [], "python": ["def", "param", "return", "len"],
     "pip": "A def can count the letters in a word and hand that number back. Then a loop can use it!",
     "job": "Make jumps_for() hand back len(word), then jump once for each letter in Pip.",
     "coach": [
               ('def jumps_for(word):', "Make jumps_for. It takes a word."),
               ('    return len(word)', "Give back how many letters."),
               ('for i in range(jumps_for("Pip")):', "🔁 Do this 3 times, for Pip:"),
               ('    jump()', "Jump. Inside the loop."),
     ],
     "goals": [("Your pal jumps 3 times", lambda r: r.n("jump") == 3 and r.return_values >= 1,
                lambda r: f"Your pal jumped {r.n('jump')} times. Pip has 3 letters, so use jumps_for(\"Pip\") in range()."),
               ("A loop uses jumps_for() to count the jumps", lambda r: "jumps_for" in r.range_funcs,
                'Put  jumps_for("Pip")  inside range( ), like  for i in range(jumps_for("Pip")):'),
               ("jumps_for() hands back len(word) with return", lambda r: r.return_values >= 1
                and r.return_calls["len"] >= 1 and "word" in r.return_names,
                "Inside the def, write  return len(word)  . return hands the number back to range().")],
     "hints": ["Under  def jumps_for(word):  push in  return len(word)  . Then use it inside range( ).",
               'def jumps_for(word):\n    return len(word)\nfor i in range(jumps_for("Pip")):\n    jump()'],
     "reference": 'def jumps_for(word):\n    return len(word)\nfor i in range(jumps_for("Pip")):\n    jump()'},

    {"key": "g3", "chapter": 18, "name": "Pick a mood", "adds": [], "python": ["def", "return", "if"],
     "pip": "An if inside a def can hand back different answers. Give mood_for() 8 points and 2 points to see!",
     "job": "Make mood_for() hand back happy for more than 5 points. Hand back sad for 5 or fewer. Feel both moods.",
     "coach": [
               ('def mood_for(points):', "Make mood_for. It takes points."),
               ('    if points > 5:', "Is it more than 5?"),
               ('        return "happy"', "Yes? Give back happy."),
               ('    return "sad"', "If not, give back sad."),
               ('feel(mood_for(8))', "8 is more than 5. Happy face."),
               ('feel(mood_for(2))', "2 is not more than 5. Sad face."),
     ],
     "goals": [("Your pal feels happy, then sad", lambda r: [a[0] for n, a in r.log if n == "feel"][:2] == ["happy", "sad"]
                and r.return_values >= 1,
                "Use feel(mood_for(8)) then feel(mood_for(2)): 8 is more than 5, and 2 is not."),
               ("mood_for() picks the feeling inside feel()", lambda r: r.call_in_call["mood_for"] >= 2,
                "Put mood_for( ) inside feel( ), like  feel(mood_for(8))  and  feel(mood_for(2))  ."),
               ("mood_for() hands back both moods with return", lambda r: r.return_values >= 2 and r.ifs >= 1,
                'Use  return "happy"  under the if, and  return "sad"  after it.')],
     "hints": ['Under  def mood_for(points):  put  if points > 5:  with  return "happy"  pushed in. Then  return "sad"  back out.',
               'def mood_for(points):\n    if points > 5:\n        return "happy"\n    return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))'],
     "reference": 'def mood_for(points):\n    if points > 5:\n        return "happy"\n    return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))'},
    # And, Or, Not: two questions at once. and needs both to be yes, or needs one, and != means
    # "not the same".
    {"key": "o1", "chapter": 19, "name": "In between", "adds": [], "python": ["and", "if", "for"],
     "pip": "and asks two questions at once. Both answers have to be yes!",
     "job": "Count from 1 to 9. Say the number and jump only when it's more than 3 and less than 7.",
     "coach": [
               ('for n in range(1, 10):', "Count n from 1 to 9."),
               ('    if n > 3 and n < 7:', "More than 3 AND less than 7? Both!"),
               ('        say(n)', "Yes? Say the number."),
               ('        jump()', "And jump!"),
     ],
     "goals": [("Your pal says 4, 5 and 6, and jumps for each", lambda r: r.said[:3] == ["4", "5", "6"] and "3" not in r.said
                and r.n("jump") == len(r.said) and r.ands >= 1,
                lambda r: "Ask both questions in one if:  if n > 3 and n < 7:" if r.ands < 1
                else "Push  jump()  in under the if too, next to  say(n)  ." if r.said[:3] == ["4", "5", "6"]
                else f"Your pal said {r.said[:4]}. Only 4, 5 and 6 are more than 3 and less than 7."),
               ("The if asks two questions with and", lambda r: r.ands >= 1 and r.ifs >= 1,
                "Join the two questions with and:  n > 3 and n < 7"),
               ("The if is inside a loop that counts", lambda r: r.fors >= 1 and r.ands >= 1,
                "Push the if in under  for n in range(1, 10):")],
     "hints": ['Under the loop, push in  if n > 3 and n < 7:  . Push  say(n)  and  jump()  in under the if.',
               'for n in range(1, 10):\n    if n > 3 and n < 7:\n        say(n)\n        jump()'],
     "reference": 'for n in range(1, 10):\n    if n > 3 and n < 7:\n        say(n)\n        jump()'},

    {"key": "o2", "chapter": 19, "name": "Either one", "adds": [], "python": ["or", "if", "list"],
     "pip": "or asks two questions too, but one yes is enough!",
     "job": "Go through cat, fish, dog and frog. Say it can run if it's a cat or a dog.",
     "coach": [
               ('for animal in ["cat", "fish", "dog", "frog"]:', "Four pets, one at a time."),
               ('    if animal == "cat" or animal == "dog":', "A cat OR a dog? One yes is enough."),
               ('        say(animal + " can run!")', "Say that it can run."),
     ],
     "goals": [("Your pal says cat can run!, then dog can run!", lambda r: r.said[:2] == ["cat can run!", "dog can run!"]
                and "fish can run!" not in r.said and r.ors >= 1,
                lambda r: 'Ask both questions in one if:  if animal == "cat" or animal == "dog":' if r.ors < 1
                else f"Your pal said {r.said[:3]}. Only the cat and the dog can run."),
               ("The if asks two questions with or", lambda r: r.ors >= 1 and r.ifs >= 1,
                'Join the two questions with or:  animal == "cat" or animal == "dog"'),
               ("The loop goes through the pets", lambda r: r.fors >= 1 and r.ors >= 1,
                'Push the if in under  for animal in ["cat", "fish", "dog", "frog"]:')],
     "hints": ['Write  if animal == "cat" or animal == "dog":  and push in  say(animal + " can run!")  .',
               'for animal in ["cat", "fish", "dog", "frog"]:\n    if animal == "cat" or animal == "dog":\n        say(animal + " can run!")'],
     "reference": 'for animal in ["cat", "fish", "dog", "frog"]:\n    if animal == "cat" or animal == "dog":\n        say(animal + " can run!")'},

    {"key": "o3", "chapter": 19, "name": "Not that one", "adds": [], "python": ["noteq", "if", "list"],
     "pip": "!= means NOT the same. Your pal can dance for every mood that isn't sad!",
     "job": "Go through happy, sad and cool. Feel and dance for every mood that is not sad.",
     "coach": [
               ('for mood in ["happy", "sad", "cool"]:', "Three moods, one at a time."),
               ('    if mood != "sad":', "!= means NOT the same. Skip sad!"),
               ('        feel(mood)', "Show the mood."),
               ('        dance()', "And dance!"),
     ],
     "goals": [("Your pal feels happy, then cool, and never sad", lambda r: _feels(r)[:2] == ["happy", "cool"] and "sad" not in _feels(r)
                and r.not_sames >= 1,
                lambda r: 'Skip sad with  if mood != "sad":' if r.not_sames < 1
                else f"Your pal felt {_feels(r)[:3]}. Feel every mood that is not sad."),
               ("The if uses != to skip sad", lambda r: r.not_sames >= 1 and r.ifs >= 1,
                'Ask  if mood != "sad":  . != means not the same.'),
               ("Your pal dances for each mood it feels", lambda r: r.not_sames >= 1 and r.n("dance") == len(_feels(r)) >= 2,
                "Push  dance()  in under the if, next to  feel(mood)  .")],
     "hints": ['Write  if mood != "sad":  and push in  feel(mood)  and  dance()  .',
               'for mood in ["happy", "sad", "cool"]:\n    if mood != "sad":\n        feel(mood)\n        dance()'],
     "reference": 'for mood in ["happy", "sad", "cool"]:\n    if mood != "sad":\n        feel(mood)\n        dance()'},

    # Fact Cards: a { } card keeps facts by name. Read one with card["name"], change one with
    # card["name"] = ..., and look one up with a variable, like moods[sky].
    {"key": "f1", "chapter": 20, "name": "Pet card", "adds": [], "python": ["card"],
     "pip": "A card keeps facts. Each fact has a name. Put the name in [ ] to read the fact!",
     "job": "Make a card for a puppy called Rex. Use the card to bring out the pet and to say its name.",
     "coach": [
               ('card = {"kind": "puppy", "name": "Rex"}', "2 facts: kind is puppy, name is Rex."),
               ('pet(card["kind"])', 'card["kind"] reads the kind fact. Out comes a puppy!'),
               ('say("Hi, " + card["name"] + "!")', 'card["name"] reads Rex. Your pal says Hi, Rex!'),
     ],
     "goals": [("A puppy comes out, and your pal says Hi, Rex!", lambda r: _pets_on(r)[:1] == ["puppy"]
                and "Hi, Rex!" in r.said and r.card_reads >= 2,
                lambda r: "Read both facts from the card: pet(card[\"kind\"]) and card[\"name\"] inside say()."
                if r.card_reads < 2 else f"Your pal said {r.said[:2]}. Say  \"Hi, \" + card[\"name\"] + \"!\""),
               ("The facts are on a card, in { }", lambda r: r.biggest_card >= 2,
                'Put both facts in curly brackets:  card = {"kind": "puppy", "name": "Rex"}'),
               ("You read both facts with card[\"...\"]", lambda r: {"kind", "name"} <= r.card_keys_read,
                'Use  card["kind"]  inside pet( ), and  card["name"]  inside say( ).')],
     "hints": ['Facts go in { }, like  "kind": "puppy"  . Read one with  card["kind"]  .',
               'card = {"kind": "puppy", "name": "Rex"}\npet(card["kind"])\nsay("Hi, " + card["name"] + "!")'],
     "reference": 'card = {"kind": "puppy", "name": "Rex"}\npet(card["kind"])\nsay("Hi, " + card["name"] + "!")'},

    {"key": "f2", "chapter": 20, "name": "Change the card", "adds": [], "python": ["card", "cardset"],
     "pip": "You can change one fact on a card, and keep the rest. Then read it again!",
     "job": "Your pal's card says happy. Feel it. Then change the mood fact to silly, and feel it again.",
     "coach": [
               ('card = {"mood": "happy"}', "A card with one fact. mood is happy."),
               ('feel(card["mood"])', "Read the mood. Happy face!"),
               ('card["mood"] = "silly"', "Change the mood fact to silly. The card keeps it."),
               ('feel(card["mood"])', "Read the mood again. Now it's silly!"),
     ],
     "goals": [("Your pal feels happy, then silly", lambda r: _feels(r)[:2] == ["happy", "silly"] and r.card_reads >= 2,
                lambda r: "Both feel( ) lines read the card: feel(card[\"mood\"])." if r.card_reads < 2
                else f"Your pal felt {_feels(r)[:2]}. Feel the card's mood, change it to silly, then feel it again."),
               ("You change the fact with card[\"mood\"] = ...", lambda r: r.card_sets >= 1,
                'Change one fact on its own line:  card["mood"] = "silly"'),
               ("Both feel( ) lines read card[\"mood\"]", lambda r: r.read_in["feel"] >= 2,
                'Put  card["mood"]  inside both feel( ) lines.')],
     "hints": ['Change a fact like this:  card["mood"] = "silly"  . Then  feel(card["mood"])  again.',
               'card = {"mood": "happy"}\nfeel(card["mood"])\ncard["mood"] = "silly"\nfeel(card["mood"])'],
     "reference": 'card = {"mood": "happy"}\nfeel(card["mood"])\ncard["mood"] = "silly"\nfeel(card["mood"])'},

    {"key": "f3", "chapter": 20, "name": "Weather card", "adds": [], "python": ["card", "for", "list"],
     "pip": "A card can match one thing to another: sun to happy, rain to sad. A loop can look each one up!",
     "job": "Make a card that matches each sky to a mood. Then loop over sun and rain, and feel each one.",
     "coach": [
               ('moods = {"sun": "happy", "rain": "sad"}', "Each sky has a mood."),
               ('for sky in ["sun", "rain"]:', "Go through the skies, one at a time."),
               ('    say(sky)', "Pushed in. Say the sky."),
               ('    feel(moods[sky])', "Look up this sky on the card. No quotes!"),
     ],
     "goals": [("Your pal feels happy, then sad", lambda r: _feels(r)[:2] == ["happy", "sad"]
                and r.card_lookups >= 1,
                lambda r: "Look each sky up on the card with  moods[sky]  inside feel( )." if r.card_lookups < 1
                else f"Your pal felt {_feels(r)[:2]}. Loop over sun, then rain."),
               ("The card has a mood for each sky", lambda r: r.biggest_card >= 2,
                'Give the card 2 facts:  {"sun": "happy", "rain": "sad"}'),
               ("A loop looks up each sky with moods[sky]", lambda r: r.fors >= 1 and r.card_lookups >= 1,
                'In the loop, use  moods[sky]  with no quotes round sky.')],
     "hints": ['Loop with  for sky in ["sun", "rain"]:  and push in  feel(moods[sky])  .',
               'moods = {"sun": "happy", "rain": "sad"}\nfor sky in ["sun", "rain"]:\n    say(sky)\n    feel(moods[sky])'],
     "reference": 'moods = {"sun": "happy", "rain": "sad"}\nfor sky in ["sun", "rain"]:\n    say(sky)\n    feel(moods[sky])'},
    # Count It Up: going through a card with a loop. for key in card gives each fact's name,
    # votes[snack] += 1 counts, and an if can ask about each fact.
    {"key": "y1", "chapter": 21, "name": "Every fact", "adds": [], "python": ["card", "cardloop"],
     "pip": "A for loop can go through a card. Each time round, it gives you the name of one fact!",
     "job": "Make a card for a kitten that can spin. Loop through it and say each fact, like kind is kitten.",
     "coach": [
               ('card = {"kind": "kitten", "trick": "spin"}', "A card with 2 facts."),
               ('for key in card:', "Go through the fact names: kind, then trick."),
               ('    say(key + " is " + card[key])', "Say the name, then look up its fact."),
     ],
     "goals": [("Your pal says kind is kitten, then trick is spin", lambda r: r.said[:2] == ["kind is kitten", "trick is spin"]
                and r.card_lookups >= 1,
                lambda r: "Inside the loop, look the fact up with  card[key]  ." if r.card_lookups < 1
                else f"Your pal said {r.said[:2]}. Say  key + \" is \" + card[key]  ."),
               ("The loop goes through the card", lambda r: r.card_loops >= 1,
                "Loop through the card itself:  for key in card:"),
               ("Each fact is looked up with card[key]", lambda r: r.card_loops >= 1 and r.card_lookups >= 1,
                "Use  card[key]  inside the loop, with no quotes round key.")],
     "hints": ['Write  for key in card:  and push in  say(key + " is " + card[key])  .',
               'card = {"kind": "kitten", "trick": "spin"}\nfor key in card:\n    say(key + " is " + card[key])'],
     "reference": 'card = {"kind": "kitten", "trick": "spin"}\nfor key in card:\n    say(key + " is " + card[key])'},

    {"key": "y2", "chapter": 21, "name": "Count the votes", "adds": [], "python": ["card", "cardset", "for", "list"],
     "pip": "A card can count things! Start each one at 0, then add 1 every time it comes up.",
     "job": "The class voted cake, pie, cake. Count the votes on a card, then say cake's votes and pie's votes.",
     "coach": [
               ('votes = {"cake": 0, "pie": 0}', "Each snack starts with 0 votes."),
               ('for snack in ["cake", "pie", "cake"]:', "Three votes: cake, pie, cake."),
               ('    votes[snack] += 1', "Add 1 to this snack's votes."),
               ('say(votes["cake"])', "Cake got 2 votes."),
               ('say(votes["pie"])', "Pie got 1 vote."),
     ],
     "goals": [("Your pal says 2, then 1", lambda r: r.said[:2] == ["2", "1"] and r.card_counts >= 1,
                lambda r: "Count in the loop with  votes[snack] += 1  ." if r.card_counts < 1
                else f"Your pal said {r.said[:2]}. Say votes[\"cake\"], then votes[\"pie\"]."),
               ("The loop counts with votes[snack] += 1", lambda r: r.card_counts >= 1 and r.fors >= 1,
                "Push  votes[snack] += 1  in under the for line."),
               ("You read the counts from the card", lambda r: {"cake", "pie"} <= r.card_keys_read,
                'Say  votes["cake"]  and  votes["pie"]  at the end.')],
     "hints": ['Push in  votes[snack] += 1  under the loop. Then say  votes["cake"]  and  votes["pie"]  .',
               'votes = {"cake": 0, "pie": 0}\nfor snack in ["cake", "pie", "cake"]:\n    votes[snack] += 1\nsay(votes["cake"])\nsay(votes["pie"])'],
     "reference": 'votes = {"cake": 0, "pie": 0}\nfor snack in ["cake", "pie", "cake"]:\n    votes[snack] += 1\nsay(votes["cake"])\nsay(votes["pie"])'},

    {"key": "y3", "chapter": 21, "name": "Big scores", "adds": [], "python": ["card", "cardloop", "if"],
     "pip": "Loop through a card of scores, and ask about each one. Cheer for every score more than 4!",
     "job": "Ana has 3, Ben has 7, Cy has 5. Loop through the scores. Say the name and cheer for each score more than 4.",
     "coach": [
               ('scores = {"Ana": 3, "Ben": 7, "Cy": 5}', "Three friends and their scores."),
               ('for name in scores:', "Go through each friend's name."),
               ('    if scores[name] > 4:', "Look up their score. More than 4?"),
               ('        say(name)', "Yes? Say their name."),
               ('        cheer()', "And cheer for them!"),
     ],
     "goals": [("Your pal says Ben and Cy, and cheers twice", lambda r: r.said[:2] == ["Ben", "Cy"] and "Ana" not in r.said
                and r.n("cheer") >= 2 and r.lookup_ifs >= 1,
                lambda r: "Ask about each score with  if scores[name] > 4:  inside the loop." if r.lookup_ifs < 1
                else f"Your pal said {r.said} and cheered {r.n('cheer')} times. Only Ben and Cy have more than 4."),
               ("The loop goes through the scores card", lambda r: r.card_loops >= 1,
                "Loop through the card:  for name in scores:"),
               ("The if looks up each score with scores[name]", lambda r: r.lookup_ifs >= 1 and r.biggest_card >= 3,
                "Inside the loop:  if scores[name] > 4:  then push in  say(name)  and  cheer()  .")],
     "hints": ['In the loop, write  if scores[name] > 4:  and push  say(name)  and  cheer()  in under it.',
               'scores = {"Ana": 3, "Ben": 7, "Cy": 5}\nfor name in scores:\n    if scores[name] > 4:\n        say(name)\n        cheer()'],
     "reference": 'scores = {"Ana": 3, "Ben": 7, "Cy": 5}\nfor name in scores:\n    if scores[name] > 4:\n        say(name)\n        cheer()'},
    # Find It: the loop patterns every program uses. Keep the biggest so far, keep only some in a new
    # list, and remember that something turned up.
    {"key": "z1", "chapter": 22, "name": "Biggest one", "adds": [], "python": ["for", "if", "biggest"],
     "pip": "A loop can find the biggest score. Keep the best so far, and swap it when a bigger one comes along!",
     "job": "Go through the scores 3, 9 and 4. Keep the biggest in best, then say best at the end.",
     "coach": [
               ('scores = [3, 9, 4]', "Three scores."),
               ('best = 0', "The best so far. Start at 0."),
               ('for s in scores:', "Look at each score."),
               ('    if s > best:', "Bigger than the best so far?"),
               ('        best = s', "Yes? Now it's the best."),
               ('say(best)', "Not pushed in. Say the best at the end."),
     ],
     "goals": [("Your pal says 9, once", lambda r: len(_loop_numbers(r)) >= 3 and r.said == [str(max(_loop_numbers(r)))] and bool(r.keeps),
                lambda r: "Keep the biggest in the loop:  if s > best:  then  best = s  ." if not r.keeps
                else f"Your pal said {r.said[:4]}. Say best once, after the loop: not pushed in."),
               ("best starts at 0, above the loop", lambda r: any(k in r.starts for k in r.keeps),
                "Put  best = 0  on its own line, above the for line."),
               ("The loop swaps in each bigger score", lambda r: bool(r.keeps) and r.fors >= 1,
                "Inside the loop:  if s > best:  and pushed in under it,  best = s")],
     "hints": ['Start with  best = 0  . In the loop, ask  if s > best:  and then  best = s  . Say best at the end.',
               'scores = [3, 9, 4]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\nsay(best)'],
     "reference": 'scores = [3, 9, 4]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\nsay(best)'},

    {"key": "z2", "chapter": 22, "name": "Only the big ones", "adds": [], "python": ["append", "if", "filter"],
     "pip": "A loop can make a new list with only the ones you want. Start it empty, then append the big ones!",
     "job": "Go through 3, 9, 4 and 7. Put every score more than 5 in a new list called big, then say big.",
     "coach": [
               ('scores = [3, 9, 4, 7]', "Four scores."),
               ('big = []', "An empty list for the big ones."),
               ('for s in scores:', "Look at each score."),
               ('    if s > 5:', "More than 5?"),
               ('        big.append(s)', "Yes? Add it to big."),
               ('say(big)', "Say the big ones at the end."),
     ],
     "goals": [("Your pal says [9, 7]", lambda r: r.said == [show_value([v for v in _loop_numbers(r) if v > 5])]
                and len(_loop_numbers(r)) >= 4 and bool(r.filters),
                lambda r: "Add each big one in the loop:  big.append(s)  under  if s > 5:" if not r.filters
                else f"Your pal said {r.said[:3]}. Say big once, after the loop."),
               ("big starts as an empty list, above the loop", lambda r: bool(r.filters & r.starts_empty),
                "Put  big = []  on its own line, above the for line."),
               ("The loop appends only the scores more than 5", lambda r: bool(r.filters) and r.ifs >= 1,
                "Inside the loop:  if s > 5:  and pushed in under it,  big.append(s)")],
     "hints": ['Start with  big = []  . In the loop, ask  if s > 5:  and then  big.append(s)  . Say big at the end.',
               'scores = [3, 9, 4, 7]\nbig = []\nfor s in scores:\n    if s > 5:\n        big.append(s)\nsay(big)'],
     "reference": 'scores = [3, 9, 4, 7]\nbig = []\nfor s in scores:\n    if s > 5:\n        big.append(s)\nsay(big)'},

    {"key": "z3", "chapter": 22, "name": "Is it there?", "adds": [], "python": ["if", "flag"],
     "pip": "A True or False variable can remember if something turned up. Then, after the loop, you can ask it!",
     "job": "Look through dog, fish and cat for the cat. Remember it in found, then cheer after the loop if found.",
     "coach": [
               ('pets = ["dog", "fish", "cat"]', "Three pets."),
               ('found = False', "Not found yet."),
               ('for p in pets:', "Look at each pet."),
               ('    if p == "cat":', "Is it the cat?"),
               ('        found = True', "Yes! Found it."),
               ('if found:', "After the loop: did we find it?"),
               ('    cheer()', "Cheer!"),
     ],
     "goals": [("Your pal cheers once, after the loop", lambda r: r.n("cheer") == 1 and bool(r.flags & r.after_ifs),
                lambda r: "Remember it with  found = True  in the loop, then  if found:  after it." if not r.flags
                else f"Your pal cheered {r.n('cheer')} times. Cheer once, after the loop:  if found:  not pushed in."),
               ("found starts as False, above the loop", lambda r: any(isinstance(r.starts.get(k), ast.Constant)
                and r.starts[k].value is False for k in r.flags),
                "Put  found = False  on its own line, above the for line."),
               ("The loop sets found = True when it sees the cat", lambda r: bool(r.flags) and r.fors >= 1,
                'Inside the loop:  if p == "cat":  and pushed in under it,  found = True')],
     "hints": ['Start with  found = False  . In the loop,  if p == "cat":  then  found = True  . After the loop,  if found:  cheer.',
               'pets = ["dog", "fish", "cat"]\nfound = False\nfor p in pets:\n    if p == "cat":\n        found = True\nif found:\n    cheer()'],
     "reference": 'pets = ["dog", "fish", "cat"]\nfound = False\nfor p in pets:\n    if p == "cat":\n        found = True\nif found:\n    cheer()'},
    # ⏩ Shortcuts: in asks if something is in a list (no loop needed), break stops a loop early,
    # and a third number in range() counts in steps.
    {"key": "q1", "chapter": 23, "name": "Is it in?", "adds": [], "python": ["isin", "if", "list"],
     "pip": "In Find It you looked for the cat with a whole loop. Here's a shortcut: the word in asks if something is in a list!",
     "job": "Ask if cat is in the pets list, and cheer if it is. Then ask about frog, and jump if frog is in.",
     "coach": [
               ('pets = ["dog", "fish", "cat"]', "Three pets."),
               ('if "cat" in pets:', "Is cat in the list?"),
               ('    cheer()', "Yes! Cheer."),
               ('if "frog" in pets:', "Is frog in the list?"),
               ('    jump()', "No frog, so no jump."),
     ],
     "goals": [("Your pal cheers for the cat", lambda r: r.ins >= 1 and "cat" in _the_list(r) and r.n("cheer") == 1,
                lambda r: 'Ask with  if "cat" in pets:  and push  cheer()  in under it.' if r.ins < 1
                else f"Your pal cheered {r.n('cheer')} times. Cheer once, when cat is in the list."),
               ("The frog question uses in too, and only jumps if frog is there", lambda r: r.ins >= 2
                and r.n("jump") == int("frog" in _the_list(r)),
                'Add  if "frog" in pets:  with  jump()  pushed in under it.'),
               ("No loop needed: in does the looking", lambda r: r.ins >= 2 and r.fors == 0,
                "Take the for loop out. in looks through the list by itself.")],
     "hints": ['Write  if "cat" in pets:  and push in  cheer()  . Then the same for frog with  jump()  .',
               'pets = ["dog", "fish", "cat"]\nif "cat" in pets:\n    cheer()\nif "frog" in pets:\n    jump()'],
     "reference": 'pets = ["dog", "fish", "cat"]\nif "cat" in pets:\n    cheer()\nif "frog" in pets:\n    jump()'},

    {"key": "q2", "chapter": 23, "name": "Stop right there", "adds": [], "python": ["for", "if", "break"],
     "pip": "break stops a loop right away, even if there's more to go. Your pal says each snack, but stops at the yucky one!",
     "job": "Go through cake, pie, broccoli and jelly. Say each snack, but break out of the loop at broccoli. Then say Yuck!",
     "coach": [
               ('snacks = ["cake", "pie", "broccoli", "jelly"]', "Four snacks. One is yucky!"),
               ('for s in snacks:', "Look at each snack."),
               ('    if s == "broccoli":', "Is it the yucky one?"),
               ('        break', "Yes? Stop the loop right now!"),
               ('    say(s)', "Not yucky? Say it."),
               ('say("Yuck!")', "After the loop, say Yuck."),
     ],
     "goals": [("Your pal says the snacks before broccoli, then Yuck!", lambda r: _before_stop(r) is not None
                and r.said == _before_stop(r) + ["Yuck!"] and r.breaks >= 1,
                lambda r: 'Stop the loop with  break  pushed in under  if s == "broccoli":' if r.breaks < 1
                else f"Your pal said {r.said[:5]}. Say each snack under the if, then  say(\"Yuck!\")  after the loop."),
               ("break is inside the if, inside the loop", lambda r: r.breaks >= 1,
                'Under  if s == "broccoli":  , push in  break  .'),
               ("jelly never gets said: the loop stopped", lambda r: r.breaks >= 1 and "broccoli" in _the_list(r)
                and not any(s in r.said for s in _the_list(r)[_the_list(r).index("broccoli"):]),
                "Put  say(s)  under the if, so broccoli is checked before it's said.")],
     "hints": ['In the loop:  if s == "broccoli":  then  break  pushed in. Under the if, not pushed in as far,  say(s)  .',
               'snacks = ["cake", "pie", "broccoli", "jelly"]\nfor s in snacks:\n    if s == "broccoli":\n        break\n    say(s)\nsay("Yuck!")'],
     "reference": 'snacks = ["cake", "pie", "broccoli", "jelly"]\nfor s in snacks:\n    if s == "broccoli":\n        break\n    say(s)\nsay("Yuck!")'},

    {"key": "q3", "chapter": 23, "name": "Count by twos", "adds": [], "python": ["for", "step"],
     "pip": "range can skip numbers! A third number says how big each step is. range(2, 11, 2) counts 2, 4, 6, 8, 10.",
     "job": "Count by twos from 2 to 10. Say each number and jump each time. Then cheer once at the end.",
     "coach": [
               ('for n in range(2, 11, 2):', "Start at 2, stop before 11, step 2."),
               ('    say(n)', "Say the number."),
               ('    jump()', "Jump each time."),
               ('cheer()', "Cheer once, at the end!"),
     ],
     "goals": [("Your pal says 2, 4, 6, 8, 10", lambda r: r.said[:5] == ["2", "4", "6", "8", "10"] and r.range_steps >= 1,
                lambda r: "Count in steps with three numbers:  for n in range(2, 11, 2):" if r.range_steps < 1
                else f"Your pal said {r.said[:6]}. range stops before the middle number, so use 11 to get to 10."),
               ("Your pal jumps once for each number", lambda r: len(r.said) >= 5 and r.n("jump") == len(r.said),
                "Push  jump()  in under the for line, next to  say(n)  ."),
               ("One cheer, after the loop", lambda r: r.n("cheer") == 1 and bool(r.log) and r.log[-1][0] == "cheer",
                "Put  cheer()  at the bottom, not pushed in.")],
     "hints": ['Write  for n in range(2, 11, 2):  and push in  say(n)  and  jump()  . Then  cheer()  at the bottom.',
               'for n in range(2, 11, 2):\n    say(n)\n    jump()\ncheer()'],
     "reference": 'for n in range(2, 11, 2):\n    say(n)\n    jump()\ncheer()'},
    # 👥 Team Cards: a list that holds cards, gone through with a loop. Read each card, add them up, find the top one.
    {"key": "i1", "chapter": 24, "name": "Team cards", "adds": [], "python": ["card", "cardlist", "for"],
     "pip": "A list can hold cards! Each card is one friend. A loop hands you one card at a time.",
     "job": "Make a card for Ana with a cat and Ben with a dog. Put them in a team list. Loop through it and say Ana has a cat, then Ben has a dog.",
     "coach": [
               ('ana = {"name": "Ana", "pet": "cat"}', "Ana's card."),
               ('ben = {"name": "Ben", "pet": "dog"}', "Ben's card."),
               ('team = [ana, ben]', "A list with both cards in it."),
               ('for buddy in team:', "Take one card at a time."),
               ('    say(buddy["name"] + " has a " + buddy["pet"])', "Read two facts from this card."),
     ],
     "goals": [("Your pal says Ana has a cat, then Ben has a dog", lambda r: bool(r.team)
                and r.said[:len(r.team)] == [f'{c.get("name")} has a {c.get("pet")}' for c in r.team],
                lambda r: "Loop through the list of cards:  for buddy in team:" if not r.team
                else f'Your pal said {r.said[:3]}. Say  buddy["name"] + " has a " + buddy["pet"]  .'),
               ("The loop goes through the team list", lambda r: r.card_lists >= 1,
                "Put both cards in a list,  team = [ana, ben]  , then  for buddy in team:"),
               ("Each card's facts are read with buddy[...]", lambda r: r.card_lists >= 1 and {"name", "pet"} <= r.card_keys_read,
                'Inside the loop, read  buddy["name"]  and  buddy["pet"]  .')],
     "hints": ['Write  team = [ana, ben]  , then  for buddy in team:  and push in the say line.',
               'ana = {"name": "Ana", "pet": "cat"}\nben = {"name": "Ben", "pet": "dog"}\nteam = [ana, ben]\nfor buddy in team:\n    say(buddy["name"] + " has a " + buddy["pet"])'],
     "reference": 'ana = {"name": "Ana", "pet": "cat"}\nben = {"name": "Ben", "pet": "dog"}\nteam = [ana, ben]\nfor buddy in team:\n    say(buddy["name"] + " has a " + buddy["pet"])'},

    {"key": "i2", "chapter": 24, "name": "Add them up", "adds": [], "python": ["cardlist", "change"],
     "pip": "Each friend won some stars. Add them all up! Start total at 0, then add each card's stars.",
     "job": "Ana won 3 stars and Ben won 5. Loop through their cards, add up the stars in total, then say total.",
     "coach": [
               ('ana = {"name": "Ana", "stars": 3}', "Ana won 3 stars."),
               ('ben = {"name": "Ben", "stars": 5}', "Ben won 5 stars."),
               ('total = 0', "No stars added up yet."),
               ('for buddy in [ana, ben]:', "Take one card at a time."),
               ('    total += buddy["stars"]', "Add this friend's stars."),
               ('say(total)', "After the loop, say the total."),
     ],
     "goals": [("Your pal says 8", lambda r: _star_total(r) is not None and r.said == [str(_star_total(r))] and r.card_adds >= 1,
                lambda r: 'Add each card\'s stars in the loop:  total += buddy["stars"]' if r.card_adds < 1
                else f"Your pal said {r.said[:4]}. Say total once, after the loop: not pushed in."),
               ("total starts at 0, above the loop", lambda r: any(isinstance(r.starts.get(k), ast.Constant)
                and r.starts[k].value == 0 for k in r.adds_to),
                "Put  total = 0  on its own line, above the for line."),
               ("The loop adds each card's stars with +=", lambda r: r.card_adds >= 1 and r.card_lists >= 1,
                'Loop through the cards,  for buddy in [ana, ben]:  , and push in  total += buddy["stars"]')],
     "hints": ['Start with  total = 0  . In the loop,  total += buddy["stars"]  . Say total at the end.',
               'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 5}\ntotal = 0\nfor buddy in [ana, ben]:\n    total += buddy["stars"]\nsay(total)'],
     "reference": 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 5}\ntotal = 0\nfor buddy in [ana, ben]:\n    total += buddy["stars"]\nsay(total)'},

    {"key": "i3", "chapter": 24, "name": "Top of the team", "adds": [], "python": ["cardlist", "biggest"],
     "pip": "Who won the most stars? Keep the top card so far, like in Biggest one. Then say its name!",
     "job": "Ana has 3 stars, Ben has 7, Cy has 5. Loop through their cards, keep the one with the most stars in top, then say its name.",
     "coach": [
               ('ana = {"name": "Ana", "stars": 3}', "Ana won 3 stars."),
               ('ben = {"name": "Ben", "stars": 7}', "Ben won 7 stars."),
               ('cy = {"name": "Cy", "stars": 5}', "Cy won 5 stars."),
               ('top = ana', "Start with Ana as the top."),
               ('for buddy in [ana, ben, cy]:', "Look at each card."),
               ('    if buddy["stars"] > top["stars"]:', "More stars than the top so far?"),
               ('        top = buddy', "Yes? This card is the new top."),
               ('say(top["name"])', "After the loop, say the top name."),
     ],
     "goals": [("Your pal says Ben", lambda r: _top_name(r) is not None and r.said == [_top_name(r)] and bool(r.keeps),
                lambda r: 'Keep the top card in the loop:  if buddy["stars"] > top["stars"]:  then  top = buddy  .' if not r.keeps
                else f'Your pal said {r.said[0]}, but {_top_name(r)} has the most stars. Check the if: more stars is  >  .'
                if len(r.said) == 1 and _top_name(r) else f'Your pal said {r.said[:4]}. Say  top["name"]  once, after the loop.'),
               ("top starts as a card, above the loop", lambda r: any(k in r.starts for k in r.keeps),
                "Put  top = ana  on its own line, above the for line."),
               ("The loop goes through all the cards", lambda r: bool(r.keeps) and r.card_lists >= 1 and len(r.team) >= 3,
                "Loop through all three cards:  for buddy in [ana, ben, cy]:")],
     "hints": ['Start with  top = ana  . In the loop,  if buddy["stars"] > top["stars"]:  then  top = buddy  .',
               'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 7}\ncy = {"name": "Cy", "stars": 5}\ntop = ana\nfor buddy in [ana, ben, cy]:\n    if buddy["stars"] > top["stars"]:\n        top = buddy\nsay(top["name"])'],
     "reference": 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 7}\ncy = {"name": "Cy", "stars": 5}\ntop = ana\nfor buddy in [ana, ben, cy]:\n    if buddy["stars"] > top["stars"]:\n        top = buddy\nsay(top["name"])'},
    # 🏁 Big Challenge: nothing new, but each mixes ideas from different chapters, and the guide
    # starts off ("own"): the student writes it. 🖐 Show me still brings the guide back, and Help me helps.
    {"key": "x1", "chapter": 25, "name": "Vote winner", "adds": [], "python": [], "own": True,
     "pip": "🏁 Challenge! No guide this time: you write it. Count the votes on a card, then find the winner with a loop. Stuck? Press Help me.",
     "job": "The class voted cake, pie, cake, jelly, cake. Count the votes on a card. Then loop through the card and say the snack with the most votes.",
     "coach": [
               ('votes = {"cake": 0, "pie": 0, "jelly": 0}', "Every snack starts at 0."),
               ('for v in ["cake", "pie", "cake", "jelly", "cake"]:', "Go through each vote."),
               ('    votes[v] += 1', "Count this vote."),
               ('best = "cake"', "Start with cake as the winner."),
               ('for snack in votes:', "Look at each snack on the card."),
               ('    if votes[snack] > votes[best]:', "More votes than the winner so far?"),
               ('        best = snack', "Yes? It's the new winner."),
               ('say(best)', "After the loop, say the winner."),
     ],
     "goals": [("Your pal says cake", lambda r: _winner(r) is not None and r.said == [_winner(r)] and r.card_counts >= 1 and bool(r.keeps),
                lambda r: "First count the votes in a loop:  votes[v] += 1" if r.card_counts < 1
                else "Then find the winner with a second loop:  if votes[snack] > votes[best]:  and  best = snack" if not r.keeps
                else f"Your pal said {r.said[0]}, but {_winner(r)} has the most votes. Check the if: more votes is  >  ."
                if len(r.said) == 1 and _winner(r) else f"Your pal said {r.said[:4]}. Say best once, after the loop."),
               ("The votes are counted in a loop with += 1", lambda r: r.card_counts >= 1 and r.fors >= 1,
                "Go through the votes and push in  votes[v] += 1  ."),
               ("A loop through the card finds the winner", lambda r: bool(r.keeps) and r.card_loops >= 1,
                "Loop through the card,  for snack in votes:  , and keep the biggest in best.")],
     "hints": ['Two loops! The first counts:  votes[v] += 1  . The second finds the winner, like Biggest one:  if votes[snack] > votes[best]:',
               'votes = {"cake": 0, "pie": 0, "jelly": 0}\nfor v in ["cake", "pie", "cake", "jelly", "cake"]:\n    votes[v] += 1\nbest = "cake"\nfor snack in votes:\n    if votes[snack] > votes[best]:\n        best = snack\nsay(best)'],
     "reference": 'votes = {"cake": 0, "pie": 0, "jelly": 0}\nfor v in ["cake", "pie", "cake", "jelly", "cake"]:\n    votes[v] += 1\nbest = "cake"\nfor snack in votes:\n    if votes[snack] > votes[best]:\n        best = snack\nsay(best)'},

    {"key": "x2", "chapter": 25, "name": "Count the vowels", "adds": [], "python": [], "own": True,
     "pip": "🏁 Challenge! No guide this time. Count the a, e, i, o and u letters in a word. Then jump once for each one!",
     "job": "Go through the letters of banana. Count each letter that is in \"aeiou\". Say the count, then jump that many times.",
     "coach": [
               ('word = "banana"', "The word to check."),
               ('count = 0', "None counted yet."),
               ('for letter in word:', "Look at each letter."),
               ('    if letter in "aeiou":', "Is it a, e, i, o or u?"),
               ('        count += 1', "Yes? Count it."),
               ('say(count)', "After the loop, say the count."),
               ('for i in range(count):', "Then go round once for each one."),
               ('    jump()', "Jump!"),
     ],
     "goals": [("Your pal says 3", lambda r: len(_word(r)) >= 4 and r.said[:1] == [str(_vowels(r))] and r.ins >= 1 and r.adds >= 1,
                lambda r: 'Ask about each letter with  if letter in "aeiou":  in the loop.' if r.ins < 1
                else "Count with  count += 1  under the if." if r.adds < 1
                else f"Your pal said {r.said[:4]}. Say count once, after the loop."),
               ("count starts at 0, above the loop", lambda r: any(isinstance(r.starts.get(k), ast.Constant)
                and r.starts[k].value == 0 for k in r.adds_to),
                "Put  count = 0  on its own line, above the for line."),
               ("Your pal jumps once for each vowel", lambda r: _vowels(r) >= 1 and r.n("jump") == _vowels(r) and r.range_name,
                "Jump with a second loop:  for i in range(count):  and push in  jump()  .")],
     "hints": ['Start with  count = 0  . In the loop,  if letter in "aeiou":  then  count += 1  . After it, say count and jump with  range(count)  .',
               'word = "banana"\ncount = 0\nfor letter in word:\n    if letter in "aeiou":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()'],
     "reference": 'word = "banana"\ncount = 0\nfor letter in word:\n    if letter in "aeiou":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()'},

    {"key": "x3", "chapter": 25, "name": "Star moods", "adds": [], "python": [], "own": True,
     "pip": "🏁 The last challenge! Make your own command that hands back a mood, then use it on a whole team of cards.",
     "job": "Make mood_for(n): more than 4 stars hands back happy, or else sad. Ana has 6 stars and Ben has 2. Loop through their cards, say each name and feel mood_for their stars.",
     "coach": [
               ('def mood_for(n):', "Your own command. It needs a number."),
               ('    if n > 4:', "More than 4 stars?"),
               ('        return "happy"', "Hand back happy."),
               ('    return "sad"', "Not enough? Hand back sad."),
               ('ana = {"name": "Ana", "stars": 6}', "Ana won 6 stars."),
               ('ben = {"name": "Ben", "stars": 2}', "Ben won 2 stars."),
               ('for buddy in [ana, ben]:', "Take one card at a time."),
               ('    say(buddy["name"])', "Say whose card it is."),
               ('    feel(mood_for(buddy["stars"]))', "Feel the mood for their stars."),
     ],
     "goals": [("Your pal says Ana and feels happy, then Ben and feels sad", lambda r: bool(r.team) and r.return_values >= 2
                and r.said[:len(r.team)] == [str(c.get("name")) for c in r.team]
                and _feels(r)[:len(r.team)] == ["happy" if isinstance(c.get("stars"), int) and c["stars"] > 4 else "sad" for c in r.team],
                lambda r: "Make  def mood_for(n):  with a  return  for happy and one for sad." if r.return_values < 2
                else "Loop through the cards:  for buddy in [ana, ben]:" if not r.team
                else f"Your pal said {r.said[:3]} and felt {_feels(r)[:3]}. Say each name, then  feel(mood_for(buddy[\"stars\"]))  ."),
               ("mood_for hands back a mood with return", lambda r: r.return_values >= 2 and any(r.call_in_call[d] for d in r.defs),
                'Use it inside feel:  feel(mood_for(buddy["stars"]))'),
               ("The loop goes through a list of cards", lambda r: r.card_lists >= 1 and {"name", "stars"} <= r.card_keys_read,
                'In the loop, read  buddy["name"]  and  buddy["stars"]  .')],
     "hints": ['First the def, with  if n > 4:  and  return "happy"  , then  return "sad"  . Then loop through the cards.',
               'def mood_for(n):\n    if n > 4:\n        return "happy"\n    return "sad"\nana = {"name": "Ana", "stars": 6}\nben = {"name": "Ben", "stars": 2}\nfor buddy in [ana, ben]:\n    say(buddy["name"])\n    feel(mood_for(buddy["stars"]))'],
     "reference": 'def mood_for(n):\n    if n > 4:\n        return "happy"\n    return "sad"\nana = {"name": "Ana", "stars": 6}\nben = {"name": "Ben", "stars": 2}\nfor buddy in [ana, ben]:\n    say(buddy["name"])\n    feel(mood_for(buddy["stars"]))'},
    # 🔠 Word Tricks: words can change themselves. .replace() swaps a word, .split() cuts a sentence into a list of words.
    {"key": "wt1", "chapter": 26, "name": "Swap a word", "adds": [], "python": ["replace"],
     "pip": "Words have tricks! .replace() swaps one word for another. Your pal loves cats, but let's make it dogs.",
     "job": 'Put "I love cats" in line. Swap cats for dogs with .replace(), then say line.',
     "coach": [
               ('line = "I love cats"', "Some words to change."),
               ('line = line.replace("cats", "dogs")', "Swap cats for dogs."),
               ('say(line)', "Say the new words."),
     ],
     "goals": [("Your pal says the new words", lambda r: len(r.said) == 1 and r.said[0].startswith("I love ") and r.said[0] != "I love cats",
                lambda r: f"Your pal said {r.said[:3]}. Say line once, after the replace line." if r.said else 'Add  say(line)  at the bottom.'),
               ("The swap is done with .replace()", lambda r: r.methods["replace"] >= 1,
                'Use  line.replace("cats", "dogs")  , and keep it:  line = ...'),
               ("The new words are kept in line", lambda r: bool(r.said) and r.values.get("line") == r.said[0],
                'Keep the new words:  line = line.replace("cats", "dogs")')],
     "hints": ['line.replace("cats", "dogs")  makes new words. Keep them:  line = line.replace("cats", "dogs")',
               'line = "I love cats"\nline = line.replace("cats", "dogs")\nsay(line)'],
     "reference": 'line = "I love cats"\nline = line.replace("cats", "dogs")\nsay(line)'},

    {"key": "wt2", "chapter": 26, "name": "Word by word", "adds": [], "python": ["split", "for"],
     "pip": ".split() cuts a sentence at the spaces and gives you a list of words. Then a loop can take them one at a time!",
     "job": 'Split "red blue green" into a list of words. Loop through it: say each word and jump.',
     "coach": [
               ('words = "red blue green".split()', "Cut it into a list of words."),
               ('for w in words:', "Take one word at a time."),
               ('    say(w)', "Say this word."),
               ('    jump()', "Jump for each word."),
     ],
     "goals": [("Your pal says red, blue, green", lambda r: bool(_list_of(r, "words")) and r.said == _list_of(r, "words") and len(r.said) >= 3,
                lambda r: "Make the list with .split(), then loop through it:  for w in words:" if not _list_of(r, "words")
                else f"Your pal said {r.said[:4]}. Say each word in the loop:  say(w)"),
               ("The list comes from .split()", lambda r: r.methods["split"] >= 1, 'Write  words = "red blue green".split()'),
               ("One jump for each word", lambda r: len(r.said) >= 3 and r.n("jump") == len(r.said),
                "Push  jump()  in under the for line, next to  say(w)  .")],
     "hints": ['words = "red blue green".split()  , then  for w in words:  with  say(w)  and  jump()  pushed in.',
               'words = "red blue green".split()\nfor w in words:\n    say(w)\n    jump()'],
     "reference": 'words = "red blue green".split()\nfor w in words:\n    say(w)\n    jump()'},

    {"key": "wt3", "chapter": 26, "name": "How many words?", "adds": [], "python": ["split", "len"],
     "pip": "A split sentence is a list, so len() can count its words. Then your pal spins once for each one!",
     "job": 'Split "my pal can dance" into words. Say how many words there are, then spin that many times.',
     "coach": [
               ('sentence = "my pal can dance"', "The sentence to count."),
               ('words = sentence.split()', "Cut it into words."),
               ('say(len(words))', "Say how many words."),
               ('for i in range(len(words)):', "Once for each word."),
               ('    spin()', "Spin!"),
     ],
     "goals": [("Your pal says 4", lambda r: bool(_list_of(r, "words")) and r.said[:1] == [str(len(_list_of(r, "words")))],
                lambda r: "Say how many words:  say(len(words))" if _list_of(r, "words") else 'Split the sentence:  words = sentence.split()'),
               ("One spin for each word", lambda r: bool(_list_of(r, "words")) and r.n("spin") == len(_list_of(r, "words")),
                "Loop  for i in range(len(words)):  and push in  spin()  ."),
               ("The words come from .split()", lambda r: r.methods["split"] >= 1 and r.calls["len"] >= 1,
                "Use .split() to make the list, and len() to count it.")],
     "hints": ['words = sentence.split()  makes a list. len(words) counts it. Use len(words) in say() and in range().',
               'sentence = "my pal can dance"\nwords = sentence.split()\nsay(len(words))\nfor i in range(len(words)):\n    spin()'],
     "reference": 'sentence = "my pal can dance"\nwords = sentence.split()\nsay(len(words))\nfor i in range(len(words)):\n    spin()'},
    # 🧺 Python's Helpers: sum() adds up a list, sorted() puts it in order, max() and min() find the biggest and smallest.
    {"key": "hp1", "chapter": 27, "name": "Add them all", "adds": [], "python": ["sum"],
     "pip": "In Add them up you used a loop to add. Python has a helper for that: sum() adds up a whole list in one go!",
     "job": "Your team scored 3, 5 and 2. Put the scores in a list, add them up with sum(), say the total, then cheer.",
     "coach": [
               ('scores = [3, 5, 2]', "Three scores in a list."),
               ('total = sum(scores)', "sum() adds them all up."),
               ('say(total)', "Say the total."),
               ('cheer()', "Hooray!"),
     ],
     "goals": [("Your pal says 10", lambda r: bool(_list_of(r, "scores")) and r.said[:1] == [str(sum(n for n in _list_of(r, "scores") if isinstance(n, int)))],
                lambda r: f"Your pal said {r.said[:3]}. Say the total:  say(total)" if r.said else "Add  say(total)  ."),
               ("The adding is done by sum()", lambda r: r.calls["sum"] >= 1 and r.fors == 0,
                "No loop needed:  total = sum(scores)"),
               ("A cheer at the end", lambda r: r.n("cheer") == 1 and bool(r.log) and r.log[-1][0] == "cheer", "Put  cheer()  at the bottom.")],
     "hints": ['total = sum(scores)  adds the whole list. Then  say(total)  and  cheer()  .',
               'scores = [3, 5, 2]\ntotal = sum(scores)\nsay(total)\ncheer()'],
     "reference": 'scores = [3, 5, 2]\ntotal = sum(scores)\nsay(total)\ncheer()'},

    {"key": "hp2", "chapter": 27, "name": "In order", "adds": [], "python": ["sorted", "for"],
     "pip": "sorted() puts a list in order: A to Z for words, small to big for numbers. Line up the friends!",
     "job": "Mia, Ben and Ana want to line up A to Z. Loop through sorted(names): say each name and wave.",
     "coach": [
               ('names = ["Mia", "Ben", "Ana"]', "Not in order yet."),
               ('for n in sorted(names):', "Go through them A to Z."),
               ('    say(n)', "Say this name."),
               ('    wave()', "Wave hello!"),
     ],
     "goals": [("Your pal says Ana, Ben, Mia", lambda r: bool(_list_of(r, "names")) and r.said == sorted(_list_of(r, "names"), key=str.lower),
                lambda r: "Loop through  sorted(names)  , not names." if r.calls["sorted"] < 1 else f"Your pal said {r.said[:4]}. Say each name in the loop."),
               ("The order comes from sorted()", lambda r: r.calls["sorted"] >= 1, "Write  for n in sorted(names):"),
               ("One wave for each name", lambda r: len(r.said) >= 3 and r.n("wave") == len(r.said), "Push  wave()  in under the for line.")],
     "hints": ['for n in sorted(names):  then push in  say(n)  and  wave()  .',
               'names = ["Mia", "Ben", "Ana"]\nfor n in sorted(names):\n    say(n)\n    wave()'],
     "reference": 'names = ["Mia", "Ben", "Ana"]\nfor n in sorted(names):\n    say(n)\n    wave()'},

    {"key": "hp3", "chapter": 27, "name": "Best and worst", "adds": [], "python": ["maxlist"],
     "pip": "max() finds the biggest in a list, and min() the smallest. No loop needed!",
     "job": "The scores are 4, 9, 2 and 7. Say the biggest with max(), then the smallest with min(). Then jump the smallest number of times.",
     "coach": [
               ('scores = [4, 9, 2, 7]', "Four scores."),
               ('say(max(scores))', "The biggest one."),
               ('say(min(scores))', "The smallest one."),
               ('for i in range(min(scores)):', "As many times as the smallest."),
               ('    jump()', "Jump!"),
     ],
     "goals": [("Your pal says 9, then 2", lambda r: _nums_list(r, "scores") and r.said[:2] == [str(max(_nums_list(r, "scores"))), str(min(_nums_list(r, "scores")))],
                lambda r: f"Your pal said {r.said[:3]}. First  say(max(scores))  , then  say(min(scores))  ."),
               ("Your pal jumps 2 times", lambda r: _nums_list(r, "scores") and r.n("jump") == min(_nums_list(r, "scores")),
                "Loop  for i in range(min(scores)):  and push in  jump()  ."),
               ("max() and min() do the finding", lambda r: r.calls["max"] >= 1 and r.calls["min"] >= 1 and not r.keeps,
                "Use  max(scores)  and  min(scores)  : no if needed.")],
     "hints": ['say(max(scores))  then  say(min(scores))  . Then  for i in range(min(scores)):  with  jump()  .',
               'scores = [4, 9, 2, 7]\nsay(max(scores))\nsay(min(scores))\nfor i in range(min(scores)):\n    jump()'],
     "reference": 'scores = [4, 9, 2, 7]\nsay(max(scores))\nsay(min(scores))\nfor i in range(min(scores)):\n    jump()'},
    # 🎛️ Handy Defaults: def wave_hi(times=2): gives a value to use when the call leaves it out.
    {"key": "df1", "chapter": 28, "name": "Wave twice", "adds": [], "python": ["default"],
     "pip": "A def can have a default. times=2 means 2, unless you give another number.",
     "job": "Make wave_hi(times=2) that waves times times. Use it once with nothing in the ( ), then once with 4.",
     "coach": [
               ('def wave_hi(times=2):', "times is 2, unless you say."),
               ('    for i in range(times):', "Repeat times times."),
               ('        wave()', "Wave!"),
               ('wave_hi()', "Nothing in ( ): 2 waves."),
               ('wave_hi(4)', "This time: 4 waves."),
     ],
     "goals": [("Your pal waves 6 times", lambda r: r.n("wave") >= 6,
                lambda r: f"Your pal waved {r.n('wave')} times. Use both: wave_hi() waves 2, and wave_hi(4) waves 4."),
               ("The def has a default, like times=2", lambda r: r.defaults >= 1, "Write the def line like this:  def wave_hi(times=2):"),
               ("You use it once with nothing in the ( )", lambda r: r.default_calls >= 1 and len(r.own_calls) >= 1,
                "Add a line  wave_hi()  with nothing in the brackets.")],
     "hints": ['def wave_hi(times=2):  then a loop inside it. Use it twice:  wave_hi()  and  wave_hi(4)  .',
               'def wave_hi(times=2):\n    for i in range(times):\n        wave()\nwave_hi()\nwave_hi(4)'],
     "reference": 'def wave_hi(times=2):\n    for i in range(times):\n        wave()\nwave_hi()\nwave_hi(4)'},

    {"key": "df2", "chapter": 28, "name": "Hi or Hello", "adds": [], "python": ["default", "fstring"],
     "pip": "Only the last things in a def can have defaults. greet(name, word=\"Hi\") needs a name, and says Hi unless you pick another word.",
     "job": 'Make greet(name, word="Hi") that says the word and the name. Greet Ana with the default, then Ben with "Hello".',
     "coach": [
               ('def greet(name, word="Hi"):', "word is Hi, unless you say."),
               ('    say(f"{word}, {name}!")', "Say the word and the name."),
               ('greet("Ana")', "Hi, Ana!"),
               ('greet("Ben", "Hello")', "Hello, Ben!"),
     ],
     "goals": [("Your pal says Hi, Ana! then Hello, Ben!", lambda r: len(r.said) >= 2 and r.said[0].endswith(", Ana!") and r.said[1] == "Hello, Ben!",
                lambda r: f"Your pal said {r.said[:3]}. Use  say(f\"{{word}}, {{name}}!\")  in the def."),
               ("word has a default", lambda r: r.defaults >= 1, 'Write  def greet(name, word="Hi"):'),
               ("Ana gets the default word", lambda r: r.default_calls >= 1, 'Use  greet("Ana")  with only the name.')],
     "hints": ['def greet(name, word="Hi"):  and inside,  say(f"{word}, {name}!")  . Then  greet("Ana")  and  greet("Ben", "Hello")  .',
               'def greet(name, word="Hi"):\n    say(f"{word}, {name}!")\ngreet("Ana")\ngreet("Ben", "Hello")'],
     "reference": 'def greet(name, word="Hi"):\n    say(f"{word}, {name}!")\ngreet("Ana")\ngreet("Ben", "Hello")'},

    {"key": "df3", "chapter": 28, "name": "Cheer up", "adds": [], "python": ["default"],
     "pip": "Defaults work for words too. cheer_up() makes your pal happy, unless you ask for another mood!",
     "job": 'Make cheer_up(mood="happy") that feels the mood and cheers. Use it with nothing, then with "silly".',
     "coach": [
               ('def cheer_up(mood="happy"):', "mood is happy, unless you say."),
               ('    feel(mood)', "Show the mood."),
               ('    cheer()', "And cheer!"),
               ('cheer_up()', "Happy."),
               ('cheer_up("silly")', "Silly this time."),
     ],
     "goals": [("Your pal feels happy, then silly", lambda r: _feel_list(r)[:2] == ["happy", "silly"],
                lambda r: f"Your pal felt {_feel_list(r)[:3]}. Use  feel(mood)  in the def: cheer_up() is happy, and cheer_up(\"silly\") is silly."),
               ("Two cheers", lambda r: r.n("cheer") == 2, "Put  cheer()  inside the def, under  feel(mood)  ."),
               ("mood has a default, and the first one uses it", lambda r: r.defaults >= 1 and r.default_calls >= 1,
                'Write  def cheer_up(mood="happy"):  and use  cheer_up()  once with nothing in it.')],
     "hints": ['def cheer_up(mood="happy"):  with  feel(mood)  and  cheer()  inside. Then  cheer_up()  and  cheer_up("silly")  .',
               'def cheer_up(mood="happy"):\n    feel(mood)\n    cheer()\ncheer_up()\ncheer_up("silly")'],
     "reference": 'def cheer_up(mood="happy"):\n    feel(mood)\n    cheer()\ncheer_up()\ncheer_up("silly")'},
    # 🟩 Grid World: a list of lists is a grid. grid[row][spot] picks one square; a loop in a loop visits them all.
    {"key": "gr1", "chapter": 29, "name": "Rows and rows", "adds": [], "python": ["grid", "nested"],
     "pip": "A list can hold lists! Each inner list is a row, like the rows on your drawing. A loop in a loop visits every square.",
     "job": "Make a grid of two rows: [1, 0, 1] and [0, 1, 0]. Go through every square: jump on a 1, wave on a 0.",
     "coach": [
               ('grid = [[1, 0, 1], [0, 1, 0]]', "Two rows of squares."),
               ('for row in grid:', "Take one row."),
               ('    for spot in row:', "Take each square in the row."),
               ('        if spot == 1:', "Is it a 1?"),
               ('            jump()', "Yes: jump."),
               ('        else:', "No, it's a 0."),
               ('            wave()', "Wave."),
     ],
     "goals": [("Your pal jumps 3 times and waves 3 times", lambda r: bool(r.grids) and (r.n("jump"), r.n("wave")) == _grid_count(r),
                lambda r: "Make a grid: a list with lists inside,  [[1, 0, 1], [0, 1, 0]]" if not r.grids
                else f"Your pal jumped {r.n('jump')} and waved {r.n('wave')} times. Jump on each 1 and wave on each 0."),
               ("A loop in a loop", lambda r: r.loop_depth >= 2, "Inside  for row in grid:  , push in  for spot in row:"),
               ("The grid has 2 rows of 3", lambda r: bool(r.grids) and len(r.grids[0]) >= 2 and all(len(row) >= 3 for row in r.grids[0]),
                "Make each row its own list of 3:  [1, 0, 1]")],
     "hints": ['for row in grid:  then pushed in  for spot in row:  , then an if: jump on 1, else wave.',
               'grid = [[1, 0, 1], [0, 1, 0]]\nfor row in grid:\n    for spot in row:\n        if spot == 1:\n            jump()\n        else:\n            wave()'],
     "reference": 'grid = [[1, 0, 1], [0, 1, 0]]\nfor row in grid:\n    for spot in row:\n        if spot == 1:\n            jump()\n        else:\n            wave()'},

    {"key": "gr2", "chapter": 29, "name": "One square", "adds": [], "python": ["grid"],
     "pip": "grid[0] is the first row. grid[0][1] is the second square in the first row. Two [ ] in a row!",
     "job": 'Make a grid: ["cat", "dog"] on top and ["fish", "bird"] under it. Say the square at grid[0][1], then grid[1][0].',
     "coach": [
               ('grid = [["cat", "dog"], ["fish", "bird"]]', "Two rows, two squares each."),
               ('say(grid[0][1])', "Top row, second square."),
               ('say(grid[1][0])', "Next row, first square."),
     ],
     "goals": [("Your pal says dog, then fish", lambda r: bool(r.grids) and _grid_at(r, 0, 1) is not None and r.said[:2] == [_grid_at(r, 0, 1), _grid_at(r, 1, 0)],
                lambda r: f"Your pal said {r.said[:3]}. Rows count from 0:  grid[0][1]  is the top row, second square."),
               ("Each square is picked with two [ ]", lambda r: r.grid_reads >= 2, "Write  grid[0][1]  : the row, then the square."),
               ("No loop needed", lambda r: r.grid_reads >= 1 and r.fors == 0, "Use  grid[0][1]  straight away, with no for loop.")],
     "hints": ['say(grid[0][1])  says the top row\'s second square. Rows and squares both count from 0.',
               'grid = [["cat", "dog"], ["fish", "bird"]]\nsay(grid[0][1])\nsay(grid[1][0])'],
     "reference": 'grid = [["cat", "dog"], ["fish", "bird"]]\nsay(grid[0][1])\nsay(grid[1][0])'},

    {"key": "gr3", "chapter": 29, "name": "Count the stars", "adds": [], "python": ["grid", "nested", "change"],
     "pip": "The sky is a grid: 1 is a star, 0 is dark. Count every star with a loop in a loop!",
     "job": "The sky has 3 rows. Count the 1s in every row, say the count, then make stars().",
     "coach": [
               ('sky = [[0, 1, 0], [1, 1, 0], [0, 0, 1]]', "1 is a star. 0 is dark."),
               ('count = 0', "No stars counted yet."),
               ('for row in sky:', "Take one row."),
               ('    for spot in row:', "Take each spot in it."),
               ('        if spot == 1:', "Is it a star?"),
               ('            count += 1', "Count it."),
               ('say(count)', "After the loops, say it."),
               ('stars()', "Sparkle!"),
     ],
     "goals": [("Your pal says 4", lambda r: bool(r.grids) and r.said[:1] == [str(_grid_count(r)[0])],
                lambda r: f"Your pal said {r.said[:3]}. Say count once, after both loops: not pushed in."),
               ("count goes up with +=", lambda r: r.adds >= 1 and r.loop_depth >= 2, "Inside the if, push in  count += 1  ."),
               ("Stars at the end", lambda r: r.n("stars") == 1 and bool(r.log) and r.log[-1][0] == "stars", "Put  stars()  at the bottom.")],
     "hints": ['count = 0  , then  for row in sky:  and  for spot in row:  and  if spot == 1:  with  count += 1  .',
               'sky = [[0, 1, 0], [1, 1, 0], [0, 0, 1]]\ncount = 0\nfor row in sky:\n    for spot in row:\n        if spot == 1:\n            count += 1\nsay(count)\nstars()'],
     "reference": 'sky = [[0, 1, 0], [1, 1, 0], [0, 0, 1]]\ncount = 0\nfor row in sky:\n    for spot in row:\n        if spot == 1:\n            count += 1\nsay(count)\nstars()'},
    # 🛟 Oops-proof: try: runs some code, and except: runs instead if it makes a mistake.
    {"key": "op1", "chapter": 30, "name": "Not a number", "adds": [], "python": ["try"],
     "pip": "Sometimes code makes a mistake, like int(\"seven\"). try: has a go, and except: catches the mistake so the show goes on!",
     "job": 'Try to make a number from "seven" with int(). If that goes wrong, say That is not a number! instead.',
     "coach": [
               ('word = "seven"', "Words, not digits."),
               ('try:', "Have a go."),
               ('    n = int(word)', "This goes wrong!"),
               ('    say(n)', "Skipped, because of the mistake."),
               ('except ValueError:', "Caught it!"),
               ('    say("That is not a number!")', "Say this instead."),
     ],
     "goals": [("Your pal says That is not a number!", lambda r: len(r.said) == 1 and (r.said[0] == "That is not a number!" or r.said[0].isdigit()),
                lambda r: f"Your pal said {r.said[:3]}. Under  except ValueError:  push in the say line."),
               ("The mistake is caught by except", lambda r: "ValueError" in r.caught, "Put  int(word)  inside  try:  , pushed in."),
               ("try and except are in your code", lambda r: r.tries >= 1, "try: goes first, then  except ValueError:  , both not pushed in.")],
     "hints": ['try:  then pushed in  n = int(word)  and  say(n)  . Then  except ValueError:  and the say line pushed in.',
               'word = "seven"\ntry:\n    n = int(word)\n    say(n)\nexcept ValueError:\n    say("That is not a number!")'],
     "reference": 'word = "seven"\ntry:\n    n = int(word)\n    say(n)\nexcept ValueError:\n    say("That is not a number!")'},

    {"key": "op2", "chapter": 30, "name": "Some are numbers", "adds": [], "python": ["try", "for"],
     "pip": "Put try: inside a loop, and one mistake doesn't stop the rest. Jump for each number, and say oops for the one that isn't!",
     "job": 'Go through "3", "two" and "2". Jump that many times for each number. If it isn\'t a number, say Oops and the word.',
     "coach": [
               ('for t in ["3", "two", "2"]:', "Three things to try."),
               ('    try:', "Have a go."),
               ('        for i in range(int(t)):', "That many times."),
               ('            jump()', "Jump!"),
               ('    except ValueError:', "Not a number?"),
               ('        say("Oops: " + t)', "Say which one."),
     ],
     "goals": [("Your pal jumps 5 times", lambda r: r.n("jump") >= 5, lambda r: f"Your pal jumped {r.n('jump')} times. 3 and 2 make 5."),
               ("Your pal says Oops: two", lambda r: "Oops: two" in r.said and all(s.startswith("Oops: ") for s in r.said), lambda r: f"Your pal said {r.said[:3]}. Under except, say  \"Oops: \" + t  ."),
               ("try is inside the loop", lambda r: r.tries >= 1 and "ValueError" in r.caught and r.n("jump") >= 3,
                "Push  try:  in under the for line, so the loop keeps going after a mistake.")],
     "hints": ['In the loop:  try:  , and inside it  for i in range(int(t)):  with  jump()  . Then  except ValueError:  with the say.',
               'for t in ["3", "two", "2"]:\n    try:\n        for i in range(int(t)):\n            jump()\n    except ValueError:\n        say("Oops: " + t)'],
     "reference": 'for t in ["3", "two", "2"]:\n    try:\n        for i in range(int(t)):\n            jump()\n    except ValueError:\n        say("Oops: " + t)'},

    {"key": "op3", "chapter": 30, "name": "Missing fact", "adds": [], "python": ["try", "card"],
     "pip": "Reading a fact a card doesn't have is a KeyError. Catch it, then give the card that fact!",
     "job": 'Rex\'s card has a name but no age. Try to say dog["age"]. If it\'s missing, say No age yet, set the age to 3, then say it.',
     "coach": [
               ('dog = {"name": "Rex"}', "No age on this card."),
               ('try:', "Have a go."),
               ('    say(dog["age"])', "There's no age!"),
               ('except KeyError:', "Caught it."),
               ('    say("No age yet")', "Say so."),
               ('    dog["age"] = 3', "Give it an age."),
               ('say(dog["age"])', "Now it has one."),
     ],
     "goals": [("Your pal says No age yet, then 3", lambda r: len(r.said) == 2 and r.said[0] in ("No age yet", r.said[1]) and r.said[1].isdigit(),
                lambda r: f"Your pal said {r.said[:3]}. Under except: say No age yet and set the age. After it, say the age."),
               ("The KeyError is caught", lambda r: "KeyError" in r.caught, 'Put  say(dog["age"])  inside  try:  , and  except KeyError:  under it.'),
               ("The card gets an age", lambda r: r.card_sets >= 1, 'Under except, push in  dog["age"] = 3  .')],
     "hints": ['try:  with  say(dog["age"])  , then  except KeyError:  with the say and  dog["age"] = 3  . Then say the age again.',
               'dog = {"name": "Rex"}\ntry:\n    say(dog["age"])\nexcept KeyError:\n    say("No age yet")\n    dog["age"] = 3\nsay(dog["age"])'],
     "reference": 'dog = {"name": "Rex"}\ntry:\n    say(dog["age"])\nexcept KeyError:\n    say("No age yet")\n    dog["age"] = 3\nsay(dog["age"])'},
    # 🔄 Game Loop: while True: goes round for ever, and break gets out. Every game in the Arcade is built like this.
    {"key": "gl1", "chapter": 31, "name": "Until three", "adds": [], "python": ["whiletrue", "change"],
     "pip": "while True: goes round and round for ever! The only way out is break. Games are made like this.",
     "job": "Start n at 0. In a while True: loop, jump and add 1 to n. Break when n is 3. Then cheer.",
     "coach": [
               ('n = 0', "No jumps yet."),
               ('while True:', "Round and round!"),
               ('    jump()', "Jump."),
               ('    n += 1', "Count it."),
               ('    if n == 3:', "Is that 3?"),
               ('        break', "Yes: get out."),
               ('cheer()', "After the loop."),
     ],
     "goals": [("Your pal jumps 3 times, then cheers", lambda r: r.n("jump") >= 3 and r.n("cheer") == 1 and bool(r.log) and r.log[-1][0] == "cheer",
                lambda r: f"Your pal jumped {r.n('jump')} times. Break when n == 3, and put  cheer()  after the loop."),
               ("The loop is while True:", lambda r: r.while_trues >= 1, "Write  while True:  , with a capital T."),
               ("break gets out of it", lambda r: r.loop_breaks >= 1, "Under  if n == 3:  push in  break  .")],
     "hints": ['while True:  with  jump()  ,  n += 1  and  if n == 3:  then  break  , all pushed in. Then  cheer()  .',
               'n = 0\nwhile True:\n    jump()\n    n += 1\n    if n == 3:\n        break\ncheer()'],
     "reference": 'n = 0\nwhile True:\n    jump()\n    n += 1\n    if n == 3:\n        break\ncheer()'},

    {"key": "gl2", "chapter": 31, "name": "Roll a six", "adds": [], "python": ["whiletrue", "random"], "seeds": range(12),
     "pip": "You can't know how many rolls it takes to get a 6! while True: keeps rolling, and break stops at the 6.",
     "job": "Keep rolling a dice with randint(1, 6) and say each roll. Stop when it's a 6. Then cheer.",
     "coach": [
               ('while True:', "Keep rolling."),
               ('    roll = randint(1, 6)', "Roll the dice."),
               ('    say(roll)', "Say the roll."),
               ('    if roll == 6:', "A six?"),
               ('        break', "Stop rolling."),
               ('cheer()', "We got a six!"),
     ],
     "goals": [("Your pal keeps rolling until a 6", lambda r: bool(r.said) and r.said[-1] in "123456" and r.said[-1] not in r.said[:-1],
                lambda r: f"Your pal said {r.said[:6]}. Say each roll, and break right after a 6."),
               ("while True: and break", lambda r: r.while_trues >= 1 and r.loop_breaks >= 1, "Use  while True:  and, under  if roll == 6:  ,  break  ."),
               ("A cheer at the end", lambda r: r.n("cheer") == 1 and bool(r.log) and r.log[-1][0] == "cheer", "Put  cheer()  after the loop, not pushed in.")],
     "hints": ['In  while True:  :  roll = randint(1, 6)  ,  say(roll)  , and  if roll == 6:  with  break  .',
               'while True:\n    roll = randint(1, 6)\n    say(roll)\n    if roll == 6:\n        break\ncheer()'],
     "reference": 'while True:\n    roll = randint(1, 6)\n    say(roll)\n    if roll == 6:\n        break\ncheer()'},

    {"key": "gl3", "chapter": 31, "name": "Get to 10", "adds": [], "python": ["whiletrue", "random", "change"], "seeds": range(12),
     "pip": "A game adds points until you win. Add a surprise 1 to 3 points each go, and stop at 10 or more!",
     "job": "Start points at 0. In while True:, add randint(1, 3) and jump. Break when points is 10 or more. Then say points.",
     "coach": [
               ('points = 0', "The game starts."),
               ('while True:', "Each go."),
               ('    points += randint(1, 3)', "1, 2 or 3 points."),
               ('    jump()', "Jump each go."),
               ('    if points >= 10:', "10 or more?"),
               ('        break', "You win!"),
               ('say(points)', "Say the final score."),
     ],
     "goals": [("Your pal says a score of 10 or more", lambda r: len(r.said) == 1 and r.said[0].isdigit() and int(r.said[0]) >= 10 and _num(r, "points") == int(r.said[0]),
                lambda r: f"Your pal said {r.said[:3]}. Break when  points >= 10  , then say points after the loop."),
               ("One jump each go", lambda r: r.n("jump") >= 4 and r.adds >= 1, "Push  jump()  in under while, next to the  points +=  line."),
               ("while True: and break", lambda r: r.while_trues >= 1 and r.loop_breaks >= 1, "Use  while True:  and break under the if.")],
     "hints": ['points += randint(1, 3)  and  jump()  in the loop. Then  if points >= 10:  and  break  .',
               'points = 0\nwhile True:\n    points += randint(1, 3)\n    jump()\n    if points >= 10:\n        break\nsay(points)'],
     "reference": 'points = 0\nwhile True:\n    points += randint(1, 3)\n    jump()\n    if points >= 10:\n        break\nsay(points)'},
    # 🐣 My Own Kind of Thing: class Pet: is a recipe for things. Each one keeps its own facts (self.name) and has its own commands.
    {"key": "cl1", "chapter": 32, "name": "My first class", "adds": [], "python": ["class", "self"],
     "pip": "A class is a recipe for making things. Pet(\"Rex\") makes one pet, and self.name is that pet's own name!",
     "job": 'Make a class Pet. __init__ keeps the name in self.name. hello() says Hi, I am and the name. Make Rex and say hello.',
     "coach": [
               ('class Pet:', "A recipe for pets."),
               ('    def __init__(self, name):', "Runs when a pet is made."),
               ('        self.name = name', "Keep this pet's name."),
               ('    def hello(self):', "A command every pet has."),
               ('        say(f"Hi, I am {self.name}!")', "Say its own name."),
               ('rex = Pet("Rex")', "Make a pet called Rex."),
               ('rex.hello()', "Rex says hello."),
     ],
     "goals": [("Your pal says Hi, I am Rex!", lambda r: r.said[:1] == ["Hi, I am Rex!"] and all(s.startswith("Hi, I am ") for s in r.said),
                lambda r: f"Your pal said {r.said[:3]}. In hello(), say  f\"Hi, I am {{self.name}}!\"" if r.said else "Use it:  rex.hello()"),
               ("A class with __init__ that keeps self.name", lambda r: "__init__" in r.methods_made and "name" in r.self_facts,
                "Inside the class:  def __init__(self, name):  and pushed in  self.name = name"),
               ("Rex is made from the class", lambda r: r.made >= 1 and r.own_calls["hello"] >= 1, 'Write  rex = Pet("Rex")  , then  rex.hello()  .')],
     "hints": ['class Pet:  with two defs pushed in. Each def starts with self. Then  rex = Pet("Rex")  and  rex.hello()  .',
               'class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(f"Hi, I am {self.name}!")\nrex = Pet("Rex")\nrex.hello()'],
     "reference": 'class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(f"Hi, I am {self.name}!")\nrex = Pet("Rex")\nrex.hello()'},

    {"key": "cl2", "chapter": 32, "name": "Two from one", "adds": [], "python": ["class", "self", "for"],
     "pip": "One recipe, lots of things! Make two pals from one class. Each keeps its own name.",
     "job": 'Make a class Pal with a name and a hello() that says the name and waves. Make Ana and Ben, then loop through them and say hello.',
     "coach": [
               ('class Pal:', "A recipe for pals."),
               ('    def __init__(self, name):', "When a pal is made."),
               ('        self.name = name', "Its own name."),
               ('    def hello(self):', "Every pal can say hello."),
               ('        say(self.name)', "Say its name."),
               ('        wave()', "And wave."),
               ('ana = Pal("Ana")', "One pal."),
               ('ben = Pal("Ben")', "Another pal."),
               ('for p in [ana, ben]:', "Take each pal."),
               ('    p.hello()', "This pal says hello."),
     ],
     "goals": [("Your pal says Ana, then Ben", lambda r: r.said[:2] == ["Ana", "Ben"],
                lambda r: f"Your pal said {r.said[:3]}. In hello(), say  self.name  ."),
               ("Two pals made from one class", lambda r: r.made >= 2 and len(r.classes) == 1, 'Make two:  ana = Pal("Ana")  and  ben = Pal("Ben")'),
               ("A loop says hello to each, with a wave", lambda r: r.fors >= 1 and r.n("wave") == 2 and r.own_calls["hello"] >= 2,
                "Loop  for p in [ana, ben]:  and push in  p.hello()  .")],
     "hints": ['The class is like Pet, with  say(self.name)  and  wave()  in hello(). Then make two and loop:  p.hello()  .',
               'class Pal:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(self.name)\n        wave()\nana = Pal("Ana")\nben = Pal("Ben")\nfor p in [ana, ben]:\n    p.hello()'],
     "reference": 'class Pal:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(self.name)\n        wave()\nana = Pal("Ana")\nben = Pal("Ben")\nfor p in [ana, ben]:\n    p.hello()'},

    {"key": "cl3", "chapter": 32, "name": "Keep score", "adds": [], "python": ["class", "self", "change"],
     "pip": "A thing can change its own facts. add() puts points on self.points, and the thing remembers them!",
     "job": "Make a class Score. It starts with self.points at 0. add(n) adds n to self.points and jumps. Add 2, then 5, then say the points.",
     "coach": [
               ('class Score:', "A recipe for scores."),
               ('    def __init__(self):', "When it's made."),
               ('        self.points = 0', "It starts at 0."),
               ('    def add(self, n):', "Add some points."),
               ('        self.points += n', "Its own points go up."),
               ('        jump()', "Jump for joy."),
               ('s = Score()', "Make a score."),
               ('s.add(2)', "2 points."),
               ('s.add(5)', "5 more."),
               ('say(s.points)', "How many now?"),
     ],
     "goals": [("Your pal says 7", lambda r: len(r.said) == 1 and r.said[0].isdigit() and int(r.said[0]) >= 7, lambda r: f"Your pal said {r.said[:3]}. Say  s.points  at the end."),
               ("add() changes self.points", lambda r: r.fact_adds >= 1 and "points" in r.self_facts, "In add(), push in  self.points += n  ."),
               ("Two adds, two jumps", lambda r: r.own_calls["add"] >= 2 and r.n("jump") == 2, "Use  s.add(2)  and  s.add(5)  , and jump in add().")],
     "hints": ['__init__ sets  self.points = 0  . add(self, n) does  self.points += n  and  jump()  . Then make it and add twice.',
               'class Score:\n    def __init__(self):\n        self.points = 0\n    def add(self, n):\n        self.points += n\n        jump()\ns = Score()\ns.add(2)\ns.add(5)\nsay(s.points)'],
     "reference": 'class Score:\n    def __init__(self):\n        self.points = 0\n    def add(self, n):\n        self.points += n\n        jump()\ns = Score()\ns.add(2)\ns.add(5)\nsay(s.points)'},
    # 🎓 Python Pro: no guide. Ideas from the new chapters, mixed together.
    {"key": "pp1", "chapter": 33, "name": "Cat counter", "adds": [], "python": [], "own": True,
     "pip": "🎓 Python Pro! No guide: you write it. Split the words, count the cats, and jump once for each. Stuck? Press Help me.",
     "job": 'The words are "cat dog cat bird cat". Split them, count how many are cat, say the count, then jump that many times.',
     "coach": [
               ('words = "cat dog cat bird cat".split()', "A list of words."),
               ('count = 0', "No cats yet."),
               ('for w in words:', "Each word."),
               ('    if w == "cat":', "A cat?"),
               ('        count += 1', "Count it."),
               ('say(count)', "How many cats."),
               ('for i in range(count):', "That many times."),
               ('    jump()', "Jump!"),
     ],
     "goals": [("Your pal says 3 and jumps 3 times", lambda r: bool(_list_of(r, "words")) and r.said[-1:] == [str(r.n("jump"))]
                and r.n("jump") in [_list_of(r, "words").count(w) for w in ("cat", "dog")] and r.n("jump") > 0,
                lambda r: f"Your pal said {r.said[:3]} and jumped {r.n('jump')} times. Count the cats, say it once, then jump that many."),
               ("The words come from .split()", lambda r: r.methods["split"] >= 1, 'Start with  words = "cat dog cat bird cat".split()'),
               ("A loop counts with +=", lambda r: r.adds >= 1 and r.fors >= 1, 'In a loop:  if w == "cat":  then  count += 1  .')],
     "hints": ['Split, then count like Count It Up:  if w == "cat":  and  count += 1  . Say count, then a jump loop.',
               'words = "cat dog cat bird cat".split()\ncount = 0\nfor w in words:\n    if w == "cat":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()'],
     "reference": 'words = "cat dog cat bird cat".split()\ncount = 0\nfor w in words:\n    if w == "cat":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()'},

    {"key": "pp2", "chapter": 33, "name": "Pet parade", "adds": [], "python": [], "own": True,
     "pip": "🎓 Python Pro! No guide. Make a Pet class where each pet has a name and a number of hops. Then parade them!",
     "job": 'Pet(name, hops) keeps both. show() says the name, then jumps hops times. Make Rex with 2 hops and Tom with 1. Put them in a list and show each.',
     "coach": [
               ('class Pet:', "The recipe."),
               ('    def __init__(self, name, hops):', "Two things to keep."),
               ('        self.name = name', "Its name."),
               ('        self.hops = hops', "How many hops."),
               ('    def show(self):', "Its turn in the parade."),
               ('        say(self.name)', "Say the name."),
               ('        for i in range(self.hops):', "Hop that many times."),
               ('            jump()', "Hop!"),
               ('pets = [Pet("Rex", 2), Pet("Tom", 1)]', "Two pets in a list."),
               ('for p in pets:', "Each pet."),
               ('    p.show()', "Its turn!"),
     ],
     "goals": [("Your pal says Rex, then Tom, with 3 jumps", lambda r: r.said[:2] == ["Rex", "Tom"] and r.n("jump") >= 3,
                lambda r: f"Your pal said {r.said[:3]} and jumped {r.n('jump')} times. Make Rex with 2 hops and Tom with 1."),
               ("Each pet keeps its name and hops", lambda r: {"name", "hops"} <= r.self_facts and r.made >= 2,
                "In __init__, keep both:  self.name = name  and  self.hops = hops  ."),
               ("A loop shows each pet", lambda r: r.fors >= 2 and r.own_calls["show"] >= 2, "Loop through the list and use  p.show()  .")],
     "hints": ['Like Two from one, with a second fact:  self.hops = hops  . show() says the name and loops  range(self.hops)  .',
               'class Pet:\n    def __init__(self, name, hops):\n        self.name = name\n        self.hops = hops\n    def show(self):\n        say(self.name)\n        for i in range(self.hops):\n            jump()\npets = [Pet("Rex", 2), Pet("Tom", 1)]\nfor p in pets:\n    p.show()'],
     "reference": 'class Pet:\n    def __init__(self, name, hops):\n        self.name = name\n        self.hops = hops\n    def show(self):\n        say(self.name)\n        for i in range(self.hops):\n            jump()\npets = [Pet("Rex", 2), Pet("Tom", 1)]\nfor p in pets:\n    p.show()'},

    {"key": "pp3", "chapter": 33, "name": "Safe adder", "adds": [], "python": [], "own": True,
     "pip": "🎓 Python Pro! No guide. Add up the numbers in a list of words. Skip the words that aren't numbers.",
     "job": 'Go through "4", "x" and "3". Add each number to total. For one that isn\'t a number, say Skip and the word. Then say total.',
     "coach": [
               ('total = 0', "Nothing added yet."),
               ('for t in ["4", "x", "3"]:', "Each one."),
               ('    try:', "Have a go."),
               ('        total += int(t)', "Add it."),
               ('    except ValueError:', "Not a number?"),
               ('        say("Skip " + t)', "Say which one."),
               ('say(total)', "The total."),
     ],
     "goals": [("Your pal says Skip x, then 7", lambda r: r.said[:1] == ["Skip x"] and len(r.said) >= 2 and r.said[-1].isdigit() and int(r.said[-1]) >= 7,
                lambda r: f"Your pal said {r.said[:3]}. Say Skip under except, and the total after the loop."),
               ("try catches the mistake inside the loop", lambda r: "ValueError" in r.caught and r.fors >= 1,
                "Push  try:  in under the for line, with  total += int(t)  inside it."),
               ("total adds up with +=", lambda r: r.adds >= 1 and _num(r, "total") == 7, "Inside try:  total += int(t)")],
     "hints": ['Like Some are numbers:  try:  in the loop,  total += int(t)  , and  except ValueError:  with the say.',
               'total = 0\nfor t in ["4", "x", "3"]:\n    try:\n        total += int(t)\n    except ValueError:\n        say("Skip " + t)\nsay(total)'],
     "reference": 'total = 0\nfor t in ["4", "x", "3"]:\n    try:\n        total += int(t)\n    except ValueError:\n        say("Skip " + t)\nsay(total)'},
]

# Small reads of what a program ended with, for the chapters after 🏁 Big Challenge.
def _list_of(r, name):
    held = r.values.get(name)
    return held if isinstance(held, list) else []


def _nums_list(r, name):
    held = _list_of(r, name)
    return held if held and all(isinstance(n, int) and not isinstance(n, bool) for n in held) else []


def _num(r, name):
    held = r.values.get(name)
    return held if isinstance(held, int) and not isinstance(held, bool) else None


def _feel_list(r):
    return [a[0] for n, a in r.log if n == "feel"]


def _grid_count(r):
    """(how many 1s, how many 0s) in the first grid the program made."""
    rows = r.grids[0] if r.grids else []
    return sum(row.count(1) for row in rows), sum(row.count(0) for row in rows)


def _grid_at(r, row, spot):
    rows = r.grids[0] if r.grids else []
    try:
        return str(rows[row][spot])
    except (IndexError, TypeError):
        return None


# "Your turn": after a mission, one change for the student to make with the guide off.
# (what it asks, check, a hint that says where to change). The guide's own code never passes.
REMIXES = {
    "a1": ("Make your pal say 3 things.", lambda r: r.n("say") >= 3,
           'Add one more  say("...")  line at the bottom, with your own words.'),
    "a2": ("Make your pal jump 3 times.", lambda r: r.n("jump") >= 3,
           "Add one more  jump()  line."),
    "a3": ("After the spotlight, walk on to spot 10, the edge. Then come back to spot 2.",
           lambda r: 10 in _visited(r) and r.x == 2,
           "From spot 7 to spot 10 is 3 steps: add  right(3)  under the say line. Then change the number in  left(5)  so your pal gets back to spot 2."),
    "h1": ("Wave 3 times, then jump.", lambda r: r.n("wave") >= 3 and r.first("wave", "wave", "wave", "jump"),
           "Add one more  wave()  line, then  jump()  at the bottom."),
    "h3": ("Change the middle feeling to a new one: angry, sleepy, silly, cool or calm.",
           lambda r: any(c == "feel" and a and a[0] in ("angry", "sleepy", "silly", "cool", "calm") for c, a in r.log),
           'Change the middle feeling, like  feel("silly")'),
    "h4": ("Dance two times before you cheer.", lambda r: r.first("dance", "dance", "cheer"),
           "Add one more  dance()  line under the first one."),
    "b1": ("Make your pal jump 10 times. Keep it 2 lines!", lambda r: r.n("jump") >= 10 and r.fors >= 1 and r.code_lines <= 2,
           "Change only one thing: the number in  range(5)"),
    "b2": ("Put a jump inside the loop too, so your pal jumps 4 times.",
           lambda r: r.n("jump") >= 4 and r.fors >= 1 and r.n("confetti") == 1,
           "Add  jump()  pushed in under the for line, next to  right(1)  and  left(1)"),
    "m1": ("Make your pal change its face in its move, like  feel(\"silly\")  .", lambda r: r.n("feel") >= 1 and _actions(r) >= 3,
           'Add a  feel("...")  line anywhere in your move. The faces are happy, sad, surprised, angry, sleepy, silly, cool and calm.'),
    "d1": ("Add a second thing to wear, and spin again.", lambda r: len(_outfits(r)) >= 2 and r.n("spin") >= 2,
           'Add another  wear("...")  line, like  wear("tiara")  , and a  spin()  after it.'),
    "d2": ("Add a fourth outfit at the end, then a move.", lambda r: len(_outfits(r)) >= 4 and _moves_between_wears(r) >= 3
           and bool(r.worn.get("hat")),
           "Add a new  wear(...)  line after the dance, then add a move."),
    "d3": ("Twirl 5 times instead of 3.", lambda r: r.fors >= 1 and r.n("spin") >= 5,
           "Change only one thing: the number in  range(3)"),
    "e1": ("Bring a different pet, and give it two tricks.", lambda r: len(_pets_on(r)) >= 1 and _pets_on(r)[0] != "puppy" and len(_tricks(r)) >= 2,
           'Change  "puppy"  to another pet, like  "frog"  , and add another  pet_trick(...)  line.'),
    "e2": ("Play fetch 5 times, then give your pet a hug.", lambda r: r.fors >= 1 and _tricks(r).count("fetch") >= 5 and "love" in _tricks(r),
           'Change the number in  range(3)  , then add  pet_trick("love")  at the bottom.'),
    "e3": ("Add a nap to the loop, so it goes hop, spin, nap.", lambda r: r.fors >= 1 and _tricks(r)[:3] == ["hop", "spin", "nap"],
           'Add  pet_trick("nap")  inside the loop, under the spin.'),
    "t1": ("Grow two times, then shrink two times.", lambda r: r.n("grow") >= 2 and r.n("shrink") >= 2,
           "Add one more  grow()  and one more  shrink()"),
    "t2": ("Keep left and right, and add a look up, then a look down.", lambda r: _in_order(r, ("look", ("up",)), ("look", ("down",))),
           'Add  look("up")  and  look("down")  just above  look("front")'),
    "l1": ("Count all the way to 10.", lambda r: all(str(n) in r.said for n in range(1, 11)),
           "Change only one thing: the number in  range(5)"),
    "l2": ("Add a 4th name to the list. Try your own name!", lambda r: len(set(r.said)) >= 4 and r.lists >= 1,
           'Put a comma after "Cy" and add a name in  " marks, inside the [ ]'),
    "v1": ("Give your pal a new name: change Luna to any name you like.",
           lambda r: r.said_var() >= 2 and not any("luna" in s.lower() for s in r.said),
           'Change only the first line, like  name = "Sparkle"'),
    "v2": ("Change one line so your pal jumps 7 times.",
           lambda r: r.n("jump") == 7 and r.range_name and r.fstrings >= 1,
           "Change only the first line:  jumps = 7"),
    "w1": ("Use your move 3 times.", lambda r: sum(r.own_calls.values()) >= 3,
           "Add one more  boogie()  line at the bottom, not pushed in."),
    "w2": ("Jump on 5 instead of 3.", lambda r: r.n("jump") == 1 and _after_number(r, "5"),
           "Change only one thing: the 3 in  if i == 3:"),
    "r1": ('Add a 4th mood to the list, like  "sleepy"  .', lambda r: len(_moods(r)) >= 4,
           'Put a comma after "cool" and add another feeling in  " marks, inside the [ ]'),
    "r2": ("Make your pal jump when it rolls a 1, and still cheer on a 6.",
           lambda r: r.randoms >= 1 and any(o.n("jump") for o in r.others) and all((o.n("jump") > 0) == (o.said[:1] == ["1"]) and (o.n("cheer") > 0) == (o.said[:1] == ["6"]) for o in r.others),
           "Add another if at the bottom, not pushed in:  if roll == 1:  with  jump()  pushed in under it."),
    "r3": ("Make it a surprise from 5 to 10 jumps.", lambda r: all(5 <= o.n("jump") <= 10 for o in r.others) and len({o.n("jump") for o in r.others}) >= 2,
           "Change only the two numbers in  randint(2, 5)"),
    "k1": ("Make your pal do 3 things on every click.", lambda r: len(r.reacts) >= 3 and all(_click_moves(r, i) >= 3 for i in range(3)),
           "Add one more line under  def on_click():  , pushed in like the others. Try  spin()"),
    "c1": ("Then walk all the way back to spot 0, with a second while loop.", lambda r: r.whiles >= 2 and 10 in _visited(r) and r.x == 0,
           "Add  while x() > 0:  at the bottom, with  left(1)  pushed in under it."),
    "c2": ("Count down from 10 instead of 5.", lambda r: _countdown(r) >= 10, "Change only one thing: the 5 in the first line."),
    "j1": ("Add a 4th snack to the list. Change nothing else.", lambda r: len(_the_list(r)) >= 4 and _says_each(r) and r.said[-1] == str(len(_the_list(r))),
           "Inside the [ ] brackets, put a comma and one more snack in quotes."),
    "j2": ("Add yourself to the party with one more .append().", lambda r: r.methods["append"] >= 3 and len(_the_list(r)) >= 4 and _says_each(r),
           'Add  guests.append("...")  with your name, above the for line.'),
    "j3": ("Feel the middle mood too, in between, with [1].", lambda r: 1 in r.positions and len(_the_list(r)) >= 3
           and _feels(r)[:3] == [_the_list(r)[0], _the_list(r)[1], _the_list(r)[-1]],
           "Add  feel(moods[1])  just above the line with moods[-1]."),
    "s1": ("Make every jump worth 5 points instead of 2.", lambda r: _nums(r)[:2] == [5, 10], "Change only one thing: the number after +="),
    "s2": ("Add one more elif, so your pal spins on a 1.", lambda r: r.elifs >= 2 and all((o.n("spin") > 0) == (_roll(o) == 1) for o in r.others),
           "Add  elif roll == 1:  with  spin()  pushed in under it, just above the else."),
    "s3": ("Add a third hop with a bigger number, like hop(6).", lambda r: sum(r.own_calls.values()) >= 3 and max((c for c, _ in _hops(r)), default=0) >= 5,
           "Add one more line at the bottom, not pushed in, like  hop(6)"),
    "n1": ("Make it 4 rounds, and wave 3 times each round.", lambda r: r.n("wave") >= 12 and r.n("jump") >= 4 and r.loop_depth >= 2,
           "Change the numbers in the two range( ) lines. The outside one is rounds, the inside one is waves."),
    "n2": ("Go up to 4. Your pal should say the whole 4 by 4 times table.", lambda r: _table(r) >= 16 and r.loop_depth >= 2,
           "Change the last number in both range(1, 4) lines. Both loops should count 1, 2, 3, 4."),
    "n3": ("Climb one more stair, so there are 4 steps.", lambda r: _stair_runs(r) == [1, 2, 3, 4],
           "Change only one thing: the 3 in range(3)"),
    "k2": ("Make your pal spin on the 3rd click, as well as cheer.", lambda r: len(r.reacts) >= 4 and [r.did(i, "spin") for i in range(4)] == [False, False, True, False],
           "Add  spin()  under  cheer()  , pushed in just as far."),
    "u1": ("Sing C, D, E, then C again, then cheer.", lambda r: [n for n, _ in _notes(r)][:4] == ["C", "D", "E", "C"] and r.n("cheer") >= 1,
           'Add one more  note("C")  line above  cheer()'),
    "u2": ("Add the high note C2 to your tune.", lambda r: "C2" in [n for n, _ in _notes(r)] and r.fors >= 1
           and any(isinstance(r.values.get(name), list) for name in r.loops_over),
           'In the list, put a comma after the last "A" and add "C2"'),
    "u3": ("Play your beat 5 times instead of 3.", lambda r: [n for n, _ in _notes(r)] == ["C", "rest", "G"] * 5 + ["C"] and _notes(r)[-1] == ("C", 2),
           "Change only one thing: the 3 in range(3)"),
    "p1": ("Use your own name instead of Luna.", lambda r: bool(_word(r)) and _word(r) != "Luna" and r.said[:1] == [_word(r) * 3],
           'Change only the first line, like  name = "Mia"'),
    "p2": ("Use a longer word, like Pixel, and jump that many times.",
           lambda r: len(_word(r)) >= 5 and r.said[:1] == [str(len(_word(r)))] and r.n("jump") == len(_word(r)) and r.range_len,
           'Change only the word in the first line, like  word = "Pixel"'),
    "p3": ("Say the whole word at the end too, before you cheer.",
           lambda r: bool(_word(r)) and r.said[-1:] == [_word(r)] and r.fors >= 1,
           "Add  say(word)  just above  cheer()"),
    "g1": ("At the bottom, say double(2) as well, so your pal also says 4.",
           lambda r: r.said[:3] == ["6", "10", "4"] and r.return_values >= 1 and r.call_in_call["double"] >= 3,
           "Add one more line at the bottom:  say(double(2))"),
    "g2": ('After the jumps, use jumps_for again to say how many letters Pip has. Just the number!',
           lambda r: r.said == ["3"] and r.n("jump") == 3 and r.return_values >= 1
           and r.call_in_call["jumps_for"] >= 2,
           'Add  say(jumps_for("Pip"))  under the jump line.'),
    "g3": ("Make 5 points count as happy too. Then feel mood_for(5).",
           lambda r: [a[0] for n, a in r.log if n == "feel"][:3] == ["happy", "sad", "happy"]
           and r.return_values >= 2 and r.call_in_call["mood_for"] >= 3,
           "Change the  >  in the if to  >=  . Then add  feel(mood_for(5))  at the bottom."),
    "o1": ("Let 7 in too: change the 7 so your pal also says 7.",
           lambda r: r.said == ["4", "5", "6", "7"] and r.ands >= 1,
           "Change  n < 7  to  n < 8  ."),
    "o2": ('Frogs can run too! Add a third question to the if:  or animal == "frog"',
           lambda r: r.said == ["cat can run!", "dog can run!", "frog can run!"] and r.ors >= 1,
           'At the end of the if line, before the  :  , add  or animal == "frog"'),
    "o3": ('Add "silly" to the end of the list. Your pal skips sad, so silly gets a dance too.',
           lambda r: _feels(r) == ["happy", "cool", "silly"] and r.n("dance") == 3 and r.not_sames >= 1,
           'Inside the [ ], add  , "silly"  at the end.'),
    "f1": ('Add a trick to the card, like "trick": "fetch". Then do pet_trick(card["trick"]).',
           lambda r: r.n("pet_trick") >= 1 and r.read_in["pet_trick"] >= 1 and r.biggest_card >= 3
           and "Hi, Rex!" in r.said,
           'Inside the { }, add  , "trick": "fetch"  . Then add  pet_trick(card["trick"])  at the bottom.'),
    "f2": ("Change the mood one more time, to cool. Then feel it.",
           lambda r: _feels(r)[:3] == ["happy", "silly", "cool"] and r.card_sets >= 2 and r.read_in["feel"] >= 3,
           'At the bottom, add  card["mood"] = "cool"  and then  feel(card["mood"])  .'),
    "f3": ('Add a new sky: "snow" feels surprised. Put it on the card and in the list.',
           lambda r: "surprised" in _feels(r) and len(_feels(r)) >= 3 and r.biggest_card >= 3 and r.card_lookups >= 1,
           'Inside the { }, add  , "snow": "surprised"  . Inside the [ ], add  , "snow"  .'),
    "z1": ("Add a 12 to the end of the scores. The loop finds it by itself.",
           lambda r: r.said == ["12"] and bool(r.keeps),
           "Inside the [ ], add  , 12  at the end."),
    "z2": ("Add a 6 to the end of the scores. It's more than 5, so it goes in big too.",
           lambda r: r.said == ["[9, 7, 6]"] and bool(r.filters),
           "Inside the [ ], add  , 6  at the end."),
    "z3": ('Also say "Found it!" the moment the cat turns up, inside the loop.',
           lambda r: "Found it!" in r.said and r.n("cheer") == 1 and bool(r.flags),
           'Under  found = True  , add  say("Found it!")  pushed in the same.'),
    "y1": ('Add a third fact, "name": "Tom". The loop says it too.',
           lambda r: r.said[:3] == ["kind is kitten", "trick is spin", "name is Tom"] and r.card_loops >= 1 and r.card_lookups >= 1,
           'Inside the { }, add  , "name": "Tom"  . You don\'t need to change the loop!'),
    "y2": ('Add jelly to the votes: start it at 0, give it one vote in the list, then say its votes too.',
           lambda r: r.said[:3] == ["2", "1", "1"] and r.card_counts >= 1 and r.biggest_card >= 3,
           'Add  , "jelly": 0  inside the { },  , "jelly"  inside the [ ], and  say(votes["jelly"])  at the bottom.'),
    "y3": ('Add a new friend to the card: "Dee" has 9.',
           lambda r: r.said == ["Ben", "Cy", "Dee"] and r.n("cheer") == 3 and r.lookup_ifs >= 1,
           'Inside the { }, add  , "Dee": 9  . The loop does the rest!'),
    "q1": ('Add "frog" to the pets list. Now your pal jumps too!',
           lambda r: "frog" in _the_list(r) and r.n("jump") == 1 and r.n("cheer") == 1 and r.ins >= 2,
           'Inside the [ ], add  , "frog"  at the end.'),
    "q2": ('Put "apple" in the list, just before broccoli. Your pal says it too.',
           lambda r: "apple" in r.said and _before_stop(r) is not None and r.said == _before_stop(r) + ["Yuck!"] and r.breaks >= 1,
           'Inside the [ ], add  "apple",  just before "broccoli".'),
    "q3": ("Keep counting by twos all the way to 20.",
           lambda r: r.said[:10] == [str(n) for n in range(2, 21, 2)] and r.range_steps >= 1,
           "Change only the middle number in range: it stops just before it."),
    "i1": ('Add a third card: Cy has a frog. Put it in the team too.',
           lambda r: len(r.team) >= 3 and r.said[:len(r.team)] == [f'{c.get("name")} has a {c.get("pet")}' for c in r.team],
           'Add  cy = {"name": "Cy", "pet": "frog"}  , then  , cy  inside the [ ].'),
    "i2": ("Add Cy with 4 stars. Make the card and put it in the loop's list.",
           lambda r: len(r.team) >= 3 and _star_total(r) is not None and _star_total(r) >= 12 and r.said == [str(_star_total(r))] and r.card_adds >= 1,
           'Add  cy = {"name": "Cy", "stars": 4}  , then  , cy  inside the [ ] of the for line.'),
    "i3": ("Add Dee with 9 stars. Put the card in the loop's list too.",
           lambda r: len(r.team) >= 4 and _top_name(r) is not None and r.said == [_top_name(r)] and max(c["stars"] for c in r.team) >= 8 and bool(r.keeps),
           'Add  dee = {"name": "Dee", "stars": 9}  , then  , dee  inside the [ ] of the for line.'),
    "x1": ("Add 3 more votes for pie at the end of the list. Now pie wins!",
           lambda r: r.said == ["pie"] and _winner(r) == "pie" and r.card_counts >= 1 and bool(r.keeps),
           'Inside the [ ] of the first for line, add  , "pie", "pie", "pie"  .'),
    "x2": ('Use a longer word, like "watermelon". Your pal counts its vowels by itself.',
           lambda r: len(_word(r)) >= 7 and _word(r) != "banana" and r.said[:1] == [str(_vowels(r))] and r.n("jump") == _vowels(r) and r.ins >= 1,
           'Change only the first line, like  word = "watermelon"'),
    "x3": ("Add Cy with 5 stars. 5 is more than 4, so Cy is happy.",
           lambda r: len(r.team) >= 3 and _feels(r)[:len(r.team)] == ["happy" if isinstance(c.get("stars"), int) and c["stars"] > 4 else "sad" for c in r.team]
           and _feels(r).count("happy") >= 2 and r.return_values >= 2,
           'Add  cy = {"name": "Cy", "stars": 5}  , then  , cy  inside the [ ] of the for line.'),
    "wt1": ('Swap cats for a different word this time, like frogs.',
            lambda r: len(r.said) == 1 and r.said[0].startswith("I love ") and r.said[0] not in ("I love cats", "I love dogs") and r.methods["replace"] >= 1,
            'Change only "dogs" in the replace line.'),
    "wt2": ('Add a fourth colour to the sentence, like pink.',
            lambda r: len(_list_of(r, "words")) >= 4 and r.said == _list_of(r, "words") and r.n("jump") == len(r.said) and r.methods["split"] >= 1,
            'Add a word inside the quotes on the first line.'),
    "wt3": ('Use your own sentence with 6 words or more.',
            lambda r: len(_list_of(r, "words")) >= 6 and r.said[:1] == [str(len(_list_of(r, "words")))] and r.n("spin") == len(_list_of(r, "words")),
            'Change only the words in the first line.'),
    "hp1": ('Add a fourth score, 10, to the list.',
            lambda r: len(_nums_list(r, "scores")) >= 4 and r.said[:1] == [str(sum(_nums_list(r, "scores")))] and r.calls["sum"] >= 1,
            'Add  , 10  inside the [ ] of the first line.'),
    "hp2": ('Add two more friends to the list. sorted() puts them in order too.',
            lambda r: len(_list_of(r, "names")) >= 5 and r.said == sorted(_list_of(r, "names"), key=str.lower) and r.calls["sorted"] >= 1,
            'Add two names inside the [ ] of the first line.'),
    "hp3": ('Change the scores so the smallest is 3. Your pal jumps 3 times.',
            lambda r: _nums_list(r, "scores") and min(_nums_list(r, "scores")) == 3 and r.n("jump") == 3 and r.calls["min"] >= 1,
            'Change the 2 in the scores list to a bigger number, and put in a 3.'),
    "df1": ('Change the default to 3, so wave_hi() waves 3 times.',
            lambda r: r.n("wave") == 7 and r.defaults >= 1 and r.default_calls >= 1,
            'Change only the def line:  times=3'),
    "df2": ('Change the default word to Hey.',
            lambda r: r.said[:2] == ["Hey, Ana!", "Hello, Ben!"] and r.default_calls >= 1,
            'Change only the def line:  word="Hey"'),
    "df3": ('Add one more line at the end:  cheer_up("sleepy")',
            lambda r: _feel_list(r)[:3] == ["happy", "silly", "sleepy"] and r.n("cheer") == 3,
            'Add  cheer_up("sleepy")  at the very bottom.'),
    "gr1": ('Add a third row to the grid: [1, 1, 1].',
            lambda r: bool(r.grids) and len(r.grids[0]) >= 3 and (r.n("jump"), r.n("wave")) == _grid_count(r),
            'Add  , [1, 1, 1]  just before the last  ]  of the first line.'),
    "gr2": ('Add a third row, ["frog", "owl"], and say grid[2][1] too.',
            lambda r: bool(r.grids) and len(r.grids[0]) >= 3 and _grid_at(r, 2, 1) is not None and _grid_at(r, 2, 1) in r.said and r.grid_reads >= 3,
            'Add the row to the grid, then a new line  say(grid[2][1])  .'),
    "gr3": ('Add a fourth row to the sky with two stars: [1, 0, 1].',
            lambda r: bool(r.grids) and len(r.grids[0]) >= 4 and r.said[:1] == [str(_grid_count(r)[0])] and _grid_count(r)[0] >= 6,
            'Add  , [1, 0, 1]  just before the last  ]  of the first line.'),
    "op1": ('Change the word to "7". Now int() works, so your pal says 7.',
            lambda r: r.said == ["7"] and r.tries >= 1,
            'Change only the first line:  word = "7"'),
    "op2": ('Add "four" and "1" to the list.',
            lambda r: "Oops: four" in r.said and "Oops: two" in r.said and r.n("jump") == 6,
            'Add  , "four", "1"  inside the [ ] of the first line.'),
    "op3": ('Give Rex an age of 5 on the first line. Now there\'s no mistake to catch.',
            lambda r: r.said == ["5", "5"] and r.tries >= 1,
            'Change the first line:  dog = {"name": "Rex", "age": 5}'),
    "gl1": ('Make your pal jump 5 times before the cheer.',
            lambda r: r.n("jump") == 5 and r.while_trues >= 1 and bool(r.log) and r.log[-1][0] == "cheer",
            'Change the number in the if line.'),
    "gl2": ('Stop at a 1 instead of a 6.',
            lambda r: bool(r.said) and r.said[-1] == "1" and "1" not in r.said[:-1] and r.while_trues >= 1,
            'Change the number in the if line.'),
    "gl3": ('Make the game go to 20 instead of 10.',
            lambda r: len(r.said) == 1 and r.said[0].isdigit() and int(r.said[0]) >= 20 and _num(r, "points") == int(r.said[0]) and r.while_trues >= 1,
            'Change the number in the if line.'),
    "cl1": ('Make a second pet called Tom, and have it say hello too.',
            lambda r: len(r.said) >= 2 and all(s.startswith("Hi, I am ") for s in r.said) and len(set(r.said)) >= 2 and r.made >= 2,
            'Add  tom = Pet("Tom")  and  tom.hello()  at the bottom.'),
    "cl2": ('Make a third pal, Cy, and add it to the loop.',
            lambda r: len(r.said) >= 3 and r.made >= 3 and r.n("wave") == len(r.said),
            'Add  cy = Pal("Cy")  , then  , cy  inside the [ ] of the for line.'),
    "cl3": ('Add 10 more points with one more add(). Your pal says 17.',
            lambda r: r.said == ["17"] and r.own_calls["add"] >= 3,
            'Add  s.add(10)  just above the say line.'),
    "pp1": ('Count the dogs instead of the cats.',
            lambda r: bool(_list_of(r, "words")) and r.said[:1] == [str(_list_of(r, "words").count("dog"))] and r.n("jump") == _list_of(r, "words").count("dog")
            and _list_of(r, "words").count("dog") != _list_of(r, "words").count("cat"),
            'Change "cat" in the if line to "dog".'),
    "pp2": ('Add a third pet, Bo, who hops 3 times.',
            lambda r: len(r.said) >= 3 and r.made >= 3 and r.n("jump") >= 6,
            'Add  , Pet("Bo", 3)  inside the [ ] of the pets line.'),
    "pp3": ('Add "ten" and "5" to the list.',
            lambda r: "Skip ten" in r.said and r.said[-1:] == ["12"],
            'Add  , "ten", "5"  inside the [ ] of the for line.'),
}
# "Guess first": before the first run of the guide's code, one question about what it will do.
# (question, choices, the right choice). test_pixel_turn.py checks each answer against a real run.
# My Move has none: its code is the student's own.
GUESSES = {
    "a1": ("How many speech bubbles will you see?", ["1", "2", "3"], 1),
    "a2": ("What happens between the two jumps?", ["Your pal talks", "Nothing", "Your pal spins"], 0),
    "a3": ("Where will your pal be at the end?", ["On the spotlight, spot 7", "Back on spot 2", "Off the stage"], 1),
    "h1": ("How many times will your pal wave?", ["1", "2", "3"], 1),
    "h3": ("Which face will your pal have at the end?", ["Sad", "Surprised", "Happy"], 2),
    "h4": ("What comes last?", ["Dancing", "Cheering", "Hearts"], 2),
    "b1": ("There is one jump() inside the loop. How many jumps will you see?", ["1", "5", "2"], 1),
    "b2": ("How many times will confetti fall?", ["Once", "4 times", "8 times"], 0),
    "e1": ("What does the puppy do at the end?", ["Hops", "Spins", "Says hi"], 0),
    "e2": ("How many times does the kitten fetch?", ["1", "3", "4"], 1),
    "e3": ("How many hops in the whole show?", ["1", "2", "4"], 1),
    "d1": ("What does your pal do right after it puts on the crown?", ["Spins", 'Says "Fancy!"', "Jumps"], 0),
    "d2": ("Which hat is on at the very end?", ["Party hat", "Sun hat", "No hat"], 1),
    "d3": ("How many times does your pal twirl?", ["1", "3", "6"], 1),
    "t1": ("Will your pal be big or small at the end?", ["Big", "Small, like at the start"], 1),
    "t2": ("Where will the eyes look at the end?", ["Left", "Right", "At us"], 2),
    "l1": ("What number will your pal say first?", ["0", "1", "5"], 1),
    "l2": ("What will your pal say first?", ["Hi Ana", "Hi name", "Hi Cy"], 0),
    "v1": ("What will the first speech bubble say?", ["I am name", "I am Luna", "Luna"], 1),
    "v2": ("What will your pal say at the end?", ["{jumps} jumps!", "4 jumps!", "jumps jumps!"], 1),
    "w1": ("boogie has 2 jumps in it. How many jumps in the whole show?", ["2", "3", "4"], 2),
    "w2": ("How many times will your pal jump?", ["Once", "3 times", "5 times"], 0),
    "r1": ("Which face can your pal NOT make with this code?", ["Happy", "Silly", "Sad"], 2),
    "r2": ("What's the biggest number your pal can say?", ["5", "6", "7"], 1),
    "r3": ("What's the fewest jumps your pal can do?", ["0", "2", "5"], 1),
    "k1": ("Pip clicks your pal 3 times. How many times will it jump?", ["Never", "Once", "3 times"], 2),
    "k2": ("What does your pal do on the 2nd click?", ["Cheers", "Jumps", "Nothing"], 1),
    "c1": ("How many steps will your pal take?", ["2", "8", "10"], 1),
    "c2": ("What's the last number your pal says?", ["0", "1", "5"], 1),
    "j1": ("What's the last thing your pal says?", ["pie", "3", "Yum, cake"], 1),
    "j2": ("How many hellos will your pal say?", ["1", "2", "3"], 2),
    "j3": ("Which face will your pal have at the end?", ["Happy", "Sad", "Silly"], 2),
    "s1": ("What's the last number your pal says?", ["5", "10", "2"], 1),
    "s2": ("What does your pal do when it rolls a 5?", ["Cheers", "Jumps", "Feels sad"], 1),
    "s3": ("How many jumps in the whole show?", ["4", "6", "2"], 1),
    "n1": ("How many times will your pal wave?", ["3", "6", "2"], 1),
    "n2": ("How many facts will your pal say?", ["3", "6", "9"], 2),
    "n3": ("How many jumps will your pal make?", ["1", "3", "6"], 1),
    "u1": ("How many notes will your pal sing?", ["1", "3", "4"], 1),
    "u2": ("What is the last note your pal sings?", ["A long C", "A long G", "A rest"], 1),
    "u3": ("How many rests will your pal play?", ["1", "3", "9"], 1),
    "p1": ("How many times will the name Luna appear in the bubble?", ["1", "4", "3"], 2),
    "p2": ("How many times will your pal jump?", ["1", "5", "4"], 2),
    "p3": ("What will your pal say first?", ["u", "Luna", "L"], 2),
    "g1": ("What number will your pal say first?", ["3", "6", "10"], 1),
    "g2": ("How many times will your pal jump?", ["2", "5", "3"], 2),
    "g3": ("How will your pal feel first?", ["Sad", "Silly", "Happy"], 2),
    "o1": ("What number will your pal say first?", ["1", "4", "3"], 1),
    "o2": ("Which pet will your pal say first?", ["fish", "cat", "dog"], 1),
    "o3": ("How many times will your pal dance?", ["3", "2", "1"], 1),
    "f1": ("What will your pal say?", ["Hi, name!", "Hi, Rex!", "Hi, puppy!"], 1),
    "f2": ("How will your pal feel the second time?", ["Happy", "Sad", "Silly"], 2),
    "f3": ("How will your pal feel second?", ["Sad", "Happy", "Silly"], 0),
    "z1": ("What will your pal say?", ["4", "9", "3"], 1),
    "z2": ("What will your pal say?", ["[3, 4]", "[9, 7]", "[9]"], 1),
    "z3": ("How many times will your pal cheer?", ["0", "1", "3"], 1),
    "y1": ("What will your pal say first?", ["trick is spin", "kind is kitten", "kitten is kind"], 1),
    "y2": ("What number will your pal say first?", ["1", "3", "2"], 2),
    "y3": ("Whose name will your pal say first?", ["Ben", "Ana", "Cy"], 0),
    "q1": ("What will your pal do?", ["Cheer and jump", "Only cheer", "Only jump"], 1),
    "q2": ("What will your pal say last?", ["jelly", "Yuck!", "broccoli"], 1),
    "q3": ("What number will your pal say last?", ["11", "10", "8"], 1),
    "i1": ("What will your pal say first?", ["Ben has a dog", "Ana has a cat", "name has a pet"], 1),
    "i2": ("What will your pal say?", ["3", "35", "8"], 2),
    "i3": ("Whose name will your pal say?", ["Ana", "Cy", "Ben"], 2),
    "x1": ("What will your pal say?", ["pie", "cake", "3"], 1),
    "x2": ("What number will your pal say?", ["6", "3", "2"], 1),
    "x3": ("How will your pal feel at the end?", ["Happy", "Sad", "Silly"], 1),
    "wt1": ("What will your pal say?", ["I love dogs", "I love cats", "dogs"], 0),
    "wt2": ("How many times will your pal jump?", ["1", "3", "13"], 1),
    "wt3": ("What number will your pal say?", ["4", "16", "1"], 0),
    "hp1": ("What number will your pal say?", ["3", "10", "352"], 1),
    "hp2": ("Which name will your pal say first?", ["Mia", "Ana", "Ben"], 1),
    "hp3": ("How many times will your pal jump?", ["9", "2", "4"], 1),
    "df1": ("How many times will your pal wave?", ["2", "4", "6"], 2),
    "df2": ("What will your pal say first?", ["Hi, Ana!", "Hello, Ana!", "Ana"], 0),
    "df3": ("How will your pal feel at the end?", ["Happy", "Silly", "Sad"], 1),
    "gr1": ("How many times will your pal jump?", ["2", "3", "6"], 1),
    "gr2": ("What will your pal say first?", ["cat", "dog", "fish"], 1),
    "gr3": ("What number will your pal say?", ["3", "4", "9"], 1),
    "op1": ("What will your pal say?", ["seven", "7", "That is not a number!"], 2),
    "op2": ("How many times will your pal jump?", ["5", "3", "0"], 0),
    "op3": ("What will your pal say last?", ["3", "No age yet", "Rex"], 0),
    "gl1": ("How many times will your pal jump?", ["1", "3", "For ever"], 1),
    "gl2": ("What will your pal say last?", ["1", "6", "It changes"], 1),
    "gl3": ("Can the score your pal says be less than 10?", ["Yes", "No"], 1),
    "cl1": ("What will your pal say?", ["Hi, I am Rex!", "Hi, I am self.name!", "Pet"], 0),
    "cl2": ("How many times will your pal wave?", ["1", "2", "3"], 1),
    "cl3": ("What number will your pal say?", ["2", "5", "7"], 2),
    "pp1": ("What number will your pal say?", ["3", "5", "1"], 0),
    "pp2": ("How many times will your pal jump?", ["2", "3", "1"], 1),
    "pp3": ("What will your pal say last?", ["7", "43", "Skip x"], 0),
}
# "Fix it": after a mission, Pip's code for it with one bug in it, to find and fix.
# (what went wrong, the code with the bug, check that it's fixed, a hint that says where to look).
# Half stop the show with a message, half run but do the wrong thing. test_pixel_fix.py
# checks every bug really breaks its check and the guide's code passes it.
# My Move has none: its code is the student's own.
FIXES = {
    "a1": ("Pip's show won't even start!", 'say("Hello)\nsay("I am so happy to be here")',
           lambda r: r.n("say") >= 2, 'Look at line 1. Words need a  "  at both ends.'),
    "a2": ("Pip wanted jump, talk, jump. The show stops before the last jump!", 'jump()\nsay("Wheee!")\njump',
           lambda r: r.first("jump", "say", "jump"), "Line 3 is missing something every command needs."),
    "a3": ("Pip's pal walks right past the spotlight!", 'right(6)\nsay("Here I am!")\nleft(6)',
           lambda r: 7 in _visited(r) and r.first("right", "say") and r.x == 2,
           "The pal starts on spot 2 and the light is on spot 7. Count the steps, then fix both numbers."),
    "h1": ("Pip's pal says hello, then the show stops!", 'say("Hello!")\nwav()\nwave()',
           lambda r: r.n("wave") >= 2 and r.first("say", "wave"), "Look closely at the spelling on line 2."),
    "h3": ("Pip's pal can't find its first feeling!", 'feel(sad)\nwait(1)\nfeel("surprised")\nwait(1)\nfeel("happy")',
           lambda r: _in_order(r, ("feel", ("sad",)), ("feel", ("happy",))), 'Feelings are words. Words need  "  marks at both ends.'),
    "h4": ("Pip's pal won't dance!", "Dance()\ncheer()\nhearts()",
           lambda r: r.first("dance", "cheer", "hearts"), "Python cares about capital letters. Commands start with a small letter."),
    "b1": ("Pip wanted 5 jumps, but the pal jumps only once!", "for i in range(1):\n    jump()",
           lambda r: r.n("jump") >= 5 and r.fors >= 1, "The number in  range( )  is how many times the loop goes round."),
    "b2": ("Pip wanted confetti once, at the end. It falls 4 times!", "for i in range(4):\n    right(1)\n    left(1)\n    confetti()",
           lambda r: r.n("right") >= 4 and r.n("confetti") == 1 and r.log[-1][0] == "confetti",
           "Lines pushed in are inside the loop. Should confetti be inside?"),
    "e1": ("Pip's pet never comes on stage, so the show stops!", 'pet("pupy")\nsay("Hi, puppy!")\npet_trick("hop")',
           lambda r: len(_pets_on(r)) >= 1 and r.first("pet", "say", "pet_trick"),
           "Look at line 1. The pet's name is spelled wrong."),
    "e2": ("Pip's kitten only fetches once!", 'pet("kitten")\nfor i in range(1):\n    pet_trick("fetch")\nsay("Good kitty!")',
           lambda r: r.fors >= 1 and _tricks(r).count("fetch") >= 3 and bool(r.log) and r.log[-1][0] == "say",
           "Look at the number in range( ). It should fetch 3 times."),
    "e3": ("Pip's bunny hugs every time round the loop!", 'pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")\n    pet_trick("love")',
           lambda r: _tricks(r) == ["hop", "spin", "hop", "spin", "love"],
           "Look at line 5. It is pushed in, so it's inside the loop. Move it back out so the hug comes once, at the end."),
    "d1": ("Pip's pal can't find the crown, so the show stops!", 'wear("croun")\nspin()\nsay("Fancy!")',
           lambda r: len(_outfits(r)) >= 1 and r.first("wear", "spin", "say"),
           'Look at line 1. The word inside the brackets is not the crown\'s name.'),
    "d2": ("Pip's quick change has no move before the sun hat!", 'wear("party")\nspin()\nwear("shades")\nwear("crown")\nwear("sunhat")\ndance()',
           lambda r: len(_outfits(r)) >= 3 and _moves_between_wears(r) >= 2 and bool(r.worn.get("hat")),
           "Look at line 4. It should be a move, not another hat."),
    "d3": ("Pip's twirl only goes round once!", 'wear("tiara")\nfor i in range(1):\n    spin()\nfeel("happy")',
           lambda r: len(_outfits(r)) >= 1 and r.fors >= 1 and r.n("spin") >= 3
           and bool(r.log) and r.log[-1][0] == "feel" and r.log[-1][1] == ("happy",),
           "Look at the number in range( ). It should twirl 3 times."),
    "t1": ("Pip's pal should end up small again, but it stays big!", 'grow()\nshake()\ngrow()\nsay("Ta-da!")',
           lambda r: r.first("grow", "shake", "shrink", "say"), "Which line should make the pal small again?"),
    "t2": ("Pip's pal looks left, and then the show stops!", 'look("left")\nwait(1)\nlook("rigth")\nwait(1)\nlook("front")\nsay("Oh, hello!")',
           lambda r: _in_order(r, ("look", ("left",)), ("look", ("right",))) and ("look", ("front",)) in r.log,
           "Look closely at the spelling on line 3."),
    "l1": ("Pip's pal should count 1 to 5, but it starts at 0!", "for i in range(5):\n    say(i)\n    jump()",
           lambda r: all(str(n) in r.said for n in range(1, 6)) and "0" not in r.said,
           "i starts at 0. What can you add to i so it starts at 1?"),
    "l2": ('Pip\'s pal says "Hi AnaBen"! Ana and Ben got stuck together.', 'for name in ["Ana" "Ben", "Cy"]:\n    say("Hi " + name)\n    jump()',
           lambda r: len(set(r.said)) >= 3 and not any("AnaBen" in s for s in r.said),
           "Look at the list. Something goes between every name."),
    "v1": ("Pip's pal forgot its own name!", 'name = "Luna"\nsay("I am " + Name)\nsay(name.upper() + " IS HERE")',
           lambda r: r.said_var() >= 2, "Capital letters matter in names. Is it  name  or  Name  ?"),
    "v2": ('Pip changed jumps to 7. The pal says "7 jumps!" but only jumps 4 times!',
           'jumps = 7\nfor i in range(4):\n    jump()\ngrow()\nsay(f"{jumps} jumps!")',
           lambda r: r.range_name and any(s.split()[0] == str(r.n("jump")) for s in r.said if s.split()), "range(4) always goes round 4 times. Put the variable's name in the brackets instead."),
    "w1": ("Pip made a move called boogie, but the show stops when it's time to use it!",
           "def boogie():\n    jump()\n    spin()\n    jump()\nboogie\nboogie",
           lambda r: sum(r.own_calls.values()) >= 2, "To use a command, it needs  ( )  after its name."),
    "r1": ("Pip's surprise won't even start!", 'mood = choice("happy", "silly", "cool")\nfeel(mood)\nsay("I feel " + mood)',
           lambda r: r.randoms >= 1 and len(_moods(r)) >= 2, "choice() needs a list, and a list goes in  [ ]  brackets."),
    "r2": ("Pip's pal cheers when it rolls a 1, not a 6!", "roll = randint(1, 6)\nsay(roll)\nif roll == 1:\n    cheer()",
           lambda r: r.randoms >= 1 and any(o.n("cheer") for o in r.others)
           and all((o.n("cheer") > 0) == (o.said[:1] == ["6"]) for o in r.others), "Look at the number in the if line."),
    "r3": ("Pip's pal says how many after every single jump!", 'jumps = randint(2, 5)\nfor i in range(jumps):\n    jump()\n    say(f"{jumps} lucky jumps!")',
           lambda r: all(o.n("say") == 1 and o.log[-1][0] == "say" for o in r.others), "Lines pushed in are inside the loop. Should the say line be inside?"),
    "w2": ("Pip's count stops at 1!", "for i in range(1, 6):\n    say(i)\n    if i = 3:\n        jump()",
           lambda r: r.n("jump") == 1 and _after_three(r), "To ask if two things are the same, Python uses  ==  , two equals signs."),
    "c1": ("Pip's pal walks the wrong way, and the show never ends!", 'while x() < 10:\n    left(1)\nsay("The edge!")',
           lambda r: 10 in _visited(r) and r.log[-1][0] == "say", "Which way is the edge? Look at the line inside the loop."),
    "c2": ("Pip's countdown says 5 again and again and never stops!", 'n = 5\nwhile n > 0:\n    say(n)\nn = n - 1\ncheer()',
           lambda r: _countdown(r) >= 5 and r.n("cheer") == 1, "The line that makes n smaller has to go round with the loop. Is it pushed in?"),
    "k1": ("Pip's pal giggles once at the very start, and never when it's clicked!", 'def on_click():\n    jump()\nsay("Hee hee!")',
           lambda r: len(r.reacts) >= 3 and all(r.did(i, "jump") and r.did(i, "say") for i in range(3)),
           "Only lines pushed in under  def on_click():  wait for a click. Is the say line pushed in?"),
    "k2": ("Pip's show won't even start! Something is wrong near the end.", 'def on_click():\n    say(clicks())\n    if clicks() == 3:\n        cheer()\n    else:\n    jump()',
           lambda r: len(r.reacts) >= 4 and all(r.did(i, "jump") for i in (0, 1, 3)), "Look at the last line. What's under  else:  has to be pushed in."),
    "j1": ("Pip's pal says yum only 2 times, and two snacks are squashed together!", 'snacks = ["cake" "apple", "pie"]\nfor snack in snacks:\n    say("Yum, " + snack)\nsay(len(snacks))',
           lambda r: len(_the_list(r)) >= 3 and _says_each(r), "Look at the list on line 1. Every snack needs a comma after it, except the last."),
    "j2": ("Pip's pal only says hi to Cy!", 'guests = ["Ana"]\nguests.append("Ben")\nguests = ["Cy"]\nfor guest in guests:\n    say("Hi " + guest)\nwave()',
           lambda r: len(_the_list(r)) >= 3 and _says_each(r), "Line 3 makes a brand new list with only Cy on it. Use  .append()  to add to the list instead."),
    "j3": ("Pip's show stops with a message about position 3!", 'moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[3])\nsay("Last: " + moods[-1])',
           lambda r: len(_the_list(r)) >= 2 and _feels(r)[-1:] == _the_list(r)[-1:], "Positions start at 0, so 3 moods are at 0, 1 and 2. Use [-1] for the last one."),
    "s1": ("Pip's pal says 2 every time. The points never add up!", 'for i in range(5):\n    points = 0\n    jump()\n    points += 2\n    say(points)\ncheer()',
           lambda r: _counts_up(r) >= 5, "Where is  points = 0  ? Inside the loop, points starts again from 0 every time round."),
    "s2": ("Pip's pal cheers on a 6, and then jumps too!", 'roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nif roll >= 4:\n    jump()\nelse:\n    feel("sad")',
           lambda r: r.elifs >= 1 and all((o.n("jump") > 0) == (_roll(o) in (4, 5)) for o in r.others),
           "The second if asks its question even after a 6. Make it  elif  , so it only asks when the first answer was no."),
    "s3": ("Pip's show stops: hop has no number!", 'def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop()',
           lambda r: sum(r.own_calls.values()) >= 2 and len({c for c, _ in _hops(r)}) >= 2, "Look at the last line. hop needs a number in its ( ), like  hop(4)"),
    "n1": ("Pip wanted 2 waves each round, but the pal waves only once!", 'for round in range(3):\n    for i in range(1):\n        wave()\n    jump()',
            lambda r: r.n("wave") >= 6 and r.n("jump") >= 3 and r.loop_depth >= 2,
            "The number in range( ) is how many times that loop goes round."),
    "n2": ("Pip's table stops at 3 x 2! Each row is missing its fact with 3.", 'for i in range(1, 4):\n    for j in range(1, 3):\n        say(f"{i} x {j} = {i * j}")',
            lambda r: _table(r) >= 9 and r.loop_depth >= 2,
            "Look at the second range( ). It says how many facts are in each row."),
    "n3": ("Pip's stairs are all the same size! The first should be 1 step, then 2, then 3.", 'for step in range(3):\n    for i in range(2):\n        right(1)\n    jump()',
            lambda r: _stair_runs(r) == [1, 2, 3] and r.log[-1][0] == "jump",
            "Inside range( ), use the stair number, not a 2. Step 0 should go once, step 1 twice."),
    "u1": ("Pip's tune should be C, D, E, but it ends on the wrong note!", 'note("C")\nnote("D")\nnote("D")\ncheer()',
             lambda r: [n for n, _ in _notes(r)][:3] == ["C", "D", "E"] and r.n("cheer") >= 1,
             "Look at line 3. C, D, E: which note is missing?"),
    "u2": ("Pip's loop sings C again and again! It should sing each note on the list.", 'tune = ["C", "C", "G", "G", "A", "A"]\nfor n in tune:\n    note("C")\nnote("G", 2)',
             lambda r: [n for n, _ in _notes(r)] == ["C", "C", "G", "G", "A", "A", "G"],
             'Look at the line pushed in under the for loop. It should sing the note the loop is on.'),
    "u3": ("Pip's beat has a note that isn't real, so the show stops!", 'def beat():\n    note("C")\n    note("rest")\n    note("Q")\nfor i in range(3):\n    beat()\nnote("C", 2)',
             lambda r: [n for n, _ in _notes(r)] == ["C", "rest", "G"] * 3 + ["C"] and _notes(r)[-1] == ("C", 2),
             'Look at line 4. The notes are C, D, E, F, G, A, B, C2 and rest.'),
    "p1": ("Pip wanted the name 3 times, but the pal says it only twice!", 'name = "Luna"\nsay(name * 2)\ncheer()',
           lambda r: bool(_word(r)) and r.said[:1] == [_word(r) * 3] and r.n("say") == 1
           and bool(r.log) and r.log[-1][0] == "cheer",
           "Look at the * line. The number after * is how many times the word is said."),
    "p2": ("Pip's pal says 5, but it jumps only 4 times! Both should match the word.", 'word = "Luna"\nsay(len(word) + 1)\nfor i in range(len(word)):\n    jump()',
           lambda r: bool(_word(r)) and r.said[:1] == [str(len(_word(r)))] and r.n("jump") == len(_word(r)) and r.range_len,
           "Look at the say line. It counts one extra, so it says 5. The word has 4 letters. Make it count just the letters."),
    "p3": ("Pip's show stops: the word has no letter at position 4!", 'word = "Luna"\nsay(word[4])\nfor letter in word:\n    say(letter)\ncheer()',
           lambda r: bool(_word(r)) and r.said[:1] == [_word(r)[0]]
           and r.said[1:1 + len(_word(r))] == list(_word(r)) and bool(r.log) and r.log[-1][0] == "cheer",
           "Positions start at 0. The 4 letters are at 0, 1, 2 and 3. Try the position of the first letter."),
    "g1": ("Pip's double() says the answer instead of handing it back. So say(double(3)) says 'nothing'!", 'def double(n):\n    say(n * 2)\nsay(double(3))\nsay(double(5))',
           lambda r: r.said[:2] == ["6", "10"] and r.return_values >= 1,
           "Look at line 2. say() says the answer, but the def hands nothing back. Use  return  instead of  say()  ."),
    "g2": ("Pip forgot return, so range() gets nothing and the show stops!", 'def jumps_for(word):\n    len(word)\nfor i in range(jumps_for("Pip")):\n    jump()',
           lambda r: r.n("jump") == 3 and "jumps_for" in r.range_funcs and r.return_values >= 1,
           "Look at line 2. len(word) counts the letters, but nothing is handed back. Use  return  ."),
    "g3": ("Pip pushed the last return inside the if. So 2 points gets nothing, and the show stops!", 'def mood_for(points):\n    if points > 5:\n        return "happy"\n        return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))',
           lambda r: [a[0] for n, a in r.log if n == "feel"][:2] == ["happy", "sad"] and r.return_values >= 2,
           'Line 4 is pushed in too far. Move it back out, in line with the if. It should run when the answer is no.'),
    "o1": ("Pip's pal jumps for every number!", 'for n in range(1, 10):\n    if n > 3 or n < 7:\n        say(n)\n        jump()',
           lambda r: r.said[:3] == ["4", "5", "6"] and "3" not in r.said and r.ands >= 1,
           "Look at line 2.  or  says yes if just one is true. Use  and  so both have to be true."),
    "o2": ('Pip wrote  or "dog"  with no question, so the show stops!', 'for animal in ["cat", "fish", "dog", "frog"]:\n    if animal == "cat" or "dog":\n        say(animal + " can run!")',
           lambda r: r.said[:2] == ["cat can run!", "dog can run!"] and "fish can run!" not in r.said and r.ors >= 1,
           'Look at line 2. Each side of or needs a whole question:  animal == "dog"'),
    "o3": ("Pip's pal only feels sad!", 'for mood in ["happy", "sad", "cool"]:\n    if mood == "sad":\n        feel(mood)\n        dance()',
           lambda r: _feels(r)[:2] == ["happy", "cool"] and "sad" not in _feels(r) and r.not_sames >= 1,
           "Look at line 2.  ==  means the same. Use  !=  for NOT the same."),
    "f1": ("Pip left the quotes off a fact name, so the show stops!", 'card = {"kind": "puppy", name: "Rex"}\npet(card["kind"])\nsay("Hi, " + card["name"] + "!")',
           lambda r: _pets_on(r)[:1] == ["puppy"] and "Hi, Rex!" in r.said and r.card_reads >= 2,
           'Look at line 1. Every fact name needs quotes, like  "kind"  .'),
    "f2": ("Pip changed the whole card, not one fact, so the show stops!", 'card = {"mood": "happy"}\nfeel(card["mood"])\ncard = "silly"\nfeel(card["mood"])',
           lambda r: _feels(r)[:2] == ["happy", "silly"] and r.card_sets >= 1,
           'Look at line 3. To change one fact, write  card["mood"] = "silly"  .'),
    "f3": ("Pip put quotes round sky, so the card looks for a fact called sky!", 'moods = {"sun": "happy", "rain": "sad"}\nfor sky in ["sun", "rain"]:\n    say(sky)\n    feel(moods["sky"])',
           lambda r: _feels(r)[:2] == ["happy", "sad"] and r.card_lookups >= 1,
           "Look at line 4. Take the quotes off sky, so it uses the loop's sky."),
    "z1": ("Pip's pal says lots of numbers, not just the biggest!", 'scores = [3, 9, 4]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\n    say(best)',
           lambda r: r.said == ["9"] and bool(r.keeps),
           "Look at line 6.  say(best)  is pushed in, so it runs every time round. Move it back out."),
    "z2": ("Pip's list only ever has one score in it!", 'scores = [3, 9, 4, 7]\nbig = []\nfor s in scores:\n    if s > 5:\n        big = [s]\nsay(big)',
           lambda r: r.said == ["[9, 7]"] and bool(r.filters),
           "Look at line 5.  big = [s]  makes a new list each time. Use  big.append(s)  to add to it."),
    "z3": ("Pip's loop never remembers the cat, so the show stops!", 'pets = ["dog", "fish", "cat"]\nfound = False\nfor p in pets:\n    if p == "cat":\n        found == True\nif found:\n    cheer()',
           lambda r: r.n("cheer") == 1 and bool(r.flags & r.after_ifs),
           "Look at line 5.  ==  asks a question. Use one  =  to keep True in found."),
    "y1": ("Pip put quotes round key, so the card looks for a fact called key!", 'card = {"kind": "kitten", "trick": "spin"}\nfor key in card:\n    say(key + " is " + card["key"])',
           lambda r: r.said[:2] == ["kind is kitten", "trick is spin"] and r.card_lookups >= 1,
           "Look at line 3. Take the quotes off key, so it uses the loop's key."),
    "y2": ("Pip's votes never go past 1!", 'votes = {"cake": 0, "pie": 0}\nfor snack in ["cake", "pie", "cake"]:\n    votes[snack] = 1\nsay(votes["cake"])\nsay(votes["pie"])',
           lambda r: r.said[:2] == ["2", "1"] and r.card_counts >= 1,
           "Look at line 3.  = 1  sets it to 1 every time. Use  += 1  to add one."),
    "y3": ("Pip's pal says the scores, not the names!", 'scores = {"Ana": 3, "Ben": 7, "Cy": 5}\nfor name in scores:\n    if scores[name] > 4:\n        say(scores[name])\n        cheer()',
           lambda r: r.said == ["Ben", "Cy"] and r.lookup_ifs >= 1,
           "Look at line 4.  scores[name]  is the score. To say who it is, use  say(name)  ."),
    "q1": ("Pip's pal never cheers, but the cat is right there!", 'pets = ["dog", "fish", "cat"]\nif "cat" in "pets":\n    cheer()\nif "frog" in pets:\n    jump()',
           lambda r: r.n("cheer") == 1 and r.n("jump") == 0 and r.ins >= 2,
           'Look at line 2.  "pets"  in quotes is only the word pets. Take the quotes off to look in the list.'),
    "q2": ("Pip's pal says broccoli, and the loop stops too late!", 'snacks = ["cake", "pie", "broccoli", "jelly"]\nfor s in snacks:\n    if s == "jelly":\n        break\n    say(s)\nsay("Yuck!")',
           lambda r: r.said == ["cake", "pie", "Yuck!"] and r.breaks >= 1,
           "Look at line 3. The loop should stop at the yucky snack, broccoli."),
    "q3": ("Pip's pal never gets to 10!", 'for n in range(2, 10, 2):\n    say(n)\n    jump()\ncheer()',
           lambda r: r.said[:5] == ["2", "4", "6", "8", "10"] and r.range_steps >= 1,
           "Look at line 1. range stops before the middle number, so 10 never comes. Make it 11."),
    "i1": ("Pip's team has no cards in it, so the show stops!", 'ana = {"name": "Ana", "pet": "cat"}\nben = {"name": "Ben", "pet": "dog"}\nteam = ["ana", "ben"]\nfor buddy in team:\n    say(buddy["name"] + " has a " + buddy["pet"])',
           lambda r: r.said[:2] == ["Ana has a cat", "Ben has a dog"] and r.card_lists >= 1,
           'Look at line 3.  "ana"  in quotes is only a word. Take the quotes off to put the cards in.'),
    "i2": ("Pip's total is only Ben's stars!", 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 5}\ntotal = 0\nfor buddy in [ana, ben]:\n    total = buddy["stars"]\nsay(total)',
           lambda r: r.said == ["8"] and r.card_adds >= 1,
           "Look at line 5.  =  keeps only this card's stars. Use  +=  to add them."),
    "i3": ("Pip's pal picks the friend with the fewest stars!", 'ana = {"name": "Ana", "stars": 3}\nben = {"name": "Ben", "stars": 7}\ncy = {"name": "Cy", "stars": 5}\ntop = ana\nfor buddy in [ana, ben, cy]:\n    if buddy["stars"] < top["stars"]:\n        top = buddy\nsay(top["name"])',
           lambda r: r.said == ["Ben"] and bool(r.keeps),
           "Look at line 6.  <  looks for fewer stars. Use  >  for more."),
    "x1": ("Pip's pal says lots of snacks, not just the winner!", 'votes = {"cake": 0, "pie": 0, "jelly": 0}\nfor v in ["cake", "pie", "cake", "jelly", "cake"]:\n    votes[v] += 1\nbest = "cake"\nfor snack in votes:\n    if votes[snack] > votes[best]:\n        best = snack\n    say(best)',
           lambda r: r.said == ["cake"] and bool(r.keeps),
           "Look at the last line.  say(best)  is pushed in, so it runs every time round. Move it back out."),
    "x2": ("Pip's pal finds no vowels in banana!", 'word = "banana"\ncount = 0\nfor letter in word:\n    if letter == "aeiou":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()',
           lambda r: r.said[:1] == ["3"] and r.n("jump") == 3 and r.ins >= 1,
           'Look at line 4.  ==  asks if the letter is all of "aeiou". Use  in  to ask if it is one of them.'),
    "x3": ("Pip gave mood_for the name, not the stars, so the show stops!", 'def mood_for(n):\n    if n > 4:\n        return "happy"\n    return "sad"\nana = {"name": "Ana", "stars": 6}\nben = {"name": "Ben", "stars": 2}\nfor buddy in [ana, ben]:\n    say(buddy["name"])\n    feel(mood_for(buddy["name"]))',
           lambda r: _feels(r)[:2] == ["happy", "sad"] and r.return_values >= 2,
           'Look at the last line. mood_for needs the stars:  buddy["stars"]  .'),
    "wt1": ("Pip's pal still loves cats!", 'line = "I love cats"\nline.replace("cats", "dogs")\nsay(line)',
            lambda r: r.said == ["I love dogs"],
            "Look at line 2. .replace() makes new words, but they're not kept. Write  line = line.replace(...)  ."),
    "wt2": ("Pip's pal says one letter at a time!", 'words = "red blue green"\nfor w in words:\n    say(w)\n    jump()',
            lambda r: r.said == ["red", "blue", "green"] and r.n("jump") == 3,
            "Look at line 1. Without  .split()  the loop goes letter by letter."),
    "wt3": ("Pip's pal counts letters, not words!", 'sentence = "my pal can dance"\nwords = sentence.split()\nsay(len(sentence))\nfor i in range(len(words)):\n    spin()',
            lambda r: r.said[:1] == ["4"] and r.n("spin") == 4,
            "Look at line 3. Count the words list, not the sentence."),
    "hp1": ("Pip's pal says the whole list, not the total!", 'scores = [3, 5, 2]\ntotal = sum(scores)\nsay(scores)\ncheer()',
            lambda r: r.said[:1] == ["10"],
            "Look at line 3. Say the total."),
    "hp2": ("Pip's friends aren't in order!", 'names = ["Mia", "Ben", "Ana"]\nfor n in names:\n    say(n)\n    wave()',
            lambda r: r.said == ["Ana", "Ben", "Mia"] and r.calls["sorted"] >= 1,
            "Look at line 2. Go through  sorted(names)  ."),
    "hp3": ("Pip's pal jumps far too many times!", 'scores = [4, 9, 2, 7]\nsay(max(scores))\nsay(min(scores))\nfor i in range(max(scores)):\n    jump()',
            lambda r: r.n("jump") == 2,
            "Look at line 4. Jump as many times as the smallest score."),
    "df1": ("Pip's def has no default, so the show stops!", 'def wave_hi(times):\n    for i in range(times):\n        wave()\nwave_hi()\nwave_hi(4)',
            lambda r: r.n("wave") == 6 and r.defaults >= 1,
            "Look at line 1. Give times a default:  times=2"),
    "df2": ("Python says no to Pip's def line!", 'def greet(word="Hi", name):\n    say(f"{word}, {name}!")\ngreet("Ana")\ngreet("Ben", "Hello")',
            lambda r: r.said[:2] == ["Hi, Ana!", "Hello, Ben!"],
            "Look at line 1. Put the one with a default last, after name."),
    "df3": ("Pip's pal never feels silly!", 'def cheer_up(mood="happy"):\n    feel("happy")\n    cheer()\ncheer_up()\ncheer_up("silly")',
            lambda r: _feel_list(r)[:2] == ["happy", "silly"],
            "Look at line 2. Use the mood it was given:  feel(mood)"),
    "gr1": ("Pip's pal never jumps!", 'grid = [[1, 0, 1], [0, 1, 0]]\nfor row in grid:\n    for spot in grid:\n        if spot == 1:\n            jump()\n        else:\n            wave()',
            lambda r: (r.n("jump"), r.n("wave")) == (3, 3),
            "Look at line 3. Go through the spots in this row:  for spot in row:"),
    "gr2": ("Pip's show stops on the first square!", 'grid = [["cat", "dog"], ["fish", "bird"]]\nsay(grid[0][2])\nsay(grid[1][0])',
            lambda r: r.said[:2] == ["dog", "fish"],
            "Look at line 2. A row of 2 has positions 0 and 1."),
    "gr3": ("Pip's pal counts the empty squares!", 'sky = [[0, 1, 0], [1, 1, 0], [0, 0, 1]]\ncount = 0\nfor row in sky:\n    for spot in row:\n        if spot == 0:\n            count += 1\nsay(count)\nstars()',
            lambda r: r.said[:1] == ["4"],
            "Look at line 5. A star is a 1. Count those."),
    "op1": ("Pip's show stops with a mistake!", 'word = "seven"\ntry:\n    n = int(word)\n    say(n)\nexcept KeyError:\n    say("That is not a number!")',
            lambda r: r.said == ["That is not a number!"],
            "Look at line 5. int() of words is a ValueError, not a KeyError."),
    "op2": ("Pip's show stops right away!", 'for t in ["3", "two", "2"]:\n    try:\n        for i in range(t):\n            jump()\n    except ValueError:\n        say("Oops: " + t)',
            lambda r: r.n("jump") == 5,
            'Look at line 3. t is a word, like "3". Turn it into a number first with int().'),
    "op3": ("Pip's show stops at the end!", 'dog = {"name": "Rex"}\ntry:\n    say(dog["age"])\nexcept KeyError:\n    say("No age yet")\n    dog["name"] = 3\nsay(dog["age"])',
            lambda r: r.said == ["No age yet", "3"],
            "Look at line 6. It changes the card's name. Give the card an age instead."),
    "gl1": ("Pip's loop never stops!", 'n = 0\nwhile True:\n    jump()\n    n -= 1\n    if n == 3:\n        break\ncheer()',
            lambda r: r.n("jump") == 3,
            "Look at line 4. n goes down, so it's never 3. Make it go up."),
    "gl2": ("Pip's pal rolls for ever!", 'while True:\n    roll = randint(1, 6)\n    say(roll)\n    if roll == 7:\n        break\ncheer()',
            lambda r: bool(r.said) and r.said[-1] == "6",
            "Look at line 4. A dice only goes up to 6."),
    "gl3": ("Pip's game ends after one go!", 'points = 0\nwhile True:\n    points += randint(1, 3)\n    jump()\n    if points >= 1:\n        break\nsay(points)',
            lambda r: len(r.said) == 1 and r.said[0].isdigit() and int(r.said[0]) >= 10,
            "Look at line 5. The game is won at 10, not 1."),
    "cl1": ("Pip's pet forgets its name!", 'class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hello(self):\n        say(f"Hi, I am {name}!")\nrex = Pet("Rex")\nrex.hello()',
            lambda r: r.said == ["Hi, I am Rex!"],
            "Look at line 5. In hello(), the name is kept in  self.name  ."),
    "cl2": ("Both of Pip's pals are called Ana!", 'class Pal:\n    def __init__(self, name):\n        self.name = "Ana"\n    def hello(self):\n        say(self.name)\n        wave()\nana = Pal("Ana")\nben = Pal("Ben")\nfor p in [ana, ben]:\n    p.hello()',
            lambda r: r.said == ["Ana", "Ben"],
            "Look at line 3. Keep the name it was given:  self.name = name"),
    "cl3": ("Pip's score is always 0!", 'class Score:\n    def __init__(self):\n        self.points = 0\n    def add(self, n):\n        points = self.points + n\n        jump()\ns = Score()\ns.add(2)\ns.add(5)\nsay(s.points)',
            lambda r: r.said == ["7"],
            "Look at line 5. Change the thing's own points:  self.points += n"),
    "pp1": ("Pip's pal counts every word!", 'words = "cat dog cat bird cat".split()\ncount = 0\nfor w in words:\n    if w == "cat":\n    count += 1\nsay(count)\nfor i in range(count):\n    jump()',
            lambda r: r.said[-1:] == ["3"] and r.n("jump") == 3,
            "Look at line 5.  count += 1  should only happen for a cat: push it in under the if."),
    "pp2": ("Pip's pets all hop once!", 'class Pet:\n    def __init__(self, name, hops):\n        self.name = name\n        self.hops = hops\n    def show(self):\n        say(self.name)\n        for i in range(1):\n            jump()\npets = [Pet("Rex", 2), Pet("Tom", 1)]\nfor p in pets:\n    p.show()',
            lambda r: r.said == ["Rex", "Tom"] and r.n("jump") == 3,
            "Look at line 7. Hop as many times as this pet's own hops:  range(self.hops)"),
    "pp3": ("Pip's adder stops at x!", 'total = 0\nfor t in ["4", "x", "3"]:\n    try:\n        total += int(t)\n    except KeyError:\n        say("Skip " + t)\nsay(total)',
            lambda r: r.said == ["Skip x", "7"],
            "Look at line 5. int() of a word is a ValueError."),
}
for _lv in LEVELS:
    _lv["remix"] = REMIXES[_lv["key"]]
    _lv["guess"] = GUESSES.get(_lv["key"])
    _lv["fix"] = FIXES.get(_lv["key"])

# 🎬 Free stage: after My Move, a stage with no stars and no rules, where a student makes any
# show they like with every command they've learned, plus stage toys no mission teaches.
FREE_AFTER = "m1"
SCENE_STARS = {"wedding": 20, "snowy": 30, "candy": 40, "space": 50, "castle": 60}     # places that open with stars


def free_setup(stars):
    """The Free stage knows how many stars a student has, so scene() can open places with them."""
    def setup(show):
        show.stars = stars
    return setup
STAGE_TOYS = ("scene", "sound", "note", "rain", "snow", "friend", "friend_say", "friend_jump", "bye", "hide", "appear", "pet", "pet_trick")
FREE = {"key": "free", "name": "Free stage", "chapter": None,
        "pip": "The stage is all yours! No stars and no rules: make any show you'd like to watch. "
               "Try the stage toys:  scene(\"beach\")  for a new place,  note(\"C\")  to sing, and  friend(\"cat\")  for a friend, or  pet(\"puppy\")  for a pet. All words says what each one does.",
        "job": "Make any show you like.", "goals": [], "hints": [], "coach": [], "adds": list(STAGE_TOYS)}

# 💡 Give me an idea: small shows to start from, all runnable on the Free stage as soon as
# it opens. They use the commands and stage toys open at My Move, plus Python the page
# already runs; the later ones add a loop in a loop, words and return, and still work for a
# student who has just finished My Move.
FREE_IDEAS = [
    ("A day at the beach", 'scene("beach")\nsay("Time to swim!")\nfor i in range(3):\n    jump()\nsound("yay")\nfeel("happy")'),
    ("A friend comes to play", 'friend("cat")\nfriend_say("Can I play?")\nsay("Yes! Let\'s dance!")\ndance()\nfriend_jump()\nhearts()'),
    ("Walk the dog", 'pet("puppy")\nsay("Come on, Buddy!")\nright(3)\npet_trick("fetch")\nsay("Good dog!")\npet_trick("love")\nhearts()'),
    ("A magic trick", 'say("Watch this!")\nsound("drum")\nhide()\nwait(1)\nappear()\nsound("tada")\nconfetti()'),
    ("Snow day", 'scene("park")\nsnow()\nsay("Brrr! It\'s cold!")\nfeel("surprised")\nfor i in range(2):\n    spin()\ndance()'),
    ("A starry night", 'scene("night")\nsay("Look at the stars!")\nfor i in range(3):\n    jump()\nstars()\nfeel("happy")'),
    ("Walk with the arrow keys", 'say("Press the arrow keys!")\ndef on_key(key):\n    if key == "left":\n        left(1)\n    if key == "right":\n        right(1)\n    if key == "space":\n        jump()'),
    ("A rainy day", 'scene("park")\nrain()\nfeel("sad")\nsay("Oh no, rain!")\nwait(1)\nfeel("happy")\nsay("I love puddles!")\ndance()'),
    ("Sing Twinkle Twinkle", 'tune = ["C", "C", "G", "G", "A", "A", "G", "F", "F", "E", "E", "D", "D"]\nfor n in tune:\n    note(n)\nnote("C", 2)'),
    ("Robot dance party", 'say("Beep boop! Dance time!")\nfor party in range(2):\n    for step in range(3):\n        jump()\n        spin()\n    cheer()\nconfetti()'),
    ("Spell my name", 'name = "Luna"\nsay("Watch me spell my name!")\nfor letter in name:\n    say(letter)\n    jump()\ncheer()'),
    ("Ode to Joy", 'tune = ["E", "E", "F", "G", "G", "F", "E", "D", "C", "C", "D", "E", "E", "D"]\nfor n in tune:\n    note(n)\nnote("D", 4)\ncheer()'),
    ("Drum beat", 'def beat():\n    note("C")\n    note("C")\n    note("rest")\n    jump()\nsay("Boom boom!")\nfor i in range(3):\n    beat()\ncheer()'),
    ("Count the stars", 'def count_stars():\n    return 4\nsay("Let\'s count the stars!")\nsay(count_stars())\nfor i in range(count_stars()):\n    stars()'),
    ("Picnic with a friend", 'scene("park")\nfriend("bunny")\nfriend_say("I brought cake!")\nsay("Yum! Let\'s dance!")\nfor i in range(2):\n    friend_jump()\nfor n in ["C", "E", "G"]:\n    note(n)\nnote("C2", 2)\ncheer()'),
    ("My pet's card", 'card = {"kind": "bunny", "trick": "hop"}\npet(card["kind"])\nsay("Meet my " + card["kind"] + "!")\nfor i in range(3):\n    pet_trick(card["trick"])\nhearts()'),
    ("Class vote", 'votes = {"cake": 0, "pie": 0}\nfor v in ["pie", "cake", "pie", "pie"]:\n    votes[v] += 1\nsay("Pie wins!")\nfor i in range(votes["pie"]):\n    jump()\ncheer()'),
]


def free_commands(upto):
    """What works on the Free stage: every command learned up to this mission, and the stage toys."""
    return tuple(dict.fromkeys(commands_for(upto) + STAGE_TOYS))


# 🥚 Finishing every third chapter gives an egg (spotty from the 9th chapter), and the very last one a golden egg.
CHAPTER_EGGS = {ch["key"]: ("golden" if i == len(CHAPTERS) - 1 else "spotty" if i >= 8 else "egg")
                for i, ch in enumerate(CHAPTERS) if i % 3 == 2 or i == len(CHAPTERS) - 1}
LEVEL_ORDER = [lv["key"] for lv in LEVELS]
LEVEL_BY_KEY = {lv["key"]: lv for lv in LEVELS}
# 👗 The Dress Up missions went in between My Move and Encore! after some students
# had already saved progress. The server uses these to keep old saves open.
DRESS_KEYS = ("d1", "d2", "d3")
PET_KEYS = ("e1", "e2", "e3")      # 🐾 Pet Tricks went in after Dress Up (Nov 20)
REMIX_COINS = 15           # once per mission, for doing its Your turn
GUESS_COINS = 5            # for a right first guess on a mission
FIX_COINS = 15             # once per mission, for fixing Pip's bug
MASTER_COINS = 20          # 💎 a mission mastered: 3 stars, its Your turn and its Fix it
MASTER_BADGE = 5           # mastered missions for the 💎 Code Master trophy
# 💻 Lines of code a student has written in missions (counted on each first finish, at most
# LINES_MAX for one mission). Passing one of these is a big moment.
LINES_MILESTONES = (10, 25, 50, 100, 200, 300, 500, 750, 1000)
LINES_MAX = 30
LINES_BADGE = 100


def code_lines(code):
    """How many lines of real code: not blank, not only a # note."""
    return min(LINES_MAX, sum(1 for line in str(code).split("\n") if line.strip() and not line.strip().startswith("#")))

# 🪜 Easing in: the guide takes its help away one step at a time, for each kind of line (the same
# commands, Python words and pushed-in depth; any words, numbers and names).
#   0  🖐 one key at a time: a kind of line the student hasn't typed before
#   1  👀 look and type: the whole line is shown, and they type it themselves
#   2  ✏️ fill the gaps: each command and Python word shows only its first letter
#   3  🧠 from memory: only the words and numbers it needs are shown
# A line typed without extra help goes up a step in the next mission, one that needed help stays,
# and one that went back to the keys goes down. The page gives more help by itself after a miss or
# two. Each line pays as many coins as the step it was typed at, on the mission's first finish.
# A mission's new idea is never a kind they've typed, so the guide still walks them through it.
# Lines with an f-string always get the keys.
EASE_TOP = 3
MEMORY_KEYWORDS = ("for", "in", "if", "elif", "else", "while", "def", "return", "and", "or", "not",
                   "True", "False", "break", "range")
_SHAPE_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|\d+|[A-Za-z_]\w*|\S')


@functools.lru_cache(None)       # only ever a mission's guide lines, and asked for on every run
def line_shape(line):
    """A guide line with its words, numbers and names blanked out, or None if it can't be one."""
    if re.search(r'\bf["\']', line):
        return None
    keep = set(EVERYTHING) | set(HELPERS) | set(MEMORY_KEYWORDS)
    out = []
    for t in _SHAPE_TOKEN.findall(line.strip()):
        if t[0] in "\"'":
            out.append("S")
        elif t[0].isdigit():
            out.append("N")
        elif t[0].isalpha() or t[0] == "_":
            out.append(t if t in keep else "V")
        else:
            out.append(t)
    return f"{(len(line) - len(line.lstrip(' '))) // 4}|{' '.join(out)}"


def ease_steps(key, finished, ease):
    """The step (0 to EASE_TOP) each line of a mission's guide starts at. `ease` is {kind of line: step}."""
    seen = Counter(shape for k in set(finished) if k != key and k in LEVEL_BY_KEY
                   for shape in {line_shape(c[0]) for c in LEVEL_BY_KEY[k]["coach"]})
    out, here = [], set()
    for line, _ in LEVEL_BY_KEY[key]["coach"]:
        shape = line_shape(line)
        if not shape:
            out.append(0)
        elif shape in seen:
            # No step kept for it yet (finished before steps were kept): a step off for every 3 missions it was in.
            out.append(ease.get(shape, min(EASE_TOP, 1 + seen[shape] // 3)))
        else:
            out.append(1 if seen and shape in here else 0)      # its second time in this mission: never in the very first
        here.add(shape)
    return out


def ease_clean(steps, eased):
    """What the page says each line was typed at: None, or 0 to the step the line started at."""
    if not isinstance(eased, list):
        return [None] * len(steps)
    return [done if type(done) is int and 0 <= done <= step and step else None
            for step, done in zip(steps, eased[:len(steps)] + [None] * len(steps))]


def ease_after(key, steps, eased, ease):
    """Move each kind of line this run typed up, down, or leave it. `eased` is from ease_clean."""
    runs = {}
    for (line, _), step, done in zip(LEVEL_BY_KEY[key]["coach"], steps, eased):
        if done is not None:
            runs.setdefault(line_shape(line), []).append((step, done))
    for shape, tries in runs.items():
        step = tries[0][0]
        if any(done == 0 for _, done in tries):
            ease[shape] = max(1, step - 1)
        elif all(done == start for start, done in tries):
            ease[shape] = min(EASE_TOP, step + 1)
        else:
            ease[shape] = step


def fix_lines(key):
    """Fix it's last bit of help: the bug's line (from 1), and the line that fixes it, or the whole code if one line won't do."""
    bad, good, lines = FIXES[key][1].split("\n"), LEVEL_BY_KEY[key]["reference"].split("\n"), quiz_bug_lines(key)
    if not lines:
        return None
    at, answer = lines[0], LEVEL_BY_KEY[key]["reference"]
    if len(lines) == 1 and len(bad) == len(good):
        bad[at] = good[at]
        if run_level(LEVEL_BY_KEY[key], "\n".join(bad), PIP).get("fix"):
            answer = good[at]
    return {"line": at + 1, "answer": answer}


# 🔮 Pip's Quiz: once a day, quick questions about code from missions the student has
# finished. Reading code and saying what it does, and finding a bug by reading, are
# what the guide can't do for them. Two "what will it do?" (from GUESSES, each checked
# against a real run) and one "which line has the bug?" (from FIXES: the bug is the line
# that differs from the guide's code). Each is answered once; right answers pay coding coins.
QUIZ_GUESSES = 2
QUIZ_BUGS = 1
QUIZ_AFTER = 3             # missions finished before there's a quiz
QUIZ_COINS = 5             # each right answer
QUIZ_ALL = 10              # and all of them right


# Where the guide's code differs from Pip's on a line that isn't the bug: v2's  jumps = 7  is what
# Pip wanted (the bug is range(4)), and s1's  for  line only moved because  points = 0  went inside it.
QUIZ_BUG_LINES = {"v2": [1], "s1": [1]}


def quiz_bug_lines(key):
    """The line numbers (from 0) where Pip's buggy code for a mission differs from the guide's."""
    if key in QUIZ_BUG_LINES:
        return QUIZ_BUG_LINES[key]
    bad, good = FIXES[key][1].split("\n"), LEVEL_BY_KEY[key]["reference"].split("\n")
    return [i for i, (a, b) in enumerate(zip(bad, good)) if a != b]


def quiz_pick(finished, rng):
    """Today's questions for a student, as [kind, mission] pairs, or [] if too few are finished."""
    done = [k for k in LEVEL_ORDER if k in set(finished)]
    if len(done) < QUIZ_AFTER:
        return []
    guesses = rng.sample([k for k in done if k in GUESSES], min(QUIZ_GUESSES, sum(k in GUESSES for k in done)))
    bugs = [k for k in done if k in FIXES and quiz_bug_lines(k)]
    bugs = rng.sample([k for k in bugs if k not in guesses] or bugs, min(QUIZ_BUGS, len(bugs)))
    return [["guess", k] for k in guesses] + [["bug", k] for k in bugs]


def quiz_question(kind, key):
    """What the page shows for one question (never the answer)."""
    lv = LEVEL_BY_KEY[key]
    if kind == "guess":
        ask, choices, _ = GUESSES[key]
        return {"kind": kind, "name": lv["name"], "code": lv["reference"], "ask": ask, "choices": choices}
    return {"kind": kind, "name": lv["name"], "code": FIXES[key][1], "ask": FIXES[key][0], "job": lv["job"]}


def quiz_check(kind, key, choice):
    """(right?, the right answer, a few words on why)."""
    if kind == "guess":
        ask, choices, right = GUESSES[key]
        return choice == right, right, f"It's: {choices[right]}"
    lines = quiz_bug_lines(key)
    return choice in lines, lines, FIXES[key][3]


# 🔮 Pip's check: after every CHECK_EVERY missions, the next mission opens after a short check
# with the same kinds of questions as the quiz: one "what will it do?" and one "which line has
# the bug?" from the missions just done, and one "what will it do?" from an earlier mission, so
# old ideas come back. Nobody can fail it: a wrong pick gets a hint and another go. Coins are
# for right first time.
CHECK_EVERY = 3
CHECK_GUESS_HINT = "Not yet! Read it again, one line at a time. Then pick again."


def check_gate(i):
    """Whether the mission at this place in LEVEL_ORDER opens after a check."""
    return 0 < i < len(LEVEL_ORDER) and i % CHECK_EVERY == 0 and bool(check_pick(LEVEL_ORDER[i], random.Random(0)))


def check_pick(unlock, rng):
    """The check before mission `unlock`, as [kind, mission] pairs: a guess and a bug from the
    missions just before it, then a guess from an earlier one (or the block's other guess)."""
    g = LEVEL_ORDER.index(unlock)
    block, before = LEVEL_ORDER[max(0, g - CHECK_EVERY):g], LEVEL_ORDER[:max(0, g - CHECK_EVERY)]
    guesses = [k for k in block if k in GUESSES]
    bugs = [k for k in block if k in FIXES and quiz_bug_lines(k)]
    out = []
    if guesses:
        out.append(["guess", rng.choice(guesses)])
    if bugs:
        out.append(["bug", rng.choice([k for k in bugs if ["guess", k] not in out] or bugs)])
    older = [k for k in before if k in GUESSES] or [k for k in guesses if ["guess", k] not in out]
    if older and out:
        out.append(["guess", rng.choice(older)])
    return out


def _in_order(r, first, then):
    """True if `first` is in the log and `then` comes after it."""
    return first in r.log and then in r.log[r.log.index(first) + 1:]


def _after_three(r):
    """True if the first jump comes right after saying 3."""
    return _after_number(r, "3")


def _after_number(r, number):
    """True if the first jump comes right after saying this number."""
    was = None
    for name, args in r.log:
        if name == "jump":
            return was == number
        if name == "say" and args:
            was = str(args[0])
    return False


def _moods(r):
    """Every feeling a run picked, over all the runs."""
    return {args[0] for o in r.others for name, args in o.log if name == "feel" and args}


def _click_moves(r, i):
    """How many things the pal did after click number i (0 is the first)."""
    return sum(1 for name, _ in r.reacts[i] if name in MOVE_ACTIONS) if i < len(r.reacts) else 0


def _click_name_slip(r):
    """A def that's nearly on_click (onclick, On_click, on_clicked) gets named."""
    near = [d for d in r.defs if d.lower().replace("_", "") in ("onclick", "onclicked", "onclicks", "clicked", "click")]
    return f"Nothing happens when I click your pal. Did you mean  def on_click():  instead of  def {near[0]}():  ? It has to be spelled just like that." if near else None


def _countdown(r):
    """The number a countdown to 1 started from, at the end of what the pal said, or 0."""
    nums = [int(s) for s in r.said if s.lstrip("-").isdigit()]
    if not nums or nums[-1] != 1:
        return 0
    i = len(nums) - 1
    while i > 0 and nums[i - 1] == nums[i] + 1:
        i -= 1
    return nums[i]


def _click_said(r, i, words):
    return i < len(r.reacts) and any(name == "say" and args and str(args[0]) == str(words) for name, args in r.reacts[i])


def _the_list(r):
    """The longest list the program kept in a variable, or []."""
    lists = [v for v in r.values.values() if isinstance(v, list)]
    return max(lists, key=len) if lists else []


def _notes(r):
    """The notes the pal sang, in order, as (note, beats) pairs, like [("C", 1), ("E", 2)]."""
    return r.notes


def _word(r):
    """The longest word the program kept in a variable, or ""."""
    words = [v for v in r.values.values() if isinstance(v, str)]
    return max(words, key=len) if words else ""


def _says_each(r):
    """True if the pal said every thing on the list (inside its words)."""
    items = _the_list(r)
    return bool(items) and all(any(str(x) in s for s in r.said) for x in items)


def _loop_numbers(r):
    """🔍 The whole numbers in the list the loop goes through, like scores = [3, 9, 4]."""
    for name in r.loops_over:
        held = r.values.get(name)
        if isinstance(held, list) and held and all(isinstance(v, int) and not isinstance(v, bool) for v in held):
            return held
    return []


def _feels(r):
    return [args[0] for name, args in r.log if name == "feel" and args]


def _before_stop(r):
    """⏩ The snacks before broccoli, when there's something after it for break to skip; else None."""
    items = _the_list(r)
    if "broccoli" not in items or items.index("broccoli") == len(items) - 1:
        return None
    return [str(s) for s in items[:items.index("broccoli")]]


def _star_total(r):
    """👥 All the stars on the cards the loop goes through, or None."""
    stars = [c.get("stars") for c in r.team]
    return sum(stars) if len(stars) >= 2 and all(type(s) is int for s in stars) else None


def _top_name(r):
    """👥 The name on the card with the most stars (the first, if two tie), or None."""
    if len(r.team) < 3 or not all(type(c.get("stars")) is int for c in r.team):
        return None
    return str(max(r.team, key=lambda c: c["stars"]).get("name"))


def _winner(r):
    """🏁 The snack with the most votes on the counted card (the first, if two tie), or None."""
    cards = [v for v in r.values.values() if isinstance(v, dict) and len(v) >= 2
             and all(type(n) is int for n in v.values()) and sum(v.values()) >= 3]
    return max(cards[0], key=cards[0].get) if cards else None


def _vowels(r):
    """🏁 How many a, e, i, o and u letters the word has."""
    return sum(1 for ch in _word(r) if ch in "aeiou")


def _nums(r):
    return [int(s) for s in r.said if s.lstrip("-").isdigit()]


def _table(r):
    """How many different times-table facts the pal said, like "3 x 2 = 6", all correct."""
    facts = set()
    for said in r.said:
        fact = re.fullmatch(r"\s*(\d+)\s*x\s*(\d+)\s*=\s*(\d+)\s*", said)
        if fact and int(fact[1]) * int(fact[2]) == int(fact[3]):
            facts.add((int(fact[1]), int(fact[2])))
    return len(facts)


def _stair_runs(r):
    """How many steps right the pal took before each jump, like [1, 2, 3] for stairs."""
    runs, steps = [], 0
    for name, args in r.log:
        if name in ("right", "left"):
            step = args[0] if args else 1
            steps += step if name == "right" else -step
        elif name == "jump":
            runs.append(steps)
            steps = 0
    return runs


def _counts_up(r):
    """How many numbers the pal said, if they go up by the same step each time, or 0."""
    nums = _nums(r)
    steps = {b - a for a, b in zip(nums, nums[1:])}
    return len(nums) if len(nums) >= 2 and len(steps) == 1 and steps.pop() > 0 else 0


def _roll(o):
    """The dice number a run said first, or 0."""
    return int(o.said[0]) if o.said and o.said[0].isdigit() else 0


def _hops(r):
    """(jumps since the last say, what was said) for every say."""
    out, jumps = [], 0
    for name, args in r.log:
        if name == "jump":
            jumps += 1
        elif name == "say":
            out.append((jumps, args[0] if args else ""))
            jumps = 0
    return out


def _visited(r):
    spot, seen = START, {START}
    for name, args in r.log:
        if name in ("right", "left"):
            step = args[0] if args else 1
            spot = max(0, min(SPOTS - 1, spot + (step if name == "right" else -step)))
            seen.add(spot)
    return seen


# The live room. Words are tapped, not typed, unless the teacher turns typing on.
ROOM_WORDS = {
    "Wedding": ["Here comes the bride!", "Do you promise?", "I do!", "I do too!", "You look beautiful!", "Congratulations!",
                "Let's eat cake!", "Best wedding ever!", "Catch the flowers!"],
    "Happy": ["Hello!", "Hooray!", "I love you!", "Thank you!", "Ha ha ha!", "Wow!", "Yes!", "You're my best friend!"],
    "Hiding": ["Find me!", "Squeak!", "Over here!", "You can't see me!", "Peekaboo!", "I'm a rock!"],
    "Story": ["Look over there!", "Come with me!", "Oh no!", "Help!", "I have an idea!", "Follow me!", "What was that?", "We did it!", "Bye bye!"],
}
ROOM_SAYS = {word for words in ROOM_WORDS.values() for word in words}
ROOM_MOVES = ("wave", "dance", "jump", "cheer", "spin", "nap")
ROOM_RESTS = ("sit", "read")
ROOM_BUDDIES = 3           # how many of a student's other drawings come to the Hang out
ROOM_FX = ("hearts", "stars", "confetti", "petals", "bouquet", "bells", "march", "cake")
LIVE_WORDS_MAX = 60

# ---- Hang out ------------------------------------------------------------------
HANG_AFTER = "a3"          # finishing this mission opens the Hang out
HANG_PLACES = ("park", "wedding", "beach", "night")

# Each mission's first finish opens a box with one of these. "class" ones come
# from the class party meter, for everyone at once.
GIFTS = {
    "party": {"name": "Party hat", "slot": "hat"}, "tophat": {"name": "Top hat", "slot": "hat"},
    "flower": {"name": "Flower", "slot": "hat"}, "bow": {"name": "Big bow", "slot": "hat"},
    "cap": {"name": "Cool cap", "slot": "hat"}, "wizard": {"name": "Wizard hat", "slot": "hat"},
    "shades": {"name": "Cool shades", "slot": "face"}, "heartglasses": {"name": "Heart glasses", "slot": "face"},
    "moustache": {"name": "Silly moustache", "slot": "face"},
    "goldspark": {"name": "Gold sparkles", "slot": "sparkle"}, "heartspark": {"name": "Heart sparkles", "slot": "sparkle"},
    "crown": {"name": "Golden crown", "slot": "hat", "class": True}, "rainbow": {"name": "Rainbow sparkles", "slot": "sparkle", "class": True},
    "bubblehelmet": {"name": "Bubble helmet", "slot": "hat", "class": True},
    # These have a price: they come from the shop, never from a box.
    "beanie": {"name": "Rainbow hat", "slot": "hat", "price": 40}, "bunny": {"name": "Bunny ears", "slot": "hat", "price": 50},
    "catears": {"name": "Cat ears", "slot": "hat", "price": 50}, "pirate": {"name": "Pirate hat", "slot": "hat", "price": 60},
    "halo": {"name": "Halo", "slot": "hat", "price": 80}, "starglasses": {"name": "Star glasses", "slot": "face", "price": 60},
    "icespark": {"name": "Ice sparkles", "slot": "sparkle", "price": 70}, "leafspark": {"name": "Leaf sparkles", "slot": "sparkle", "price": 70},
    "frog": {"name": "Frog hat", "slot": "hat", "price": 55}, "witch": {"name": "Witch hat", "slot": "hat", "price": 60},
    "flowercrown": {"name": "Flower crown", "slot": "hat", "price": 70}, "unicorn": {"name": "Unicorn horn", "slot": "hat", "price": 90},
    "monocle": {"name": "Fancy monocle", "slot": "face", "price": 45}, "heromask": {"name": "Hero mask", "slot": "face", "price": 55},
    "galaxyspark": {"name": "Galaxy sparkles", "slot": "sparkle", "price": 90},
    # More for gift boxes.
    "tiara": {"name": "Tiara", "slot": "hat"}, "chef": {"name": "Chef hat", "slot": "hat"},
    "cowboy": {"name": "Cowboy hat", "slot": "hat"}, "headphones": {"name": "Headphones", "slot": "hat"},
    "roundglasses": {"name": "Round glasses", "slot": "face"}, "clownnose": {"name": "Clown nose", "slot": "face"},
    "blush": {"name": "Rosy cheeks", "slot": "face"},
    "candyspark": {"name": "Candy sparkles", "slot": "sparkle"}, "firespark": {"name": "Fire sparkles", "slot": "sparkle"},
    "propeller": {"name": "Propeller cap", "slot": "hat"}, "bubblespark": {"name": "Bubble sparkles", "slot": "sparkle"},
    "beret": {"name": "Beret", "slot": "hat"}, "pixelshades": {"name": "Pixel shades", "slot": "face"},
    "gradcap": {"name": "Graduation cap", "slot": "hat"}, "viking": {"name": "Viking helmet", "slot": "hat"},
    "sprout": {"name": "Little sprout", "slot": "hat"}, "freckles": {"name": "Freckles", "slot": "face"},
    "codespark": {"name": "Code sparkles", "slot": "sparkle"}, "petalspark": {"name": "Petal sparkles", "slot": "sparkle"},
    "loophat": {"name": "Loop hat", "slot": "hat"}, "spiralhat": {"name": "Spiral hat", "slot": "hat"},
    "loopspark": {"name": "Loop sparkles", "slot": "sparkle"},
    "notehat": {"name": "Music-note hat", "slot": "hat"}, "pianohat": {"name": "Piano hat", "slot": "hat"},
    "notespark": {"name": "Note sparkles", "slot": "sparkle"},
    "wordhat": {"name": "Letter blocks hat", "slot": "hat"}, "bookhat": {"name": "Storybook hat", "slot": "hat"},
    "letterspark": {"name": "Letter sparkles", "slot": "sparkle"},
    "boxhat": {"name": "Gift box hat", "slot": "hat"}, "returnhat": {"name": "Boomerang hat", "slot": "hat"},
    "givespark": {"name": "Give-back sparkles", "slot": "sparkle"},
    "thinkcap": {"name": "Thinking cap", "slot": "hat"}, "bulbhat": {"name": "Light bulb hat", "slot": "hat"},
    "zapspark": {"name": "Zap sparkles", "slot": "sparkle"},
    "cardhat": {"name": "Card crown", "slot": "hat"}, "filehat": {"name": "Index box hat", "slot": "hat"},
    "cardspark": {"name": "Card sparkles", "slot": "sparkle"},
    "detectivehat": {"name": "Detective hat", "slot": "hat"}, "magnifier": {"name": "Magnifying glass", "slot": "face"},
    "findspark": {"name": "Found-it sparkles", "slot": "sparkle"},
    "rockethat": {"name": "Rocket hat", "slot": "hat"}, "speedgoggles": {"name": "Speed goggles", "slot": "face"},
    "zipspark": {"name": "Zoom sparkles", "slot": "sparkle"},
    "captaincap": {"name": "Captain's cap", "slot": "hat"}, "teamband": {"name": "Team face paint", "slot": "face"},
    "teamspark": {"name": "Team sparkles", "slot": "sparkle"},
    "checkcap": {"name": "Checkered cap", "slot": "hat"}, "champshades": {"name": "Champ shades", "slot": "face"},
    "finishspark": {"name": "Finish sparkles", "slot": "sparkle"},
    "abacushat": {"name": "Abacus hat", "slot": "hat"}, "scorehat": {"name": "Scoreboard hat", "slot": "hat"},
    "numberspark": {"name": "Number sparkles", "slot": "sparkle"},
    # The chapters after 🏁 Big Challenge: a hat, a face or hat thing, and sparkles each.
    "abchat": {"name": "Letter tiles hat", "slot": "hat"}, "quotemark": {"name": "Quote marks", "slot": "face"},
    "wordspark": {"name": "Word sparkles", "slot": "sparkle"},
    "baskethat": {"name": "Basket hat", "slot": "hat"}, "helperbadge": {"name": "Helper badge", "slot": "face"},
    "helperspark": {"name": "Helper sparkles", "slot": "sparkle"},
    "knobhat": {"name": "Big knob hat", "slot": "hat"}, "dialglasses": {"name": "Dial glasses", "slot": "face"},
    "dialspark": {"name": "Dial sparkles", "slot": "sparkle"},
    "gridhat": {"name": "Grid hat", "slot": "hat"}, "pixelcheeks": {"name": "Pixel cheeks", "slot": "face"},
    "gridspark": {"name": "Grid sparkles", "slot": "sparkle"},
    "lifering": {"name": "Life ring hat", "slot": "hat"}, "safetygoggles": {"name": "Safety goggles", "slot": "face"},
    "safespark": {"name": "Safe sparkles", "slot": "sparkle"},
    "arcadehat": {"name": "Joystick hat", "slot": "hat"}, "gamevisor": {"name": "Game visor", "slot": "face"},
    "gamespark": {"name": "Game sparkles", "slot": "sparkle"},
    "eggshell": {"name": "Eggshell hat", "slot": "hat"}, "chickbeak": {"name": "Chick beak", "slot": "face"},
    "chickspark": {"name": "Chick sparkles", "slot": "sparkle"},
    "pythoncrown": {"name": "Python crown", "slot": "hat"}, "proshades": {"name": "Pro shades", "slot": "face"},
    "prospark": {"name": "Pro sparkles", "slot": "sparkle"},
    # 👗 Dress Up: three showy things from the new chapter's gift boxes.
    "showhat": {"name": "Show hat", "slot": "hat"}, "diva": {"name": "Diva shades", "slot": "face"},
    "glamspark": {"name": "Glam sparkles", "slot": "sparkle"},
    # 🐾 Pet Tricks: three more for the gift boxes.
    "kittyband": {"name": "Kitty headband", "slot": "hat"}, "pawglasses": {"name": "Paw glasses", "slot": "face"},
    "bonespark": {"name": "Bone sparkles", "slot": "sparkle"},
    # These unlock by themselves when a goal is reached: [what is counted, how many].
    "gemcrown": {"name": "Gem crown", "slot": "hat", "goal": ["gems", 9]},
    "fishhat": {"name": "Fish hat", "slot": "hat", "goal": ["fish", 5]},
    "friendspark": {"name": "Friendship sparkles", "slot": "sparkle", "goal": ["friends", 5]},
    "goldshades": {"name": "Gold shades", "slot": "face", "goal": ["rounds", 10]},
    "dragon": {"name": "Dragon horns", "slot": "hat", "goal": ["stars", 15]},
    "astro": {"name": "Space helmet", "slot": "hat", "goal": ["gems", 21]},
    "superspark": {"name": "Superstar sparkles", "slot": "sparkle", "goal": ["stars", 27]},
    "chestspark": {"name": "Treasure sparkles", "slot": "sparkle", "goal": ["chests", 5]},
    "captain": {"name": "Captain hat", "slot": "hat", "goal": ["chests", 20]},
    # 🫙 For kinds of bug in the Bug jar (pixel_bugs.py).
    "jarhat": {"name": "Bug jar hat", "slot": "hat", "goal": ["bugs", 4]},
    "ladyspark": {"name": "Ladybug sparkles", "slot": "sparkle", "goal": ["bugs", 8]},
    "bugcrown": {"name": "Bug Catcher crown", "slot": "hat", "goal": ["bugs", 11]},      # every kind but the rare 🦠 Mystery Germ
    # 🐾 For hatching different pets.
    "pawspark": {"name": "Paw sparkles", "slot": "sparkle", "goal": ["pets", 3]},
    "puppyears": {"name": "Puppy ears", "slot": "hat", "goal": ["pets", 8]},
    "pawcrown": {"name": "Paw crown", "slot": "hat", "goal": ["pets", 18]},
    # ✨ Fancy: the big things to save up for. 100 coins or more puts them on the shop's Fancy shelf.
    "sunhat": {"name": "Sun hat", "slot": "hat", "price": 100}, "musicspark": {"name": "Music sparkles", "slot": "sparkle", "price": 120},
    "princess": {"name": "Princess hat", "slot": "hat", "price": 120}, "starmask": {"name": "Sparkly mask", "slot": "face", "price": 110},
    "butterflyspark": {"name": "Butterfly sparkles", "slot": "sparkle", "price": 130},
    "diamondtiara": {"name": "Diamond tiara", "slot": "hat", "price": 150}, "royalcrown": {"name": "Royal crown", "slot": "hat", "price": 200},
    # ❄️ Winter: two in the shop, and three goals in the Snow Village.
    "bobble": {"name": "Bobble hat", "slot": "hat", "price": 45}, "earmuffs": {"name": "Fluffy earmuffs", "slot": "hat", "price": 50},
    "santa": {"name": "Santa hat", "slot": "hat", "goal": ["presents", 5]},
    "antlers": {"name": "Reindeer antlers", "slot": "hat", "goal": ["snowballs", 25]},
    "snowspark": {"name": "Snowflake sparkles", "slot": "sparkle", "goal": ["presents", 15]},
}
GIFTS.update(pixel_items.GIFTS)      # 🛹 rides, 🪽 things for the back, and more to wear
FANCY_PRICE = 100          # wearables this dear go on the shop's ✨ Fancy shelf

# ✏️ Wear your own drawing: a copy of one of your drawings, worn as a hat or on the face.
# It's a copy, so changing or deleting the drawing later leaves it as it was.
MY_WEAR_PRICE = 15
MY_WEAR_MAX = 6
MY_WEAR_SLOTS = ("hat", "face")
# ✏️ Make a thing: a student draws something on a little grid in the Hang out, and walks it
# over to a friend. A hat or a face thing is worn like a drawing from 🧢 Me (it goes in the
# same "mywear" list); a snack, a toy or a home thing goes in the bag ("made").
MADE_KINDS = {"snack": {"name": "Snack", "icon": "🍰", "price": 10, "do": "Eat it"},
              "toy": {"name": "Toy", "icon": "🧸", "price": 15, "do": "Hold it"},
              "home": {"name": "Home thing", "icon": "🛋️", "price": 15, "do": "Put it in my home"},
              "hat": {"name": "Hat", "icon": "🎩", "price": MY_WEAR_PRICE, "do": "Put it on"},
              "face": {"name": "Face thing", "icon": "👓", "price": MY_WEAR_PRICE, "do": "Put it on"}}
# Name ideas to tap. A student can also type their own name (made_name_ok checks it), and the
# teacher can rename or hide one from the teacher page.
MADE_NAMES = {"snack": ("Cake", "Cookie", "Pizza", "Donut", "Ice cream", "Sandwich", "Apple", "Candy", "Taco", "Pie", "Sushi", "Soup"),
              "toy": ("Ball", "Teddy", "Robot", "Kite", "Car", "Doll", "Magic wand", "Dino", "Plane", "Yo-yo", "Boat", "Rocket"),
              "home": ("Lamp", "Plant", "Picture", "Chair", "Clock", "Rug", "Statue", "Pet bed", "Sign", "Tent", "Vase", "Box"),
              "hat": ("Hat", "Crown", "Bow", "Helmet", "Cap", "Flower", "Ears", "Horns"),
              "face": ("Glasses", "Mask", "Moustache", "Sticker", "Beard", "Nose")}
MADE_COPY_PRICE = 5        # another one of something a student drew: drawing it is only paid for once
DESIGNS_MAX = 40           # drawings kept for making another; the oldest goes first
MADE_MAX = 12              # snacks, toys and home things in a bag
MADE_GRIDS = (32, 48)      # ✏️ Make's grid sizes a student can pick from
MADE_GRID = 32             # the drawing grid, with the 🎨 easel's colours (PAINT_COLOURS); things made on the old 12 and 16 grids still work
MADE_NAME_MAX = 20         # letters in a name a student types
# Words a typed name can't have. Most only count as a whole word ("hell" but not "hello");
# the worst count anywhere in the name, even squashed together or spelled with numbers.
NAME_ANYWHERE = ("fuck", "fuk", "shit", "bitch", "cunt", "nigg", "fag", "whore", "slut", "porn", "penis", "vagina",
                 "asshole", "dildo", "wank", "twat", "rapist", "nazi", "hitler", "retard", "boob", "pussy", "sexy", "kkk")
NAME_WORDS = ("ass", "arse", "butt", "butthole", "dick", "cock", "sex", "rape", "tits", "titties", "nude", "naked", "hell",
              "damn", "crap", "piss", "bastard", "stupid", "idiot", "dumb", "ugly", "loser", "hate", "kys", "suck", "sucks")
_LEET = str.maketrans("013457@$!", "oieastasi")


def made_name(raw):
    """A name a student typed for a thing they made, tidied: letters, numbers, spaces and a
    little punctuation, at most MADE_NAME_MAX long. "" if nothing's left."""
    if not isinstance(raw, str):
        return ""
    text = re.sub(r"[^A-Za-z0-9 '!?.-]", "", raw)
    return re.sub(r" +", " ", text).strip()[:MADE_NAME_MAX].strip()


def made_name_ok(name):
    """Is a typed name all right for the class to see?"""
    low = name.lower().translate(_LEET)
    squashed = re.sub(r"[^a-z]", "", low)
    if any(w in squashed for w in NAME_ANYWHERE):
        return False
    words = set(re.findall(r"[a-z]+", low))
    return not words & set(NAME_WORDS)
GIVE_NEAR = 200            # how close a friend has to be to hand them something (a place is 320 across)
GIVE_GAP = 2               # seconds between gifts
SNACK_WORDS = ("Yum!", "So tasty!", "Mmm!", "My favourite!", "Delicious!", "Crunch crunch!")

# 🎨 Paintings and the 🏛️ Museum. A painting is PAINT_W x PAINT_H squares, one letter a
# square: "." is the bare canvas, and the rest are places in PAINT_COLOURS. Painting is
# free. A painter puts up to MUSEUM_EACH of their paintings in the Museum, each with a
# price; anyone else can buy a copy for their home, once, and the coins go to the painter.
# The painter keeps the painting. A painter types a title, or taps an idea from PAINT_TITLES,
# like ✏️ Make's names (made_name_ok checks it), and can rename it later.
PAINT_W, PAINT_H = 32, 24
PAINT_SIZES = ((32, 24), (48, 36), (64, 48))     # a painter picks one; the art's length says which, so old paintings stay 32 x 24
PAINT_COLOURS = ("#1b1530", "#5a5470", "#a9a3bd", "#ffffff", "#6b3f2a", "#a8693f", "#e0a878", "#ffd9bd",
                 "#b3123a", "#e8294f", "#ff8f3f", "#ffd23f", "#fff3a8", "#ff8fc7", "#ffc9e0", "#a05ce8",
                 "#1f8a4c", "#4cc35a", "#b6ec7a", "#1fb5a8", "#2f6fe4", "#7ab8ff", "#c6e6ff", "#2a2f7a",
                 # 🎡 the colour wheel: 12 hues round from red, light then bright then dark (pixel_art.js wheelHtml)
                 "#fda5a5", "#fdd1a5", "#fdfda5", "#d1fda5", "#a5fda5", "#a5fdd1", "#a5fdfd", "#a5d1fd", "#a5a5fd", "#d1a5fd", "#fda5fd", "#fda5d1",
                 "#f42525", "#f48c25", "#f4f425", "#8cf425", "#25f425", "#25f48c", "#25f4f4", "#258cf4", "#2525f4", "#8c25f4", "#f425f4", "#f4258c",
                 "#861313", "#864c13", "#868613", "#4d8613", "#138613", "#13864d", "#138686", "#134c86", "#131386", "#4c1386", "#861386", "#86134d")
PAINT_INKS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(PAINT_COLOURS)]
PAINT_PAPER = "#fffdf6"    # the colour of "." (the bare canvas)
PAINT_MIN = 12             # squares painted before a painting can be kept
PAINT_FRAMES = ("Wood", "Gold", "White", "Black", "Rainbow")
PAINT_TITLES = ("Sunset", "Night sky", "The sea", "A rainbow", "My pet", "My family", "My friend", "Me!",
                "My home", "A castle", "A dragon", "A monster", "A robot", "Outer space", "A rocket", "Flowers",
                "A tree", "Mountains", "The beach", "Snow day", "A storm", "Fruit", "Pizza", "Cake",
                "A cat", "A dog", "A fish", "A bird", "A unicorn", "A dinosaur", "A car", "A city",
                "A garden", "Under the sea", "A dream", "Happy", "Colours", "Shapes", "Patterns", "A surprise")
PAINT_PRICES = (5, 10, 15, 20, 30)
PAINT_PRICE = 10           # the price a painting starts with
PAINT_MAX = 8              # paintings a student has painted and kept
PAINT_BOUGHT_MAX = 12      # copies a student has bought
PAINT_NEWS_MAX = 10        # "Ben bought your painting!" notes kept for a painter who isn't here
MUSEUM_EACH = 3            # each painter's paintings in the Museum at once
MUSEUM_WALL = 6            # frames on the Museum's wall in the Hang out: the newest painting of each painter
MUSEUM = "museum"          # the place. It opens at the class party after the last of HANG_REWARDS, so
                           # it's never in HANG_WORLD (no gems or chests wait on it), like the Snow Village.
MUSEUM_REWARD = {"kind": "place", "key": MUSEUM, "name": "🏛️ Museum"}

# 🛒 The Market: a student sells things from ✏️ Make (ones they drew, or were given) at their
# own stall, with a price picked from MARKET_PRICES. The buyer gets the thing itself: it
# leaves the seller's bag, and all the coins go to the seller. It's open from the start, and
# like the Museum it's never in HANG_WORLD (no gems or chests wait on it).
MARKET = "market"
MARKET_PRICES = (5, 10, 15, 20, 30)     # quick picks; a student can also type any price in MARKET_MIN..MARKET_MAX
MARKET_MIN, MARKET_MAX = 1, 100
MARKET_EACH = 3            # things on a stall at once
MARKET_STALLS = 8          # stalls standing in the Hang out: the sellers who put something out last, 4 in each of MARKET_PLACES
STREET = "street"          # 🛍️ Market Street, next to the Market, with four more stalls
MARKET_PLACES = (MARKET, STREET)
ART_PARK = "artpark"       # 🎨 Art Park: easels to paint at, open from the start and never in HANG_WORLD
MARKET_NEWS_MAX = 10       # "Ben bought your cookie!" notes kept for a seller who isn't here
# 🏪 How a student's own stall looks, picked in 🏪 My stall: the awning's two colours, a sign they
# type (like "Mia's Cookies", checked like every typed name), and something to make it pretty.
STALL_AWNINGS = (("Red", "#e8294f", "#fffdf6"), ("Blue", "#2f6fe4", "#fffdf6"), ("Green", "#1f8a4c", "#fffdf6"),
                 ("Orange", "#ff8f3f", "#fff3a8"), ("Purple", "#a05ce8", "#fffdf6"), ("Sunny", "#ffd23f", "#e8294f"),
                 ("Sea", "#1fb5a8", "#fffdf6"), ("Pink", "#ff8fc7", "#fffdf6"), ("Night", "#2a2f7a", "#ffd23f"),
                 ("Candy", "#ff8fc7", "#7ab8ff"), ("Mint", "#4cc35a", "#fff3a8"), ("Choc", "#6b3f2a", "#ffd9bd"))
STALL_DECOS = {"none": "Nothing", "flowers": "🌷 Flowers", "balloons": "🎈 Balloons", "lights": "💡 Lights",
               "plants": "🪴 Plants", "stars": "⭐ Stars", "hearts": "💖 Hearts", "flags": "🚩 Flags"}
STALL_SIGN_MAX = 14        # letters on a stall's sign, so it fits over the stall


def wear_cut(drawing):
    """The first frame of a drawing, cut down to the squares that are drawn."""
    size, frame = drawing["size"], drawing["frames"][0]
    rows = [frame[i * size:(i + 1) * size] for i in range(size)]
    ys = [y for y, row in enumerate(rows) if set(row) != {"."}]
    if not ys:
        return None
    xs = [x for x in range(size) if any(row[x] != "." for row in rows)]
    return {"size": size, "palette": drawing["palette"], "rows": [row[xs[0]:xs[-1] + 1] for row in rows[ys[0]:ys[-1] + 1]]}
# 🐾 Pets: an egg hatches into a pet that follows your pal around the Hang out. Tap an egg a
# few times to warm it up and it hatches. An egg never gives a pet you already have until you
# have every pet that egg can give. The pictures are in pixel_stage.js PET_ART.
PETS = {
    "puppy": {"name": "Puppy", "egg": "egg"}, "kitten": {"name": "Kitten", "egg": "egg"},
    "bunny": {"name": "Bunny", "egg": "egg"}, "hamster": {"name": "Hamster", "egg": "egg"},
    "chick": {"name": "Chick", "egg": "egg"}, "frog": {"name": "Frog", "egg": "egg"},
    "turtle": {"name": "Turtle", "egg": "egg"}, "piggy": {"name": "Piglet", "egg": "egg"},
    "fox": {"name": "Fox", "egg": "spotty"}, "panda": {"name": "Panda", "egg": "spotty"},
    "penguin": {"name": "Penguin", "egg": "spotty"}, "owl": {"name": "Owl", "egg": "spotty"},
    "axolotl": {"name": "Axolotl", "egg": "spotty"}, "koala": {"name": "Koala", "egg": "spotty"},
    "unicorn": {"name": "Unicorn", "egg": "golden"}, "dragon": {"name": "Baby dragon", "egg": "golden"},
    "starcat": {"name": "Star cat", "egg": "golden"}, "slime": {"name": "Rainbow slime", "egg": "golden"},
    # ❄️ Only while the Snow Village is open.
    "polarbear": {"name": "Polar bear cub", "egg": "snow"}, "arcticfox": {"name": "Arctic fox", "egg": "snow"},
    "snowowl": {"name": "Snowy owl", "egg": "snow"}, "reindeer": {"name": "Reindeer", "egg": "snow"},
    # 👑 Only from the Legend egg.
    "phoenixchick": {"name": "Baby phoenix", "egg": "legend"}, "crystalfox": {"name": "Crystal fox", "egg": "legend"},
    "galaxybunny": {"name": "Galaxy bunny", "egg": "legend"},
}
EGGS = {"egg": {"name": "Pet egg", "price": 40, "icon": "🥚"},
        "spotty": {"name": "Spotty egg", "price": 90, "icon": "🥚"},
        "golden": {"name": "Golden egg", "price": 200, "icon": "🥚"},
        "snow": {"name": "Snow egg", "price": 120, "icon": "🥚", "season": "winter"},
        "legend": {"name": "Legend egg", "price": 500, "icon": "🥚", "legend": True}}
PET_ALIASES = {"dog": "puppy", "cat": "kitten", "pig": "piggy", "piglet": "piggy", "rabbit": "bunny", "chicken": "chick",
               "duck": "chick", "bird": "owl", "star cat": "starcat", "baby dragon": "dragon", "rainbow slime": "slime",
               "doggy": "puppy", "doggie": "puppy", "pup": "puppy", "kitty": "kitten", "bunny rabbit": "bunny", "froggy": "frog",
               "tortoise": "turtle", "bear": "polarbear", "polar bear": "polarbear", "arctic fox": "arcticfox",
               "snowy owl": "snowowl", "deer": "reindeer", "hamster": "hamster"}
PET_WARM = 5               # taps to hatch an egg
SHINY_ODDS = 15            # about one hatch in this many is ✨ shiny: a golden outline and sparkles
# 🎉 Once the class party meter has brought every reward, each full meter is an egg for everyone:
# spotty, and every third one golden. A child gets the ones they missed next time they come (up to 2).
PARTY_EGG_GOLDEN = 3
PARTY_EGGS_AT_ONCE = 2     # finishing a whole chapter gives an egg: a spotty one from this chapter on
PET_MAX = 30               # pets one student can keep
EGG_MAX = 6                # eggs waiting at once
PAT_GAP = 1                # seconds between pats
PET_TRICKS = ("hop", "spin", "love", "nap", "fetch")
# 🎀 Collars, bought once each and swapped freely between pets. The colours are in pixel_stage.js PET_COLLARS.
PET_COLLARS = {"red": {"name": "Red collar", "price": 15}, "blue": {"name": "Blue collar", "price": 15},
               "pink": {"name": "Pink collar", "price": 15}, "bell": {"name": "Bell collar", "price": 30},
               "gold": {"name": "Gold collar", "price": 50}, "rainbow": {"name": "Rainbow collar", "price": 60},
               "diamond": {"name": "Diamond collar", "price": 150, "legend": True}, "galaxy": {"name": "Galaxy collar", "price": 300, "legend": True}}
# 🎁 A surprise to open once a day in the Hang out. Every DAILY_EVERY-th day it's a golden egg.
# Missing a day loses nothing: it counts days you came, not days in a row.
DAILY_EVERY = 5
NEWS = 6                   # ✨ which "New in the Hang out!" card is up: 1 was night 4's, 2 pets and the daily surprise, 3 Pip, the quiz, 🧠 and 💎, 4 rides and 🏆 Unlock, 5 🪄 Magic and the 🎡 Fun Park, 6 🏝️ My island
DAILY_COINS = (10, 25)
# 💕 Love: pats (from anyone), tricks and snacks. Each pet takes in PET_LOVE_DAY a day, and
# wins something to wear at each step. The pictures are pixel_stage.js PET_DRESS.
PET_LOVE_DAY = 15
PET_SNACK_LOVE = 3
PET_LOVE_STEPS = ((10, "bow", "a bow"), (30, "sparkle", "sparkles"), (60, "crown", "a tiny crown"))
HOME_PETS = 8              # pets wandering about a home (the one out with you is with you)
PET_NAMES = ("Buttons", "Pickle", "Mochi", "Biscuit", "Peanut", "Sprinkles", "Noodle", "Pebble", "Muffin",
             "Bubbles", "Ziggy", "Coco", "Jelly", "Taco", "Pip", "Snowy", "Sunny", "Waffles", "Nugget",
             "Bean", "Cupcake", "Rocket", "Twinkle", "Pudding", "Fluffy", "Toast", "Maple", "Star",
             "Pancake", "Doodle", "Sprout", "Ginger", "Kiwi", "Luna", "Bubblegum", "Marshmallow", "Pepper", "Ziggy Jr")


ARCADE_AFTER = "gl3"        # 🕹️ the Arcade opens by itself after this mission, the end of 🔄 Game Loop
BOX_GIFTS = tuple(key for key, gift in GIFTS.items() if not any(gift.get(k) for k in ("class", "price", "goal", "level", "admin")))
GOAL_GIFTS = tuple(key for key, gift in GIFTS.items() if gift.get("goal"))
LEVEL_GIFTS = tuple(key for key, gift in GIFTS.items() if gift.get("level"))
WEAR_SLOTS = ("hat", "face", "sparkle")
ROOM_SLOTS = WEAR_SLOTS + pixel_items.MORE_SLOTS     # what can be worn in the Hang out: code can only wear() the first three
WEAR_KEYS = tuple(key for key, gift in GIFTS.items() if gift.get("slot") in WEAR_SLOTS)
# A few friendly words a child might try first. They point at real things to wear.
WEAR_ALIASES = {"hat": "party", "glasses": "shades", "sparkle": "goldspark", "sparkles": "goldspark"}

# What each full party meter brings, in order. After these it's just a party.
HANG_REWARDS = [{"kind": "place", "key": "snowy", "name": "Snowy hill"}, {"kind": "gift", "key": "crown", "name": "Golden crown"},
                {"kind": "place", "key": "candy", "name": "Candy land"}, {"kind": "gift", "key": "rainbow", "name": "Rainbow sparkles"},
                {"kind": "place", "key": "space", "name": "Outer space"},
                {"kind": "gift", "key": "bubblehelmet", "name": "Bubble helmet"},
                {"kind": "place", "key": "sea", "name": "Under the sea"},
                {"kind": "place", "key": "petpark", "name": "🐾 Pet Park"}]
# The Hang out is one long world: each place sits beside the last, and a new place
# from the party meter makes it longer.
PLACE_W = 320
# How deep the ground is on the screen, in the same pixels as PLACE_W: a step of 1 in y
# (from the back of the ground to the front) is this far. pixel_stage.js GROUND_DEEP.
GROUND_DEEP = 66
HANG_WORLD = HANG_PLACES + tuple(r["key"] for r in HANG_REWARDS if r["kind"] == "place")
HANG_FINDS = tuple(f"{place}{i}" for place in HANG_WORLD for i in range(3))     # gems to find, three in each place
HANG_TOYS = ("splash", "bounce", "apples", "bells", "cake", "petals", "sand", "coconut", "sparks", "fireflies", "stars", "snow", "candy", "rocket", "bubbles")
PLACED_EACH = 5            # drawings each student can leave out in the world
PLACED_ALL = 60            # and in the whole world, oldest going first
PLACE_GAP = .5             # seconds between placing drawings
TOY_GAP = 1                # seconds between toys
MISSION_POINTS = 2         # a mission's first finish fills the meter this much
MOVE_POINTS = 1            # and a My Move this much, once in a while per student
MOVE_POINT_GAP = 45        # seconds


# ---- Coins, the shop and homes ---------------------------------------------------
# Coding pays the most. Coins from playing stop at PLAY_COINS_DAY each day, so the
# way to more is always a mission.
COINS_FIRST = 20           # a mission's first finish
COINS_STAR = 10            # and each new star
# 🍀 Now and then a mission pays double, so finishing one always has a little "maybe!" in it.
LUCKY_CHANCE = .2
# ⚡ The teacher's Double coins: for this long, every mission pays double (and lucky ones x4).
RUSH_SECONDS = 300
COINS_GEM = 3
COINS_CATCH = 1            # a star in a star shower
COINS_FRIEND = 3           # a first high-five with someone
COINS_ROUND = 5            # finishing a round of a game
COINS_WIN = 5              # and winning it
COINS_FISH = 1
COINS_NEW_FISH = 4         # more, the first time for each kind
COINS_MURAL = 5            # 10 squares on the class mural, once a day
PLAY_COINS_DAY = 40
# 🎮 Each mission finished today lets the Hang out pay this many more play coins today,
# so when the games stop paying, a mission is what opens more.
PLAY_PER_MISSION = 20

# ---- ⭐ Pal level and the 🎡 prize wheel -----------------------------------------------
# Every coin a student earns also counts towards their pal's level (spending never takes
# it away). Level 2 comes after LEVEL_FIRST coins and each level after needs LEVEL_STEP
# more than the last, so the first ones come quickly. Each level up is one spin of the
# prize wheel, which always wins something. The wheel's own coins don't count for levels.
LEVEL_FIRST = 30
LEVEL_STEP = 10
LEVEL_FEED_EVERY = 5       # the class feed hears about levels 5, 10, 15...
# 🎨 Drawing fills the level too, with play coins (so the daily limit holds): COINS_DRAW for
# each DRAW_SQUARES squares a drawing gains over what it had when it was first saved, and
# COINS_NUMBERS for finishing a colour-by-numbers picture.
COINS_DRAW = 2
DRAW_SQUARES = 40
COINS_NUMBERS = 5
# The wheel, clockwise from the top: (kind, coins or None, how likely). pixel_joy.js draws
# the same slots in the same order, so keep them together.
SPIN_SLOTS = (("coins", 10, 16), ("wear", None, 12), ("coins", 20, 14), ("coins", 15, 16),
              ("egg", None, 6), ("coins", 25, 12), ("coins", 50, 4), ("coins", 30, 10))
SPIN_WEAR_COINS = 30       # the 🎁 slot pays this when every box gift is already theirs
SPIN_EGG_COINS = 40        # and the 🥚 slot this, when there's no room for an egg
SPIN_GOLDEN_EVERY = 5      # 🌟 the spin for every 5th level is on a golden wheel: coins are doubled
MYSTERY_PRICE = 50         # 🎁 a Mystery box in the Shop: one box gift (BOX_GIFTS) you don't have yet, but which?


def pal_level(earned):
    """(level, coins into this level, coins this level needs) for a lifetime of coins earned."""
    level, need = 1, LEVEL_FIRST
    while earned >= need:
        earned -= need
        level += 1
        need += LEVEL_STEP
    return level, earned, need

# Things for a home. A price of 0 is there from the start, unless it's a "prize" (the
# home level that wins it). A thing with a price can be bought again and again, and each
# copy goes out on its own. "toy" is what happens when someone clicks it (pixel_stage.js
# TOY_FX).
FURNITURE = {
    "rug": {"name": "Round rug", "price": 0}, "plant": {"name": "Pot plant", "price": 0},
    "balloons": {"name": "Balloons", "price": 15, "toy": "pop"}, "cupcakes": {"name": "Cupcakes", "price": 15, "toy": "snack"},
    "duck": {"name": "Rubber duck", "price": 15, "toy": "quack"}, "lamp": {"name": "Lamp", "price": 20, "toy": "glow"},
    "teddy": {"name": "Teddy", "price": 20, "toy": "hug"}, "flowers": {"name": "Flower bed", "price": 20, "toy": "petals"},
    "petbed": {"name": "Pet bed", "price": 25, "toy": "zzz"},
    "table": {"name": "Table", "price": 25, "toy": "snack"}, "beanbag": {"name": "Bean bag", "price": 25, "toy": "bounce"},
    "toybox": {"name": "Toy box", "price": 30, "toy": "bounce"}, "tree": {"name": "Little tree", "price": 30, "toy": "apples"},
    "shelf": {"name": "Bookshelf", "price": 35, "toy": "book"}, "fridge": {"name": "Fridge", "price": 35, "toy": "snack"},
    "stove": {"name": "Stove", "price": 35, "toy": "cook"}, "wardrobe": {"name": "Wardrobe", "price": 35, "toy": "dressup"},
    "bed": {"name": "Bed", "price": 40, "toy": "zzz"}, "sofa": {"name": "Sofa", "price": 40, "toy": "bounce"},
    "tv": {"name": "TV", "price": 45, "toy": "tv"}, "swing": {"name": "Swing", "price": 45, "toy": "wheee"},
    "chest": {"name": "Treasure chest", "price": 45, "toy": "treasure"}, "tank": {"name": "Fish tank", "price": 50, "toy": "blub"},
    "drums": {"name": "Drum kit", "price": 50, "toy": "drums"}, "telescope": {"name": "Telescope", "price": 50, "toy": "stars"},
    "trampoline": {"name": "Trampoline", "price": 50, "toy": "bounce"}, "bunkbed": {"name": "Bunk bed", "price": 55, "toy": "zzz"},
    "piano": {"name": "Piano", "price": 55, "toy": "notes"}, "disco": {"name": "Disco ball", "price": 60, "toy": "party"},
    "fountain": {"name": "Fountain", "price": 60, "toy": "splash"}, "slide": {"name": "Slide", "price": 65, "toy": "wheee"},
    "arcade": {"name": "Arcade game", "price": 70, "toy": "arcade"}, "rocketbed": {"name": "Rocket bed", "price": 75, "toy": "zzz"},
    "robot": {"name": "Robot buddy", "price": 80, "toy": "beep"}, "dragonegg": {"name": "Dragon egg", "price": 100, "toy": "magic"},
    "globe": {"name": "Globe", "price": 30, "toy": "spin"}, "snowglobe": {"name": "Snow globe", "price": 30, "toy": "snow"},
    "partycake": {"name": "Party cake", "price": 30, "toy": "cake"}, "gumball": {"name": "Gumball machine", "price": 35, "toy": "candy"},
    "mirror": {"name": "Magic mirror", "price": 35, "toy": "dressup"}, "easel": {"name": "Easel", "price": 40, "toy": "paint"},
    "bathtub": {"name": "Bubble bath", "price": 40, "toy": "bubbles"}, "saturn": {"name": "Planet lamp", "price": 40, "toy": "glow"},
    "guitar": {"name": "Guitar", "price": 45, "toy": "notes"}, "hammock": {"name": "Hammock", "price": 45, "toy": "zzz"},
    "bunny": {"name": "Bunny", "price": 50, "toy": "bounce"}, "icecream": {"name": "Ice cream cart", "price": 55, "toy": "snack"},
    "puppy": {"name": "Puppy", "price": 60, "toy": "woof"}, "kitty": {"name": "Kitty", "price": 60, "toy": "meow"},
    "canopy": {"name": "Princess bed", "price": 65, "toy": "zzz"}, "rocketship": {"name": "Toy rocket", "price": 70, "toy": "rocket"},
    "trophy": {"name": "Gold trophy", "price": 0, "prize": 1, "toy": "cheer"},
    "rainbowarch": {"name": "Rainbow", "price": 0, "prize": 3, "toy": "stars"},
    "throne": {"name": "Golden throne", "price": 0, "prize": 4, "toy": "cheer"},
    "unicornpal": {"name": "Unicorn", "price": 0, "prize": 6, "toy": "magic"},
    "crystalball": {"name": "Crystal ball", "price": 0, "prize": 7, "toy": "magic"},
    "babydragon": {"name": "Baby dragon", "price": 0, "prize": 8, "toy": "sparks"},
    "wishwell": {"name": "Wishing well", "price": 0, "prize": 9, "toy": "magic"},
    "phoenix": {"name": "Phoenix", "price": 0, "prize": 11, "toy": "sparks"},
    "goldpal": {"name": "Golden pal statue", "price": 0, "prize": 12, "toy": "cheer"},
    # 🌟 Dream buys: big and dear, for saving up a long time. They're furniture like the rest.
    "tower": {"name": "Castle tower", "price": 300, "dream": True, "toy": "bells"},
    "balloonride": {"name": "Hot air balloon", "price": 350, "dream": True, "toy": "wheee"},
    "coaster": {"name": "Rollercoaster", "price": 450, "dream": True, "toy": "wheee"},
    "bigdragon": {"name": "Big dragon", "price": 500, "dream": True, "toy": "sparks"},
    # 🎯 Won in the Home goals book (HOME_GOALS), never sold.
    "dinoskel": {"name": "Dino skeleton", "price": 0, "goal": "finds_all", "toy": "magic"},
    "fireworks": {"name": "Fireworks", "price": 0, "goal": "rooms_10", "toy": "party"},
    # ⛏️ Found by digging in the Basement (DIG_FINDS). Each one is the finder's to put out.
    "dig_bone": {"name": "Dino bone", "price": 0, "dig": True, "toy": "admire"},
    "dig_shell": {"name": "Fossil shell", "price": 0, "dig": True, "toy": "admire"},
    "dig_coin": {"name": "Old coin", "price": 0, "dig": True, "toy": "treasure"},
    "dig_crystal": {"name": "Crystal", "price": 0, "dig": True, "toy": "glow"},
    "dig_toycar": {"name": "Old toy car", "price": 0, "dig": True, "toy": "beep"},
    "dig_pot": {"name": "Ancient pot", "price": 0, "dig": True, "toy": "admire"},
    "dig_geode": {"name": "Geode", "price": 0, "dig": True, "toy": "glow"},
    "dig_nugget": {"name": "Gold nugget", "price": 0, "dig": True, "toy": "treasure"},
    "dig_ruby": {"name": "Ruby", "price": 0, "dig": True, "toy": "magic"},
    "dig_amber": {"name": "Bug in amber", "price": 0, "dig": True, "toy": "admire"},
    "dig_skull": {"name": "Dino skull", "price": 0, "dig": True, "toy": "admire"},
    "dig_egg": {"name": "Golden egg", "price": 0, "dig": True, "toy": "magic"},
}
FURNITURE.update(pixel_items.FURNITURE)
# A piece that's out can be painted another colour (0 is how it came), flipped, and made
# small, normal or big. It's free: it's still the same piece.
FURN_PAINTS = 8
FURN_SIZES = 3
# A "room" wall or floor comes with that room and can't be bought on its own.
HOME_WALLS = {"w_cream": {"name": "Cream walls", "price": 0}, "w_pink": {"name": "Pink walls", "price": 30},
              "w_blue": {"name": "Blue walls", "price": 30}, "w_mint": {"name": "Mint walls", "price": 30},
              "w_sky": {"name": "Sky walls", "price": 35}, "w_sea": {"name": "Sea walls", "price": 35},
              "w_candy": {"name": "Candy stripes", "price": 40}, "w_night": {"name": "Starry walls", "price": 40},
              "w_attic": {"name": "Wood walls", "price": 0, "room": "r_attic"},
              "w_castle": {"name": "Castle walls", "price": 0, "room": "r_secret"},
              "w_green": {"name": "Green walls", "price": 30}, "w_dots": {"name": "Polka dots", "price": 35},
              "w_hearts": {"name": "Heart walls", "price": 40},
              "w_bubble": {"name": "Bubble walls", "price": 0, "room": "r_bath"},
              "w_splat": {"name": "Paint splats", "price": 0, "room": "r_art"},
              "w_music": {"name": "Music walls", "price": 0, "room": "r_music"},
              "w_paws": {"name": "Paw prints", "price": 0, "room": "r_pets"},
              "w_leaf": {"name": "Leafy walls", "price": 0, "room": "r_tree"},
              "w_space": {"name": "Space walls", "price": 0, "room": "r_space"},
              "w_sweets": {"name": "Lollipop walls", "price": 0, "room": "r_candy"},
              "w_star": {"name": "Star walls", "price": 0, "prize": 7},
              "w_rainbow": {"name": "Rainbow walls", "price": 0, "prize": 10},
              "w_stone": {"name": "Stone walls", "price": 0, "room": "r_basement"},
              "w_cave": {"name": "Cave walls", "price": 0, "room": "r_cave"},
              "w_lab": {"name": "Lab walls", "price": 0, "room": "r_lab"},
              "w_curtain": {"name": "Red curtains", "price": 0, "room": "r_cinema"},
              "w_aqua": {"name": "Fish tank walls", "price": 0, "room": "r_aquarium"},
              "w_bakery": {"name": "Cupcake walls", "price": 0, "room": "r_bakery"},
              "w_wizard": {"name": "Magic walls", "price": 0, "room": "r_wizard"},
              "w_jungle": {"name": "Jungle walls", "price": 0, "room": "r_dino"},
              # 👑 The Legendary rooms' own walls: they move (pixel_items.LIVE_LOOKS)
              "w_throne": {"name": "Throne room walls", "price": 0, "room": "r_throne"},
              "w_lair": {"name": "Dragon's lair walls", "price": 0, "room": "r_lair"}}
HOME_FLOORS = {"f_wood": {"name": "Wood floor", "price": 0}, "f_check": {"name": "Checked floor", "price": 30},
               "f_grass": {"name": "Grass floor", "price": 30}, "f_carpet": {"name": "Purple carpet", "price": 30},
               "f_tile": {"name": "Blue tiles", "price": 30}, "f_sand": {"name": "Sand floor", "price": 35},
               "f_cloud": {"name": "Cloud floor", "price": 40}, "f_rainbow": {"name": "Rainbow floor", "price": 0, "prize": 2},
               "f_gold": {"name": "Gold floor", "price": 0, "prize": 5},
               "f_red": {"name": "Red carpet", "price": 35}, "f_ice": {"name": "Ice floor", "price": 40},
               "f_stage": {"name": "Stage floor", "price": 0, "room": "r_music"},
               "f_moon": {"name": "Moon floor", "price": 0, "room": "r_space"},
               "f_candy": {"name": "Candy floor", "price": 0, "room": "r_candy"},
               "f_diamond": {"name": "Diamond floor", "price": 0, "prize": 8},
               "f_stone": {"name": "Stone floor", "price": 0, "room": "r_basement"},
               "f_crystal": {"name": "Crystal floor", "price": 0, "room": "r_cave"},
               "f_starry": {"name": "Starry rug", "price": 0, "room": "r_wizard"}}
HOME_WALLS.update(pixel_items.WALLS)
HOME_FLOORS.update(pixel_items.FLOORS)
# More rooms, bought in the shop. They join on in a row in the order they're bought, and
# a pal walks from one to the next through an open doorway. Each kind comes with its own
# walls and floor (the owner gets those to use anywhere) and something built in.
HOME_ROOMS = {"r_bed": {"name": "Bedroom", "icon": "🛏️", "price": 50, "wall": "w_blue", "floor": "f_carpet"},
              "r_bath": {"name": "Bathroom", "icon": "🛁", "price": 55, "wall": "w_bubble", "floor": "f_tile"},
              "r_kitchen": {"name": "Kitchen", "icon": "🍳", "price": 60, "wall": "w_mint", "floor": "f_check"},
              "r_play": {"name": "Playroom", "icon": "🧸", "price": 70, "wall": "w_candy", "floor": "f_carpet"},
              "r_art": {"name": "Art studio", "icon": "🎨", "price": 75, "wall": "w_splat", "floor": "f_check"},
              "r_garden": {"name": "Garden", "icon": "🌻", "price": 80, "wall": "w_sky", "floor": "f_grass"},
              "r_music": {"name": "Music room", "icon": "🎸", "price": 85, "wall": "w_music", "floor": "f_stage"},
              "r_attic": {"name": "Attic", "icon": "🕯️", "price": 90, "wall": "w_attic", "floor": "f_wood"},
              "r_library": {"name": "Library", "icon": "📚", "price": 95, "wall": "w_green", "floor": "f_red"},
              "r_pets": {"name": "Pet room", "icon": "🐾", "price": 100, "wall": "w_paws", "floor": "f_grass"},
              "r_games": {"name": "Game room", "icon": "🕹️", "price": 110, "wall": "w_night", "floor": "f_carpet"},
              "r_tree": {"name": "Treehouse", "icon": "🌳", "price": 120, "wall": "w_leaf", "floor": "f_wood"},
              "r_pool": {"name": "Pool room", "icon": "🏊", "price": 140, "wall": "w_sea", "floor": "f_tile"},
              "r_space": {"name": "Space room", "icon": "🚀", "price": 160, "wall": "w_space", "floor": "f_moon"},
              "r_secret": {"name": "Secret room", "icon": "🗝️", "price": 180, "wall": "w_castle", "floor": "f_sand"},
              "r_candy": {"name": "Candy room", "icon": "🍭", "price": 200, "wall": "w_sweets", "floor": "f_candy"},
              "r_bakery": {"name": "Bakery", "icon": "🧁", "price": 90, "wall": "w_bakery", "floor": "f_check"},
              "r_cinema": {"name": "Cinema", "icon": "🎬", "price": 130, "wall": "w_curtain", "floor": "f_red"},
              "r_aquarium": {"name": "Aquarium", "icon": "🐠", "price": 150, "wall": "w_aqua", "floor": "f_sand"},
              "r_wizard": {"name": "Wizard room", "icon": "🧙", "price": 170, "wall": "w_wizard", "floor": "f_starry"},
              "r_dino": {"name": "Dino room", "icon": "🦖", "price": 190, "wall": "w_jungle", "floor": "f_grass"},
              # ⛏️ Underground ("deep"): the Basement digs out a floor under the house, and the
              # rooms that "need" it can only be built after it, and only go down there.
              "r_basement": {"name": "Basement", "icon": "⛏️", "price": 100, "wall": "w_stone", "floor": "f_stone", "deep": True},
              "r_cave": {"name": "Crystal cave", "icon": "💎", "price": 150, "wall": "w_cave", "floor": "f_crystal", "deep": True, "needs": "r_basement"},
              "r_lab": {"name": "Secret lab", "icon": "🧪", "price": 170, "wall": "w_lab", "floor": "f_tile", "deep": True, "needs": "r_basement"},
              # 👑 Legendary rooms: their walls move. The house has room for one more up top and one more down below.
              "r_throne": {"name": "Throne room", "icon": "🏰", "price": 400, "wall": "w_throne", "floor": "f_red", "legend": True},
              "r_lair": {"name": "Dragon's lair", "icon": "🐉", "price": 800, "wall": "w_lair", "floor": "f_lava", "deep": True, "needs": "r_basement", "legend": True}}
HOME_FIRST = "Living room"
# The Treehouse comes with the Treetop, a room of its own that starts on top of it.
TREETOP = {"name": "Treetop", "icon": "🪺", "wall": "w_sky", "floor": "f_wood"}
# A home is a dollhouse: a grid HOUSE_W rooms across and HOUSE_H floors up, floor 0 being
# the ground. Each room has its own spot ("at": [column, floor]) that its owner can change in
# the 🏗️ House plan. Rooms side by side on a floor join with an open doorway, and a room
# with a room on top of it has stairs up. Two rules keep every room reachable: the rooms on
# the ground floor touch each other, and a room upstairs has a room under it. The Living
# room has the front door, so it stays on the ground.
HOUSE_W, HOUSE_H = 6, 4
STAIRS_X = (272, 48)       # from a room's left: where the stairs up are on an even floor, and on an odd one
# ⛏️ Once the Basement is built, a home has HOUSE_DEEP floors under the ground too (floor -1).
# A room down there hangs under a room on the ground. Its screens come after the floors above
# (room_slot). The stairs down from the ground are at BASEMENT_STAIRS_X, clear of the front door.
HOUSE_DEEP = 1
HOUSE_SLOTS = HOUSE_W * (HOUSE_H + HOUSE_DEEP)
BASEMENT_STAIRS_X = 200


def stairs_x(floor):
    """Where the stairs between this floor and the one above it are, from a room's left."""
    return BASEMENT_STAIRS_X if floor < 0 else STAIRS_X[floor % 2]


# ⛏️ Digging in the Basement: DIG_DAY digs a day at the dirt wall (DIG_X from the room's left).
# Each dig finds one of these, by how likely it is out of 100. Something new goes into the
# finder's things to put out. If it's one they have already, the spade digs once more, and
# if that's one they have too, it pays DIG_COINS play coins instead.
DIG_FINDS = {"dig_bone": ("🦴", 15), "dig_shell": ("🐚", 14), "dig_coin": ("🪙", 13), "dig_crystal": ("🔮", 12),
             "dig_toycar": ("🚗", 10), "dig_pot": ("🏺", 9), "dig_geode": ("🪨", 7), "dig_nugget": ("✨", 6),
             "dig_ruby": ("💎", 5), "dig_amber": ("🟠", 3), "dig_skull": ("💀", 3), "dig_egg": ("🥚", 3)}
# 🗝️ The Secret room's password: up to SECRET_MAX letters, and SECRET_TRIES wrong guesses a minute.
SECRET_MAX = 20
SECRET_TRIES = 5
DIG_DAY = 3
DIG_X = 60
DIG_COINS = 3
# A home grows up as it fills: a point for each thing out (two for a drawing with code),
# ROOM_POINTS for each room built, and one for each heart from a visitor. Each level
# after the first wins a prize that can't be bought.
HOME_LEVELS = (("Tiny hut", 0), ("Cozy cottage", 4), ("Happy house", 9), ("Big house", 15),
               ("Super house", 22), ("Mansion", 30), ("Dream castle", 40), ("Sky palace", 55), ("Royal kingdom", 75),
               ("Star castle", 95), ("Cloud city", 120), ("Rainbow empire", 150), ("Galaxy palace", 190))
ROOM_POINTS = 3
HEART_POINTS_MAX = 10      # hearts count up to this many points
COINS_HEART = 2            # the owner's, when a visitor gives their home a heart
COINS_OPENHOUSE = 3        # the host's, once a day, when friends came to an open house
# Everything with a price, and which shelf of the shop it's on.
SHOP = dict({key: dict(gift, kind="wear") for key, gift in GIFTS.items() if gift.get("price")},
            **{key: dict(item, kind="furniture") for key, item in FURNITURE.items() if item["price"]},
            **{key: dict(item, kind="wall") for key, item in HOME_WALLS.items() if item["price"]},
            **{key: dict(item, kind="floor") for key, item in HOME_FLOORS.items() if item["price"]},
            **{key: dict(item, kind="room") for key, item in HOME_ROOMS.items()})
SHOP_CHEAPEST = min(item["price"] for item in SHOP.values())     # the first thing a student can afford
HOME_TOYS = frozenset(item["toy"] for item in FURNITURE.values() if "toy" in item) | {"admire"}     # admire: a ✏️ drawn home thing
HOME_ART = 5               # drawings a student can hang up in each room
HOME_ITEMS = 12            # pieces of furniture in each room
# The four limits above (HOME_ITEMS, HOME_ART, MADE_MAX, PAINT_BOUGHT_MAX) are where a new pal
# starts. Each one grows by this much for every ⭐ level, so there's always more to unlock.
CAP_STEPS = {"items": 4, "art": 1, "bag": 4, "bought": 4, "copies": 2}
CAP_BASE = {"items": HOME_ITEMS, "art": HOME_ART, "bag": MADE_MAX, "bought": PAINT_BOUGHT_MAX, "copies": 3}


def cap_at(which, level):
    """How many a pal of this ⭐ level can have: "items" in a room, "art" in a room, "bag", "bought" paintings."""
    return CAP_BASE[which] + CAP_STEPS[which] * (level - 1)
# 🎯 The Home goals book: (key, icon, what to do, what's counted, how many, coins). The owner
# presses to collect the coins once it's done. A goal that a FURNITURE "goal" names wins
# that thing too. The counts are in server.home_goal_counts.
HOME_GOALS = (("things_5", "🛋️", "Put 5 things out in your home", "things", 5, 10),
              ("things_15", "🛋️", "Put 15 things out", "things", 15, 20),
              ("things_40", "🛋️", "Put 40 things out", "things", 40, 50),
              ("full_room", "📦", "Put 8 things in one room", "fullest", 8, 20),
              ("art_3", "🖼️", "Hang up 3 drawings or paintings", "art", 3, 15),
              ("rooms_2", "🚪", "Build 2 rooms", "rooms", 2, 15),
              ("rooms_5", "🚪", "Build 5 rooms", "rooms", 5, 30),
              ("rooms_10", "🚪", "Build 10 rooms", "rooms", 10, 60),
              ("rooms_all", "🏰", "Build every room there is", "rooms", None, 150),
              ("upstairs", "⬆️", "Put a room upstairs", "upstairs", 1, 10),
              ("basement", "⛏️", "Dig a basement", "deep", 1, 20),
              ("digs_10", "⛏️", "Dig 10 times in your basement", "digs", 10, 20),
              ("finds_6", "🦴", "Find 6 different treasures", "finds", 6, 30),
              ("finds_all", "🦕", "Find every treasure", "finds", None, 100),
              ("hearts_3", "❤️", "Get 3 hearts from friends", "hearts", 3, 15),
              ("hearts_10", "❤️", "Get 10 hearts from friends", "hearts", 10, 40),
              ("level_3", "🏡", "Make your home a Big house", "level", 3, 25),
              ("level_6", "🏰", "Make your home a Dream castle", "level", 6, 60),
              ("level_9", "⭐", "Make your home a Star castle", "level", 9, 100),
              ("dream", "🌟", "Buy a dream thing", "dreams", 1, 50))
HOME_FRONT = 80            # first room: its outside door is on the left, so things keep to the right of it


def home_free(item):
    """Whether everyone has this thing for a home from the start."""
    return not item["price"] and not any(item.get(k) for k in ("prize", "room", "goal", "dig", "level", "set_prize"))


def home_level(points):
    """Which of HOME_LEVELS a home with this many points is."""
    return max(i for i, (_, need) in enumerate(HOME_LEVELS) if points >= need)


def home_prizes(level):
    """The keys of everything a home at this level has won."""
    return [key for key, item in {**FURNITURE, **HOME_WALLS, **HOME_FLOORS}.items() if 0 < item.get("prize", 0) <= level]


def road_prizes(level):
    """The keys of everything for a home that the ⭐ Level road has given a pal of this level."""
    return [key for at, key in pixel_items.LEVEL_ROAD if at <= level and key not in GIFTS]


def set_prizes(stuff):
    """The keys of the big prizes for the 🧩 furniture sets that are all there in `stuff`."""
    return [row["prize"] for row in pixel_items.SETS.values() if all(key in stuff for key in row["pieces"])]

# Fishing at the beach: (picture, name, how often out of 100).
FISH = {"minnow": ("🐟", "Little fish", 34), "stripy": ("🐠", "Stripy fish", 22), "shell": ("🐚", "Shell", 12), "boot": ("🥾", "Old boot", 10),
        "puffer": ("🐡", "Puffer fish", 9), "crab": ("🦀", "Crab", 7), "octopus": ("🐙", "Octopus", 4), "whale": ("🐳", "Tiny whale", 2)}
FISH_X = 140               # where the pier is, from the left of the Beach
FISH_WAIT = (2, 5)         # seconds until a bite
FISH_BITE = 2.5            # seconds to reel it in
DANCE_MOVES = ("wave", "jump", "spin", "cheer")

# ---- Code race: a Hang out game where everyone codes the same little job ----------
# Round 1 takes a job from the first list (commands in order), round 2 from the
# second (a loop), round 3 from the third (more than one thing in a loop). A job is
# what the pal must do, in order, and how many loops it must use. `said` is what its
# say() lines must be, and those words may show in the room even with typing off. `notes`
# is what its note() lines must sing, in order, and `depth` 2 asks for a loop in a loop.
RACE_COMMANDS = ("say", "jump", "wave", "spin", "dance", "cheer", "hearts", "stars", "confetti", "note")
RACE_ICONS = {"say": "💬", "jump": "🦘", "wave": "👋", "spin": "🌀", "dance": "💃", "cheer": "🎉",
              "hearts": "💕", "stars": "⭐", "confetti": "🎊", "note": "🎵",
              # 🐾 the Pet Park's chest: pet() and each pet_trick() count as moves of their own
              "pet": "🐾", "pet_hop": "⏫", "pet_spin": "💫", "pet_fetch": "🎾", "pet_love": "🤗", "pet_nap": "💤"}
RACE_JOBS = (
    ({"job": "Jump 2 times.", "want": ["jump"] * 2, "answer": "jump()\njump()"},
     {"job": "Wave, then spin.", "want": ["wave", "spin"], "answer": "wave()\nspin()"},
     {"job": 'Say "Hello!", then jump.', "want": ["say", "jump"], "said": ["Hello!"], "answer": 'say("Hello!")\njump()'},
     {"job": "Cheer, then make hearts.", "want": ["cheer", "hearts"], "answer": "cheer()\nhearts()"},
     {"job": "Spin 3 times.", "want": ["spin"] * 3, "answer": "spin()\nspin()\nspin()"},
     {"job": "Sing C, then E, then G.", "want": ["note"] * 3, "notes": ["C", "E", "G"],
      "chips": ['note("C")', 'note("E")', 'note("G")'], "answer": 'note("C")\nnote("E")\nnote("G")'},
     {"job": 'Say "Hi" 3 times in one bubble.', "want": ["say"], "said": ["HiHiHi"], "words": ["Hi"],
      "chips": ['say("Hi" * 3)'], "answer": 'say("Hi" * 3)'}),
    ({"job": "Jump 5 times. Use a loop!", "want": ["jump"] * 5, "loops": 1, "answer": "for i in range(5):\n    jump()"},
     {"job": "Spin 4 times with a loop. Then cheer!", "want": ["spin"] * 4 + ["cheer"], "loops": 1,
      "answer": "for i in range(4):\n    spin()\ncheer()"},
     {"job": "Wave 3 times. Use a loop!", "want": ["wave"] * 3, "loops": 1, "answer": "for i in range(3):\n    wave()"},
     {"job": "Jump 10 times! Use a loop.", "want": ["jump"] * 10, "loops": 1, "answer": "for i in range(10):\n    jump()"},
     {"job": "Make stars 4 times with a loop. Then jump!", "want": ["stars"] * 4 + ["jump"], "loops": 1,
      "answer": "for i in range(4):\n    stars()\njump()"},
     {"job": "Sing C 3 times. Use a loop!", "want": ["note"] * 3, "notes": ["C"] * 3, "loops": 1,
      "chips": ['note("C")'], "answer": 'for i in range(3):\n    note("C")'}),
    ({"job": "Jump, then spin. Do that 3 times with a loop!", "want": ["jump", "spin"] * 3, "loops": 1,
      "answer": "for i in range(3):\n    jump()\n    spin()"},
     {"job": "Count 1, 2, 3 with say(). Use a loop!", "want": ["say"] * 3, "said": ["1", "2", "3"], "loops": 1,
      "chips": ["say(i + 1)"], "answer": "for i in range(3):\n    say(i + 1)"},
     {"job": "Wave 2 times, then jump 2 times. Use 2 loops!", "want": ["wave"] * 2 + ["jump"] * 2, "loops": 2,
      "answer": "for i in range(2):\n    wave()\nfor i in range(2):\n    jump()"},
     {"job": "Make hearts, then cheer. Do that 3 times with a loop!", "want": ["hearts", "cheer"] * 3, "loops": 1,
      "answer": "for i in range(3):\n    hearts()\n    cheer()"},
     {"job": 'Say "Hooray!", then jump. Do that 3 times with a loop!', "want": ["say", "jump"] * 3, "said": ["Hooray!"] * 3,
      "loops": 1, "answer": 'for i in range(3):\n    say("Hooray!")\n    jump()'},
     {"job": "Do 2 rounds of: jump 3 times, then cheer. Use a loop in a loop!", "want": (["jump"] * 3 + ["cheer"]) * 2,
      "loops": 2, "depth": 2, "answer": "for round in range(2):\n    for i in range(3):\n        jump()\n    cheer()"}),
)
RACE_ROUNDS = len(RACE_JOBS)


def _plain(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _note_slots(names, notes):
    """Line note names up with the moves, and None where a move isn't note()."""
    notes, at, slots = list(notes or ()), 0, []
    for name in names:
        if name == "note":
            slots.append(notes[at] if at < len(notes) else "")
            at += 1
        else:
            slots.append(None)
    return slots


def _race_icon(name, note=None):
    if name == "note":
        return f"{RACE_ICONS['note']} {note}" if note else RACE_ICONS["note"]
    return RACE_ICONS.get(name, "❓")


def race_icons(names, notes=()):
    """Pictures of the moves, with a note's name: 🦘 🦘, or 🎵 C 🎵 E 🎵 G."""
    slots = _note_slots(names, notes)
    shown = " ".join(_race_icon(n, note) for n, note in list(zip(names, slots))[:12])
    return shown + (" ..." if len(names) > 12 else "")


RACE_WORDS = {"say": "say", "jump": "jump", "wave": "wave", "spin": "spin", "dance": "dance", "cheer": "cheer",
              "hearts": "hearts", "stars": "stars", "confetti": "confetti", "note": "note",
              "pet": "pet", "pet_hop": "pet hop", "pet_spin": "pet spin", "pet_fetch": "pet fetch", "pet_love": "pet hug", "pet_nap": "pet nap"}


def _race_word_labels(names, notes=()):
    slots = _note_slots(names, notes)
    return [(f"🎵 {note}" if name == "note" and note else
             f"{_race_icon(name, note)} {RACE_WORDS.get(name, name)}")
            for name, note in zip(names, slots)]


def _race_words_labels(labels):
    for size in range(2, len(labels) // 2 + 1):      # a pattern done again and again
        times = len(labels) // size
        if len(labels) % size == 0 and labels == labels[:size] * times and len(set(labels[:size])) > 1:
            return f"{_race_words_labels(labels[:size])}. Do that {times} times"
    runs = []
    for label in labels:
        if runs and runs[-1][0] == label:
            runs[-1][1] += 1
        else:
            runs.append([label, 1])
    shown = [f"{label}" + (f" {k} times" if k > 1 else "") for label, k in runs[:8]]
    return ", then ".join(shown) + (" ..." if len(runs) > 8 else "")


def race_words(names, notes=()):
    """Moves in words and pictures, with repeats counted: 🦘 jump 3 times, then 🌀 spin.
    Note names are shown too, so a miss can say which note was wrong."""
    labels = _race_word_labels(names, notes)
    if len(names) > 2 and names[0] == "pet":       # 🐾 bring the pet first, then its tricks, repeats counted
        return f"{labels[0]}, then {_race_words_labels(labels[1:])}"
    return _race_words_labels(labels)


def race_miss(did, want, wants, looped=False, did_notes=(), want_notes=()):
    """What a student's pal did against what's wanted, and the one thing to change."""
    did_slots, want_slots = _note_slots(did, did_notes), _note_slots(want, want_notes)

    def label(names, slots, i):
        if names[i] == "note" and slots[i]:
            return f"🎵 {slots[i]}"
        return f"{RACE_ICONS.get(names[i], '')} {RACE_WORDS.get(names[i], names[i])}"

    if len(did) < len(want) and did == want[:len(did)]:
        missing = len(want) - len(did)
        nxt = label(want, want_slots, len(did))
        tip = (f"Good start! {missing} more to go. Next is {nxt}."
               if missing > 1 else f"So close! Just one more: {nxt}.")
    elif len(did) > len(want) and did[:len(want)] == want:
        extra = len(did) - len(want)
        tip = (f"That's {extra} too many! Make the number in the loop smaller." if looped
               else f"That's {extra} too many! Take away {'a line' if extra == 1 else f'{extra} lines'}.")
    else:
        first = min(len(did), len(want))
        i = next((i for i in range(first)
                  if did[i] != want[i] or (did[i] == "note" and did_slots[i] != want_slots[i])), first)
        if did[i] == want[i] == "note" and did_slots[i] != want_slots[i]:
            tip = f"Move {i + 1} should be 🎵 {want_slots[i]}, but your pal sang 🎵 {did_slots[i]}."
        else:
            tip = (f"Move {i + 1} should be {label(want, want_slots, i)}, "
                   f"but your pal did {label(did, did_slots, i)}.")
    return f"Your pal did: {race_words(did, did_notes)}.\n{wants}: {race_words(want, want_notes)}.\n{tip}"


def race_check(job, code, wants="The job wants"):
    """Runs a student's code for a Code race job. Returns whether it does the job,
    a message for the student, the error's line, and the steps for the Hang out."""
    out = perform(code, PIP, commands=RACE_COMMANDS + (("pet", "pet_trick") if job.get("pets") else ()))
    r, error = out["report"], out["error"]
    did = [f"pet_{str(args[0]).lower()}" if name == "pet_trick" and args else name for name, args in r.log]
    did_notes = [n for n, _ in r.notes]          # as sung: note("c") sings a C, like on stage
    want_notes = list(job.get("notes") or ())
    if error:
        closed = re.search(r"(\w+)\(\) isn't open yet.*", error)
        if closed:
            error = error[:closed.start()] + ("The Code race uses " + ", ".join(f"{c}()" for c in RACE_COMMANDS) + ".")
        return {"ok": False, "message": "🐞 " + error, "line": out["line"]}
    want = job["want"]
    if not did:
        message = "Your pal didn't do anything yet. Tap a green command to add it."
    elif did != want:
        message = race_miss(did, want, wants, r.fors + r.whiles > 0, did_notes, want_notes)
    elif job.get("said") and [_plain(s) for s in r.said] != [_plain(s) for s in job["said"]]:
        message = ("Your pal said " + ", ".join(f'"{s}"' for s in r.said) + f". {wants} "
                   + ", ".join(f'"{s}"' for s in job["said"]) + ".")
    elif want_notes and did_notes != want_notes:
        message = race_miss(did, want, wants, r.fors + r.whiles > 0, did_notes, want_notes)
    elif r.fors + r.whiles < job.get("loops", 0):
        if job.get("depth", 0) > 1:
            message = ("That's the right moves! Now use a loop in a loop: tap 🔁 for, "
                       "then tap 🔁 for again inside it.")
        elif job["loops"] == 1:
            message = "That's the right moves! Now use a loop: tap 🔁 for."
        else:
            message = f"That's the right moves! Now use {job['loops']} loops, one for each move."
    elif r.loop_depth < job.get("depth", 0):
        message = ("That's the right moves! Now put one loop inside the other: tap 🔁 for, "
                   "then tap 🔁 for again inside it.")
    else:
        return {"ok": True, "message": "⭐ You solved it! Watch your pal.", "steps": compile_move(out["steps"])}
    return {"ok": False, "message": message, "line": None}


# ---- Code chests: one in each place of the Hang out, and code opens it ---------------
# A chest's puzzle is a Code race job. It changes every day, the same for the whole class
# so friends can help each other, and gets harder further along the world. Each student
# opens each chest once a day.
CHEST_SPOTS = {"park": (240, .62), "wedding": (90, .59), "beach": (282, .53), "night": (92, .56),
               "snowy": (240, .72), "candy": (252, .59), "space": (62, .53), "sea": (64, .56),
               "petpark": (36, .72)}     # x in the place, and how deep
CHEST_TIER = {"park": 0, "wedding": 1, "beach": 1, "night": 2, "snowy": 2, "candy": 3, "space": 3, "sea": 3, "petpark": 1}
CHEST_JOBS = RACE_JOBS + ((
    {"job": "Count 1 to 5 with say(). Use a loop!", "want": ["say"] * 5, "said": ["1", "2", "3", "4", "5"], "loops": 1,
     "chips": ["say(i + 1)"], "answer": "for i in range(5):\n    say(i + 1)"},
    {"job": "Count down 3, 2, 1 with a loop. Then cheer!", "want": ["say"] * 3 + ["cheer"], "said": ["3", "2", "1"], "loops": 1,
     "chips": ["say(3 - i)"], "answer": "for i in range(3):\n    say(3 - i)\ncheer()"},
    {"job": "Jump, spin and wave. Do that 3 times with a loop!", "want": ["jump", "spin", "wave"] * 3, "loops": 1,
     "answer": "for i in range(3):\n    jump()\n    spin()\n    wave()"},
    {"job": "Spin 2 times, then make hearts 3 times. Use 2 loops!", "want": ["spin"] * 2 + ["hearts"] * 3, "loops": 2,
     "answer": "for i in range(2):\n    spin()\nfor i in range(3):\n    hearts()"},
    {"job": "Sing C, then E, then G. Do that 2 times with a loop!", "want": ["note"] * 6,
     "notes": ["C", "E", "G"] * 2, "loops": 1,
     "chips": ['note("C")', 'note("E")', 'note("G")'],
     "answer": 'for i in range(2):\n    note("C")\n    note("E")\n    note("G")'},
    {"job": 'Say "Hi" 3 times in one bubble, then jump!', "want": ["say", "jump"], "said": ["HiHiHi"], "words": ["Hi"],
     "chips": ['say("Hi" * 3)'], "answer": 'say("Hi" * 3)\njump()'}),)
CHEST_COINS = 10           # coding coins, so no daily limit
# 🐾 The Pet Park's chest wants pet code. pet() brings any pet; each trick counts as its own move.
PET_CHEST_JOBS = (
    {"job": "Bring a pet, then make it hop 2 times.", "want": ["pet", "pet_hop", "pet_hop"], "pets": True,
     "chips": ['pet("puppy")', 'pet_trick("hop")'], "answer": 'pet("puppy")\npet_trick("hop")\npet_trick("hop")'},
    {"job": "Bring a pet. Make it fetch 3 times with a loop!", "want": ["pet"] + ["pet_fetch"] * 3, "loops": 1, "pets": True,
     "chips": ['pet("kitten")', 'pet_trick("fetch")'], "answer": 'pet("kitten")\nfor i in range(3):\n    pet_trick("fetch")'},
    {"job": "Bring a pet. Hop, then spin. Do that 2 times with a loop!", "want": ["pet"] + ["pet_hop", "pet_spin"] * 2, "loops": 1, "pets": True,
     "chips": ['pet("bunny")', 'pet_trick("hop")', 'pet_trick("spin")'],
     "answer": 'pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")'},
    {"job": 'Bring a pet, say "Good pet!", then give it a hug.', "want": ["pet", "say", "pet_love"], "said": ["Good pet!"], "pets": True,
     "chips": ['pet("frog")', 'say("Good pet!")', 'pet_trick("love")'], "answer": 'pet("frog")\nsay("Good pet!")\npet_trick("love")'},
)


def chest_chips(job):
    """The green buttons at a chest: only the moves its puzzle needs, so nothing else gets in the way."""
    chips = list(job.get("chips", []))
    if job.get("pets"):
        return chips          # pet jobs list their own buttons: pet("...") and pet_trick("...")
    for name in dict.fromkeys(job["want"]):
        if name == "say":
            chips += [] if any(c.startswith("say(") for c in chips) else [f'say("{w}")' for w in dict.fromkeys(job.get("said", ["Hello!"]))]
        elif name == "note":
            chips += [] if any(c.startswith("note(") for c in chips) else [f'note("{w}")' for w in dict.fromkeys(job.get("notes", ["C"]))]
        else:
            chips.append(f"{name}()")
    return chips


def chest_job(place, day):
    """Today's puzzle for the chest in this place."""
    jobs = PET_CHEST_JOBS if place == "petpark" else CHEST_JOBS[CHEST_TIER[place]]
    return random.Random(f"chest {day} {place}").choice(jobs)


def party_egg(n):
    """The n-th party egg (from 1)."""
    return "golden" if n % PARTY_EGG_GOLDEN == 0 else "spotty"


def party_goal(level):
    return min(10 + 5 * level, 30)


# ---- 🎨 Draw & guess: one pal draws a secret word on a little grid, the others tap the picture ----
# The guesses are pictures with words, so nobody has to type or spell.
GUESS_WORDS = (("cat", "🐱", "Cat"), ("dog", "🐶", "Dog"), ("fish", "🐟", "Fish"), ("star", "⭐", "Star"), ("heart", "❤️", "Heart"),
               ("house", "🏠", "House"), ("tree", "🌳", "Tree"), ("flower", "🌸", "Flower"), ("apple", "🍎", "Apple"),
               ("rainbow", "🌈", "Rainbow"), ("sun", "☀️", "Sun"), ("moon", "🌙", "Moon"), ("ghost", "👻", "Ghost"),
               ("snowman", "⛄", "Snowman"), ("cake", "🎂", "Cake"), ("car", "🚗", "Car"), ("boat", "⛵", "Boat"),
               ("bunny", "🐰", "Bunny"), ("icecream", "🍦", "Ice cream"), ("balloon", "🎈", "Balloon"), ("pizza", "🍕", "Pizza"),
               ("crown", "👑", "Crown"), ("butterfly", "🦋", "Butterfly"), ("mushroom", "🍄", "Mushroom"), ("frog", "🐸", "Frog"),
               ("present", "🎁", "Present"), ("snake", "🐍", "Snake"), ("banana", "🍌", "Banana"), ("gem", "💎", "Gem"),
               ("robot", "🤖", "Robot"), ("rocket", "🚀", "Rocket"), ("umbrella", "☂️", "Umbrella"))
GUESS_BY_KEY = {w[0]: w for w in GUESS_WORDS}
DRAW_GRID = 12             # squares across and down
DRAW_COLOURS = ("#1b1530", "#e8294f", "#ff9a3c", "#ffd93b", "#35b55a", "#2f6fe4", "#a05ce8", "#ff8fc7", "#8a5a33", "#ffffff")
DRAW_CHOICES = 6           # pictures to pick from, the right one among them


# ---- ❄️ Winter: the Snow Village ------------------------------------------------------
# From WINTER_FROM to WINTER_TO each year the world gets one more place at its far end. It's
# never in HANG_WORLD, so gems, chests and goals that need every place don't wait on it.
# In it: a class tree to hang a drawing on, a snowman the class rolls together, and every day
# five presents to find, one in each of PRESENT_PLACES, the same spots for everyone.
WINTER_FROM, WINTER_TO = (11, 16), (12, 31)     # (month, day), both days included
VILLAGE = "village"
TREE_X = 92                # where the class tree stands in the village
TREE_MAX = 40              # ornaments: one for each student, the oldest going first
SNOWMAN_X, SNOWMAN_DEEP = 238, .49
SNOWMAN_BALLS = 30         # snowballs the class rolls to finish a snowman
SNOWMAN_REACH = 46         # how close a pal has to be to roll one
SNOWBALL_GAP = 1           # seconds between one student's snowballs
SNOWMAN_POINTS = 2         # a finished snowman fills the party meter this much
SNOWMAN_POINTS_DAY = 3     # for the first few snowmen each day
PRESENT_PLACES = HANG_PLACES + (VILLAGE,)
COINS_PRESENT = 2


def winter_on(month, day):
    return WINTER_FROM <= (month, day) <= WINTER_TO


def presents_on(day):
    """Today's presents: one in each place, somewhere new every day."""
    rng = random.Random(f"presents {day}")
    spots = []
    for place in PRESENT_PLACES:
        x = rng.randint(24, 296)
        while place == VILLAGE and (abs(x - TREE_X) < 40 or abs(x - SNOWMAN_X) < 34):     # not under the tree or the snowman
            x = rng.randint(24, 296)
        spots.append({"place": place, "x": x, "deep": round(rng.uniform(.3, .95), 2)})
    return spots


MOVE_NAMES = ("Moon Hop", "Super Spin", "Wiggle Blast", "Star Dance", "Happy Stomp", "Noodle Arms", "Sparkle Slide", "Turbo Twirl",
              "Bunny Bounce", "Disco Dash", "Jelly Jump", "Rocket Roll", "Silly Shuffle", "Thunder Clap", "Cloud Skip", "Pixel Party")
MOVE_MAX = 24              # the most steps one My Move can play
MOVE_GAP = 6               # seconds between presses, however short the move is
MOVE_MS = {"jump": 650, "wave": 1400, "dance": 2400, "cheer": 1400, "spin": 600, "nap": 3200,
           "hearts": 600, "stars": 600, "confetti": 600}
PERFORM_MS = 20000         # a Free stage show performed for friends plays at most this long
ROOM_SPOT = 26             # how far one spot on the Code stage is in the Hang out
WALK_MS_PER_PIXEL = 12


def compile_move(steps):
    """A finished program's steps, as the list the Hang out replays."""
    out, spot = [], START
    for s in steps:
        do = s["do"]
        if do == "walk":
            out.append({"do": "walk", "dx": (s["to"] - spot) * ROOM_SPOT,
                        "ms": max(200, abs(s["to"] - spot) * ROOM_SPOT * WALK_MS_PER_PIXEL)})
            spot = s["to"]
        elif do == "say":
            out.append({"do": "say", "text": str(s["text"])[:LIVE_WORDS_MAX], "ms": 1200})
        elif do == "feel":
            out.append({"do": "feel", "mood": s["mood"], "ms": 400})
        elif do == "wait":
            out.append({"do": "wait", "ms": min(2000, int(s["beats"] * 450))})
        elif do == "note":
            out.append({"do": "note", "name": s["name"], "beats": s["beats"],
                        "ms": NOTE_MS * s["beats"]})
        elif do in MOVE_MS:
            out.append({"do": do, "ms": MOVE_MS[do]})
    return out[:MOVE_MAX]


def stage_move(steps, x, words_allowed, max_x=312, max_ms=None, min_x=8):
    """A saved move, ready for this pal at this spot in the room. say() takes
    any words, so only words from the tap list show unless typing is on.
    With `max_ms`, the rest of a too-long show is left out too.
    Returns the steps, where the pal ends up, and how long it all takes."""
    played, total = [], 0
    for s in steps:
        if s["do"] == "say" and not (words_allowed or s["text"] in ROOM_SAYS):
            continue
        if max_ms is not None and total + s["ms"] > max_ms:
            break
        s = dict(s)
        if s["do"] == "walk":
            x = max(min_x, min(max_x, x + s.pop("dx")))
            s["x"] = x
        played.append(s)
        total += s["ms"]
    return played, x, total


def commands_for(key):
    """Every command open at this mission: everything up to it."""
    open_now = []
    for lv in LEVELS:
        open_now += lv["adds"]
        if lv["key"] == key:
            return tuple(open_now)
    return EVERYTHING


def run_level(lv, code, pal, seed=0, surprise=None):
    """Run a mission. Random missions run on many seeds, so the stars mean the
    program works every time. The first run is the one the student watches:
    with `surprise`, a random mission's watched run gets that seed of its own."""
    commands = lv.get("commands") or commands_for(lv["key"])
    seeds = list(lv.get("seeds", [0]))
    if surprise is not None and "seeds" in lv:
        seeds = [surprise - seed] + seeds
    runs = [perform(code, pal, lv.get("rehearse", ()), s + seed, commands, lv.get("setup"))
            for s in seeds]
    main = runs[0]
    report = main["report"]
    report.others = [r["report"] for r in runs]
    good = not any(r["error"] for r in runs)
    stars, reply = [], None
    for text, check, miss in lv["goals"]:
        got = bool(good and check(report))
        stars.append(got)
        if not got and reply is None and miss and good:
            reply = miss(report) if callable(miss) else miss
    quoted = re.search(r"""==\s*(["'])(\d+)\1""", code)
    if reply and quoted:             # if i == "3": runs, but a word is never the same as a number
        reply = (f"Your code asks if something is the same as {quoted[1]}{quoted[2]}{quoted[1]} with quotes, which is a word, "
                 f"not a number. Take the quotes off:  == {quoted[2]}")
    if reply:
        no_f = re.search(r'(?<![fF\w])"([^"]*\{(\w+)\}[^"]*)"', code)
        no_braces = re.search(r'\bf"([^"{}]*)"', code)
        if no_f and no_f[2] in code.split(no_f[0])[0]:        # say("{jumps} jumps!") after jumps = 4
            reply = f'Your pal said the {{ }} out loud. Put an f just before the quotes:  f"{no_f[1]}"  Then {{{no_f[2]}}} is filled in.'
        elif no_braces:
            reply = f'An f-string fills in names inside  {{ }}  , like  f"{{jumps}} jumps!"  Yours has no {{ }} yet:  f"{no_braces[1]}"'
    out = public(main)
    if not main["error"] and good is False:
        bad = next(r for r in runs if r["error"])
        out["error"], out["line"] = bad["error"], bad["line"]
    remix = lv.get("remix")
    out["remix"] = bool(good and remix and remix[1](report))
    fix = lv.get("fix")
    out["fix"] = bool(good and fix and fix[2](report))
    return dict(out, stars=stars, reply=reply, seed=seeds[0] + seed,
                rehearsed=list(lv.get("rehearse", ())))


# ---- Furniture students draw and code ----------------------------------------------
# Any drawing put out at home (or in the world) can have a program. Clicking it
# runs the program's on_click, and everyone in that place sees what it does.
THING_COMMANDS = ("say", "sound", "note", "wear", "jump", "spin", "shake", "grow", "shrink", "hide", "appear",
                  "pose", "play", "wait", "hearts", "stars", "confetti", "clicks") + HELPERS
THING_FRAMES = 4           # frames a placed drawing keeps, for pose() and play()
THING_STEPS = 30           # the most steps one click can play
THING_GAP = .6             # seconds between one student's clicks on things
THING_MS = {"jump": 620, "spin": 560, "shake": 500, "hearts": 600, "stars": 600, "confetti": 600,
            "sound": 250, "size": 300, "hide": 300, "appear": 300, "pose": 350}
THING_START = 'def on_click():\n    jump()\n    sound("boing")\n    say("Hello!")\n'


POKES = ("click",) + tuple(f"key:{k}" for k in KEYS)


def poke(code, pal, events, commands, seed=0, setup=None):
    """A student clicks their pal, or presses an arrow key or space, after a show. The
    program runs again with every click and key so far, so clicks() counts up and
    variables carry on, and only what the newest one makes comes back."""
    events = [e for e in events if e in POKES][-MAX_EVENTS:]
    if not events:
        return {"steps": [], "error": None, "line": None, "listening": False}
    out = perform(code, pal, events, seed, commands, setup)
    if not out["error"] and events[-1].partition(":")[0] not in out["events"]:
        return {"steps": [], "error": None, "line": None, "listening": False}
    return {"steps": [] if out["error"] else [s for s in out["after"] if s["do"] != "event"],
            "error": out["error"], "line": out["line"], "listening": True}


def run_thing(code, drawing, clicks, seed=0):
    """One click on a thing a student drew and coded. The program replays every
    click so far, so clicks() and the program's variables carry on from last time.
    Returns the steps this click makes, or an error with its line."""
    clicks = (max(1, clicks) - 1) % MAX_EVENTS + 1
    out = perform(code, drawing, ["click"] * clicks, seed, THING_COMMANDS)
    error = out["error"]
    closed = re.search(r"(\w+)\(\) isn't open yet.*", error or "")
    if closed:
        error = error[:closed.start()] + (f"Furniture can't {closed[1]}(). It can do: "
                                          + ", ".join(f"{c}()" for c in THING_COMMANDS if c not in HELPERS) + ".")
    elif error:
        error = error.replace("Your pal has", "Your drawing has")
        if "can't work" in error:
            error += " To draw another frame, open it in 🎨 Draw and press + Copy frame."
    if not error and "click" not in out["events"]:
        error = "Nothing happens when it's clicked yet. Put your code under  def on_click():"
    return {"steps": [] if error else [s for s in out["after"] if s["do"] != "event"],
            "error": error, "line": out["line"]}


def thing_steps(steps, frames, words_allowed, look=None):
    """A click's steps, ready for the Hang out, and how the thing looks after them.
    say() takes any words, so only words from the tap list show unless typing is on."""
    look = dict(look or {"frame": 0, "size": 1, "hidden": False})
    look.setdefault("frame", 0); look.setdefault("size", 1); look.setdefault("hidden", False)
    look["wear"] = dict(look.get("wear") or {})
    out = []
    for s in steps:
        do = s["do"]
        if do == "say":
            if not (words_allowed or s["text"] in ROOM_SAYS):
                continue
            step = {"do": "say", "text": str(s["text"])[:LIVE_WORDS_MAX], "ms": 1300}
        elif do == "wait":
            step = {"do": "wait", "ms": min(2000, s["beats"] * 450)}
        elif do == "sound":
            step = {"do": "sound", "name": s["name"], "ms": THING_MS["sound"]}
        elif do == "note":
            step = {"do": "note", "name": s["name"], "beats": s["beats"],
                    "ms": NOTE_MS * s["beats"]}
        elif do == "wear":
            if s["key"] == "none":
                if s.get("slot"):
                    look["wear"].pop(s["slot"], None)
                else:
                    look["wear"] = {}
            else:
                look["wear"][s["slot"]] = s["key"]
            step = {"do": "wear", "key": s["key"], "slot": s.get("slot"), "ms": 450}
        elif do == "size":
            look["size"] = s["to"]
            step = {"do": "size", "to": s["to"], "ms": THING_MS["size"]}
        elif do in ("hide", "appear"):
            look["hidden"] = do == "hide"
            step = {"do": do, "ms": THING_MS[do]}
        elif do == "pose":
            if s["frame"] >= frames:
                continue
            look["frame"] = s["frame"]
            step = {"do": "pose", "frame": s["frame"], "ms": THING_MS["pose"]}
        elif do == "play":
            step = {"do": "play", "ms": 250 * max(2, frames)}
        elif do in THING_MS:
            step = {"do": do, "ms": THING_MS[do]}
        else:
            continue                 # a face made with pose("happy"), say: nothing to show on a thing
        out.append(step)
        if len(out) >= THING_STEPS:
            break
    return out, look
