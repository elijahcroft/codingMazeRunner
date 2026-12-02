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
        self.assertIn("🐛 Mia caught a Quote Caterpillar!", [row["text"] if isinstance(row, dict) else row for row in server.pixel_feed])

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


class Swarm(RoomBase):
    def setUp(self):
        super().setUp()
        self.ben = self.kid("Ben")
        server.pixel_entry(self.ben)["solved"].update({k: [True] * 3 for k in pixel.LEVEL_ORDER})
        self.sw = server.swarm_start()

    def go(self, p, bug):
        server.pixel_room["here"][p["id"]]["x"] = server.hang_places().index(bug["place"]) * pixel.PLACE_W + bug["x"]

    def solve(self, p, bug):
        self.go(p, bug)
        lines = self.do("swarm", p=p, bug=bug["id"])["lines"]
        pz = next(pz for pz in pixel_bugs.PUZZLES[bug["kind"]] if pz[1] == lines)
        self.do("swarm", p=p, bug=bug["id"], line=pz[2])
        return self.do("swarm", p=p, bug=bug["id"], line=pz[2], fix=pz[3])

    def test_it_has_enough_bugs_of_beginner_kinds_and_the_room_sees_it(self):
        self.assertEqual(len(self.sw["bugs"]), pixel_bugs.SWARM_MIN)
        self.assertTrue(all(b["kind"] in pixel_bugs.SWARM_KINDS for b in self.sw["bugs"]))
        view = server.room_view(self.ana, -1)["swarm"]
        self.assertEqual((view["of"], view["caught"]), (pixel_bugs.SWARM_MIN, 0))

    def test_each_student_gets_code_at_their_level(self):
        bug = next(b for b in self.sw["bugs"] if len(pixel_bugs.PUZZLES[b["kind"]]) > 1 and max(pz[0] for pz in pixel_bugs.PUZZLES[b["kind"]]) > 0)
        self.go(self.ana, bug)
        self.go(self.ben, bug)
        mine = self.do("swarm", bug=bug["id"])["lines"]
        theirs = self.do("swarm", p=self.ben, bug=bug["id"])["lines"]
        self.assertEqual(next(pz[0] for pz in pixel_bugs.PUZZLES[bug["kind"]] if pz[1] == mine), 0)
        self.assertGreater(next(pz[0] for pz in pixel_bugs.PUZZLES[bug["kind"]] if pz[1] == theirs), 0)

    def test_a_catch_is_for_everyone_and_a_second_try_hears_who(self):
        bug = self.sw["bugs"][0]
        out = self.solve(self.ana, bug)
        self.assertTrue(out["caught"])
        self.assertEqual(out["paid"], pixel_bugs.SWARM_COINS)
        self.assertEqual(server.swarm_view()["caught"], 1)
        self.assertNotIn(bug["id"], [b["id"] for b in server.swarm_view()["bugs"]])
        self.go(self.ben, bug)
        self.assertEqual(self.do("swarm", p=self.ben, bug=bug["id"])["taken"], "Ana")

    def test_catching_them_all_pays_every_catcher_a_bonus(self):
        coins = server.pixel_entry(self.ben)["coins"]
        for n, bug in enumerate(self.sw["bugs"]):
            out = self.solve(self.ana if n else self.ben, bug)
        self.assertTrue(out["done"])
        self.assertTrue(server.swarm_view()["done"])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins + pixel_bugs.SWARM_COINS + pixel_bugs.SWARM_BONUS)

    def test_it_flies_away_when_time_is_up(self):
        self.sw["until"] = 0
        self.assertIsNone(server.swarm_view())
        self.assertIn("error", self.do("swarm", bug=0))


class MakeABug(RoomBase):
    def setUp(self):
        super().setUp()
        server.pixel_class["made_bugs"] = []
        self.ben = self.kid("Ben")
        for p in (self.ana, self.ben):
            server.pixel_entry(p)["solved"].update({k: [True] * 3 for k in pixel.LEVEL_ORDER[:12]})
        server.pixel_entry(self.ana)["bugs"] = {"colon": 1, "quote": 1, "typo": 1}

    def make(self, p=None, **data):
        return server.bug_make(p or self.ana, dict({"lines": ["for i in range(3):", "    jump()"], "bad": 0, "broken": "for i in range(3)"}, **data))

    def test_it_needs_three_kinds_first(self):
        self.assertIn("Catch 3", self.make(self.ben)["error"])

    def test_a_good_one_is_kept_and_named(self):
        out = self.make()
        self.assertEqual(out["made"]["kind"], "colon")
        self.assertEqual(len(server.pixel_class["made_bugs"]), 1)
        self.assertEqual(self.make(lines=['say("Hi")', "jump()"], bad=1, broken="jmup()")["made"]["kind"], "typo")
        self.assertEqual(len(server.pixel_class["made_bugs"]), 1)        # one each: the new one takes the old one's place

    def test_mistakes_get_plain_reasons(self):
        self.assertIn("work", self.make(lines=["jump("], bad=0, broken="jump(")["error"])
        self.assertIn("change", self.make(broken="for i in range(3):")["error"])
        self.assertIn("still works", self.make(lines=['say("Hi")'], broken='say("Bye")')["error"])
        self.assertIn("kinder", self.make(lines=['say("you are dumb")'], broken='say("you are dumb)')["error"])
        self.assertIn("short", self.make(lines=['say("' + "a" * 50 + '")'], broken="x")["error"])

    def test_a_classmate_gets_it_as_a_wild_bug_and_the_maker_hears(self):
        self.make()
        wild = server.wild_today(self.ben)
        made = [i for i, b in enumerate(wild["bugs"]) if b.get("made")]
        self.assertEqual(len(made), 1)
        self.assertFalse([b for b in server.wild_today(self.ana)["bugs"] if b.get("made")])     # never your own
        i = made[0]
        view = next(v for v in server.wild_view(self.ben) if v["i"] == i)
        self.assertEqual((view["by"], view["lines"]), ("Ana", ["for i in range(3)", "    jump()"]))
        b = wild["bugs"][i]
        server.pixel_room["here"][self.ben["id"]]["x"] = server.hang_places().index(b["place"]) * pixel.PLACE_W + b["x"]
        coins = server.pixel_entry(self.ana)["coins"]
        self.do("bugwild", p=self.ben, i=i, line=0)
        out = self.do("bugwild", p=self.ben, i=i, line=0, fix="for i in range(3):")
        self.assertTrue(out["caught"])
        self.assertEqual(server.pixel_entry(self.ana)["coins"], coins + pixel_bugs.MADE_CAUGHT_COINS)
        self.assertEqual(server.pixel_class["made_bugs"][0]["caught"], 1)

    def test_a_beginner_does_not_get_one_they_cannot_read(self):
        self.make()
        cy = self.kid("Cy")
        server.pixel_entry(cy)["solved"]["a1"] = [True] * 3
        self.assertFalse([b for b in server.wild_today(cy)["bugs"] if b.get("made")])

    def test_the_teacher_can_take_one_away_and_it_leaves_the_world(self):
        self.make()
        server.wild_today(self.ben)
        made_id = server.pixel_class["made_bugs"][0]["id"]
        self.assertTrue(server.pixel_post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "bugmade_del", "bug": made_id})["ok"])
        self.assertEqual(server.pixel_class["made_bugs"], [])
        self.assertFalse([v for v in server.wild_view(self.ben) if v.get("by")])
