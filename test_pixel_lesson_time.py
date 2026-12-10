"""📚 Lesson time: the teacher makes everyone do some missions before anything else opens."""
import unittest
from unittest.mock import patch

import pixel
import server


class LessonTime(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved)])
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["hang_let_in"] = True
        return p

    def finish(self, p, n):
        entry = server.pixel_entry(p)
        for key in [k for k in pixel.LEVEL_ORDER if k not in entry["solved"]][:n]:
            entry["solved"][key] = [True, False, False]

    def start(self, n):
        self.assertTrue(server.pixel_teacher({"action": "lesson_time", "need": n})["ok"])

    def test_locked_until_done(self):
        ana = self.kid("Ana")
        self.finish(ana, 3)
        self.assertTrue(server.room_do(ana, {"what": "join"})["ok"])
        self.start(2)
        self.assertNotIn(ana["id"], server.pixel_room["here"])       # taken out of the Hang out
        self.assertEqual(server.pixel_state(ana)["lesson"], {"done": 0, "need": 2, "mins_left": 0})
        self.assertIn("lesson", server.room_do(ana, {"what": "join"})["error"])
        self.finish(ana, 1)
        self.assertEqual(server.lesson_of(ana), {"done": 1, "need": 2, "mins_left": 0})
        server.pixel_entry(ana)["remixed"].append(pixel.LEVEL_ORDER[0])
        self.assertIsNone(server.lesson_of(ana))
        self.assertTrue(server.room_do(ana, {"what": "join"})["ok"])

    def test_minutes_on_code_as_well(self):
        ana = self.kid("Ana")
        self.assertTrue(server.pixel_teacher({"action": "lesson_time", "need": 1, "mins": 10})["ok"])
        self.finish(ana, 1)                                   # the mission is done, the minutes aren't
        self.assertEqual(server.lesson_of(ana), {"done": 1, "need": 1, "mins_left": 10})
        server.lesson_clock(ana, "hang", "", 600)             # time anywhere but Code doesn't count
        server.lesson_clock(ana, "stage", "a2", 9 * 60 + 30)
        self.assertEqual(server.lesson_of(ana)["mins_left"], 1)
        server.lesson_clock(ana, "stage", "a2", 30)
        self.assertIsNone(server.lesson_of(ana))
        ben = self.kid("Ben")                                 # the minutes alone don't open it either
        server.lesson_clock(ben, "stage", "a1", 600)
        self.assertEqual(server.lesson_of(ben), {"done": 0, "need": 1, "mins_left": 0})
        self.assertIn("error", server.pixel_teacher({"action": "lesson_time", "need": 1, "mins": 999}))
        with open("pixel_page.js", encoding="utf-8") as f:
            self.assertIn("mins_left", f.read())
        with open("pixel_teacher.html", encoding="utf-8") as f:
            self.assertIn('id="lessonMins"', f.read())

    def test_a_student_who_joins_later_has_it_too(self):
        self.start(1)
        self.assertEqual(server.lesson_of(self.kid("Late")), {"done": 0, "need": 1, "mins_left": 0})

    def test_off_and_let_go(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.start(3)
        self.assertTrue(server.pixel_teacher({"action": "lesson_let_go", "name": "Ana"})["ok"])
        self.assertIsNone(server.lesson_of(ana))
        self.assertIsNotNone(server.lesson_of(ben))
        self.start(0)
        self.assertIsNone(server.lesson_of(ben))

    def test_everything_already_done_is_never_locked(self):
        ana = self.kid("Ana")
        entry = server.pixel_entry(ana)
        self.finish(ana, len(pixel.LEVEL_ORDER))
        entry["remixed"] = list(pixel.LEVEL_ORDER)
        entry["fixed"] = [k for k in pixel.LEVEL_ORDER if pixel.LEVEL_BY_KEY[k]["fix"]]
        self.start(2)
        self.assertIsNone(server.lesson_of(ana))

    def test_each_student_can_have_their_own_number(self):
        ana, ben, cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        each = lambda name, need: server.pixel_teacher({"action": "lesson_each", "name": name, "need": need})
        self.assertTrue(each("Ana", 1)["ok"])        # fewer for Ana
        self.assertTrue(each("Ben", 4)["ok"])        # more for Ben
        self.assertTrue(each("Cy", 0)["ok"])         # Cy is never locked
        self.start(2)
        self.assertEqual(server.lesson_of(ana), {"done": 0, "need": 1, "mins_left": 0})
        self.assertEqual(server.lesson_of(ben), {"done": 0, "need": 4, "mins_left": 0})
        self.assertIsNone(server.lesson_of(cy))
        self.finish(ana, 1)
        self.assertIsNone(server.lesson_of(ana))
        self.assertTrue(each("Ben", None)["ok"])     # back to the class's number
        self.assertEqual(server.lesson_of(ben), {"done": 0, "need": 2, "mins_left": 0})
        rows = {s["name"]: s for s in server.pixel_overview()["students"]}
        self.assertEqual((rows["Ana"]["lesson_own"], rows["Ben"]["lesson_own"], rows["Cy"]["lesson_own"]), (1, None, 0))

    def test_more_to_do_takes_them_out_of_the_hang_out(self):
        ana = self.kid("Ana")
        self.finish(ana, 2)
        self.start(1)
        self.finish(ana, 1)
        self.assertTrue(server.room_do(ana, {"what": "join"})["ok"])
        server.pixel_teacher({"action": "lesson_each", "name": "Ana", "need": 3})
        self.assertNotIn(ana["id"], server.pixel_room["here"])

    def test_bad_each(self):
        self.kid("Ana")
        for bad in (-1, 11, "2", True):
            self.assertIn("error", server.pixel_teacher({"action": "lesson_each", "name": "Ana", "need": bad}))
        self.assertIn("error", server.pixel_teacher({"action": "lesson_each", "name": "Nobody", "need": 2}))

    def test_bad_numbers(self):
        for bad in (None, -1, 99, "2", True):
            self.assertIn("error", server.pixel_teacher({"action": "lesson_time", "need": bad}))


if __name__ == "__main__":
    unittest.main()
