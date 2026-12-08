"""⏩ Shortcuts, 👥 Team Cards and 🏁 Big Challenge: the three chapters after 🔍 Find It."""
import unittest

import pixel
import pixel_magic
import server
from test_pixel import StudioOverHttp

KEYS = ["q1", "q2", "q3", "i1", "i2", "i3", "x1", "x2", "x3"]


def run(key, code=None):
    lv = pixel.LEVEL_BY_KEY[key]
    return pixel.run_level(lv, lv["reference"] if code is None else code, pixel.PIP)


class TheChapters(unittest.TestCase):
    def test_they_come_last(self):
        self.assertEqual([ch["key"] for ch in pixel.CHAPTERS[-11:-8]], ["q", "i", "x"])     # the 8 chapters after them came on 2026-12-07
        self.assertEqual(pixel.LEVEL_ORDER[-33:-24], KEYS)
        self.assertEqual(len(pixel.LEVELS), 93)
        self.assertEqual(pixel.CHAPTER_EGGS["pp"], "golden")
        self.assertEqual([pixel_magic.SPELLS[k]["title"] for k in "qix"], ["Shortcut Pro", "Team Captain", "Challenge Champ"])
        for key in ("rockethat", "speedgoggles", "zipspark", "captaincap", "teamband", "teamspark", "checkcap", "champshades", "finishspark"):
            self.assertIn(key, pixel.BOX_GIFTS)

    def test_only_the_big_challenge_and_python_pro_start_with_the_guide_off(self):
        self.assertEqual([k for k in pixel.LEVEL_ORDER if pixel.LEVEL_BY_KEY[k].get("own")], ["x1", "x2", "x3", "pp1", "pp2", "pp3"])
        for key in ("x1", "x2", "x3", "pp1", "pp2", "pp3"):
            self.assertEqual(pixel.LEVEL_BY_KEY[key]["python"], [])      # nothing new: it mixes what they know

    def test_each_reference_earns_all_three_stars(self):
        for key in KEYS:
            with self.subTest(level=key):
                out = run(key)
                self.assertEqual(out["stars"], [True, True, True], out["reply"] or out["error"])

    def test_the_fixes(self):
        for key in KEYS:
            with self.subTest(level=key):
                self.assertFalse(run(key, pixel.FIXES[key][1])["fix"])
                self.assertTrue(run(key)["fix"])


class Shortcuts(unittest.TestCase):
    def test_a_loop_or_plain_says_are_not_the_shortcut(self):
        self.assertFalse(run("q1", 'pets = ["dog", "fish", "cat"]\nfor p in pets:\n    if p == "cat":\n        cheer()')["stars"][0])
        self.assertFalse(run("q2", 'say("cake")\nsay("pie")\nsay("Yuck!")')["stars"][0])
        self.assertFalse(run("q3", 'for n in [2, 4, 6, 8, 10]:\n    say(n)\n    jump()\ncheer()')["stars"][0])

    def test_frog_in_the_list_means_a_jump(self):
        out = run("q1", 'pets = ["frog", "cat"]\nif "cat" in pets:\n    cheer()\nif "frog" in pets:\n    jump()')
        self.assertTrue(all(out["stars"]), out["reply"])

    def test_saying_before_the_if_is_called_out(self):
        out = run("q2", 'snacks = ["cake", "pie", "broccoli", "jelly"]\nfor s in snacks:\n    say(s)\n    if s == "broccoli":\n        break\nsay("Yuck!")')
        self.assertFalse(out["stars"][0])
        self.assertIn("broccoli", out["reply"])

    def test_range_stopping_at_10_says_why(self):
        self.assertIn("use 11", run("q3", pixel.FIXES["q3"][1])["reply"])


class TeamCards(unittest.TestCase):
    def test_cards_typed_inside_the_list_work_too(self):
        out = run("i1", 'team = [{"name": "Ana", "pet": "cat"}, {"name": "Ben", "pet": "dog"}]\nfor b in team:\n    say(b["name"] + " has a " + b["pet"])')
        self.assertEqual(out["stars"], [True, True, True], out["reply"])

    def test_names_in_quotes_say_to_take_the_quotes_off(self):
        self.assertIn("take the quotes off", run("i1", pixel.FIXES["i1"][1])["error"])

    def test_the_answer_comes_from_the_cards(self):
        out = run("i2", 'a = {"stars": 10}\nb = {"stars": 1}\ntotal = 0\nfor buddy in [a, b]:\n    total += buddy["stars"]\nsay(total)')
        self.assertTrue(out["stars"][0], out["reply"])
        self.assertFalse(run("i2", 'say(8)')["stars"][0])

    def test_the_wrong_top_says_who_has_most(self):
        self.assertIn("Ben has the most stars", run("i3", pixel.FIXES["i3"][1])["reply"])


class BigChallenge(unittest.TestCase):
    def test_saying_the_answer_is_not_the_challenge(self):
        for key, code in {"x1": 'say("cake")', "x2": "say(3)\njump()\njump()\njump()",
                          "x3": 'say("Ana")\nfeel("happy")\nsay("Ben")\nfeel("sad")'}.items():
            with self.subTest(level=key):
                self.assertFalse(run(key, code)["stars"][0])

    def test_a_different_word_counts_its_own_vowels(self):
        out = run("x2", 'word = "elephant"\ncount = 0\nfor letter in word:\n    if letter in "aeiou":\n        count += 1\nsay(count)\nfor i in range(count):\n    jump()')
        self.assertTrue(out["stars"][0], out["reply"])


class OverHttp(unittest.TestCase):
    setUp, tearDown, post, get = StudioOverHttp.setUp, StudioOverHttp.tearDown, StudioOverHttp.post, StudioOverHttp.get

    def test_the_page_is_told_to_start_with_the_guide_off(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        server.pixel_entry(server.players[me])["solved"].update({k: [True] * 3 for k in pixel.LEVEL_ORDER[:-1]})
        self.assertTrue(self.get(f"/pixel/level?id={me}&level=x3")["own"])
        self.assertFalse(self.get(f"/pixel/level?id={me}&level=q1")["own"])


if __name__ == "__main__":
    unittest.main()
