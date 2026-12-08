"""🧩 Lines in order: shows from the puzzle are counted per day, and the teacher sees who uses it."""
import unittest
from unittest.mock import patch

import server


class LinesOrder(unittest.TestCase):
    def setUp(self):
        saved = server.players, server.pixel_class
        self.addCleanup(lambda: (setattr(server, "players", saved[0]), setattr(server, "pixel_class", saved[1])))
        server.players, server.pixel_class = {}, {"open": 3}
        self.ana, self.ben = ({"id": f"id-{n}", "name": n, "pixel": {}} for n in ("Ana", "Ben"))
        for p in (self.ana, self.ben):
            server.players[p["id"]] = p
            server.pixel_entry(p)

    def run_b1(self, p, by_order):
        with patch.object(server, "pixel_save_soon"), patch.object(server, "pixel_feed_add"), \
                patch.object(server, "pixel_is_open", lambda entry, key: True):
            return server.pixel_post("/pixel/run", {"id": p["id"], "level": "b1", "code": "jump()", "by_order": by_order})

    def test_only_puzzle_shows_count(self):
        self.run_b1(self.ana, True)
        self.run_b1(self.ana, True)
        self.run_b1(self.ben, False)
        self.run_b1(self.ben, "yes")
        self.assertEqual(server.pixel_entry(self.ana)["order_days"], {server.pixel_day_name(): 2})
        self.assertNotIn("order_days", server.pixel_entry(self.ben))
        self.assertEqual(server.pixel_overview()["puzzle_week"], [{"name": "Ana", "n": 2}])

    def test_only_this_week_and_two_weeks_kept(self):
        server.pixel_entry(self.ana)["order_days"] = {f"2020-01-{d:02d}": 1 for d in range(1, 15)}
        self.run_b1(self.ana, True)
        days = server.pixel_entry(self.ana)["order_days"]
        self.assertEqual(len(days), 14)
        self.assertNotIn("2020-01-01", days)
        self.assertEqual(server.puzzle_week(), [{"name": "Ana", "n": 1}])


    def test_paper_strips_for_a_chapter(self):            # ✂️
        out = server.pixel_teacher({"action": "strips", "chapter": "b"})
        self.assertEqual(out["chapter"], "b")
        self.assertEqual(out["missions"][0], {"name": "Bounce!", "job": "Make your pal jump 5 times with a loop.",
                                              "lines": ["for i in range(5):", "    jump()"]})
        self.assertTrue(all(len(m["lines"]) >= 2 for m in out["missions"]))
        self.assertEqual(server.pixel_teacher({"action": "strips", "chapter": "nope"})["chapter"], server.pixel.CHAPTERS[0]["key"])
        self.assertEqual(server.pixel_post("/pixel/teacher", {"action": "strips"}), {"error": "Wrong admin key."})

if __name__ == "__main__":
    unittest.main()
