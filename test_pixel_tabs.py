"""🔓 The Hang out opens step by step: coding opens two more buttons at a time."""
import unittest
from unittest.mock import patch

import pixel
import server


class HangTabs(unittest.TestCase):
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

    def run_next(self, p):
        entry = server.pixel_entry(p)
        key = next(k for k in pixel.LEVEL_ORDER if k not in entry["solved"])
        out = pixel.run_level(pixel.LEVEL_BY_KEY[key], pixel.LEVEL_BY_KEY[key]["reference"], {"key": "pip"})
        return server.pixel_record(p, key, pixel.LEVEL_BY_KEY[key]["reference"], out)

    def test_a_new_student_starts_with_seven_buttons(self):
        ana = self.kid("Ana")
        self.assertFalse(server.pixel_entry(ana)["tabs_all"])
        shut = server.pixel_state(ana)["hang"]["shut"]
        self.assertEqual(set(shut), {"home", "shop", "pets", "art", "make", "party", "island"})
        self.assertEqual(shut["home"], 5)

    def test_coding_opens_them_two_at_a_time_and_says_so(self):
        ana = self.kid("Ana")
        said = [self.run_next(ana).get("tabs_opened") for _ in range(9)]
        self.assertEqual(said[:4], [None] * 4)          # nothing to say before the Hang out is even open
        self.assertEqual(said[4], ["home", "pets"])
        self.assertEqual(said[6], ["shop", "art"])
        self.assertEqual(said[8], ["make", "party", "island"])
        self.assertIn("🔓 Ana opened 🏠 Home and 🐾 Pets by coding!", [f["text"] for f in server.pixel_feed])
        self.assertEqual(server.hang_shut(server.pixel_entry(ana)), {})

    def test_your_turn_and_fix_it_count(self):
        ana = self.kid("Ana")
        entry = server.pixel_entry(ana)
        for _ in range(3):
            self.run_next(ana)
        entry["remixed"] += pixel.LEVEL_ORDER[:2]
        self.assertNotIn("home", server.hang_shut(entry))

    def test_students_already_in_the_hang_out_keep_everything(self):
        old = {"id": "id-old", "name": "Old", "pixel": {"solved": {k: [True, False, False] for k in pixel.LEVEL_ORDER[:3]}}}
        server.players[old["id"]] = old
        self.assertTrue(server.pixel_entry(old)["tabs_all"])
        self.assertEqual(server.hang_shut(server.pixel_entry(old)), {})
        early = {"id": "id-early", "name": "Early", "pixel": {"solved": {pixel.LEVEL_ORDER[0]: [True, False, False]}}}
        server.players[early["id"]] = early
        self.assertFalse(server.pixel_entry(early)["tabs_all"])

    def test_the_teacher_can_open_everything(self):
        ana = self.kid("Ana")
        self.assertTrue(server.pixel_teacher({"action": "tabs", "on": False})["ok"])
        self.assertEqual(server.hang_shut(server.pixel_entry(ana)), {})
        self.assertTrue(server.pixel_teacher({"action": "tabs", "on": True})["ok"])
        self.assertIn("home", server.hang_shut(server.pixel_entry(ana)))

    def test_the_teacher_sees_what_each_student_still_has_shut(self):
        ana = self.kid("Ana")
        for _ in range(3):
            self.run_next(ana)
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertEqual(row["shut"]["home"], 2)
        server.pixel_class["tabs_open"] = True
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertEqual(row["shut"], {})


if __name__ == "__main__":
    unittest.main()
