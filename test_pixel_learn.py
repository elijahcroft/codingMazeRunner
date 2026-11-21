"""🧠 From memory: guide lines a student has typed the shape of before lose their keys."""
import re
import unittest

import pixel
import server
from test_pixel import StudioOverHttp, drawing


def setUpModule():          # 🍀 no surprise double coins here: these count coins exactly
    global lucky
    lucky, pixel.LUCKY_CHANCE = pixel.LUCKY_CHANCE, 0


def tearDownModule():
    pixel.LUCKY_CHANCE = lucky


def coach(key):
    return [line for line, _ in pixel.LEVEL_BY_KEY[key]["coach"]]


def in_order(upto):
    return pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index(upto)]


class Shapes(unittest.TestCase):
    def test_words_numbers_and_names_are_blanks_but_commands_and_python_stay(self):
        self.assertEqual(pixel.line_shape('say("Hello")'), pixel.line_shape("say('Bye bye')"))
        self.assertEqual(pixel.line_shape("for i in range(3):"), pixel.line_shape("for j in range(10):"))
        self.assertNotEqual(pixel.line_shape("jump()"), pixel.line_shape("spin()"))
        self.assertNotEqual(pixel.line_shape("for i in range(3):"), pixel.line_shape("for i in range(1, 4):"))

    def test_how_far_a_line_is_pushed_in_is_part_of_its_shape(self):
        self.assertNotEqual(pixel.line_shape("    jump()"), pixel.line_shape("        jump()"))
        self.assertNotEqual(pixel.line_shape("    jump()"), pixel.line_shape("jump()"))

    def test_an_f_string_line_always_keeps_its_keys(self):
        self.assertIsNone(pixel.line_shape('say(f"{n} jumps!")'))


class WhichLines(unittest.TestCase):
    def test_the_very_first_mission_is_all_keys(self):
        self.assertEqual(pixel.memory_lines("a1", []), [])

    def test_after_say_hello_the_next_say_is_from_memory(self):
        self.assertEqual(pixel.memory_lines("a2", ["a1"]), [coach("a2").index('say("Wheee!")')])

    def test_only_finished_missions_count(self):
        self.assertEqual(pixel.memory_lines("a2", []), [])

    def test_a_missions_new_idea_always_gets_its_keys(self):
        # Going in order, the line that brings in each mission's new command is never a memory line.
        for key in pixel.LEVEL_ORDER:
            lv = pixel.LEVEL_BY_KEY[key]
            memory = pixel.memory_lines(key, in_order(key))
            for i in memory:
                with self.subTest(level=key, line=coach(key)[i]):
                    called = set(re.findall(r"\b([a-z_]+)\(", coach(key)[i]))
                    self.assertFalse(called & set(lv["adds"]))

    def test_the_first_loop_the_first_def_and_nested_loops_are_walked_through(self):
        self.assertNotIn(0, pixel.memory_lines("b1", in_order("b1")))                 # for i in range(...)
        self.assertNotIn(0, pixel.memory_lines("w1", in_order("w1")))                 # def boogie():
        n1 = coach("n1")
        inner = next(i for i, line in enumerate(n1) if line.startswith("    for"))
        self.assertNotIn(inner, pixel.memory_lines("n1", in_order("n1")))

    def test_going_in_order_most_missions_ask_for_something_from_memory(self):
        asked = [key for key in pixel.LEVEL_ORDER if pixel.memory_lines(key, in_order(key))]
        self.assertGreater(len(asked), len(pixel.LEVEL_ORDER) * 3 // 4)
        total = sum(len(pixel.memory_lines(key, in_order(key))) for key in pixel.LEVEL_ORDER)
        everything = sum(len(coach(key)) for key in pixel.LEVEL_ORDER)
        self.assertLess(total, everything * 2 // 3)       # still plenty of new things with the keys


class MemoryOverHttp(unittest.TestCase):
    setUp, tearDown, post, get = StudioOverHttp.setUp, StudioOverHttp.tearDown, StudioOverHttp.post, StudioOverHttp.get

    def join(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        self.post("/pixel/run", {"id": me, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        return me

    def run_a2(self, me, memory):
        return self.post("/pixel/run", {"id": me, "level": "a2", "code": pixel.LEVEL_BY_KEY["a2"]["reference"],
                                        "memory": memory})

    def test_the_mission_says_which_lines_are_from_memory(self):
        me = self.join()
        level = self.get(f"/pixel/level?id={me}&level=a2")
        self.assertEqual(level["memory"], [1])
        self.assertEqual(level["memory_coins"], pixel.MEMORY_COINS)

    def test_a_first_finish_pays_for_each_line_from_memory(self):
        me = self.join()
        out = self.run_a2(me, 1)
        self.assertEqual(out["rewards"]["memory"], 1)
        self.assertEqual(out["rewards"]["coins"], pixel.COINS_FIRST + 3 * pixel.COINS_STAR + pixel.MEMORY_COINS)
        self.assertEqual(server.pixel_entry(server.players[me])["memory"], 1)

    def test_never_more_than_the_guide_has_and_only_a_whole_number(self):
        me = self.join()
        self.assertEqual(self.run_a2(me, 50)["rewards"]["memory"], 1)
        again = self.post("/join", {"name": "Ben"})["id"]
        self.post("/pixel/save", {"id": again, "drawing": drawing()})
        self.post("/pixel/run", {"id": again, "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        for bad in ("3", 2.5, -1, True, None):
            with self.subTest(memory=bad):
                self.assertNotIn("memory", self.run_a2(again, bad)["rewards"])

    def test_a_second_finish_pays_no_memory_again(self):
        me = self.join()
        self.run_a2(me, 1)
        self.assertNotIn("memory", self.run_a2(me, 1)["rewards"])


class ThePage(unittest.TestCase):
    def test_the_page_sends_the_count_and_shows_it_on_the_win_card(self):
        js = open("pixel_page.js", encoding="utf-8").read()
        self.assertIn("memory: memDone.size", js)
        self.assertIn("memoryWin(r)", js)
        self.assertIn('data-coach="peek"', js)


if __name__ == "__main__":
    unittest.main()
