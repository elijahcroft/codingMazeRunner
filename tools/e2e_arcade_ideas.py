"""🎯 change-it missions and the 💭 idea helper, in a real browser. The helper talks to tools/fake_deepseek.py:

    python3 tools/fake_deepseek.py --port 8199 &
    DEEPSEEK_API_KEY=test PIXEL_AI_URL=http://127.0.0.1:8199/chat/completions \\
        MAZE_PORT=8191 MAZE_STATE_FILE=/tmp/ideas-state.json python3 server.py
    python3 tools/e2e_arcade_ideas.py --port 8191 --shots /tmp/ideas-shots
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
from e2e_arcade import Report, call, join, console   # noqa: E402

EDIT = """const b = document.getElementById('arcCode'), v = b.value, at = v.indexOf(arguments[0]);
if (at < 0) return false;
b.focus(); b.setSelectionRange(at, at + arguments[0].length); document.execCommand('insertText', false, arguments[1]); return true;"""


def box(d):
    return d.js("const s = document.getElementById('arcStep'); return s.hidden ? '' : s.innerText")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8191)
    ap.add_argument("--shots", default="/tmp/ideas-shots")
    ap.add_argument("--width", type=int, default=1366)
    ap.add_argument("--height", type=int, default=768)
    args = ap.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    os.makedirs(args.shots, exist_ok=True)
    r = Report()
    name = f"Ivy {int(time.time()) % 10000}"
    pid = call(base, "/join", {"name": name})["id"]
    call(base, "/pixel/news", {"id": pid})
    teacher = lambda **k: call(base, "/pixel/teacher", dict(k, key=server.ADMIN_KEY))
    teacher(action="arcade_let_in", name=name, on=True)
    teacher(action="arcade_ideas", on=False)
    d = wd.new(args.width, args.height)
    try:
        join(d, base, name)
        d.click("#tabArcade")
        d.wait("return !!document.querySelector('[data-starter=\"dodge\"]')", 20, "starters")
        r.check("💭 no idea box while the teacher has it off", not d.exists("#arcIdea") and "plan your own" not in d.js("return document.getElementById('arcHome').innerText"))

        # 🎯 Dodge opens with its missions; Post is locked until one is done
        d.click('[data-starter="dodge"]')
        d.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "editor")
        time.sleep(1)
        r.check("🎯 a starter opens with 3 missions", "Make it yours: 0 of 3" in box(d) and d.js("return document.querySelectorAll('[data-mission]').length") == 3, box(d))
        r.check("…each line to change says what it means", d.js("return document.querySelectorAll('#arcStep .arc-step-says').length") >= 1)
        r.check("…and the 📍 line is marked in the line numbers", d.js("return document.querySelectorAll('#arcGutter i').length") >= 1)
        d.shot(f"{args.shots}/1-missions.png")
        d.js("const t = document.getElementById('arcTitle'); t.value = 'My Dodge'; t.dispatchEvent(new Event('input', {bubbles: true}))")
        d.click("#arcPost")
        ok = d.wait("return /Finish one 🎯 mission/.test(document.getElementById('arcConsole').innerText)", 10)
        r.check("📤 Post says to finish a mission first", ok, console(d)[-200:])
        d.click('[data-mission="2"]')
        r.check("a mission can be picked", "Give your pal 3 lives" in box(d), box(d))
        assert d.js(EDIT, "player.x -= 7", "player.x -= 12")
        time.sleep(.4)
        r.check("changing the number ticks ✅ Speedy pal", "1 of 3 missions done" in box(d) and "✅ Speedy pal" in box(d), box(d))
        d.click("#arcPost")
        ok = d.wait("return /In the Arcade/.test(document.getElementById('arcadeView').innerText)", 15)
        r.check("…then it posts", ok, console(d)[-200:])
        d.click("#arcMissionsAway")
        time.sleep(.3)
        r.check("✕ puts the mission box away", d.js("return document.getElementById('arcStep').hidden"))

        # 💭 the idea helper, once the teacher turns it on
        teacher(action="arcade_ideas", on=True)
        d.click("#arcNew")
        d.js("location.reload()")
        d.wait("return !!document.getElementById('tabArcade')", 20, "reload")
        d.click("#tabArcade")
        ok = d.wait("return !!document.getElementById('arcIdea')", 20)
        r.check("💭 the idea box shows once a game is posted and the helper is on", ok)
        d.shot(f"{args.shots}/2-idea-box.png")
        d.click("#arcIdeaGo")
        r.check("an empty idea asks for more", "Tell me a bit more" in d.js("return document.getElementById('arcIdeaSay').innerText"))
        d.js("const t = document.getElementById('arcIdea'); t.value = 'A dragon made of blood'")
        d.click("#arcIdeaGo")
        ok = d.wait("return /knight/.test(document.getElementById('arcIdeaSay') ? document.getElementById('arcIdeaSay').innerText : '')", 20)
        r.check("a not-OK idea gets a kinder one instead, and no game", ok)
        d.click('[data-idea-eg]')
        d.click("#arcIdeaGo")
        ok = d.wait("return document.getElementById('arcMain').dataset.mode === 'edit' && /Your plan/.test(document.getElementById('arcStep').innerText)", 20)
        r.check("an idea becomes a new game with its plan in the yellow box", ok, box(d))
        r.check("…step 1 of 4, with what, why, kit chips and an example", all(x in box(d) for x in ("step 1 of 4", "Move the cat", "💡", "📖 keys", "An example")), box(d))
        r.check("…and the code starts nearly empty (step 1 is theirs)", "keys" not in d.js("return document.getElementById('arcCode').value"))
        d.shot(f"{args.shots}/3-plan.png")
        d.click("#arcPlanStuck")
        ok = d.wait("return !!document.querySelector('.arc-plan-hint')", 20)
        r.check("🆘 I'm stuck gives one hint", ok and "global" in box(d), box(d))
        d.click("#arcPlanDone")
        ok = d.wait("return /step 2 of 4/.test(document.getElementById('arcStep').innerText)", 10)
        r.check("✓ I did it moves to step 2", ok, box(d))
        d.click('[data-plan-step="0"]')
        r.check("an earlier step can be looked at again", "↩ Not done yet" in box(d), box(d))
        d.click('[data-plan-step="1"]')
        d.click('[data-kit-tab]')
        r.check("a 📖 kit chip opens the Game kit", not d.js("return document.getElementById('arcHelpSheet').hidden"))
        d.click("#arcHelpClose")
        d.shot(f"{args.shots}/4-step2.png")
        d.click("#arcPost")
        ok = d.wait("return /still empty/.test(document.getElementById('arcConsole').innerText)", 10)
        r.check("an empty planned game can't be posted", ok, console(d)[-200:])
        ideas = teacher(action="arcade_ideas_list")["ideas"]
        r.check("the teacher sees what was typed", [i["idea"] for i in ideas if i["name"].startswith("Ivy")][:2] ==
                ["A cat that catches falling fish", "A dragon made of blood"], ideas[:2])
        # the teacher page: the switch is on, and the ideas list shows what was typed and planned
        d.go(base + "/pixel/teacher")
        d.wait("return !!document.getElementById('gate')", 10, "teacher page")
        d.js("try { sessionStorage.setItem('pixelKey', arguments[0]); } catch (e) {}", server.ADMIN_KEY)
        d.go(base + "/pixel/teacher")
        ok = d.wait("return document.getElementById('arcadeIdeasOn').checked", 15)
        r.check("teacher page: 💭 Idea helper is switched on", ok)
        d.click("#arcadeIdeasLook")
        ok = d.wait("return /Fish Catch/.test(document.getElementById('arcadeIdeas').innerText)", 10)
        r.check("teacher page: 💭 Ideas students typed lists the idea, its plan, and the turned-down one",
                ok and "knight" in d.js("return document.getElementById('arcadeIdeas').innerText"))
        d.js("document.getElementById('t-arcade').scrollIntoView()")
        d.shot(f"{args.shots}/5-teacher.png")
        bad = [l for l in d.logs() if l.get("level") == "SEVERE"]
        r.check("no console errors", not bad, bad[:3])
    finally:
        d.close()
        teacher(action="arcade_ideas", on=False)
    fails = [x for x in r.rows if not x[1]]
    print(f"\n{len(r.rows) - len(fails)} passed, {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
