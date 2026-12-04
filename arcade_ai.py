"""💭 The Arcade's idea helper: a kid types a game idea, DeepSeek plans it as a few small steps.

Only the idea's words (and, for 🆘 I'm stuck, the kid's code and the step) are sent: no names, no ids.
Every reply is checked here before a kid sees it: its shape, its lengths, the kit names it uses, examples
of at most 3 lines that parse, and the class's word filter. A reply that fails is asked for once more.
The key comes from DEEPSEEK_API_KEY or ~/.config/pixel-pals/deepseek_key; PIXEL_AI_URL points elsewhere (tests).
"""

import ast
import json
import os
import urllib.request

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"
TIMEOUT = 30
KEY_FILE = os.path.expanduser("~/.config/pixel-pals/deepseek_key")

IDEA_MAX = 200
STEPS_MIN, STEPS_MAX = 3, 6
EXAMPLE_LINES, EXAMPLE_WIDTH = 3, 72

# Kit names a step may point at, and the 📖 Game kit tab each one opens.
KIT_TABS = {
    "update": "frame", "draw": "frame", "on_key": "frame", "on_click": "frame", "WIDTH": "frame", "HEIGHT": "frame",
    "global": "frame",
    "clear": "draw", "rect": "draw", "circle": "draw", "line": "draw", "polygon": "draw", "text": "draw",
    "sprite": "pics", "picture": "pics", "pictures": "pics", "frames": "pics",
    "keys": "keys", "mouse": "keys", "pressed": "keys",
    "Actor": "actors", "touching": "actors", "overlap": "actors", "distance": "actors", "move": "actors",
    "sound": "sound", "tone": "sound", "game_over": "sound", "time_now": "sound", "frame_count": "sound",
    "LOW_SCORE_WINS": "sound", "random": "frame",
    "save": "save", "load": "save",
}

KIT = """The game kit (real Python, nothing to import except `import random`):
- def update(): runs 30 times a second: move things, check keys, keep score.
- def draw(): runs after update(): start with clear("black"), then draw everything.
- def on_key(key): once when a key goes down ("left", "space", "a"). def on_click(x, y): once per click.
- The game is 480 wide and 360 tall. x goes right from the left edge, y goes DOWN from the top.
- A variable changed inside update() needs `global name` at the top of update().
- Drawing: clear(colour), rect(x, y, w, h, colour), circle(x, y, r, colour), line(x1, y1, x2, y2, colour, width=2),
  polygon([(x, y), ...], colour), text("words", x, y, colour, size=20, center=False). Colours: "tomato", "#ff8800".
- Pictures: sprite("pal", x, y, 48) draws the student's own pal ("pip" is a friend). picture("gem", ["..b..", ".bbb."],
  {"b": "blue"}) makes a pixel picture from strings, then sprite("gem", x, y, 32).
- Keys: keys.left, keys.right, keys.up, keys.down, keys.space are True while held. "a" in keys. pressed("space") is True
  only on the frame it went down. mouse.x, mouse.y, mouse.down, mouse.clicked.
- Actor("pal", x, y, size=48) or Actor(None, x, y, w=20, h=10, color="red"): .x .y .vx .vy .move() .draw()
  .touching(other). overlap(actor, (x, y, w, h)). distance(x1, y1, x2, y2).
- sound("coin") (coin jump hit win lose laser pop boom blip power). game_over(score) ends it; the score goes on the
  class high-score table. LOW_SCORE_WINS = True at the top if smaller is better.
- save({"coins": 4}) and load({"coins": 0}) keep things for next time.
- Lists of things: rocks = [] then rocks.append(...), and `for rock in rocks[:]:` to move them and remove them."""

START = """# 💭 My own game. My plan is in the yellow box.

def update():
    pass

def draw():
    clear("midnightblue")
"""

PLAN_SYSTEM = f"""You help a student, about 9 to 13 years old, plan their own small video game in Python, in a classroom.
They write every line themselves. You give the plan: small steps, in kind, simple words.

{KIT}

They start from this code, so step 1 begins here:
{START}
Reply with JSON only, like this:
{{"ok": true, "title": "a short name for the game", "say": "one friendly sentence about their idea",
  "steps": [{{"title": "2 to 5 words", "do": "what to make in this step, one sentence",
             "why": "the idea that makes it work, one or two short sentences",
             "kit": ["names from the kit this step uses, at most 4"],
             "example": "a tiny pattern of at most 3 lines that shows the idea"}}]}}

Rules:
- {STEPS_MIN} to {STEPS_MAX} steps. Step 1 puts the main thing of THIS game on the screen, working with the keys, the
  mouse or typing: whatever this game is about (a typing game starts with one word to type, not a moving pal).
  After every step the game still runs. The last step ends the game with game_over(score) or a goal.
- Plain words, short sentences, no jargon. A 10-year-old who learned the basics last week must understand every step.
- The example is a pattern, not their answer: use other names or numbers than their game, and never more than 3 lines.
  It must be correct Python that does what the step says (in a `for thing in things:` loop, use thing.y, not a
  different variable). Use the kit's real names.
  Never write the whole program or a whole step.
- If the idea is huge (an open world, online, 3D, a copy of a famous game), plan a small first version and say so
  in "say", kindly.
- Everything must be right for a 9-year-old at school: no blood or gore, no guns or knives or real weapons, no hurting
  people or animals, no horror or jump scares, no romance or dating, no drugs, alcohol or smoking, no mean jokes,
  nothing about real people. Cartoon action is fine (zapping space slimes, a knight and a friendly dragon).
- If the idea isn't OK for school (any of the above, or real people's names or personal details), reply {{"ok": false, "say": "one kind sentence with a school-friendly version of the
  idea", "steps": []}}. Cartoon action is fine: zapping space slimes, dodging lava, a knight and a dragon.
- Don't use brand or famous game names in the title."""

STUCK_SYSTEM = f"""A student, about 9 to 13 years old, is stuck on one step of their own small Python game.
You see the step, their code, and the last error if there was one.

{KIT}

Give ONE hint: what to look at, or the next small thing to try. Kind and short: at most 3 short sentences.
If one line is wrong, say which line number. Don't write their code for them. You may add an example pattern
of at most 3 lines that uses other names than theirs.
Reply with JSON only: {{"hint": "...", "line": a line number or null, "example": "at most 3 lines, or empty"}}"""


import re

# 🛡️ Ideas about these never go to DeepSeek: the kid gets a kind redirect from us instead.
THEMES = re.compile(r"\b(?:blood\w*|gor[ey]|guns?|gunshot|pistols?|rifles?|shotguns?|knife|knives|stab\w*|murder\w*|"
                    r"kill(?:s|ing|ed|er)?|dead\s+bod\w*|suicid\w*|die\s+in\s+real|shoot\w*\s+(?:people|kids?|person|"
                    r"humans?|teachers?|students?|schools?)|school\s+shoot\w*|terroris\w*|bombs?\s+(?:people|school)|"
                    r"nazi\w*|hitler|drugs?|weed|cocaine|beer|alcohol|drunk|vape\w*|smok\w*|cigarett\w*|sex\w*|naked|"
                    r"nude|porn\w*|kiss\w*|dating|girlfriend|boyfriend|crush|horror|jump\s*scares?|demons?|satan\w*|"
                    r"torture\w*|gambl\w*|casino|racis\w*)\b", re.I)
PERSONAL = re.compile(r"@|\d{3}[\s.-]?\d{3}[\s.-]?\d{4}|\b\d{1,5}\s+\w+\s+(?:st|street|rd|road|ave|avenue|lane|ln|dr|drive|"
                      r"way|ct|court|blvd)\b", re.I)
REDIRECT = "Let's keep it a friendly game for school. How about zapping space slimes, a knight and a dragon, or a race?"
PRIVATE = "Leave out real names, addresses and numbers: just say what your game is about."


def theme_bad(text):
    return bool(THEMES.search(text or ""))


def personal(text):
    return bool(PERSONAL.search(text or ""))


CHECK_SYSTEM = """You check things a classroom game helper is about to show a child aged 9 to 13 at school.
Say ok: false if ANY of it has: blood or gore, guns, knives or real weapons, hurting or killing people or animals,
horror or scary things, romance, dating or kissing, drugs, alcohol or smoking, swearing or rude words, mean or
hateful jokes, gambling, real people, or anything a teacher wouldn't want a 9-year-old to read.
Cartoon action is fine: zapping aliens or slimes, dodging rocks, a knight and a dragon, losing lives in a game.
Reply with JSON only: {"ok": true} or {"ok": false}"""


def school_safe(text):
    """A second look at what a kid will see. Anything but a clear yes is a no (it fails closed)."""
    if theme_bad(text):
        return False
    try:
        return ask(CHECK_SYSTEM, text).get("ok") is True
    except Unavailable:
        return False


class Unavailable(Exception):
    """The helper can't answer now: no key, no internet, or a reply that wasn't usable twice."""


def key():
    k = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not k and os.path.exists(KEY_FILE):
        with open(KEY_FILE, encoding="utf-8") as f:
            k = f.read().strip()
    return k


def ready():
    return bool(key())


def ask(system, user):
    """One chat call. Returns the reply's JSON object, or raises Unavailable."""
    k = key()
    if not k:
        raise Unavailable("no key")
    body = json.dumps({"model": MODEL, "temperature": 0.6, "max_tokens": 1400,
                       "response_format": {"type": "json_object"},
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(os.environ.get("PIXEL_AI_URL") or URL, data=body, method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {k}"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            out = json.loads(r.read().decode("utf-8"))
        return json.loads(out["choices"][0]["message"]["content"])
    except Exception as e:          # no internet, a timeout, a 4xx/5xx, or JSON that isn't
        raise Unavailable(type(e).__name__) from None


def _text(v, most):
    v = " ".join(str(v or "").split())
    return v if len(v) <= most else v[:most - 1].rsplit(" ", 1)[0] + "…"


def _example(v):
    """At most 3 short lines that parse (a lone `if` or `def` line gets a body to check it), else ""."""
    lines = [l.rstrip() for l in str(v or "").replace("\t", "    ").split("\n") if l.strip()]
    if not lines or len(lines) > EXAMPLE_LINES or any(len(l) > EXAMPLE_WIDTH for l in lines):
        return ""
    text = "\n".join(lines)
    for tail in ("", "\n    pass", "\n        pass"):
        try:
            ast.parse(text + tail)
            return text
        except SyntaxError:
            continue
    return ""


def clean_plan(raw, bad=lambda text: False):
    """A reply checked and trimmed: {"ok", "title", "say", "steps"}, or None if it can't be shown."""
    if not isinstance(raw, dict) or not isinstance(raw.get("steps"), list):
        return None
    say = _text(raw.get("say"), 220)
    if raw.get("ok") is False:
        return {"ok": False, "title": "", "say": say, "steps": []} if say and not bad(say) else None
    steps = []
    for s in raw["steps"][:STEPS_MAX]:
        if not isinstance(s, dict):
            return None
        kit = [k for k in (s.get("kit") or []) if isinstance(k, str) and k in KIT_TABS][:4]
        step = {"title": _text(s.get("title"), 40), "do": _text(s.get("do"), 180), "why": _text(s.get("why"), 240),
                "kit": kit, "example": _example(s.get("example"))}
        if not step["title"] or not step["do"]:
            return None
        steps.append(step)
    title = _text(raw.get("title"), 30)
    if len(steps) < STEPS_MIN or not title:
        return None
    every = " ".join([title, say] + [" ".join((s["title"], s["do"], s["why"], s["example"])) for s in steps])
    if bad(every):
        return None
    return {"ok": True, "title": title, "say": say, "steps": steps}


def clean_hint(raw, lines, bad=lambda text: False):
    if not isinstance(raw, dict):
        return None
    hint = _text(raw.get("hint"), 320)
    line = raw.get("line")
    line = line if type(line) is int and 1 <= line <= lines else None
    example = _example(raw.get("example"))
    if not hint or bad(hint + " " + example):
        return None
    return {"hint": hint, "line": line, "example": example}


def plan(idea, bad=lambda text: False):
    """A plan for a kid's idea, or raises Unavailable."""
    for _ in range(2):
        out = clean_plan(ask(PLAN_SYSTEM, f"The student's game idea: {idea}"), bad)
        if not out:
            continue
        shown = " ".join([out["title"], out["say"]] + [" ".join((x["title"], x["do"], x["why"], x["example"])) for x in out["steps"]])
        if school_safe(shown):
            return out
        if not out["ok"]:               # its kinder idea didn't pass: ours instead
            return {"ok": False, "title": "", "say": REDIRECT, "steps": []}
    raise Unavailable("no usable plan")


def stuck(idea, step, code, error, bad=lambda text: False):
    """One hint for the step a kid is on, or raises Unavailable."""
    numbered = "\n".join(f"{i:>3}| {l}" for i, l in enumerate(code.split("\n"), 1))
    user = (f"Their game idea: {idea}\n\nThe step they're on: {step['title']}: {step['do']}\n"
            f"Last error: {error or 'none'}\n\nTheir code (line numbers on the left):\n{numbered}")
    for _ in range(2):
        out = clean_hint(ask(STUCK_SYSTEM, user), code.count("\n") + 1, bad)
        if out and school_safe(out["hint"] + " " + out["example"]):
            return out
    raise Unavailable("no usable hint")
