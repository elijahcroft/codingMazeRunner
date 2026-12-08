"""⚡ Chapter powers: a finished chapter's idea used in a Hang out toy's code pays once."""
import unittest

import pixel
import pixel_power
import server
from test_pixel_power import Base


class ToyPowers(Base):
    def finish(self, *chapters):
        e = server.pixel_entry(self.ana)
        for lv in pixel.LEVELS:
            if pixel.CHAPTERS[lv["chapter"]]["key"] in chapters:
                e["solved"][lv["key"]] = [True, False, False]

    def test_a_power_opens_with_its_chapter_and_pays_once(self):
        self.assertEqual(self.do("tinker", toy="splash", place="park")["powers"], [])
        self.finish("b", "r")
        look = self.do("tinker", toy="splash", place="park")["powers"]
        self.assertEqual([(x["ch"], x["done"]) for x in look], [("b", False), ("r", False)])
        coins = server.pixel_entry(self.ana)["coins"]
        out = self.tinker("splash()")
        self.assertIsNone(out.get("power"))
        out = self.tinker("for i in range(3):\n    splash()")
        self.assertEqual((out["power"]["ch"], out["power"]["coins"]), ("b", pixel_power.POWER_COINS))
        self.assertIn("Loop power", out["message"])
        self.assertEqual(server.pixel_entry(self.ana)["coins"] - coins >= pixel_power.POWER_COINS, True)
        self.assertIsNone(self.tinker("for i in range(4):\n    splash()").get("power"))
        self.assertEqual(self.tinker('n = randint(1, 3)\nfor i in range(n):\n    splash()')["power"]["ch"], "r")
        self.assertEqual(server.pixel_entry(self.ana)["toy_powers"], ["b", "r"])

    def test_the_toys_own_def_is_not_a_def_power(self):
        self.finish("u")
        self.assertIsNone(self.tinker("splash()").get("power"))
        self.assertEqual(self.tinker("def boom():\n    splash()\nboom()")["power"]["ch"], "u")

    def test_the_newer_chapters_have_powers_too(self):
        checks = {ch: c for ch, *_rest, c in pixel_power.POWERS}
        ways = {"fs": 'n = 3\nsay(f"{n} jumps")\nplay()', "wt": 'say("a b".split())\nplay()', "hp": 'say(sum([1, 2]))\nplay()',
                "dv": 'def go(times=2):\n    play()\ngo()', "gr": 'g = [["a", "b"], ["c", "d"]]\nsay(g[0][1])\nplay()',
                "op": 'try:\n    say(int("x"))\nexcept ValueError:\n    play()'}
        for ch, code in ways.items():
            with self.subTest(chapter=ch):
                self.assertTrue(checks[ch](pixel_power.report("drum", code), "drum"))
                self.assertFalse(checks[ch](pixel_power.report("drum", "play()"), "drum"))

    def test_every_power_has_a_real_chapter_and_short_words(self):
        keys = {ch["key"] for ch in pixel.CHAPTERS}
        for ch, icon, name, ask, check in pixel_power.POWERS:
            self.assertIn(ch, keys)
            self.assertLessEqual(len(ask.split()), 16)
            self.assertFalse(check(pixel_power.report("splash", "splash()"), "splash"), ch)


if __name__ == "__main__":
    unittest.main()
