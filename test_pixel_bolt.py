"""🤖 Bolt, the lost robot, and 🤝 secret handshakes."""
import unittest
from unittest.mock import patch

import pixel
import pixel_bolt
import pixel_items
import server
from test_pixel_power import Base as PowerBase


class Base(PowerBase):
    def setUp(self):
        super().setUp()
        self.ben = self.kid("Ben")

    def bolt(self, p=None, **more):
        return self.do("bolt", p, **more)

    def seat(self, p):
        return server.pixel_room["here"][p["id"]]["seat"]

    def shake(self, code, a=None, b=None):
        return self.do("shake", a or self.ana, seat=self.seat(b or self.ben), code=code)

    def five(self):
        server.pixel_room["here"][self.ana["id"]]["fived"] = 0
        return self.do("five", seat=self.seat(self.ben))

    def last(self, kind):
        return [e for e in server.pixel_room["events"] if e["kind"] == kind][-1]


class Bolt(Base):
    def test_it_hides_somewhere_new_each_day_and_can_be_found_once(self):
        places = server.hang_places()
        spots = [pixel_bolt.lost_place(day, places) for day in range(8)]
        self.assertTrue(all(a != b for a, b in zip(spots, spots[1:])))
        view = server.bolt_view(server.pixel_entry(self.ana))
        self.assertFalse(view["found"])
        self.assertIn(view["lost"]["place"], places)
        before = server.pixel_entry(self.ana)["coins"]
        self.assertTrue(self.bolt(do="find")["ok"])
        self.assertEqual(server.pixel_entry(self.ana)["coins"], before + pixel_bolt.FOUND_COINS)
        self.assertIn("error", self.bolt(do="find"))
        self.assertIsNotNone(server.room_row(server.pixel_room["here"][self.ana["id"]])["bolt"])
        self.assertIsNone(server.room_row(server.pixel_room["here"][self.ben["id"]])["bolt"])

    def test_it_is_lost_again_the_next_day_and_keeps_its_code(self):
        self.bolt(do="find")
        self.bolt(code="jump()\nbeep()")
        with patch.object(server, "bolt_day", return_value=server.bolt_day() + 1):
            view = server.bolt_view(server.pixel_entry(self.ana))
            self.assertFalse(view["found"])
            self.assertEqual(view["xp"], 1)
            self.bolt(do="find")
            self.assertEqual(self.bolt()["code"], "jump()\nbeep()")

    def test_it_has_to_be_found_before_it_can_be_coded(self):
        self.assertIn("error", self.bolt(code="beep()\njump()"))

    def test_new_code_makes_it_grow_and_the_same_code_does_not(self):
        self.bolt(do="find")
        self.assertFalse(self.bolt(code=pixel_bolt.starter(0))["charged"])
        out = self.bolt(code="beep()\nspin()")
        self.assertTrue(out["charged"])
        self.assertEqual(out["view"]["xp"], 1)
        self.assertFalse(self.bolt(code="beep()\nspin()")["charged"])
        out = self.bolt(code="beep()\ndance()\njump()")
        self.assertTrue(out["grew"])
        self.assertEqual(out["power"], "lights")
        self.assertIn("lights()", out["chips"])
        self.assertTrue(self.last("bolt")["grew"])

    def test_a_power_it_does_not_have_says_how_to_get_it(self):
        self.bolt(do="find")
        out = self.bolt(code="fly()")
        self.assertFalse(out["ran"])
        self.assertIn("5 more new things", out["message"])

    def test_powers_are_steps_of_their_own(self):
        steps, error = pixel_bolt.run("for i in range(2):\n    beep()\n    fly()", 5)
        self.assertIsNone(error)
        self.assertEqual([s["name"] for s in steps], ["beep", "fly"] * 2)

    def test_error_lines_are_the_students_own(self):
        _, error = pixel_bolt.run("beep()\njump(", 30)
        self.assertIn("Line 2", error)
        _, error = pixel_bolt.run("beep()\nright(3)", 30)
        self.assertIn("Bolt can't right()", error)
        self.assertNotIn("", error)

    def test_words_follow_the_teachers_typing_rule(self):
        self.bolt(do="find")
        self.bolt(code='beep()\nsay("rude words")')
        self.assertNotIn("rude words", str(self.last("bolt")))
        self.assertIn("error", self.bolt(code='say("fly")'))

    def test_a_friend_can_click_it_to_see_its_code(self):
        self.bolt(do="find")
        self.bolt(code="spin()\nbeep()")
        self.do("poke", self.ben)
        server.pixel_room["here"][self.ana["id"]]["bolted"] = 0
        self.assertTrue(self.bolt(self.ben, do="poke", seat=self.seat(self.ana))["ok"])
        self.assertEqual([s["do"] for s in self.last("bolt")["steps"]], ["spin", "power"])
        self.assertEqual(self.bolt(self.ben, do="poke", seat=self.seat(self.ana))["error"], "wait")
        self.assertIn("error", self.bolt(self.ana, do="poke", seat=self.seat(self.ben)))

    def test_it_wakes_a_sleepy_pal(self):
        self.empty()
        self.assertTrue(self.bolt(do="find")["ok"])
        self.assertEqual(self.bolt(code="jump()\nbeep()")["bars"], 2)

    def test_help_comes_after_a_few_misses_and_works(self):
        for solved in ({}, {next(k for k in pixel.LEVEL_ORDER if pixel.LEVEL_BY_KEY[k]["chapter"] >= 2): [True] * 3}):
            p = self.kid("Cal" + str(len(solved)))
            server.pixel_entry(p)["solved"].update(solved)
            self.bolt(p, do="find")
            self.assertIsNone(self.bolt(p, code="nope()")["answer"])
            answer = self.bolt(p, code="nope()")["answer"]
            self.assertTrue(self.bolt(p, code=answer)["charged"])


class Shake(Base):
    def test_both_halves_play_on_a_high_five_and_pay_both_once(self):
        self.five()
        self.assertNotIn("shake", self.last("five"))
        coins = [server.pixel_entry(p)["coins"] for p in (self.ana, self.ben)]
        out = self.shake("spin()\nhearts()")
        self.assertFalse(out["done"])
        self.assertEqual(self.last("shake")["other"], self.seat(self.ben))
        out = self.shake("wave()\nspin()", self.ben, self.ana)
        self.assertTrue(out["done"])
        five = self.last("five")
        self.assertEqual([[s["do"] for s in half] for half in five["shake"]], [["wave", "spin"], ["spin", "hearts"]])
        for p, was, extra in zip((self.ana, self.ben), coins, (server.TINKER_COINS, 0)):
            self.assertEqual(server.pixel_entry(p)["coins"], was + extra + pixel_bolt.SHAKE_COINS)
            self.assertEqual(server.pixel_entry(p)["shake_count"], 1)
        self.shake("dance()", self.ben, self.ana)
        self.assertEqual(server.pixel_entry(self.ben)["shake_count"], 1)
        self.five()
        self.assertEqual([s["do"] for s in self.last("five")["shake"][1]], ["dance"])

    def test_it_is_only_for_friends_who_have_high_fived(self):
        self.assertIn("High-five Ben", self.shake("spin()")["error"])

    def test_the_starter_has_to_be_changed(self):
        self.five()
        out = self.shake(pixel_bolt.SHAKE_STARTER)
        self.assertFalse(out["charged"])
        self.assertEqual(server.pixel_entry(self.ana)["shakes"], {})

    def test_mistakes_and_moves_it_cannot_do_are_explained(self):
        self.five()
        self.assertIn("🐞", self.shake("spin(")["message"])
        self.assertIn("handshake can't right()", self.shake("right(3)")["message"])

    def test_words_follow_the_teachers_typing_rule(self):
        self.five()
        self.shake('spin()\nsay("rude words")')
        self.shake("wave()", self.ben, self.ana)
        self.assertNotIn("rude words", str(server.pixel_room["events"]))

    def test_a_friend_who_left_says_so(self):
        self.five()
        seat = self.seat(self.ben)
        server.room_leave(self.ben["id"])
        self.assertIn("left", self.do("shake", seat=seat, code="spin()")["error"])

    def test_finishing_one_wakes_both(self):
        self.five()
        self.shake("spin()\nwave()")
        for p in (self.ana, self.ben):
            self.empty(p)
        self.assertTrue(self.shake("dance()\nwave()", self.ben, self.ana)["charged"])
        for p in (self.ana, self.ben):
            self.assertGreater(server.power_mine(server.pixel_entry(p))["left"], .5)

    def test_a_long_handshake_is_cut_short(self):
        self.five()
        self.shake("for i in range(14):\n    spin()")
        self.assertEqual(len(server.shake_steps(self.ana, self.ben["id"])), pixel_bolt.SHAKE_STEPS)


class Cave(Base):
    def setUp(self):
        super().setUp()
        self.cal = self.kid("Cal")

    def cave(self, p, **more):
        server.pixel_room["here"][p["id"]].update(tinkered=0)
        return server.room_do(p, dict(more, what="cave"))

    def answer(self, n):
        return pixel_bolt.cave_job(server.bolt_day(), server.pixel_room["cave"]["opened"], n)["answer"]

    def light(self, p, n):
        return self.cave(p, stone=n, code=self.answer(n))

    def open(self):
        return [self.light(p, n) for n, p in enumerate((self.ana, self.ben, self.cal))]

    def test_three_students_open_it_and_everyone_can_walk_in(self):
        self.assertNotIn("cavern", server.hang_places())
        self.assertIn("error", self.cave(self.ana, do="go"))
        outs = self.open()
        self.assertEqual([o["done"] for o in outs], [False, False, True])
        self.assertEqual(outs[0]["coins"], pixel_bolt.CAVE_COINS)
        self.assertEqual(server.hang_places()[-1], "cavern")
        dee = self.kid("Dee")
        self.assertTrue(self.cave(dee, do="go")["ok"])
        self.assertGreaterEqual(server.pixel_room["here"][dee["id"]]["x"], server.cave_left())
        self.assertIn("Ana, Ben and Cal", server.pixel_feed[-1]["text"])

    def test_each_student_lights_one_until_everyone_here_has(self):
        self.assertTrue(self.light(self.ana, 0)["charged"])
        self.assertIn("ask a friend", self.light(self.ana, 1)["error"])
        self.assertIn("lit this stone already", self.light(self.ben, 0)["error"])
        server.room_leave(self.ben["id"])
        server.room_leave(self.cal["id"])
        self.assertTrue(self.light(self.ana, 1)["charged"])          # the only one here: nobody is left to ask
        self.assertTrue(self.light(self.ana, 2)["done"])

    def test_it_shuts_once_the_hang_out_is_empty(self):
        self.open()
        for p in (self.ana, self.ben, self.cal):
            server.room_leave(p["id"])
        self.kid("Dee")
        self.assertNotIn("cavern", server.hang_places())
        self.assertEqual(server.cave_view()["lit"], [None] * 3)

    def test_every_stone_can_be_answered_with_its_own_buttons(self):
        for day in range(40):
            for n in range(3):
                job = pixel_bolt.cave_job(day, 0, n)
                self.assertTrue(pixel.race_check(job, job["answer"])["ok"], job)

    def test_a_wrong_try_says_why_and_then_shows_an_answer(self):
        self.assertIsNone(self.cave(self.ana, stone=0, code="nope()")["answer"])
        answer = self.cave(self.ana, stone=0, code="nope()")["answer"]
        self.assertTrue(self.cave(self.ana, stone=0, code=answer)["charged"])

    def test_the_crystal_is_one_a_week(self):
        self.open()
        self.assertIn("Walk into", self.cave(self.ana, do="crystal")["error"])
        self.cave(self.ana, do="go")
        self.assertIn("You got the", self.cave(self.ana, do="crystal")["message"])
        self.assertTrue(self.cave(self.ana, do="crystal")["have"])
        self.assertEqual(len(server.pixel_entry(self.ana)["crystals"]), 1)
        self.assertIn("crystalcrown", server.pixel_owned(server.pixel_entry(self.ana)))
        self.assertTrue(self.cave(self.ana, do="note", n=3)["ok"])
        self.assertEqual(self.last("cavenote")["crystal"], 3)
        self.assertIn("error", self.cave(self.ana, do="note", n=99))

    def test_a_sleepy_pal_can_light_one_and_wakes(self):
        self.empty()
        self.assertTrue(self.light(self.ana, 0)["charged"])
        self.assertGreater(server.power_mine(server.pixel_entry(self.ana))["left"], .5)

    def test_nobodys_id_is_sent(self):
        self.open()
        self.assertNotIn(self.ana["id"], str(server.cave_view(self.ben)) + str(self.cave(self.ben)) + str(server.pixel_room["events"]))


class Bell(Base):
    def test_a_visit_rings_it_and_the_owner_hears(self):
        self.do("home")
        self.assertFalse(self.do("bell", code=pixel_bolt.BELL_STARTER)["charged"])
        self.assertTrue(self.do("bell", code='ring()\nhearts()\nsay("Hello!")')["charged"])
        self.do("home", out=True)
        server.home_of(server.pixel_entry(self.ana))["rang"] = 0
        out = self.do("home", self.ben, seat=self.seat(self.ana))
        bell = self.last("bell")
        self.assertEqual(out["bell"]["steps"], bell["steps"])          # the visitor's own screen plays it from here
        self.assertEqual([s["do"] for s in bell["steps"]], ["power", "hearts", "say"])
        self.assertEqual(bell["loc"], server.home_of(server.pixel_entry(self.ana))["id"])
        self.assertEqual((self.last("rang")["by"], self.last("rang")["coded"]), ("Ben", True))

    def test_it_is_coded_at_home_and_follows_the_typing_rule(self):
        self.assertIn("own home", self.do("bell", code="ring()")["error"])
        self.do("home")
        self.do("bell", code='ring()\nsay("rude words")')
        self.assertNotIn("rude words", str(self.last("bell")))
        self.assertIn("doorbell can't jump()", self.do("bell", code="jump()")["message"])

    def test_no_bell_still_tells_the_owner_so_they_can_make_one(self):
        self.do("home", self.ben, seat=self.seat(self.ana))
        self.assertFalse(self.last("rang")["coded"])
        self.assertFalse([e for e in server.pixel_room["events"] if e["kind"] == "bell"])


class Off(Base):
    def test_the_teacher_can_turn_it_off_and_nothing_is_lost(self):
        self.bolt(do="find")
        self.bolt(code="spin()\nbeep()")
        self.five()
        self.shake("spin()\nwave()")
        self.shake("dance()\nwave()", self.ben, self.ana)
        server.pixel_teacher({"action": "bolt", "on": False})
        self.assertIsNone(server.pixel_room["here"][self.ana["id"]]["bolt"])
        self.assertIsNone(server.bolt_view(server.pixel_entry(self.ana)))
        self.assertIn("error", self.bolt(code="jump()\nbeep()"))
        self.assertIn("error", self.shake("jump()\nwave()"))
        self.assertIn("error", self.do("cave"))
        self.assertIn("error", self.do("bell"))
        self.assertIsNone(server.cave_view(self.ana))
        self.five()
        self.assertNotIn("parts", self.last("five"))          # no new offers
        self.assertIn("shake", self.last("five"))             # the ones made still play
        server.pixel_teacher({"action": "bolt", "on": True})
        self.assertIsNotNone(server.pixel_room["here"][self.ana["id"]]["bolt"])
        self.assertEqual(self.bolt()["code"], "spin()\nbeep()")


class Prizes(Base):
    def test_coding_bolt_and_handshakes_win_things(self):
        entry = server.pixel_entry(self.ana)
        self.assertNotIn("antennahat", server.pixel_owned(entry))
        entry["bolt"], entry["shake_count"] = {"xp": 3}, 2
        self.assertLessEqual({"antennahat", "handhat"}, set(server.pixel_owned(entry)))
        self.assertLessEqual({"bolt", "shakes"}, set(pixel_items.CODE_GOALS))


if __name__ == "__main__":
    unittest.main()
