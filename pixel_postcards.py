"""💌 Code postcards: a tiny program a student sends to a friend.

The friend opens it and watches the sender's pal perform it on a small stage, with the code
beside it. The program runs in the missions' own interpreter (pixel.perform) with the commands
the sender has learned, and its words go through the same check as code shown on the projector.
server.py (postcard_post) knows who is whose friend and keeps the cards on the pixel entries."""
import pixel

POSTCARD_LINES = 6          # the most lines in one postcard
POSTCARD_CODE_MAX = 300     # and the most letters
POSTCARD_DAY = 3            # postcards one student can send in a day
POSTCARD_KEEP = 10          # the newest ones a student keeps
POSTCARD_COINS = 5          # for the first postcard sent each day
POSTCARD_STARTER = 'say("Hello!")\njump()'


def postcard_commands(solved):
    """The commands this student has learned: what their finished missions added."""
    return tuple(dict.fromkeys(name for lv in pixel.LEVELS if (solved.get(lv["key"]) or [False])[0] for name in lv["adds"]))


def postcard_chips(solved):
    return [pixel.USAGE[name] for name in postcard_commands(solved) if name in pixel.USAGE]


def postcard_check(code, solved, show_code, words_on):
    """Is this program all right to send? {"error": plain words} or {"code": tidy code, "steps": what the stage plays}.
    show_code(code) is the game's check for code other students see: (code, words were covered up), or None for rude words.
    words_on: the teacher lets students type their own words (then a covered word is a rude one)."""
    if not isinstance(code, str) or not code.strip():
        return {"error": 'Write a line of code first, like  say("Hello!")'}
    code = "\n".join(line.rstrip() for line in code.strip("\n").split("\n"))
    lines = [line for line in code.split("\n") if line.strip()]
    if len(lines) > POSTCARD_LINES or len(code) > POSTCARD_CODE_MAX:
        return {"error": f"A postcard is short: {POSTCARD_LINES} lines at most. Yours has {len(lines)}. Take some out."}
    out = pixel.perform(code, commands=postcard_commands(solved))
    if out["error"]:
        return {"error": "🐞 " + out["error"], "line": out["line"]}
    if not out["steps"]:
        return {"error": 'Nothing happens yet. Add a command, like  jump()  or  say("Hello!")'}
    shown = show_code(code)
    if shown is None or shown[1] and words_on:
        return {"error": "Please pick different words. Your friend will see them!"}
    if shown[1]:
        return {"error": 'Typing your own words is off today. Use words from 💬 Say in the quotes, like  say("Hello!")  and take out any # notes.'}
    return {"code": code, "steps": out["steps"]}


def postcard_sent_today(entry, day):
    sent = entry.get("postcard_sent") or ["", 0]
    return sent[1] if sent[0] == day else 0


def postcard_send(sender, to, code, day, now, sender_id, by):
    """Puts a checked postcard in a friend's box. sender and to are pixel entries.
    Returns {"error"} or {"ok": True, "first": is it the sender's first today, "left": sends left today}."""
    n = postcard_sent_today(sender, day)
    if n >= POSTCARD_DAY:
        return {"error": f"You've sent {POSTCARD_DAY} postcards today. That's the most for one day. Send more tomorrow!"}
    sender["postcard_sent"] = [day, n + 1]
    box = to.setdefault("postcards", [])
    serial = to["postcard_serial"] = to.get("postcard_serial", 0) + 1
    box.append({"id": serial, "from": sender_id, "by": by, "code": code, "day": day, "at": int(now), "seen": False})
    del box[:-POSTCARD_KEEP]
    return {"ok": True, "first": n == 0, "left": POSTCARD_DAY - n - 1}


def postcard_box(entry):
    """A student's postcards, newest first, without the code (it comes when one is opened)."""
    return [{"id": c["id"], "by": c["by"], "day": c["day"], "seen": c["seen"]} for c in reversed(entry.get("postcards") or [])]
