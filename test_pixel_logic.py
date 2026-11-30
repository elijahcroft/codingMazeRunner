"""🔀 And, Or, Not: two questions at once with and / or, and != for "not the same"."""
import unittest

import pixel
import pixel_magic


def run(key, code=None):
    lv = pixel.LEVEL_BY_KEY[key]
    return pixel.run_level(lv, lv["reference"] if code is None else code, pixel.PIP)


def error(code):
    return pixel.perform(code)["error"]


class TheChapter(unittest.TestCase):
    def test_it_comes_after_give_it_back(self):
        self.assertEqual(pixel.CHAPTERS[19], {"key": "o", "name": "And, Or, Not", "icon": "🔀"})
        self.assertEqual(pixel.LEVEL_ORDER[48:51], ["o1", "o2", "o3"])
        self.assertEqual({lv["chapter"] for lv in pixel.LEVELS[48:51]}, {19})
        self.assertEqual(pixel_magic.SPELLS["o"]["title"], "Logic Boss")
        for key in ("thinkcap", "bulbhat", "zapspark"):
            self.assertIn(key, pixel.BOX_GIFTS)

    def test_each_reference_earns_all_three_stars(self):
        for key in ("o1", "o2", "o3"):
            with self.subTest(level=key):
                self.assertEqual(run(key)["stars"], [True, True, True], run(key)["reply"])

    def test_answers_without_the_new_idea_earn_nothing(self):
        for key, code in {"o1": "for n in range(4, 7):\n    say(n)\n    jump()",
                          "o2": 'say("cat can run!")\nsay("dog can run!")',
                          "o3": 'feel("happy")\ndance()\nfeel("cool")\ndance()'}.items():
            with self.subTest(level=key):
                self.assertEqual(run(key, code)["stars"], [False, False, False])

    def test_two_ifs_instead_of_and_misses_the_and_star(self):
        out = run("o1", "for n in range(1, 10):\n    if n > 3:\n        if n < 7:\n            say(n)\n            jump()")
        self.assertFalse(out["stars"][1])

    def test_the_fixes(self):
        for key in ("o1", "o2", "o3"):
            with self.subTest(level=key):
                self.assertFalse(run(key, pixel.FIXES[key][1])["fix"])
                self.assertTrue(run(key)["fix"])


class Mistakes(unittest.TestCase):
    def test_or_with_no_question_on_one_side(self):
        e = error(pixel.FIXES["o2"][1])
        self.assertTrue(e.startswith("Line 2:"), e)
        self.assertIn('animal == "cat" or animal == "dog"', e)
        self.assertIn("and  needs a whole question", error("n = 5\nwhile n > 0 and 3:\n    n -= 1"))

    def test_true_and_false_on_one_side_are_fine(self):
        self.assertEqual(pixel.perform("n = 5\nif n > 3 and True:\n    jump()")["report"].n("jump"), 1)

    def test_a_half_question_after_and(self):
        e = error("for n in range(9):\n    if n > 3 and < 7:\n        jump()")
        self.assertIn("n > 3 and n < 7", e)

    def test_not_the_same_written_the_wrong_way(self):
        self.assertIn('if mood != "sad":', error('for mood in ["sad"]:\n    if mood =! "sad":\n        jump()'))
        self.assertIn('if mood != "sad":', error('for mood in ["sad"]:\n    if mood <> "sad":\n        jump()'))

    def test_and_from_other_languages(self):
        self.assertIn("and", error("if 1 > 0 && 2 > 1:\n    jump()"))


if __name__ == "__main__":
    unittest.main()
