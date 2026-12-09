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

    def test_plan_my_next_lesson_from_saved_work(self):                  # 🧭 not only who's here now
        self.assertIsNone(server.lesson_plan())
        before_b1 = pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("b1")]
        for name in ("Ana", "Ben"):
            p = self.kid(name, "b1", 3, online=False)
            server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in before_b1}
        self.kid("Cy", pixel.LEVEL_ORDER[0], 1, online=False)
        plan = server.pixel_overview()["plan"]
        self.assertEqual((plan["chapter"], plan["on"], plan["of"], plan["behind"], plan["slow_key"]), ("b", 2, 3, 1, ""))
        self.assertEqual((plan["stuck"]["key"], plan["stuck"]["count"], plan["stuck"]["names"]), ("b1", 2, ["Ana", "Ben"]))
        server.pixel_class["symbol_ms"] = {"(": [500], "}": [2500]}
        server.pixel_entry(server.players["id-Ben"])["solved"]["b1"] = [True, False, False]       # a finished one isn't stuck
        plan = server.lesson_plan()
        self.assertEqual((plan["stuck"], plan["slow_key"]), (None, "}"))
        for name in ("Ana", "Ben", "Cy"):         # 🎉 all finished: the page says so, not "No students yet"
            server.pixel_entry(server.players["id-" + name])["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER}
        self.assertEqual(server.lesson_plan(), {"all_done": 3})

if __name__ == "__main__":
    unittest.main()
