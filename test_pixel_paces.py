"""🧭 Two speeds (paces) the teacher sets per student: 🐢 gentle keeps the guide on and shows whole lines, 🐇 fast starts with it off."""
import unittest
from unittest.mock import patch

import pixel
import server


class Speeds(unittest.TestCase):
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        key = patch.object(server, "ADMIN_KEY", "k")
        key.start()
        self.addCleanup(key.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)

    def set(self, speed):
        return server.pixel_teacher({"key": "k", "action": "speed", "name": "Ana", "speed": speed})

    def test_fast_starts_with_the_guide_off_and_gentle_keeps_it_on(self):
        self.assertFalse(server.pixel_level(self.entry, "b1")["own"])
        self.assertTrue(server.pixel_level(self.entry, "x1")["own"])          # 🏁 Big Challenge: off for everyone
        self.assertEqual(self.set("fast"), {"ok": True})
        self.assertTrue(server.pixel_level(self.entry, "b1")["own"])
        self.assertEqual(self.set("gentle"), {"ok": True})
        self.assertFalse(server.pixel_level(self.entry, "x1")["own"])
        self.assertEqual(server.pixel_level(self.entry, "b1")["ease"], [1] * len(pixel.LEVEL_BY_KEY["b1"]["coach"]))
        self.assertEqual(self.set(""), {"ok": True})
        self.assertNotIn("speed", self.entry)
        self.assertIn("error", self.set("turbo"))

    def test_the_page_knows_the_pace_for_lines_in_order(self):        # 🧩 offered from the start at gentle
        self.assertEqual(server.pixel_state(self.p)["pace"], "")
        self.set("gentle")
        self.assertEqual(server.pixel_state(self.p)["pace"], "gentle")

    def test_easy_reading_is_a_switch_per_student(self):
        self.assertFalse(server.pixel_state(self.p)["easy_read"])
        self.assertEqual(server.pixel_teacher({"key": "k", "action": "easy_read", "name": "Ana", "on": True}), {"ok": True})
        self.assertTrue(server.pixel_state(self.p)["easy_read"])
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertTrue(row["easy_read"])
        server.pixel_teacher({"key": "k", "action": "easy_read", "name": "Ana", "on": False})
        self.assertNotIn("easy_read", self.entry)
        self.assertIn("error", server.pixel_teacher({"key": "k", "action": "easy_read", "name": "Nobody", "on": True}))

    def test_pip_suggests_from_the_last_missions(self):
        keys = pixel.LEVEL_ORDER[:pixel.PACE_LOOK]
        self.assertEqual(server.speed_hint(self.entry), "")
        for k in keys:
            self.entry["solved"][k] = [True, False, False]
            self.entry["misses"][k] = 4
        self.assertEqual(server.speed_hint(self.entry), "gentle")
        for k in keys:
            self.entry["misses"][k] = 0
            self.entry["solved"][k] = [True, True, True]
            self.entry["remixed"].append(k)
            if pixel.LEVEL_BY_KEY[k]["fix"]:
                self.entry["fixed"].append(k)
        self.assertEqual(server.speed_hint(self.entry), "fast")
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertEqual((row["speed"], row["speed_hint"]), ("", "fast"))


if __name__ == "__main__":
    unittest.main()
