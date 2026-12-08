"""The 8 chapters after 🏁 Big Challenge: 💬 f-strings, 🔠 .replace/.split, 🧺 sum/max/sorted,
🎛️ defaults, 🟩 lists of lists, 🛟 try/except, 🔄 while True, 🐣 classes. Plus the Python they open up."""
import re
import unittest

import pixel
import pixel_grasp
import pixel_magic
import server

CHAPTERS = ["fs", "wt", "hp", "dv", "gr", "op", "gl", "cl"]
KEYS = [f"{ch}{n}" for ch in CHAPTERS for n in (1, 2, 3)]
ACTIONS = ("type", "add", "put", "push", "try", "use", "change", "check", "say", "make", "move", "keep",
           "write", "count", "take", "give", "start", "loop", "jump", "dance")


def run(key, code=None):
    lv = pixel.LEVEL_BY_KEY[key]
    return pixel.run_level(lv, lv["reference"] if code is None else code, pixel.PIP)


def show(code):
    out = pixel.perform(code)
    return out["error"], out["report"].said


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


class TheChapters(unittest.TestCase):
    def test_they_come_after_the_big_challenge(self):
        self.assertEqual([ch["key"] for ch in pixel.CHAPTERS[-8:]], CHAPTERS)
        self.assertEqual(pixel.LEVEL_ORDER[-24:], KEYS)
        self.assertEqual(pixel.CHAPTER_EGGS["cl"], "golden")
        for ch in CHAPTERS:
            self.assertIn(ch, pixel_magic.SPELLS)
            self.assertIn(ch, pixel.CHAPTER_SHORT)
            self.assertIn(ch, pixel.CHAPTER_PY)

    def test_each_reference_earns_all_three_stars(self):
        for key in KEYS:
            with self.subTest(level=key):
                out = run(key)
                self.assertEqual(out["stars"], [True, True, True], out["reply"] or out["error"])

    def test_each_bug_misses_and_the_guide_fixes_it(self):
        for key in KEYS:
            with self.subTest(level=key):
                bug = run(key, pixel.FIXES[key][1])
                self.assertFalse(bug["fix"])
                self.assertFalse(all(bug["stars"]))
                self.assertTrue(run(key)["fix"])

    def test_every_mission_has_a_try_it_card(self):
        self.assertTrue(set(KEYS) <= set(pixel_grasp.TRY_FIRST))


class TheWordsAreClear(unittest.TestCase):
    """The same rules test_pixel_wording.py has for earlier chapters, for all of these."""

    @classmethod
    def setUpClass(cls):
        cls.empty = pixel.perform("")["report"]

    def test_every_missing_message_says_what_to_do_in_three_short_sentences(self):
        for key in KEYS:
            for goal, check, miss in pixel.LEVEL_BY_KEY[key]["goals"]:
                text = miss(self.empty) if callable(miss) else miss
                with self.subTest(level=key, goal=goal):
                    self.assertTrue(any(w in text.lower() for w in ACTIONS), text)
                    self.assertLessEqual(len(sentences(text)), 3, text)
                    self.assertLessEqual(max(len(s.split()) for s in sentences(text)), 20, text)

    def test_pip_and_the_job_use_short_sentences(self):
        for key in KEYS:
            lv = pixel.LEVEL_BY_KEY[key]
            for label in ("pip", "job"):
                for line in sentences(lv[label]):
                    with self.subTest(level=key, label=label):
                        self.assertLessEqual(len(line.split()), 16, line)

    def test_fix_hints_point_at_the_line_but_do_not_give_it(self):
        for key in KEYS:
            lv = pixel.LEVEL_BY_KEY[key]
            bug_lines = lv["fix"][1].splitlines()
            for line in lv["reference"].splitlines():
                if line not in bug_lines:
                    with self.subTest(level=key, line=line):
                        self.assertNotIn(line.strip(), lv["fix"][3])


class WordTricksAndHelpers(unittest.TestCase):
    def test_replace_and_split(self):
        self.assertEqual(show('w = "cat"\nsay(w.replace("c", "h"))\nfor t in "a b".split():\n    say(t)'), (None, ["hat", "a", "b"]))
        self.assertIn("two words", show('say("cat".replace("c"))')[0])

    def test_sum_max_min_and_sorted_of_a_list(self):
        self.assertEqual(show("say(sum([3, 5, 2]))\nsay(max([4, 9]))\nsay(min([4, 9]))\nsay(sorted([3, 1, 2]))"),
                         (None, ["10", "9", "4", "[1, 2, 3]"]))
        self.assertIn("all words or all numbers", show('say(sorted([1, "a"]))')[0])

    def test_counting_letters_is_not_counting_words(self):
        self.assertFalse(run("wt3", 'line = "my pal can dance"\nn = len(line)\nsay(f"{n} words!")\nfor i in range(n):\n    dance()')["stars"][0])

    def test_a_loop_instead_of_sum_misses_the_point(self):
        loop = 'coins = [3, 5, 2]\ntotal = 0\nfor c in coins:\n    total += c\nsay(f"I have {total} coins!")\ncheer()'
        self.assertFalse(run("hp1", loop)["stars"][1])


class Defaults(unittest.TestCase):
    def test_a_default_is_used_when_nothing_is_given(self):
        self.assertEqual(show('def hi(name="pal"):\n    say(name)\nhi()\nhi("Mo")'), (None, ["pal", "Mo"]))

    def test_a_default_has_to_be_plain(self):
        self.assertIn("plain number or word", show("def hop(times=[1]):\n    jump()\nhop()")[0])

    def test_too_few_still_says_so(self):
        self.assertIn("needs", show("def hop(a, times=2):\n    jump()\nhop()")[0])


class GridWorld(unittest.TestCase):
    def test_paint_fills_a_square_and_none_rubs_it_out(self):
        out = pixel.perform('paint(0, 1, "red")\npaint(7, 7, "blue")\npaint(0, 1, "none")')
        self.assertIsNone(out["error"])
        self.assertEqual(out["report"].painted, {(7, 7): "blue"})

    def test_paint_mistakes_say_what_to_do(self):
        self.assertIn("off the edge", show('paint(8, 0, "red")')[0])
        self.assertIn("Did you mean", show('paint(0, 0, "rde")')[0])
        self.assertIn("a row, a spot and a colour", show('paint(0, "red")')[0])

    def test_the_stage_draws_the_board(self):
        from pathlib import Path
        stage = (Path(__file__).parent / "pixel_stage.js").read_text(encoding="utf-8")
        self.assertIn("async paint(s, t)", stage)
        self.assertIn("function paintBoard", stage)


class TryExcept(unittest.TestCase):
    def test_a_word_that_isnt_a_number_is_caught(self):
        self.assertEqual(show('try:\n    say(int("cat"))\nexcept ValueError:\n    say("oops")'), (None, ["oops"]))

    def test_uncaught_it_stops_and_says_how_to_catch_it(self):
        error, _ = show('n = int("cat")')
        self.assertIn("try:", error)
        self.assertTrue(error.startswith("Line 1"))

    def test_the_wrong_kind_is_not_caught(self):
        self.assertIn("share by 0", show('try:\n    say(4 // 0)\nexcept ValueError:\n    say("oops")')[0])

    def test_a_bare_except_never_hides_a_loop_that_never_ends_or_a_typo(self):
        self.assertIn("never", show("try:\n    while True:\n        jump()\nexcept:\n    say(1)")[0])
        self.assertIsNotNone(show('try:\n    jupm()\nexcept:\n    say("x")')[0])

    def test_only_try_and_except(self):
        self.assertIn("else and finally", show("try:\n    jump()\nexcept ValueError:\n    jump()\nfinally:\n    jump()")[0])
        self.assertIn("ValueError", show("try:\n    jump()\nexcept KeyError:\n    jump()")[0])


class GameLoop(unittest.TestCase):
    def test_a_while_true_that_never_breaks_says_why(self):
        self.assertIn("only stops at a  break", run("gl1", pixel.FIXES["gl1"][1])["error"])

    def test_every_roll_stops_at_the_first_six(self):
        out = run("gl1")
        self.assertTrue(out["stars"][0])


class Classes(unittest.TestCase):
    PET = 'class Pet:\n    def __init__(self, name):\n        self.name = name\n        self.food = 0\n    def snack(self):\n        self.food += 1\n'

    def test_things_keep_their_own_parts(self):
        code = self.PET + 'a = Pet("A")\nb = Pet("B")\na.snack()\nsay(a.food)\nsay(b.food)\nsay(b.name)'
        self.assertEqual(show(code), (None, ["1", "0", "B"]))

    def test_mistakes_are_said_plainly(self):
        self.assertIn("needs 1 thing", show(self.PET + "Pet()")[0])
        self.assertIn("no bark()", show(self.PET + 'Pet("A").bark()')[0])
        self.assertIn("self.name", show('class Pet:\n    def __init__(self, name):\n        self.name = name\n    def hi(self):\n        say(name)\nPet("A").hi()')[0])
        self.assertIn("self", show("class Pet:\n    def hi():\n        jump()")[0])

    def test_nothing_outside_the_thing_can_be_reached(self):
        for code in (self.PET + 'say(Pet("A").__dict__)', self.PET + 'say(Pet("A").__class__)', 'x = 1\nx.y = 2',
                     self.PET + 'Pet("A").__init__.x = 1'):
            with self.subTest(code=code):
                self.assertIsNotNone(show(code)[0])


class TheArcadeStaysOpen(unittest.TestCase):
    def test_finishing_the_old_last_mission_still_opens_it(self):
        entry = {"solved": {"x3": [True, True, True]}}
        self.assertTrue(server.arcade_of(entry)["won"])
        self.assertFalse(server.arcade_of({"solved": {"x2": [True, True, True]}})["won"])


class MiniArcade(unittest.TestCase):
    """🕹️ After the last mission, Next leads into the Arcade's 📘 First game, step by step."""

    def test_the_last_mission_and_the_map_lead_to_the_first_game(self):
        from pathlib import Path
        page = (Path(__file__).parent / "pixel_page.js").read_text(encoding="utf-8")
        arcade = (Path(__file__).parent / "pixel_arcade.js").read_text(encoding="utf-8")
        self.assertIn(": firstGameButton()", page)               # nextButton with no next mission
        self.assertIn("🕹️ Mini Arcade", page)
        self.assertIn("Arcade.firstGame()", page)
        self.assertIn("return {open, close, firstGame,", arcade)
        self.assertEqual(pixel.LEVEL_ORDER[-1], "cl3")
        self.assertTrue(server.arcade_of({"solved": {"cl3": [True, False, False]}})["won"])


class TheMapSaysWhatEachChapterTeaches(unittest.TestCase):
    def test_every_chapter_has_one_short_line(self):
        self.assertEqual(set(pixel.CHAPTER_LEARN), {ch["key"] for ch in pixel.CHAPTERS})
        for key, words in pixel.CHAPTER_LEARN.items():
            with self.subTest(chapter=key):
                self.assertLessEqual(len(words.split()), 10, words)
                self.assertTrue(words.endswith("."), words)


if __name__ == "__main__":
    unittest.main()
