"""⛳ Fewer lines: a win in more lines than Pip asks for a shorter one; matching Pip then pays once."""
import unittest
from unittest.mock import patch

import pixel
import server


def longer_win():
    """A mission and a longer answer that still wins its first star."""
    for lv in pixel.LEVELS:
        code = lv["reference"].rstrip() + "\nwave()"
        out = pixel.run_level(lv, code, pixel.PIP)
        if not out["error"] and out["stars"][0] and "wave" in pixel.commands_for(lv["key"]):
            return lv, code
    raise AssertionError("no mission takes an extra wave()")


class Fewer(unittest.TestCase):
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        extras = patch.dict(server.pixel_class, {"extras_on": True})      # ✨ Fewer lines is an extra the teacher switches on
        extras.start()
        self.addCleanup(extras.stop)
        opened = patch.object(server, "pixel_is_open", lambda entry, key: True)      # 🔮 Pip's checks aren't what this is about
        opened.start()
        self.addCleanup(opened.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)
        self.lv, self.long = longer_win()
        at = pixel.LEVEL_ORDER.index(self.lv["key"])
        self.entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:at]}

    def run_it(self, code):
        return server.pixel_post("/pixel/run", {"id": self.p["id"], "level": self.lv["key"], "code": code})["rewards"]

    def test_asked_after_a_longer_win_then_paid_once(self):
        pip = pixel.code_lines(self.lv["reference"])
        r = self.run_it(self.long)
        self.assertEqual(r["fewer"], {"done": False, "lines": pip + 1, "pip": pip, "coins": pixel.FEWER_COINS})
        coins = self.entry["coins"]
        r = self.run_it(self.lv["reference"])
        self.assertEqual((r["fewer"]["done"], r["fewer"]["lines"]), (True, pip))
        self.assertGreaterEqual(self.entry["coins"] - coins, pixel.FEWER_COINS)
        self.assertNotIn("fewer", self.run_it(self.lv["reference"]))
        self.assertNotIn("fewer", self.run_it(self.long))

    def test_not_for_gentle_students_or_a_win_like_pips(self):
        self.assertNotIn("fewer", self.run_it(self.lv["reference"]))
        self.entry["solved"].pop(self.lv["key"], None)
        self.entry["fewer"] = {}
        self.entry["speed"] = "gentle"
        self.assertNotIn("fewer", self.run_it(self.long))


if __name__ == "__main__":
    unittest.main()
