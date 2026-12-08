"""🧭 Where is the class stuck: the mission most students here have 2+ misses on, and what the teacher can do."""
import time
import unittest
from unittest.mock import patch

import pixel
import server


class Stuck(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_online", {}), ("pixel_class", {}), ("pixel_notes", {})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name, key, misses, online=True):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["misses"][key] = misses
        server.pixel_online[p["id"]] = {"seen": time.time() - (0 if online else 999), "mission": key}
        return p

    def teacher(self, **data):
        return server.pixel_teacher(dict(key=server.ADMIN_KEY, **data))

    def test_the_mission_most_are_stuck_on(self):
        self.assertIsNone(server.stuck_now())
        self.kid("Ana", "b2", 3)
        self.assertIsNone(server.stuck_now())                # one student is a 🙋 Needs you, not the class
        self.kid("Ben", "b2", 2)
        self.kid("Cy", "e1", 2)
        self.kid("Dan", "e1", 1)                             # trying, not stuck
        self.kid("Eve", "e1", 5, online=False)               # gone
        st = server.stuck_now()
        self.assertEqual((st["key"], st["names"], st["chapter"]), ("b2", ["Ana", "Ben"], pixel.CHAPTERS[pixel.LEVEL_BY_KEY["b2"]["chapter"]]["key"]))
        self.assertEqual(self.teacher(action="stuck_hint", mission="b2"), {"ok": True, "sent": 2})
        self.assertIn(pixel.LEVEL_BY_KEY["b2"]["hints"][0], server.pixel_notes["id-Ana"]["text"])
        self.assertNotIn("id-Cy", server.pixel_notes)
        self.assertIn("error", self.teacher(action="stuck_hint", mission="e1"))

    def test_bug_of_the_day_can_take_that_mission(self):
        key = next(k for k in pixel.LEVEL_ORDER if server.bug_day_ok(k) and k != server.bug_day_pick())
        self.assertEqual(server.pixel_class.get("bug_day"), None)
        self.teacher(action="bug_day", do="start", mission=key)
        self.assertEqual(server.pixel_class["bug_day"]["key"], key)
        self.teacher(action="bug_day", do="start", mission="nope")       # not one that works: Pixel Pals picks
        self.assertTrue(server.bug_day_ok(server.pixel_class["bug_day"]["key"]))


if __name__ == "__main__":
    unittest.main()
