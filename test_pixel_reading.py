"""🔈 Reading help: the teacher turns on Read aloud and/or Big text for one student."""
import unittest
from pathlib import Path
from unittest.mock import patch

import pixel
import server

HERE = Path(__file__).parent


class ReadingHelp(unittest.TestCase):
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
        server.pixel_entry(p)
        return p

    def each(self, name, what, on):
        return server.pixel_teacher({"action": "reading_each", "name": name, "what": what, "on": on})

    def test_off_for_everyone_until_the_teacher_turns_it_on(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.assertEqual(server.reading_of(server.pixel_entry(ana)), {"read": False, "big": False})
        self.assertTrue(self.each("Ana", "read", True)["ok"])
        self.assertTrue(self.each("Ana", "big", True)["ok"])
        self.assertEqual(server.reading_of(server.pixel_entry(ana)), {"read": True, "big": True})
        self.assertEqual(server.reading_of(server.pixel_entry(ben)), {"read": False, "big": False})
        self.assertTrue(self.each("Ana", "read", False)["ok"])
        self.assertEqual(server.reading_of(server.pixel_entry(ana)), {"read": False, "big": True})

    def test_the_student_and_the_teacher_both_see_it(self):
        ana = self.kid("Ana")
        self.each("Ana", "big", True)
        self.assertEqual(server.pixel_state(ana)["reading"], {"read": False, "big": True})

    def test_bad_ones_are_refused(self):
        self.kid("Ana")
        self.assertIn("error", self.each("Nobody", "read", True))
        for what, on in (("loud", True), ("read", 1), ("read", "yes"), (None, True)):
            self.assertIn("error", self.each("Ana", what, on))

    def test_the_pages_use_it(self):
        page = (HERE / "pixel_page.js").read_text(encoding="utf-8")
        self.assertIn('classList.toggle("big-text"', page)
        self.assertIn("sayNow(", page)
        teacher = (HERE / "pixel_teacher.html").read_text(encoding="utf-8")
        self.assertIn('action: "reading_each"', teacher)
        self.assertIn("body.big-text #job", (HERE / "pixel.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
