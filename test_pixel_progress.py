"""📄 Progress: each Python idea per student (✅ got it / 🌱 still learning) and for the class."""
import unittest
from unittest.mock import patch

import pixel
import server


class Ideas(unittest.TestCase):
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)

    def state(self, idea):
        return next(r for r in server.pixel_ideas(self.entry) if r["idea"] == idea)

    def test_every_idea_once_in_chapter_order(self):
        rows = server.pixel_ideas(self.entry)
        self.assertEqual([r["idea"] for r in rows], list(dict.fromkeys(pixel.CHAPTER_PY[ch["key"]] for ch in pixel.CHAPTERS)))
        self.assertEqual(sum(r["of"] for r in rows), len(pixel.LEVELS))
        self.assertTrue(all(r["state"] == "" for r in rows))

    def test_learning_then_got_it(self):
        keys = [lv["key"] for lv in pixel.LEVELS if pixel.CHAPTER_PY[pixel.CHAPTERS[lv["chapter"]]["key"]] == "functions"]
        self.entry["solved"][keys[0]] = [True, False, False]
        self.assertEqual(self.state("functions")["state"], "learning")
        for k in keys:
            self.entry["solved"][k] = [True, False, False]
        self.assertEqual(self.state("functions")["state"], "learning")       # all done, but no 💎 or remembered answer yet
        self.entry["remember"] = {"a": [1, 1]}
        self.assertEqual(self.state("functions")["state"], "got")
        self.entry["remember"] = {}
        self.entry["solved"][keys[0]] = [True, True, True]
        self.entry["remixed"].append(keys[0])
        if pixel.LEVEL_BY_KEY[keys[0]]["fix"]:
            self.entry["fixed"].append(keys[0])
        self.assertEqual(self.state("functions")["state"], "got")
        book = server.pixel_book(self.p)
        self.assertEqual((book["gems"], book["belt"]), (1, ""))
        self.assertEqual(book["ideas"][0]["state"], "got")
        ideas = server.pixel_overview()["ideas"]
        self.assertEqual(ideas[0], {"idea": "functions", "got": 1, "learning": 0, "not": 0})


if __name__ == "__main__":
    unittest.main()
