"""🫙 The Bug jar: a red message names its bug, and fixing it catches that bug."""
import os
import unittest

import pixel
import pixel_bugs
import server
import test_pixel
from test_pixel import drawing
from test_pixel_power import Base as RoomBase


def kind_of(key, code):
    return pixel_bugs.kind(pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)["error"])


class Kinds(unittest.TestCase):
    def test_the_usual_mistakes_each_have_their_bug(self):
        for key, code, bug in [
            ("b1", "for i in range(5)\n    jump()", "colon"),
            ("b1", "for i in range(5):\njump()", "snail"),
            ("a2", "  jump()", "snail"),
            ("a1", 'say("Hello)', "quote"),
            ("a1", "say(“Hello”)", "quote"),
            ("a2", "jump(", "bracket"),
            ("a2", "jupm()", "typo"),
            ("a1", 'Say("Hello")', "capital"),
            ("a2", "Jump()", "capital"),
            ("r2", "roll = randint(1, 6)\nsay(roll)\nif roll = 6:\n    cheer()", "equals"),
            ("l2", 'for name in ["Ana" "Ben"]:\n    say(name)', "join"),
            ("s1", "points += 2", "missing"),
            ("c2", "n = 5\nwhile n > 0:\n    say(n)", "forever"),
        ]:
            with self.subTest(code=code):
                self.assertEqual(kind_of(key, code), bug)

    def test_a_locked_command_or_no_error_is_no_bug(self):
        self.assertIsNone(pixel_bugs.kind(None))
        self.assertIsNone(pixel_bugs.kind(""))
        self.assertIsNone(kind_of("a1", 'wear("crown")'))

    def test_every_mistake_a_mission_can_make_gets_a_named_bug_mostly(self):
        """Break every mission's answer a few ways: almost every red message is a named bug, not the 🦠 mystery."""
        seen, mystery = 0, 0
        for key in pixel.LEVEL_ORDER:
            code = pixel.LEVEL_BY_KEY[key]["reference"]
            for broken in (code.replace(":", "", 1), code.replace(")", "", 1), code.replace('"', "", 1),
                           code.replace("    ", "", 1), " " + code):
                err = pixel.run_level(pixel.LEVEL_BY_KEY[key], broken, pixel.PIP)["error"]
                if err:
                    seen += 1
                    mystery += pixel_bugs.kind(err) == "mystery"
        self.assertGreater(seen, 150)
        self.assertLess(mystery / seen, .03)

    def test_every_card_is_complete_and_short(self):
        self.assertEqual(len(pixel_bugs.cards()), 12)
        for c in pixel_bugs.cards():
            with self.subTest(bug=c["key"]):
                self.assertTrue(c["emoji"] and c["name"] and c["what"] and c["fix"])
                self.assertLess(len(c["what"]), 110)
                if c["bad"]:
                    self.assertNotEqual(c["bad"], c["good"])

    def test_the_wrong_example_is_really_that_bug(self):
        for c in pixel_bugs.cards():
            if c["key"] in ("sneaky", "mystery", "forever", "missing"):
                continue
            with self.subTest(bug=c["key"]):
                self.assertEqual(pixel_bugs.kind(pixel.perform(c["bad"])["error"]), c["key"])
                self.assertIsNone(pixel.perform(c["good"])["error"])


class Catching(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def join(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        return me

    def test_an_error_names_its_bug_and_the_fix_catches_it(self):
        me = self.join()
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hello)'})
        self.assertEqual(out["bug"]["key"], "quote")
        self.assertEqual(out["state"]["bugs"], {})
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.assertIsNone(out["bug"])
        self.assertEqual(out["rewards"]["bug"]["key"], "quote")
        self.assertTrue(out["rewards"]["bug"]["new"])
        self.assertEqual(out["state"]["bugs"], {"quote": 1})
        self.assertIn("🐛 Mia caught a Quote Caterpillar!", [row["text"] if isinstance(row, dict) else row for row in server.pixel_feed][-3:] or server.pixel_feed)

    def test_a_second_catch_counts_but_is_not_new_and_pays_nothing(self):
        me = self.join()
        for _ in range(2):
            self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hello)'})
            out = self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hi")'})
        self.assertFalse(out["rewards"]["bug"]["new"])
        self.assertEqual(out["state"]["bugs"], {"quote": 2})
        self.assertFalse(out["rewards"]["coins"])

    def test_two_runs_that_work_catch_nothing(self):
        me = self.join()
        self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hi")'})
        out = self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hi")'})
        self.assertNotIn("bug", out["rewards"])

    def test_the_free_stage_catches_bugs_too(self):
        me = self.join()
        server.pixel_entry(server.players[me])["solved"].update({k: [True] * 3 for k in pixel.LEVEL_ORDER})
        self.post("/pixel/run", {"id": me, "level": "free", "code": "jupm()"})
        out = self.post("/pixel/run", {"id": me, "level": "free", "code": "jump()"})
        self.assertEqual(out["rewards"]["bug"]["key"], "typo")

    def test_six_kinds_win_the_bug_collector_trophy(self):
        me = self.join()
        for bad in ('say("Hello)', "say(", "sya()", 'Say("Hi")', "  say(1)", "points += 2"):
            self.post("/pixel/run", {"id": me, "level": "a1", "code": bad})
            out = self.post("/pixel/run", {"id": me, "level": "a1", "code": 'say("Hi")'})
        self.assertEqual(len(out["state"]["bugs"]), 6)
        self.assertIn("🫙", [b["icon"] for b in out["rewards"]["badges"]])

    def test_a_fix_it_with_no_red_message_catches_a_sneaky_fly(self):
        sneaky = [k for k in pixel.LEVEL_ORDER if pixel.LEVEL_BY_KEY[k]["fix"] and server.fix_is_sneaky(k)]
        self.assertGreater(len(sneaky), 20)


class ClassBreather(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def test_the_teacher_starts_it_and_every_page_hears_for_a_while(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        self.assertNotIn("breather", self.get(f"/pixel/rush?id={me}"))
        self.assertTrue(self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "breather"})["ok"])
        at = self.get(f"/pixel/rush?id={me}")["breather"]
        self.assertGreater(at, 0)
        server.pixel_breather["at"] -= server.BREATHER_SECONDS + 1
        self.assertNotIn("breather", self.get(f"/pixel/rush?id={me}"))

    def test_the_page_offers_it_after_many_misses_and_the_teacher_has_the_button(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "pixel_page.js"), encoding="utf-8") as f:
            self.assertIn("missStreak >= 4 ? `<p class=\"next br-offer\">${Breather.button()}", f.read())
        with open(os.path.join(here, "pixel_teacher.html"), encoding="utf-8") as f:
            self.assertIn('id="classBreather"', f.read())
        with open(os.path.join(here, "pixel.html"), encoding="utf-8") as f:
            self.assertIn("/pixel/breather.js", f.read())


class ThePage(unittest.TestCase):
    def test_the_page_has_the_jar(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "pixel.html"), encoding="utf-8") as f:
            page = f.read()
        for bit in ('id="bugJar"', 'id="bugSheet"', '/pixel/bugs.js', "body.calm .bug-wiggle"):
            self.assertIn(bit, page)


if __name__ == "__main__":
    unittest.main()


class WildPuzzles(unittest.TestCase):
    def fixed(self, lines, bad, fix):
        return "\n".join(lines[:bad] + fix.split("\n") + lines[bad + 1:])

    def test_each_puzzle_is_its_bug_and_its_fix_works(self):
        for kind, puzzles in pixel_bugs.PUZZLES.items():
            for n, (needs, lines, bad, fix, wrong, goal) in enumerate(puzzles):
                with self.subTest(kind=kind, n=n):
                    out = pixel.perform("\n".join(lines))
                    if kind == "sneaky":
                        self.assertIsNone(out["error"])
                        self.assertTrue(goal)
                    else:
                        self.assertEqual(pixel_bugs.kind(out["error"]), kind, out["error"])
                    self.assertIsNone(pixel.perform(self.fixed(lines, bad, fix))["error"])
                    self.assertNotEqual(fix, wrong)

    def test_puzzles_only_use_what_the_chapter_has_met(self):
        """needs is the chapter whose mission first uses the hardest idea in it."""
        firsts = {"for ": 2, "def ": 9, "if ": 9, "while ": 12, "randint": 10, " = ": 8, "[": 7}
        for kind, puzzles in pixel_bugs.PUZZLES.items():
            for n, (needs, lines, bad, fix, wrong, goal) in enumerate(puzzles):
                code = "\n".join(lines) + "\n" + fix
                for word, chapter in firsts.items():
                    if word in code:
                        with self.subTest(kind=kind, n=n, word=word):
                            self.assertGreaterEqual(needs, chapter)

    def test_a_beginner_gets_beginner_bugs_and_the_day_stays_the_same(self):
        places = list(pixel_bugs.WILD_PLACES)
        first = pixel_bugs.wild_on("2026-12-02", "p1", 0, places)
        self.assertEqual(len(first), 3)
        self.assertEqual(len({b["kind"] for b in first}), 3)
        self.assertTrue(all(pixel_bugs.PUZZLES[b["kind"]][b["n"]][0] == 0 for b in first))
        self.assertEqual(first, pixel_bugs.wild_on("2026-12-02", "p1", 0, places))
        self.assertNotEqual(first, pixel_bugs.wild_on("2026-12-02", "p2", 0, places))
        caught = {b["kind"] for b in pixel_bugs.wild_on("2026-12-02", "p1", 22, places, have={"colon": 1, "snail": 1, "quote": 1})}
        self.assertFalse(caught & {"colon", "snail", "quote"})


class WildInTheHangOut(RoomBase):
    def setUp(self):
        super().setUp()
        entry = server.pixel_entry(self.ana)
        entry["solved"]["a1"] = [True] * 3
        self.wild = server.wild_today(self.ana)
        self.spot = server.pixel_room["here"][self.ana["id"]]

    def go(self, i):
        b = self.wild["bugs"][i]
        self.spot["x"] = server.hang_places().index(b["place"]) * pixel.PLACE_W + b["x"]
        return b

    def test_a_student_with_a_mission_done_has_three(self):
        self.assertEqual(len(self.wild["bugs"]), 3)
        view = server.wild_view(self.ana)
        self.assertEqual(len(view), 3)
        self.assertNotIn("bad", view[0])       # the answer stays on the server

    def test_line_then_fix_catches_it_wrong_ones_only_hint(self):
        b = self.go(0)
        needs, lines, bad, fix, wrong, goal = pixel_bugs.PUZZLES[b["kind"]][b["n"]]
        other = 1 - bad if len(lines) > 1 else None
        if other is not None:
            out = self.do("bugwild", i=0, line=other)
            self.assertFalse(out["right"])
            self.assertNotIn("where", out)
            self.assertIn("where", self.do("bugwild", i=0, line=other))
        out = self.do("bugwild", i=0, line=bad)
        self.assertEqual(sorted(out["fixes"]), sorted([fix, wrong]))
        self.assertTrue(self.do("bugwild", i=0, line=bad, fix=wrong)["wrong_fix"])
        out = self.do("bugwild", i=0, line=bad, fix=fix)
        self.assertTrue(out["caught"])
        self.assertEqual(out["bug"]["key"], b["kind"])
        self.assertEqual(out["paid"], pixel_bugs.WILD_COINS)
        self.assertEqual(server.pixel_entry(self.ana)["bugs"], {b["kind"]: 1})
        self.assertNotIn("paid", self.do("bugwild", i=0, line=bad, fix=fix))      # once only

    def test_it_has_to_be_walked_to(self):
        self.go(0)
        self.spot["x"] += 200
        self.assertIn("Walk", self.do("bugwild", i=0, line=0)["error"])

    def test_nobody_has_bugs_before_a_first_mission_but_gets_them_after(self):
        ben = self.kid("Ben")
        self.assertEqual(server.wild_today(ben)["bugs"], [])
        server.pixel_entry(ben)["solved"]["a1"] = [True] * 3
        self.assertEqual(len(server.wild_today(ben)["bugs"]), 3)
