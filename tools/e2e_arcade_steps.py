"""📘 First game, step by step, in a real browser: a student follows each step's own words
(typing into the code where the step says, not pasting the answer), and the yellow box moves on.

    MAZE_PORT=8191 MAZE_STATE_FILE=/tmp/steps-state.json python3 server.py
    python3 tools/e2e_arcade_steps.py --port 8191 --shots /tmp/steps-shots
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pixel_arcade   # noqa: E402
import server         # noqa: E402
import wd             # noqa: E402
from e2e_arcade import Report, call, join, in_frame, console   # noqa: E402

# Positions are found in the browser: it counts 📘 as two characters, Python as one.
EDIT = """const b = document.getElementById('arcCode'), v = b.value, find = arguments[0], len = arguments[1], text = arguments[2];
const at = find === null ? v.replace(/\\n+$/, '').length : v.indexOf(find);
if (at < 0) return false;
b.focus(); b.setSelectionRange(at, at + len); document.execCommand('insertText', false, text); return true;"""


def code(d):
    return d.js("return document.getElementById('arcCode').value")


def replace(d, old, new):
    assert d.js(EDIT, old, len(old), new), (old, code(d))


def insert_before(d, anchor, text):
    assert d.js(EDIT, anchor, 0, text), (anchor, code(d))


def append(d, text):
    d.js(EDIT, None, 0, "\n" + text)


# Tall enough (768): the whole step shows. Shorter: what to do, why, the 📍 and the first line to type do.
FITS = """const s = document.getElementById('arcStep'), c = s.querySelector('.arc-step-code');
if (s.scrollHeight <= s.clientHeight + 2) return true;
return arguments[0] && !!c && c.getBoundingClientRect().top + 24 <= s.getBoundingClientRect().bottom;"""


def fits(d, args):
    return args.width < 1000 or d.js(FITS, args.height < 700)


def card(d):
    return d.js("const s = document.getElementById('arcStep'); return s.hidden ? '' : s.innerText")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8191)
    ap.add_argument("--shots", default="/tmp/steps-shots")
    ap.add_argument("--width", type=int, default=1366)
    ap.add_argument("--height", type=int, default=768)
    args = ap.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    os.makedirs(args.shots, exist_ok=True)
    r = Report()
    tag = str(int(time.time()) % 10000)
    names = {k: f"{k} {tag}" for k in ("Ava", "Ben")}
    ids = {k: call(base, "/join", {"name": n})["id"] for k, n in names.items()}
    for k, pid in ids.items():
        call(base, "/pixel/news", {"id": pid})
        call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "arcade_let_in", "name": names[k], "on": True})
    S = pixel_arcade.STEPS
    ava, ben = wd.new(args.width, args.height), wd.new(args.width, args.height)
    try:
        join(ava, base, names["Ava"])
        ava.click("#tabArcade")
        ava.wait("return !!document.querySelector('[data-starter=\"steps\"]')", 15, "starters")
        r.check("📘 First game, step by step is the first starter",
                ava.js("return document.querySelector('[data-starter]').dataset.starter") == "steps")
        ava.click('[data-starter="steps"]')
        ava.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "editor")
        ava.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 60, "first run")
        r.check("step 1 shows: Move your pal", "Step 1 of 7: Move your pal" in card(ava), card(ava))
        r.check("…with the lines to type", "keys.left" in card(ava), card(ava))
        r.check("each line to type says what it does", ava.js("return document.querySelectorAll('#arcStep .arc-step-says').length") == 5, card(ava))
        r.check("📍 points at line 7 (pass), in the box and the line numbers",
                "line 7" in card(ava) and ava.js("return [...document.querySelectorAll('#arcGutter i')].map(e => e.textContent).join()") == "7",
                ava.js("return document.getElementById('arcGutter').innerHTML.slice(0, 200)"))
        r.check("only the step box is showing (one thing to do)", ava.js("return document.querySelectorAll('#arcStep .arc-step-do').length") == 1)
        ava.shot(f"{args.shots}/1-step1.png")

        # Step 1, as its words say: in place of pass
        replace(ava, "    pass", S[0]["parts"][0]["lines"])
        time.sleep(.3)
        r.check("typing step 1 moves the box to step 2", "Step 2 of 7: Add a star" in card(ava) and "Step 1 done" in card(ava), card(ava))
        ava.click("#arcRun")
        ava.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 20, "run 1")
        in_frame(ava, lambda: ava.click("#veil"))
        r.check("step 1 runs with no mistake", not ava.exists(".arc-error"), console(ava))

        # A mistake: the box says to fix it first, and stops saying so once it runs
        replace(ava, "clear(\"midnightblue\")", "clear(midnightblue)")
        ava.click("#arcRun")
        ava.wait("return /Running|Line/.test(document.getElementById('arcConsole').innerText)", 20, "run with a mistake")
        in_frame(ava, lambda: ava.exists("#veil") and ava.click("#veil"))
        ok = ava.wait("return /First fix the mistake on line/.test(document.getElementById('arcStep').innerText)", 20)
        r.check("a mistake: the step box says to fix it first, with its line", ok, card(ava))
        replace(ava, "clear(midnightblue)", "clear(\"midnightblue\")")
        ava.click("#arcRun")
        ok = ava.wait("return !/First fix/.test(document.getElementById('arcStep').innerText)", 20)
        r.check("…and stops once it runs", ok, card(ava))

        # Step 2: above def update(), and at the end of draw()
        insert_before(ava, "def update():", S[1]["parts"][0]["lines"] + "\n\n")
        append(ava, S[1]["parts"][1]["lines"])
        time.sleep(.3)
        r.check("step 2 done → Make it fall", "Step 3 of 7: Make it fall" in card(ava), card(ava))
        ava.shot(f"{args.shots}/2-step3.png")

        # Step 3: change the global line, then the end of update()
        replace(ava, "    global x\n", "    global x, star_x, star_y\n")
        insert_before(ava, "\n\ndef draw", "\n" + S[2]["parts"][1]["lines"])
        time.sleep(.3)
        r.check("step 3 done → Keep score", "Step 4 of 7: Keep score" in card(ava), card(ava))
        ava.shot(f"{args.shots}/2b-step4.png")
        r.check("the Keep score box fits (short screens: its first code line shows without scrolling)", fits(ava, args),
                ava.js("const s = document.getElementById('arcStep'); return [s.scrollHeight, s.clientHeight]"))

        # Step 4: score = 0 under star_y = 0, score on the global line, end of draw()
        replace(ava, "star_y = 0\n\n", "star_y = 0\n" + S[3]["parts"][0]["lines"] + "\n\n")
        replace(ava, "global x, star_x, star_y\n", "global x, star_x, star_y, score\n")
        append(ava, S[3]["parts"][2]["lines"])
        time.sleep(.3)
        r.check("step 4 done → Catch it", "Step 5 of 7: Catch it" in card(ava), card(ava))
        ava.shot(f"{args.shots}/2c-step5.png")
        r.check("the Catch it box fits (short screens: its first code line shows without scrolling)", fits(ava, args),
                ava.js("const s = document.getElementById('arcStep'); return [s.scrollHeight, s.clientHeight]"))

        # Step 5: end of update()
        insert_before(ava, "\n\ndef draw", "\n" + S[4]["parts"][0]["lines"])
        time.sleep(.3)
        r.check("step 5 done → Miss one and it's over", "Step 6 of 7: Miss one" in card(ava), card(ava))

        # Step 6: first line inside if star_y > HEIGHT:
        replace(ava, "    if star_y > HEIGHT:\n", "    if star_y > HEIGHT:\n" + S[5]["parts"][0]["lines"] + "\n")
        time.sleep(.3)
        r.check("step 6 done → Post it", "Step 7 of 7: Post it" in card(ava), card(ava))
        r.check("following the words gives the same program as the answer", code(ava).strip() == S[5]["full"].strip(),
                code(ava))
        ava.shot(f"{args.shots}/3-post-it.png")

        # Play it: catch nothing, a star gets past, game over with score 0
        ava.click("#arcRun")
        ava.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 20, "run 5")
        in_frame(ava, lambda: ava.click("#veil"))
        ok = ava.wait("return /Game over/.test(document.getElementById('arcConsole').innerText)", 15)
        r.check("a missed star ends the game", ok, console(ava))

        ava.js("const t = document.getElementById('arcTitle'); t.value = 'Star Catch'; t.dispatchEvent(new Event('input', {bubbles: true}))")
        ava.click("#arcPost")
        ok = ava.wait("return /You made a game and posted it/.test(document.getElementById('arcStep').innerText)", 15)
        r.check("posting it shows 🎉 and ideas", ok, card(ava) + " | console: " + console(ava)[-300:])
        ava.shot(f"{args.shots}/4-posted.png")
        ava.click("#arcStepAway")
        time.sleep(.3)
        r.check("✕ Put this box away takes the 📘 line off and hides the box",
                ava.js("return document.getElementById('arcStep').hidden") and not code(ava).startswith(pixel_arcade.STEPS_MARK))
        r.check("…and the game area is back to its usual size", not ava.js("return document.getElementById('arcMain').classList.contains('stepping')"))

        # Ben uses 🙋 Do this step for me (two taps) all the way
        join(ben, base, names["Ben"])
        ben.click("#tabArcade")
        ben.wait("return !!document.querySelector('[data-starter=\"steps\"]')", 15, "Ben starters")
        ben.click('[data-starter="steps"]')
        ben.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "Ben editor")
        ben.click("#arcStepDo")
        r.check("🙋 asks first", "Sure?" in card(ben) and "Step 1 of 7" in card(ben), card(ben))
        ben.click("#arcStepDo")
        time.sleep(.3)
        r.check("…then does step 1", "Step 2 of 7" in card(ben), card(ben))
        for k in range(5):
            ben.click("#arcStepDo"); ben.click("#arcStepDo"); time.sleep(.3)
        r.check("🙋 all the way gets to Post it", "Step 7 of 7" in card(ben), card(ben))
        ben.js("document.execCommand('undo')")
        time.sleep(.3)
        r.check("Ctrl+Z undoes a 🙋 step", "Step 6 of 7" in card(ben), card(ben))
        ben.click("#arcRun")
        ok = ben.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 30)
        r.check("Ben's game runs", ok and not ben.exists(".arc-error"), console(ben))

        # Other starters don't get the box
        ben.click("#arcNew")
        ben.wait("return !!document.querySelector('[data-starter=\"dodge\"]')", 10, "home")
        ben.click('[data-starter="dodge"]')
        ben.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "dodge")
        time.sleep(.5)
        r.check("other starters show their 🎯 missions, not the 📘 steps",
                "Make it yours" in card(ben) and "Step 1 of" not in card(ben), card(ben))
        for who, d in (("Ava", ava), ("Ben", ben)):
            bad = [l for l in d.logs() if l.get("level") == "SEVERE"]
            r.check(f"no console errors for {who}", not bad, bad[:3])
    finally:
        ava.close()
        ben.close()
    fails = [x for x in r.rows if not x[1]]
    print(f"\n{len(r.rows) - len(fails)} passed, {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
