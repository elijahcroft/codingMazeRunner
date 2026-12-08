#!/usr/bin/env python3
"""End-to-end check of 🗂️ cards in a real browser (the Fact Cards chapter and My card).

A student codes the Pet card mission and the win card says My card is open. In the Hang out's
🧢 Me pane they code a card: a broken one shows a plain message, a good one shows its facts, and
what's being typed survives the pane being rebuilt. 👋 Do → Show my card pops it up. A friend
(joined over HTTP) has a card too: a high-five shows it in the banner. The teacher clears the
friend's card and every screen drops it, and Whose card? puts a card on the board.

The server must already be running, with a fresh --state file:

    MAZE_PORT=8131 MAZE_STATE_FILE=/tmp/cards-state.json python3 server.py
    python3 tools/e2e_cards.py --port 8131

It reuses the WebDriver client in tools/e2e_coach.py and the Hang out helpers in
tools/e2e_hang.py (stdlib only). This is a tool, not a unittest: it is not named test_*.py.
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
import e2e_hang as hang  # noqa: E402


def post(base, path, data):
    req = urllib.request.Request(base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=30) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8131)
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

    teach = lambda **kw: post(base, "/pixel/teacher", dict(key=server.ADMIN_KEY, **kw))
    teach(action="tabs", on=False)                       # every Hang out button open
    teach(action="open", level=pixel.LEVEL_ORDER[-1])    # and every mission, so the friend can do Pet card first
    f1 = pixel.LEVEL_ORDER.index("f1")
    name, friend = f"Cards {random.randint(1000, 9999)}", f"Pal {random.randint(1000, 9999)}"
    me = post(base, "/join", {"name": name})["id"]
    post(base, "/pixel/save", {"id": me, "drawing": dict(pixel.PIP, key="cardpal", title="Cardy")})
    for key in pixel.LEVEL_ORDER[:f1]:
        post(base, "/pixel/run", {"id": me, "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})
    for who in ("news", "magic", "prizes"):
        post(base, "/pixel/news", {"id": me} if who == "news" else {"id": me, who: True})
    pal = post(base, "/join", {"name": friend})["id"]
    for key in pixel.LEVEL_ORDER[:3] + ["f1"]:          # the Hang out opens at 3 missions
        post(base, "/pixel/run", {"id": pal, "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})

    d = Driver(args.driver, args.browser, 1024, 600)
    try:
        d.request("POST", f"/session/{d.sid}/url", {"url": base + "/pixel"})
        d.wait("return !document.getElementById('join').hidden", 25)
        d.send("#name", name)
        d.click("#joinButton")
        d.wait("return typeof S !== 'undefined' && !!S && !document.getElementById('app').hidden", 30)
        hang.close_level_cards(d)
        time.sleep(1.5)

        # 🗂️ Pet card in the Code page: the win card says My card is open.
        d.js("document.querySelector('nav [data-view=\"stage\"]').click()")
        time.sleep(1)
        d.js("openMission('f1')")
        time.sleep(1.5)
        d.js("var t = document.querySelector('[data-coach=tryDone]'); if (t) t.click()")
        time.sleep(.5)
        d.js("var b = [...document.querySelectorAll('button')].find(b => b.offsetParent && /type it myself/.test(b.innerText)); if (b) b.click()")
        d.js("document.getElementById('code').value = arguments[0]; document.getElementById('code').dispatchEvent(new Event('input'))", pixel.LEVEL_BY_KEY["f1"]["reference"])
        d.js("document.getElementById('runButton').click()")
        time.sleep(.8)
        d.js("document.getElementById('runButton').click()")
        d.wait("return !document.getElementById('win').hidden", 30)
        line, end = "", time.time() + 8
        while time.time() < end and "card about you" not in line:
            d.js("var g = document.getElementById('giftOpen'); if (g) g.click()")
            line = d.js("var e = document.querySelector('.win-mycard'); return e ? e.innerText : ''") or ""
            time.sleep(.5)
        check("the Pet card win says My card is open", "card about you" in line, line)
        d.js("document.getElementById('win').hidden = true")

        # 🧢 Me → My card
        d.js("document.querySelector('nav [data-view=\"hang\"]').click()")
        d.wait("return typeof roomInfo !== 'undefined' && roomInfo && roomInfo.you !== null && !document.getElementById('hangView').hidden", 30)
        time.sleep(1.5)
        hang.pane(d, "me")
        check("the Me pane has a card box", d.js("return !!document.getElementById('cardCode')"))
        d.js("document.getElementById('cardCode').value = 'me = {\"food\": pizza}'")
        hang.click_room(d, "[data-cardsave]")
        time.sleep(1)
        msg = d.js("return document.getElementById('cardMsg').innerText") or ""
        check("a broken card says what's wrong", "quotes" in msg, msg)
        d.js("const t = document.getElementById('cardCode'); t.focus(); t.value = 'me = {\"fo'; t.setSelectionRange(9, 9); buildRoomButtons()")
        kept = d.js("const t = document.getElementById('cardCode'); return [t.value, document.activeElement === t]")
        check("what's being typed survives the pane being rebuilt", kept == ['me = {"fo', True], kept)
        d.js("document.getElementById('cardCode').value = 'me = {\"food\": \"pizza\", \"pet\": \"cat\"}'")
        hang.click_room(d, "[data-cardsave]")
        time.sleep(1.2)
        chips = d.js("var c = document.querySelector('.card-show'); return c ? c.innerText : ''") or ""
        check("a good card shows its facts", "pizza" in chips and "cat" in chips, chips)
        check("the first card wins the Card Maker trophy", "cardmaker" in get(base, f"/pixel/state?id={me}").get("badges_got", []) or
              any(b.get("key") == "cardmaker" and b.get("got") for b in get(base, f"/pixel/state?id={me}").get("badges", [])))
        d.js("document.querySelectorAll('.joy-sheet').forEach(e => e.remove())")

        # 👋 Do → Show my card
        hang.pane(d, "do")
        hang.click_room(d, "[data-showcard]")
        said, end = False, time.time() + 4
        while time.time() < end and not said:
            said = d.js("return document.body.innerText.includes('food: pizza')")
            time.sleep(.3)
        check("Show my card pops it up over the pal", said)

        # A friend with a card: a high-five shows it.
        post(base, "/pixel/room/do", {"id": pal, "what": "join"})
        post(base, "/pixel/room/do", {"id": pal, "what": "card", "code": 'me = {"pet": "dog", "food": "tacos"}'})
        time.sleep(2)
        hang.pane(d, "place")
        seat = None
        for _ in range(20):
            seat = hang.seat_of(d, friend)
            if seat:
                break
            time.sleep(.5)
        hang.click_js(d, f'#bigMap [data-bm-friend="{seat}"]')
        time.sleep(1.5)
        banner = ""
        for _ in range(3):
            spot = next((m for m in hang.members(d) if m["seat"] == seat and not m["me"]), None)
            if not spot:
                break
            d.js("document.getElementById('hangBanner').hidden = true")
            hang.tap_world(d, spot["x"], spot["y"])
            end = time.time() + 3
            while time.time() < end and "tacos" not in banner:
                banner = d.js("var b = document.getElementById('hangBanner'); return b && !b.hidden ? b.innerText : ''") or ""
                time.sleep(.3)
            if "tacos" in banner:
                break
        check("a high-five shows the friend's card", "tacos" in banner and "dog" in banner, [banner[:120], seat])

        # 🧑‍🏫 The teacher clears the friend's card, then puts ours on the board.
        teach(action="card_clear", id=pal)
        time.sleep(2.5)
        check("a cleared card goes from every screen", d.js("const m = roomStage.state.room.find(m => m.seat === arguments[0]); return !!m && !m.card", seat))
        teach(action="card_board", id=me)
        board = get(base, "/pixel/lesson?after=0")
        check("Whose card? puts the card on the board with no name", board.get("kind") == "card" and board.get("name") == "" and
              ["food", "pizza"] in board.get("card", []), board)
        errors = [l for l in d.logs() if l.get("level") == "SEVERE"]
        check("no console errors", not errors, errors[:3])
    finally:
        d.close()
    print(json.dumps({"checks": checks, "problems": problems, "ok": not problems}, indent=2))
    print(f"{checks - len(problems)}/{checks} checks passed")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
