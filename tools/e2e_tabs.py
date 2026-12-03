#!/usr/bin/env python3
"""End-to-end check of 🔓 the step-by-step Hang out, in a real browser.

A new student with 3 missions comes into the Hang out: six buttons are open and
Home, Pets, Shop, Art, Make and Party are shut. A shut one says how many missions
are left and has a Code button. Two more missions open Home and Pets: the win card
says so, they get a NEW tag, and a banner says so back in the Hang out. The
teacher's switch opens every button at once and puts the steps back.

The server must already be running, with a fresh --state file:

    MAZE_PORT=8130 MAZE_STATE_FILE=/tmp/tabs-state.json python3 server.py
    python3 tools/e2e_tabs.py --port 8130

It reuses the small WebDriver client in tools/e2e_coach.py (stdlib only). This is a
tool, not a unittest: it is not named test_*.py.
"""

import argparse
import json
import os
import random
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pixel  # noqa: E402
import server  # noqa: E402  (only for the admin key)
from e2e_coach import Driver  # noqa: E402


def post(base, path, data):
    req = urllib.request.Request(base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8130)
    ap.add_argument("--driver", default="chromedriver")
    ap.add_argument("--browser", default="/usr/bin/chromium")
    args = ap.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    problems, checks = [], 0

    def check(what, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            problems.append(f"{what}: {detail}")
            print("PROBLEM:", what, detail, flush=True)

    name = f"Tabs {random.randint(1000, 9999)}"
    me = post(base, "/join", {"name": name})["id"]
    post(base, "/pixel/news", {"id": me})
    post(base, "/pixel/save", {"id": me, "drawing": dict(pixel.PIP, key="tabspal", title="Tabby")})
    for key in pixel.LEVEL_ORDER[:3]:
        post(base, "/pixel/run", {"id": me, "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})

    d = Driver(args.driver, args.browser, 1024, 600)
    try:
        d.request("POST", f"/session/{d.sid}/url", {"url": base + "/pixel"})
        d.wait("return !document.getElementById('join').hidden", 25)
        d.send("#name", name)
        d.click("#joinButton")
        d.wait("return typeof S !== 'undefined' && !!S && !document.getElementById('app').hidden", 30)
        time.sleep(2)
        d.js("document.querySelectorAll('.joy-sheet').forEach(e => e.remove())")
        d.js("document.querySelector('nav [data-view=\"hang\"]').click()")
        d.wait("return typeof roomInfo !== 'undefined' && roomInfo && roomInfo.you !== null && !document.getElementById('hangView').hidden", 30)
        time.sleep(1.5)
        shut = d.js("return [...document.querySelectorAll('#roomTabs .shut')].map(b => b.dataset.pane).sort()")
        check("a new student has seven shut buttons", shut == sorted(["home", "pets", "shop", "art", "make", "party", "island"]), shut)
        d.js("document.querySelector('#roomTabs [data-pane=\"home\"]').click()")
        time.sleep(.6)
        card = d.js("var c = document.querySelector('.shut-card'); return c ? c.innerText : ''")
        check("a shut button says how many missions are left", "opens after 2 more missions" in card, card[:120])
        check("a shut button has a Code button", d.js("return !!document.querySelector('[data-shut-code]')"))
        d.js("document.querySelector('[data-shut-code]').click()")
        d.wait("return !document.getElementById('stageView').hidden", 15)
        check("the Code button goes to Code", True)
        d.js("document.querySelectorAll('.joy-sheet').forEach(e => e.remove())")
        nxt = d.js("var e = document.querySelector('.next-prize'); return e ? e.innerText : ''")
        check("the Code page says what opens next", "Home" in nxt and "Pets" in nxt, nxt[:120])

        # 🔮 Pip's check stands before the fourth mission: answer it like a student, trying each choice until it's right.
        out = post(base, "/pixel/check", {"id": me})
        for n, q in enumerate((out.get("check") or {}).get("questions", [])):
            for choice in range(len(q["choices"]) if q["kind"] == "guess" else q["code"].count("\n") + 1):
                got = post(base, "/pixel/check", {"id": me, "n": n, "choice": choice})
                if got.get("passed") or (got.get("check") or {"questions": [{}] * (n + 1)})["questions"][n].get("done"):
                    break
        # Two more missions, the second one played in the page so the win card shows.
        post(base, "/pixel/run", {"id": me, "level": pixel.LEVEL_ORDER[3], "code": pixel.LEVEL_BY_KEY[pixel.LEVEL_ORDER[3]]["reference"]})
        key = pixel.LEVEL_ORDER[4]
        d.js(f"openMission('{key}')")
        time.sleep(1.5)
        d.js("var b = [...document.querySelectorAll('button')].find(b => b.offsetParent && /type it myself/.test(b.innerText)); if (b) b.click()")
        d.js("document.getElementById('code').value = arguments[0]; document.getElementById('code').dispatchEvent(new Event('input'))", pixel.LEVEL_BY_KEY[key]["reference"])
        d.js("document.getElementById('runButton').click()")
        time.sleep(.8)
        d.js("document.getElementById('runButton').click()")
        d.wait("return !document.getElementById('win').hidden", 30)
        line = d.js("var e = document.querySelector('.win-tabs'); return e ? e.innerText : ''")
        check("the win card says Home and Pets opened", "Home" in line and "Pets" in line, line)
        d.js("document.getElementById('win').hidden = true; document.querySelectorAll('.joy-sheet').forEach(e => e.remove())")
        d.js("document.querySelector('nav [data-view=\"hang\"]').click()")
        seen, end = "", time.time() + 12         # banners take turns now: an unlock (🔓 Dragon horns) can come first, then this one
        while time.time() < end and "New in your Hang out" not in seen:
            seen = d.js("var b = document.getElementById('hangBanner'); return b && !b.hidden ? b.innerText : ''") or ""
            time.sleep(.3)
        fresh = d.js("return [...document.querySelectorAll('#roomTabs .fresh')].map(b => b.dataset.pane).sort()")
        check("the new buttons have a NEW tag", fresh == ["home", "pets"], fresh)
        check("a banner says what's new", "New in your Hang out" in seen, seen[:100])
        still = d.js("return [...document.querySelectorAll('#roomTabs .shut')].map(b => b.dataset.pane).sort()")
        check("five buttons are still shut", still == sorted(["shop", "art", "make", "party", "island"]), still)

        # The teacher's switch: everything at once, then back to steps.
        post(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "tabs", "on": False})
        time.sleep(3)
        check("the teacher can open every button", d.js("return document.querySelectorAll('#roomTabs .shut').length") == 0)
        post(base, "/pixel/teacher", {"key": server.ADMIN_KEY, "action": "tabs", "on": True})
        time.sleep(3)
        check("and put the steps back", d.js("return document.querySelectorAll('#roomTabs .shut').length") == 5)
        errors = [l for l in d.logs() if l.get("level") == "SEVERE"]
        check("no console errors", not errors, errors[:3])
    finally:
        d.close()
    print(json.dumps({"checks": checks, "problems": problems, "ok": not problems}, indent=2))
    print(f"{checks - len(problems)}/{checks} checks passed")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
