"""⌨️ The code bar: one line of Python under the Hang out picture, and your pal does it for everyone.

The line runs in the same whitelist interpreter as the missions (pixel.perform), and comes out
as the steps a ✨ My Move plays, so the Hang out already knows how to show it. A student starts
with the commands from the missions they have finished; a one-line loop opens with the first
loops chapter. server.py (room_codebar) holds the rate limit, the pay and the broadcast."""
import ast

import pixel

CODEBAR_MAX = 80            # letters in one line
CODEBAR_GAP = 3             # seconds between one student's runs, however short the line
CODEBAR_STEPS = 12          # the most things the pal does for one line
CODEBAR_MS = 8000           # and the longest it plays
CODEBAR_COINS = 2           # the first time each different command is used, and never again
# What a pal can show in the Hang out (the steps pixel.compile_move keeps), in the order missions teach them.
CODEBAR_CAN = ("say", "jump", "right", "left", "wave", "feel", "wait", "dance", "cheer", "hearts", "confetti", "spin", "stars")
CODEBAR_SHOW = {"say": 'say("Hello!")', "wait": "wait(1)", "feel": 'feel("happy")', "right": "right(2)", "left": "left(2)"}     # how a command is shown as a hint
_LOOPS = {ast.For: "for", ast.While: "while"}


def _chapter_of(lv):
    ch = pixel.CHAPTERS[lv["chapter"]]
    return f"{ch['icon']} {ch['name']}"


def codebar_from(name):
    """(mission, chapter) that opens a command, e.g. ("Dance floor", "✨ Come Alive")."""
    lv = next(lv for lv in pixel.LEVELS if name in lv["adds"])
    return lv["name"], _chapter_of(lv)


def codebar_loop_chapter(word):
    """The index of the chapter that teaches for (or while)."""
    return next(lv["chapter"] for lv in pixel.LEVELS if word in lv["python"])


def _done(solved, key):
    return bool((solved.get(key) or [False])[0])


def codebar_open(solved):
    """What this student can type: {"can": [commands], "loops": True/False}. solved = entry["solved"]."""
    got = {name for lv in pixel.LEVELS if _done(solved, lv["key"]) for name in lv["adds"]}
    return {"can": [c for c in CODEBAR_CAN if c in got], "loops": _loop_open(solved, "for")}


def _loop_open(solved, word):
    ch = codebar_loop_chapter(word)
    return all(_done(solved, lv["key"]) for lv in pixel.LEVELS if lv["chapter"] == ch)


def codebar_hint(name):
    return CODEBAR_SHOW.get(name, name + "()")


def codebar_locked(line, solved):
    """Why this line can't run for this student yet, in plain words, or None."""
    try:
        tree = ast.parse(line)
    except (SyntaxError, ValueError):
        return None          # the interpreter says what's wrong with it, in its own plain words
    can = codebar_open(solved)["can"]
    for node in ast.walk(tree):
        word = _LOOPS.get(type(node))
        if word and not _loop_open(solved, word):
            ch = pixel.CHAPTERS[codebar_loop_chapter(word)]
            return f"🔒 A  {word}  loop opens here when you finish every mission in {ch['icon']} {ch['name']}. For now, type one command, like  jump()"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name in CODEBAR_CAN and name not in can:
                mission, chapter = codebar_from(name)
                return f"🔒 {name}() opens when you finish the mission “{mission}” in {chapter}."
            if name in pixel.COMMANDS and name not in CODEBAR_CAN:
                return f"{name}() works in your missions, but not in the Hang out. Try  {codebar_hint(can[0]) if can else 'jump()'}"
    return None


def codebar_used(line, steps):
    """The different commands this line really used (a loop counts as "for"), for the first-time pay."""
    did = {"walk": ("right", "left")}
    played = {name for s in steps for name in did.get(s["do"], (s["do"],))}
    tree = ast.parse(line)
    used = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CODEBAR_CAN}
    used = {name for name in used if name in played or name in ("wait", "feel")}
    if any(isinstance(n, ast.For) for n in ast.walk(tree)) and steps:
        used.add("for")
    return sorted(used)


def codebar_run(line, solved, words_on, word_ok=pixel.made_name_ok):
    """One go. {"error": plain words} or {"steps": My Move steps, "used": [commands]}.
    say() shows a word from 💬 Say, or typed words when the teacher has typing on and they pass the word check."""
    if not isinstance(line, str) or not line.strip():
        return {"error": "Type one line first, like  jump()  and press Enter."}
    line = line.strip()
    if "\n" in line or len(line) > CODEBAR_MAX:
        return {"error": f"That's too long for the code bar. Keep it to one short line ({CODEBAR_MAX} letters)."}
    locked = codebar_locked(line, solved)
    if locked:
        return {"error": locked}
    out = pixel.perform(line, commands=tuple(codebar_open(solved)["can"]))
    if out["error"]:
        error = out["error"]
        return {"error": "🐞 " + (error[8:] if error.startswith("Line 1: ") else error)}
    for s in out["steps"]:
        if s["do"] != "say" or str(s["text"]) in pixel.ROOM_SAYS:
            continue
        if not words_on:
            return {"error": 'Typing your own words is off today. say() can use the words in 💬 Say, like  say("Hello!")'}
        if not word_ok(str(s["text"])):
            return {"error": "Please pick different words for say(). Friends will see them!"}
    steps = pixel.compile_move(out["steps"])[:CODEBAR_STEPS]
    if not steps:
        return {"error": "Nothing happens yet. Type a command, like  jump()"}
    return {"steps": steps, "used": codebar_used(line, steps)}
