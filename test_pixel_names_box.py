"""🔎 After a Free stage show: what each name held, written the way it looks in code."""
import unittest
from unittest.mock import patch

import pixel
import server


class NamesBox(unittest.TestCase):
    def test_values_look_like_code(self):
        self.assertEqual([pixel.code_value(v) for v in ("Luna", 'say "hi"', ["cat", 2], {"hp": 3}, True, None, 2.5)],
                         ['"Luna"', '"say \\"hi\\""', '["cat", 2]', '{"hp": 3}', "True", "None", "2.5"])

    def test_free_stage_runs_say_what_names_hold(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        p = {"id": "id-Ana", "name": "Ana"}
        server.players = {p["id"]: p}
        server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index(pixel.FREE_AFTER) + 1]}
        with patch.object(server, "pixel_save_soon"), patch.object(server, "pixel_feed_add"):
            out = server.pixel_post("/pixel/run", {"id": p["id"], "level": "free", "code": 'pets = ["cat", "dog"]\ncount = len(pets)\nsay(count)'})
        self.assertEqual(out["names"], [["pets", '["cat", "dog"]'], ["count", "2"]])
        lv = pixel.LEVEL_BY_KEY["a1"]
        self.assertNotIn("names", pixel.run_level(lv, lv["reference"], pixel.PIP))       # missions don't show it

    def test_missions_show_it_only_after_a_win_and_not_loop_counters(self):
        lv = pixel.LEVEL_BY_KEY["v2"]
        won = pixel.run_level(lv, lv["reference"], pixel.PIP)
        self.assertTrue(won["stars"][0])
        self.assertEqual(won["names"], [["jumps", "4"]])
        self.assertNotIn("names", pixel.run_level(lv, "jumps = 1\nsay(jumps)", pixel.PIP))      # not a win: nothing given away
        b1 = pixel.LEVEL_BY_KEY["b1"]
        self.assertNotIn("names", pixel.run_level(b1, b1["reference"], pixel.PIP))                # i from the loop isn't shown

    def test_only_the_first_few_and_short(self):
        names = pixel.free_names({f"n{i}": "x" * 100 for i in range(15)})
        self.assertEqual(len(names), pixel.NAMES_SHOW)
        self.assertEqual(len(names[0][1]), pixel.NAMES_TEXT)


if __name__ == "__main__":
    unittest.main()
