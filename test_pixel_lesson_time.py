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
        self.assertEqual(server.pixel_state(ana)["lesson"], {"done": 0, "need": 2})
        self.assertIn("lesson", server.room_do(ana, {"what": "join"})["error"])
        self.finish(ana, 1)
        self.assertEqual(server.lesson_of(ana), {"done": 1, "need": 2})
        server.pixel_entry(ana)["remixed"].append(pixel.LEVEL_ORDER[0])
        self.assertIsNone(server.lesson_of(ana))
        self.assertTrue(server.room_do(ana, {"what": "join"})["ok"])

    def test_a_student_who_joins_later_has_it_too(self):
        self.start(1)
        self.assertEqual(server.lesson_of(self.kid("Late")), {"done": 0, "need": 1})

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

    def test_bad_numbers(self):
        for bad in (None, -1, 99, "2", True):
            self.assertIn("error", server.pixel_teacher({"action": "lesson_time", "need": bad}))


if __name__ == "__main__":
    unittest.main()
