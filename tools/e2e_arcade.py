#!/usr/bin/env python3
"""End-to-end check of the 🕹️ Arcade with three students in headless Chromium.

  * Leo finishes every mission (the real way), so the Arcade opens for him by itself.
  * Mia is let in early by the teacher. Zed isn't, and never sees the tab.
  * Leo starts from a starter, makes a mistake and fixes it, names and posts a game.
  * Mia plays it from the Class Arcade: the play counts, Leo gets coins, her score
    goes on the 🏆 table. She remixes it.
  * The game box can't read the page's storage or cookies.

It needs the internet (Python comes from the Pyodide CDN). Use a fresh state file:

    MAZE_PORT=8177 MAZE_STATE_FILE=/tmp/arcade-state.json python3 server.py
    python3 tools/e2e_arcade.py --port 8177 --shots /tmp/arcade-shots
"""

import argparse
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel        # noqa: E402
import server       # noqa: E402
import wd           # noqa: E402

PAL = {"key": "e2erocket", "title": "Rocket", "size": 16, "speed": 6, "palette": ["#1b1530", "#ff5fa2"],
       "frames": ["." * 100 + "1" * 56 + "." * 100], "names": [""]}
QUICK = '''# Ends by itself, for the test
plays = load(0) + 1        # 💾 how many times this player has played it
save(plays)
score = 0
def update():
    global score
    score += 1
    if score % 5 == 0:
        tone("C4"); tone("E4", 0.3, "sine"); tone(784, 0.1, "triangle")
    if score == 20:
        game_over(42)
def draw():
    clear("teal")
    sprite("rocket", 10, 10, 64)
    text(f"{score}", 200, 150)
'''


class Report:
    def __init__(self):
        self.rows = []

    def check(self, what, ok, detail=""):
        self.rows.append((what, bool(ok), detail))
        print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  -> {str(detail)[:300]}"), flush=True)


def call(base, path, data=None):
    req = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def join(d, base, name):
    d.go(base + "/pixel")
    d.wait("return !!document.getElementById('name') && !document.getElementById('join').hidden || !document.getElementById('app').hidden", 15, "join form")
    if not d.js("return document.getElementById('app').hidden"):
        return
    d.send("#name", name)
    d.click("#joinButton")
    d.wait("return !document.getElementById('app').hidden", 15, "app")
    time.sleep(1)
    d.js("document.querySelectorAll('.sheet:not([hidden]) [data-close], .news-card button').forEach(b => b.click())")


def in_frame(d, fn):
    d.request("POST", f"/session/{d.sid}/frame", {"id": d.request("POST", f"/session/{d.sid}/element", {"using": "css selector", "value": "#arcFrame"})})
    try:
        return fn()
    finally:
        d.request("POST", f"/session/{d.sid}/frame/parent", {})


def console(d):
    return d.js("return document.getElementById('arcConsole').innerText")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8177)
    ap.add_argument("--shots", default="/tmp/arcade-shots")
    ap.add_argument("--width", type=int, default=1366)
    ap.add_argument("--height", type=int, default=768)
    args = ap.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    os.makedirs(args.shots, exist_ok=True)
    r = Report()
    tag = str(int(time.time()) % 10000)
    names = {k: f"{k} {tag}" for k in ("Leo", "Mia", "Zed")}
    ids = {k: call(base, "/join", {"name": n})["id"] for k, n in names.items()}
    for k, pid in ids.items():
        call(base, "/pixel/news", {"id": pid})
    call(base, "/pixel/save", {"id": ids["Leo"], "drawing": PAL})
    call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "open", "level": pixel.LEVEL_ORDER[-1]})
    fails = []
    for key in pixel.LEVEL_ORDER:
        out = call(base, "/pixel/run", {"id": ids["Leo"], "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})
        if out.get("error") or not (out.get("stars") or [False])[0]:
            fails.append((key, out.get("error")))
    call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "open", "level": pixel.LEVEL_ORDER[0]})
    for pid in ids.values():         # the one-time cards of prizes and magic already won would cover the page
        call(base, "/pixel/news", {"id": pid, "prizes": True})
        call(base, "/pixel/news", {"id": pid, "magic": True})
    r.check("setup: Leo finishes every mission", not fails, fails[:3])
    r.check("the Arcade opened for Leo by itself", call(base, f"/pixel/arcade?id={ids['Leo']}")["open"])
    r.check("Zed's Arcade is shut", not call(base, f"/pixel/arcade?id={ids['Zed']}")["open"])
    call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "let_in", "name": names["Mia"], "on": True})
    call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "room", "on": True})
    view = call(base, f"/pixel/arcade?id={ids['Mia']}")
    r.check("Mia (Hang out, missions not done) can't make games or play yet: nothing's posted", not view["open"] and not view["play"], view)

    leo, mia, zed = (wd.new(args.width, args.height) for _ in range(3))
    try:
        # ---- Zed: no tab ----
        join(zed, base, names["Zed"])
        r.check("Zed doesn't see the Arcade tab", zed.js("return document.getElementById('tabArcade').hidden"))

        # ---- Mia waits in the Hang out ----
        join(mia, base, names["Mia"])
        mia.click("#tabHang")
        mia.wait("return !document.getElementById('hangView').hidden", 15, "Mia in the Hang out")
        r.check("Mia has no Arcade tab before any game is posted", mia.js("return document.getElementById('tabArcade').hidden"))

        # ---- Leo makes a game ----
        join(leo, base, names["Leo"])
        leo.js("document.getElementById('tabArcade') && showView('draw')")
        time.sleep(1)
        r.check("Leo sees the Arcade tab", not leo.js("return document.getElementById('tabArcade').hidden"))
        leo.js("const x = document.querySelector('.joy-sheet .joy-close'); x && x.click()")     # the 🎡 wheel from finishing every mission
        leo.click("#tabArcade")
        leo.wait("return document.querySelectorAll('[data-starter]').length >= 5", 15, "starters")
        leo.shot(f"{args.shots}/1-home.png")
        leo.click('[data-starter="dodge"]')
        leo.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "editor")
        t0 = time.time()
        ok = leo.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 60)
        r.check("the Dodge starter opens and runs", ok, console(leo))
        print(f"   (Python started in {time.time() - t0:.1f}s)")
        r.check("the code is highlighted", leo.js("return document.querySelectorAll('#arcHl .kw').length > 5"))
        in_frame(leo, lambda: leo.click("#veil"))
        time.sleep(1.5)
        leo.shot(f"{args.shots}/2-editing.png")
        leo.js("Joy.sync(Object.assign({}, S.lv, {level: S.lv.level + 1, spins: S.lv.spins + 1}))")       # ⭐ a level up while playing
        time.sleep(2)
        r.check("🎡 a level up doesn't cover the game in the Arcade", not leo.exists(".joy-sheet"))
        leo.click('nav [data-view="draw"]')
        ok = leo.wait("return !!document.querySelector('.joy-sheet')", 5)
        r.check("…it waits until Leo leaves the Arcade", ok)
        leo.js("const x = document.querySelector('.joy-sheet .joy-close'); x && x.click()")
        leo.click("#tabArcade")
        leo.wait("return document.getElementById('arcMain').dataset.mode === 'edit'", 10, "editor again")

        # a mistake on line 3, then Go to line
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.setSelectionRange(0, 0); document.execCommand('insertText', false, 'x = 1\\ny = 2\\nprint(z)\\n')")
        leo.click("#arcRun")
        # Leaving the Arcade put Python to sleep (to free memory), so it starts again first: slow on a busy machine
        ok = leo.wait("return !!document.querySelector('.arc-error')", 45)
        r.check("a mistake shows its line", ok and "Line 3" in console(leo) and "NameError" in console(leo), console(leo))
        r.check("💡 the mistake comes with a plain tip", "Python doesn't know z yet" in console(leo), console(leo))
        r.check("the gutter marks line 3", leo.js("return (document.querySelector('#arcGutter b') || {}).textContent") == "3")
        leo.click(".arc-error [data-line]")
        r.check("Go to line picks line 3", leo.js("const b = document.getElementById('arcCode'); return b.value.slice(b.selectionStart, b.selectionEnd)") == "print(z)")
        leo.shot(f"{args.shots}/3-mistake.png")

        # a while loop that never ends: the game is stopped and the line is named
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, arguments[0])",
               "x = 0\ndef update():\n    while x < 10:\n        pass\ndef draw():\n    clear()\n")
        leo.click("#arcRun")
        leo.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 30, "run frozen")
        in_frame(leo, lambda: leo.click("#veil"))
        ok = leo.wait("return /froze/.test(document.getElementById('arcConsole').innerText)", 15)
        r.check("a frozen game is stopped and points at its while loop", ok and "line 3" in console(leo)
                and leo.js("return (document.querySelector('#arcGutter b') || {}).textContent") == "3", console(leo))
        leo.shot(f"{args.shots}/3b-frozen.png")

        # Enter keeps the indent and adds one after a colon; Tab indents
        leo.js("const b = document.getElementById('arcCode'); b.value = ''; b.dispatchEvent(new Event('input', {bubbles: true}));")
        leo.send("#arcCode", "def f():\nreturn 1")
        r.check("Enter after a colon indents", leo.js("return document.getElementById('arcCode').value") == "def f():\n    return 1",
                repr(leo.js("return document.getElementById('arcCode').value")))

        # the real game: a quick one that ends with a score
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, arguments[0])", QUICK)
        leo.js("const t = document.getElementById('arcTitle'); t.value = 'Quick Rocket'; t.dispatchEvent(new Event('input', {bubbles: true}))")
        leo.click("#arcRun")
        leo.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 20, "run quick")
        in_frame(leo, lambda: leo.click("#veil"))
        ok = leo.wait("return /Game over: score 42/.test(document.getElementById('arcConsole').innerText)", 10)
        r.check("game_over(42) reaches the page", ok, console(leo))
        leo.click("#arcPost")
        ok = leo.wait("return /In the Arcade/.test(document.getElementById('arcPost').textContent)", 10)
        r.check("Leo posts it", ok, leo.js("return document.getElementById('arcPost').textContent + ' | ' + document.getElementById('arcConsole').innerText"))
        leo.shot(f"{args.shots}/4-posted.png")
        r.check("it's in the Class Arcade list", "Quick Rocket" in leo.text("#arcClass"))
        r.check("its card has a picture of the game", leo.exists("#arcClass .arc-card img"))

        # ↩ Back to posted: break it, then go back
        r.check("no ↩ button while nothing changed", leo.js("return document.getElementById('arcRevert').hidden"))
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, 'oops(')")
        leo.wait("return !document.getElementById('arcRevert').hidden", 5, "revert shows")
        leo.click("#arcRevert")
        r.check("↩ asks first", "Really" in leo.text("#arcRevert"))
        leo.click("#arcRevert")
        ok = leo.wait("return /game_over\\(42\\)/.test(document.getElementById('arcCode').value)", 10)
        r.check("↩ brings back the posted code", ok, leo.js("return document.getElementById('arcCode').value.slice(0, 60)"))

        coins = call(base, f"/pixel/state?id={ids['Leo']}")["hang"]["coins"]

        # ---- Mia hears about it in the Hang out, then plays it ----
        ok = mia.wait("return /made a game/.test(document.getElementById('hangBanner').innerText) || !document.getElementById('tabArcade').hidden", 15)
        r.check("a banner in the Hang out tells Mia, and her Arcade tab appears", ok and not mia.js("return document.getElementById('tabArcade').hidden"),
                mia.js("return document.getElementById('hangBanner').innerText"))
        mia.shot(f"{args.shots}/4b-banner.png")
        mia.click("#tabArcade")
        mia.wait("return /Quick Rocket/.test(document.getElementById('arcClass').innerText)", 15, "Mia sees it")
        mia.click("#arcClass [data-play]")
        mia.wait("return document.getElementById('arcMain').dataset.mode === 'play'", 10, "play mode")
        mia.wait("return /Play again|⏹/.test(document.getElementById('arcTop').innerText) && !document.getElementById('arcStop').disabled", 60, "started")
        in_frame(mia, lambda: mia.click("#veil"))
        ok = mia.wait("return /42/.test(document.getElementById('arcScores').innerText)", 15)
        r.check("Mia's score goes on the table", ok, mia.text("#arcScores"))
        mia.shot(f"{args.shots}/5-played.png")
        mia.click("#arcFull")
        ok = mia.wait("return document.fullscreenElement && document.fullscreenElement.classList.contains('arc-stage')", 5)
        r.check("⛶ Full screen fills the screen with the game", ok)
        mia.js("document.exitFullscreen && document.exitFullscreen()")
        time.sleep(1)
        game = call(base, f"/pixel/arcade?id={ids['Mia']}")["class"][0]
        r.check("the play counted", game["plays"] == 1, game)
        time.sleep(1)
        saved = call(base, f"/pixel/arcade/game?id={ids['Mia']}&gid={game['gid']}").get("saved")
        r.check("💾 the game's save() is kept for Mia", saved == "1", saved)
        r.check("Leo got coins for a new player", call(base, f"/pixel/state?id={ids['Leo']}")["hang"]["coins"] > coins)
        mia.click("#arcSeeCode")
        r.check("👀 Code shows the game's code", "game_over(42)" in mia.text("#arcScores"))
        r.check("Mia can't remix or make games yet", not mia.exists("#arcRemix") and mia.js("return document.getElementById('arcNew').hidden")
                and "🔒" in mia.text("#arcMine"))
        mia.shot(f"{args.shots}/5b-code.png")

        # ---- 🐛 Mia's play crashes Leo's other game: Leo sees it in his editor ----
        crashy = call(base, "/pixel/arcade", {"id": ids["Leo"], "action": "new"})["gid"]
        call(base, "/pixel/arcade", {"id": ids["Leo"], "action": "save", "gid": crashy, "title": "Crashy",
                                     "code": "n = 0\ndef update():\n    global n\n    n += 1\n    if n == 5:\n        print(1 / 0)\ndef draw():\n    clear()\n"})
        call(base, "/pixel/arcade", {"id": ids["Leo"], "action": "post", "gid": crashy})
        mia.js("Arcade.open()")
        mia.wait("return /Crashy/.test(document.getElementById('arcClass').innerText)", 10, "Crashy listed")
        mia.click(f'#arcClass [data-play="{crashy}"]')
        mia.wait("return !document.getElementById('arcStop').disabled", 60, "Crashy started")
        in_frame(mia, lambda: mia.click("#veil"))
        ok = mia.wait("return /maker will see it/.test(document.getElementById('arcConsole').innerText)", 10)
        r.check("a crash while playing tells the player its maker will see it", ok, console(mia))
        time.sleep(1)
        leo.js("Arcade.open()")
        leo.wait(f"return !!document.querySelector('#arcMine [data-edit=\"{crashy}\"]')", 10, "Crashy in My games")
        leo.click(f'#arcMine [data-edit="{crashy}"]')
        ok = leo.wait("return /Players hit this: Line 6: ZeroDivisionError/.test(document.getElementById('arcConsole').innerText)", 10)
        r.check("🐛 the maker sees what players hit, with the line", ok, console(leo))
        leo.shot(f"{args.shots}/5c-bug-report.png")

        # ---- Leo remixes his own game from the Class Arcade ----
        before = len(call(base, f"/pixel/arcade?id={ids['Leo']}")["mine"])
        quick = next(g["gid"] for g in call(base, f"/pixel/arcade?id={ids['Leo']}")["class"] if g["title"] == "Quick Rocket")
        leo.click(f'#arcClass [data-play="{quick}"]')
        leo.wait("return document.getElementById('arcMain').dataset.mode === 'play' && !!document.getElementById('arcRemix')", 10, "Leo play mode")
        leo.click("#arcRemix")
        leo.wait("return document.getElementById('arcMain').dataset.mode === 'edit' && /remix/.test(document.getElementById('arcTitle').value)", 10, "remix opens")
        r.check("🔁 Remix makes a copy in My games", len(call(base, f"/pixel/arcade?id={ids['Leo']}")["mine"]) == before + 1)

        # ---- more of Python: numpy loads by itself; pygame says what to use instead ----
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, arguments[0])",
               "import numpy as np\nprint('numpy says', int(np.arange(5).sum()))\ndef draw():\n    clear()\n")
        leo.click("#arcRun")
        ok = leo.wait("return /numpy says 10/.test(document.getElementById('arcConsole').innerText)", 90)
        r.check("import numpy works", ok, console(leo))
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, 'import pygame\\n')")
        leo.click("#arcRun")
        ok = leo.wait("return /pygame can't/.test(document.getElementById('arcConsole').innerText)", 20)
        r.check("import pygame explains itself", ok, console(leo))

        # ---- the box can't reach the page ----
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.select(); document.execCommand('insertText', false, arguments[0])",
               "import js\ntry:\n    print('LEAK', js.localStorage.getItem('pixelId'))\nexcept Exception as e:\n    print('sealed:', type(e).__name__)\ndef draw():\n    clear()\n")
        leo.click("#arcRun")
        leo.wait("return /sealed|LEAK/.test(document.getElementById('arcConsole').innerText)", 20, "seal test")
        r.check("the game can't read the page's storage", "LEAK" not in console(leo), console(leo))

        # ---- the teacher puts it on the projector ----
        zed.go(base + "/pixel/show")
        time.sleep(3)
        gid = quick
        call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "arcade_big", "gid": gid})
        ok = zed.wait("return !document.getElementById('arcadeShow').hidden", 10)
        r.check("🎬 Big screen opens the game on the projector", ok)
        def projector_ready():
            zed.request("POST", f"/session/{zed.sid}/frame", {"id": zed.request("POST", f"/session/{zed.sid}/element", {"using": "css selector", "value": "#arcadeShowFrame"})})
            try:
                return zed.wait("return /Click to play/.test(document.getElementById('veil').innerText)", 40)
            finally:
                zed.request("POST", f"/session/{zed.sid}/frame/parent", {})
        r.check("the projector's game loads and waits for a click", projector_ready())
        r.check("the projector shows the high scores", "42" in zed.text("#arcadeShowScores"))
        zed.shot(f"{args.shots}/6-projector.png")

        # ---- the teacher page's Arcade box ----
        zed.go(base + "/pixel/teacher")
        zed.wait("return !!document.getElementById('gate')", 10, "teacher page")
        zed.js("try { sessionStorage.setItem('pixelKey', arguments[0]); } catch (e) {}", server.ADMIN_KEY)
        zed.go(base + "/pixel/teacher")
        ok = zed.wait("return /Has it:/.test(document.getElementById('arcadeOpen').innerText)", 15)
        r.check("the teacher sees who has the Arcade", ok and names["Leo"] in zed.text("#arcadeOpen"), zed.js("return document.getElementById('arcadeOpen').innerText"))
        zed.click("#arcadeLook")
        ok = zed.wait("return /Quick Rocket/.test(document.getElementById('arcadeList').innerText)", 10)
        r.check("👀 Look at the games lists it with its code", ok and "game_over(42)" in zed.js("return document.getElementById('arcadeList').textContent"))
        zed.js("document.querySelectorAll('#arcadeList details').forEach(d => d.open = true)")
        zed.click("#arcadeList [data-arcade-score]")
        ok = zed.wait("return /Removed/.test(document.getElementById('arcadeNote').innerText)", 10)
        left = call(base, f"/pixel/arcade/game?id={ids['Leo']}&gid={gid}")["scores"]
        r.check("✕ removes a high score from the teacher page", ok and not any(names["Mia"] == s["name"] for s in left), left)
        zed.click("#arcadePlayOn")
        time.sleep(1)
        off = call(base, f"/pixel/arcade?id={ids['Mia']}")["play"]
        zed.click("#arcadePlayOn")
        time.sleep(1)
        on = call(base, f"/pixel/arcade?id={ids['Mia']}")["play"]
        r.check("the teacher's switch keeps playing to the makers, and back", off is False and on is True, (off, on))
        zed.js("document.getElementById('t-arcade').scrollIntoView()")
        zed.shot(f"{args.shots}/7-teacher.png")

        # ---- 📚 Lesson time starts while Leo is typing: he's moved to Code and nothing is lost ----
        mine_gid = leo.js("return document.getElementById('arcCode').dataset.gid")
        leo.js("const b = document.getElementById('arcCode'); b.focus(); b.setSelectionRange(0, 0); document.execCommand('insertText', false, '# typed just before Lesson time\\n')")
        call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "lesson_time", "need": 1})
        ok = leo.wait("return document.getElementById('arcadeView').hidden && !document.getElementById('stageView').hidden", 30)
        r.check("📚 Lesson time moves an Arcade student to Code", ok)
        saved = next((g["code"] for g in call(base, f"/pixel/arcade?id={ids['Leo']}").get("mine", []) if g["gid"] == mine_gid), "")
        r.check("…and what they'd just typed is saved", saved.startswith("# typed just before Lesson time"), saved[:60])
        leo.click("#tabArcade")
        time.sleep(1)
        r.check("…and the Arcade stays shut until it's over", leo.js("return document.getElementById('arcadeView').hidden"))
        call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "lesson_time", "need": 0})

        # ---- Zed has drawn nothing: "pal" is Pip, so the starters still work ----
        call(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "arcade_let_in", "name": names["Zed"], "on": True})
        join(zed, base, names["Zed"])
        zed.js("document.getElementById('shelf').hidden = true")
        zed.click("#tabArcade")
        zed.wait("return document.querySelectorAll('[data-starter]').length >= 6", 15, "Zed's starters")
        zed.click('[data-starter="dodge"]')
        ok = zed.wait("return /Running/.test(document.getElementById('arcConsole').innerText)", 60)
        r.check("a student who has drawn nothing can run a starter (pal is Pip)", ok, console(zed))

        for who, d in (("Leo", leo), ("Mia", mia), ("Zed", zed)):
            bad = [l for l in d.logs() if l["level"] == "SEVERE" and "favicon" not in l["message"]]
            r.check(f"no console errors for {who}", not bad, bad[:3])
    finally:
        for d in (leo, mia, zed):
            d.close()
    failed = [w for w, ok, _ in r.rows if not ok]
    print(f"\n{len(r.rows) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
