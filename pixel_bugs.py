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
