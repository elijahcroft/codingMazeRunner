"""🔍 Find It: the loop patterns every program uses (keep the biggest, keep only some, remember you found it)."""
import unittest

import pixel
import pixel_magic


def run(key, code=None):
    lv = pixel.LEVEL_BY_KEY[key]
    return pixel.run_level(lv, lv["reference"] if code is None else code, pixel.PIP)


class TheChapter(unittest.TestCase):
    def test_it_comes_last(self):
        self.assertEqual(pixel.CHAPTERS[-1], {"key": "z", "name": "Find It", "icon": "🔍"})
        self.assertEqual(pixel.LEVEL_ORDER[-3:], ["z1", "z2", "z3"])
        self.assertEqual({lv["chapter"] for lv in pixel.LEVELS[-3:]}, {len(pixel.CHAPTERS) - 1})
        self.assertEqual(len(pixel.LEVELS), 60)
        self.assertEqual(pixel_magic.SPELLS["z"]["title"], "Super Sleuth")
        for key in ("detectivehat", "magnifier", "findspark"):
            self.assertIn(key, pixel.BOX_GIFTS)
        self.assertEqual(pixel.CHAPTER_EGGS["z"], "golden")

    def test_each_reference_earns_all_three_stars(self):
        for key in ("z1", "z2", "z3"):
            with self.subTest(level=key):
                self.assertEqual(run(key)["stars"], [True, True, True], run(key)["reply"])

    def test_answers_without_the_pattern_earn_nothing(self):
        for key, code in {"z1": "say(9)", "z2": "say([9, 7])", "z3": "cheer()",
                          "z1b": "scores = [3, 9, 4]\nsay(max(scores[0], scores[1], scores[2]))"}.items():
            with self.subTest(level=key):
                self.assertFalse(run(key[:2], code)["stars"][0])

    def test_a_list_too_short_to_search_misses(self):
        self.assertFalse(run("z1", "scores = [9]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\nsay(best)")["stars"][0])

    def test_the_answer_comes_from_the_list(self):
        out = run("z1", "scores = [5, 2, 11, 7]\nbest = 0\nfor s in scores:\n    if s > best:\n        best = s\nsay(best)")
        self.assertTrue(out["stars"][0], out["reply"])

    def test_say_inside_the_loop_is_called_out(self):
        out = run("z1", pixel.FIXES["z1"][1])
        self.assertFalse(out["stars"][0])
        self.assertIn("after the loop", out["reply"])

    def test_the_fixes(self):
        for key in ("z1", "z2", "z3"):
            with self.subTest(level=key):
                self.assertFalse(run(key, pixel.FIXES[key][1])["fix"])
                self.assertTrue(run(key)["fix"])
        self.assertIn("one  =", run("z3", pixel.FIXES["z3"][1])["error"])


if __name__ == "__main__":
    unittest.main()
