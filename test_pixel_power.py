"""🔋 Pal power and 🔧 Tinker tags: coding keeps the Hang out going."""
import time
import unittest
from unittest.mock import patch

import pixel
import pixel_power
import server


class Base(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved)])
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1, "power": "normal"}     # 🔋 off by default; these tests are about it on
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.ana = self.kid("Ana")

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["hang_let_in"] = True
        self.assertTrue(server.room_do(p, {"what": "join"})["ok"])
        return p

    def do(self, what, p=None, **more):
        p = p or self.ana
        server.pixel_room["here"][p["id"]].update(tinkered=0, toyed=0)
        return server.room_do(p, dict(more, what=what))

    def empty(self, p=None):
        mine = server.power_mine(server.pixel_entry(p or self.ana))
        mine.update(left=0.0, empty_at=time.time() - 10000)
        return mine

    def tinker(self, code, toy="splash"):
        return self.do("tinker", toy=toy, place="park", code=code)


class Power(Base):
    def test_it_runs_down_only_in_the_hang_out(self):
        now, spot = time.time(), server.pixel_room["here"][self.ana["id"]]
        for i in range(46):
            spot["power_at"] = now - 20
            server.power_touch(self.ana, now)
        self.assertEqual(server.power_mine(server.pixel_entry(self.ana))["left"], 0)
        self.assertTrue(spot["sleepy"])
        server.room_leave(self.ana["id"])
        server.power_mine(server.pixel_entry(self.ana))["left"] = .5
        server.power_touch(self.ana, now + 5000)
        self.assertEqual(server.power_mine(server.pixel_entry(self.ana))["left"], .5)

    def test_leaving_and_coming_back_never_fills_it(self):
        self.empty()
        self.do("leave")
        server.room_do(self.ana, {"what": "join"})
        self.assertTrue(server.power_view(self.ana)["sleepy"])

    def test_sleepy_can_walk_and_talk_but_not_play(self):
        self.empty()
        for what, more in (("walk", {"x": 100, "y": .5}), ("say", {"text": "Hello!"}), ("rest", {"name": "sit"}), ("go", {"name": "park"}),
                           ("home", {}), ("home", {"out": True}), ("move", {"name": "wave"})):
            self.assertNotIn("sleepy", self.do(what, **more), what)
        for what, more in (("toy", {"name": "splash", "x": 160, "y": .3}), ("move", {"name": "dance"}), ("fx", {"name": "hearts"}), ("fish", {}),
                           ("buy", {"key": "x"}), ("furnish", {}), ("dig", {}), ("make", {}), ("game", {"action": "create", "kind": "tag"})):
            self.assertTrue(self.do(what, **more).get("sleepy"), what)
        self.assertNotIn("sleepy", self.do("game", action="create", kind="code"))     # a Code race is coding

    def test_a_drawing_in_progress_can_be_finished(self):
        self.empty()["empty_at"] = time.time() - 60
        self.assertNotIn("sleepy", self.do("make"))

    def test_a_game_going_on_is_never_stopped(self):
        self.empty()
        server.pixel_room["game"] = {"joined": [1], "phase": "playing", "kind": "tag"}
        spot = server.pixel_room["here"][self.ana["id"]]
        self.assertFalse(server.power_stops(self.ana, dict(spot, seat=1), "game", {"action": "tag"}))

    def test_off_fill_and_bad_speeds(self):
        self.empty()
        self.assertTrue(server.pixel_teacher({"action": "power_fill", "name": "Ana"})["ok"])
        self.assertEqual(server.power_view(self.ana), {"bars": 5, "sleepy": False})
        self.empty()
        self.assertIn("error", server.pixel_teacher({"action": "power", "speed": "huge"}))
        server.pixel_teacher({"action": "power", "speed": "off"})
        self.assertIsNone(server.power_view(self.ana))
        self.assertNotIn("sleepy", self.do("move", name="dance"))

    def test_chest_and_mission_charge(self):
        self.empty()
        job = pixel.chest_job("park", server.chests_today(server.pixel_entry(self.ana))["day"])
        self.assertTrue(self.do("chest", place="park", code=job["answer"])["open"])
        self.assertEqual(server.power_view(self.ana)["bars"], 3)
        code = pixel.LEVEL_BY_KEY["a1"]["reference"]
        server.pixel_record(self.ana, "a1", code, pixel.run_level(pixel.LEVEL_BY_KEY["a1"], code, pixel.PIP))
        self.assertEqual(server.power_view(self.ana)["bars"], 5)
        self.empty()
        server.pixel_record(self.ana, "a1", code, pixel.run_level(pixel.LEVEL_BY_KEY["a1"], code, pixel.PIP))
        self.assertTrue(server.power_view(self.ana)["sleepy"])      # the same mission again adds nothing

    def test_teacher_page_sees_it(self):
        self.empty()
        row = server.pixel_overview()["students"][0]
        self.assertEqual(row["power"], {"bars": 0, "sleepy": True, "coded": 0, "in": True})


class Tinker(Base):
    def test_every_toy_has_a_word_and_code_that_runs(self):
        self.assertEqual(set(server.TOY_WORDS), set(pixel.HANG_TOYS))
        for toy in pixel.HANG_TOYS:
            for lv in (0, 1):
                steps, error = pixel_power.run(toy, pixel_power.starter(toy, lv))
                self.assertIsNone(error)
                self.assertIn("play", [s["do"] for s in steps])

    def test_a_change_charges_and_everyone_gets_it(self):
        self.empty()
        out = self.tinker("splash()\nsplash()\njump()")
        self.assertTrue(out["charged"])
        self.assertEqual(out["bars"], 2)
        ben = self.kid("Ben")
        self.do("toy", ben, name="splash", x=160, y=.3)
        self.assertEqual([s["do"] for s in server.pixel_room["events"][-1]["steps"]], ["play", "play", "jump"])
        self.assertEqual(server.tinkers_view(), [{"place": "park", "name": "splash", "by": "Ana", "of": "fountain"}])
        next(iter(server.pixel_room["tinkers"].values()))["until"] = 0
        self.do("toy", ben, name="splash", x=160, y=.3)
        self.assertNotIn("steps", server.pixel_room["events"][-1])

    def test_the_starter_and_repeats_add_nothing(self):
        for toy in ("splash", "apples"):
            for lv in (0, 1):
                self.assertFalse(self.tinker(pixel_power.starter(toy, lv), toy)["charged"])
        self.assertTrue(self.tinker("splash()\njump()")["charged"])
        self.assertFalse(self.tinker("splash()\njump()")["charged"])
        self.assertFalse(self.tinker("splash()\n\njump()   # hi")["charged"])
        self.assertFalse(self.tinker("apples()\njump()", "apples")["charged"])      # the same code at another toy

    def test_number_flipping_runs_out(self):
        got = [self.tinker(f"for i in range({n}):\n    splash()")["charged"] for n in (3, 4, 5, 6)]
        self.assertEqual(got, [True, True, False, False])
        self.assertTrue(self.tinker("for i in range(3):\n    splash()\n    jump()")["charged"])

    def test_nobody_gets_stuck(self):
        entry = server.pixel_entry(self.ana)
        for lv in (0, 1):
            if lv:
                entry["solved"][next(k["key"] for k in pixel.LEVELS if k["chapter"] == 2)] = [True, False, False]
            for _ in range(20):
                self.assertFalse(self.tinker("splash(")["ran"])
                out = self.tinker("splash(")
                self.assertTrue(self.tinker(out["answer"])["charged"], out["answer"])

    def test_mistakes_name_the_students_line(self):
        for code, line in (("splash()\njmp()", "Line 2"), ("splash(\n", "Line 1"), ("jump()\nfor i in range(2)\n    splash()", "Line 2")):
            message = self.tinker(code)["message"]
            self.assertTrue(message.startswith("🐞 " + line + ":"), message)
            self.assertEqual(message.count("Line "), 1, message)
        self.assertIn("A toy can't rain()", self.tinker("rain()")["message"])

    def test_words_follow_the_typing_rule(self):
        self.assertFalse(self.tinker('say("rude")')["ran"])
        self.assertNotIn("rude", str(server.pixel_room["events"]))
        server.pixel_room["words"] = True
        self.assertTrue(self.tinker('say("Any words")')["charged"])

    def test_bad_asks(self):
        for toy, place in (("nope", "park"), ("splash", "nope"), ([], "park"), ("splash", [])):
            self.assertEqual(self.do("tinker", toy=toy, place=place, code="x").get("error"), "bad")
        self.assertIn("error", self.tinker("x" * 2000))
        self.assertIn("error", self.do("tinker", toy="splash", place="park", code=5))
        self.assertFalse(self.tinker("while True:\n    splash()")["ran"])


if __name__ == "__main__":
    unittest.main()
