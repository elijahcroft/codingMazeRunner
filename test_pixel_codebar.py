"""⌨️ The code bar: one line of Python in the Hang out, and the pal does it for everyone there."""
import unittest

import pixel
import pixel_codebar
import server
from test_pixel_power import Base


def solved(n):
    return {k: [True, False, False] for k in pixel.LEVEL_ORDER[:n]}


LOOPS_DONE = max(i for i, lv in enumerate(pixel.LEVELS) if lv["chapter"] == pixel_codebar.codebar_loop_chapter("for")) + 1


class Line(unittest.TestCase):
    def run_line(self, line, n=3, words=False):
        return pixel_codebar.codebar_run(line, solved(n), words)

    def test_everyone_in_the_hang_out_has_the_basics(self):
        at = pixel.LEVEL_ORDER.index(pixel.HANG_AFTER) + 1
        can = pixel_codebar.codebar_open(solved(at))
        self.assertTrue({"say", "jump", "right", "left"} <= set(can["can"]))
        self.assertFalse(can["loops"])
        self.assertEqual(pixel_codebar.codebar_open({}), {"can": [], "loops": False})

    def test_a_command_becomes_my_move_steps(self):
        out = self.run_line("jump()")
        self.assertEqual(out, {"steps": [{"do": "jump", "ms": pixel.MOVE_MS["jump"]}], "used": ["jump"]})
        out = self.run_line('right(2); say("Hello!")')
        self.assertEqual([s["do"] for s in out["steps"]], ["walk", "say"])
        self.assertEqual(out["used"], ["right", "say"])

    def test_a_locked_command_says_which_chapter_opens_it(self):
        error = self.run_line("dance()")["error"]
        self.assertIn("🔒 dance() opens", error)
        mission, chapter = pixel_codebar.codebar_from("dance")
        self.assertIn(mission, error)
        self.assertIn(chapter, error)

    def test_loops_open_with_the_first_loops_chapter(self):
        ch = pixel.CHAPTERS[pixel_codebar.codebar_loop_chapter("for")]
        error = self.run_line("for i in range(3): jump()")["error"]
        self.assertIn("🔒", error)
        self.assertIn(ch["name"], error)
        self.assertIn("error", self.run_line("for i in range(3): jump()", LOOPS_DONE - 1))
        out = self.run_line("for i in range(3): jump()", LOOPS_DONE)
        self.assertEqual([s["do"] for s in out["steps"]], ["jump"] * 3)
        self.assertEqual(out["used"], ["for", "jump"])

    def test_it_is_capped(self):
        out = self.run_line("for i in range(50): jump()", LOOPS_DONE)
        self.assertEqual(len(out["steps"]), pixel_codebar.CODEBAR_STEPS)
        self.assertIn("too long", self.run_line("jump()" + " " * 80 + "#")["error"])
        self.assertIn("one short line", self.run_line("jump()\njump()")["error"])
        self.assertIn("error", self.run_line(""))
        self.assertIn("error", self.run_line(None))

    def test_mistakes_use_the_games_plain_words(self):
        self.assertIn("Did you mean  jump()", self.run_line("jmp()")["error"])
        self.assertNotIn("Line 1", self.run_line("jmp()")["error"])
        self.assertIn("never closes", self.run_line("jump(")["error"])
        self.assertIn("not in the Hang out", self.run_line('scene("beach")')["error"])
        self.assertIn("Nothing happens", self.run_line("if 1 > 2: jump()")["error"])

    def test_say_goes_through_the_word_check(self):
        self.assertIn("steps", self.run_line('say("Hello!")'))                # a word from 💬 Say always shows
        self.assertIn("off today", self.run_line('say("hi there")')["error"])     # typing is the teacher's switch
        self.assertEqual(self.run_line('say("hi there")', words=True)["steps"][0]["text"], "hi there")
        self.assertIn("different words", self.run_line('say("you are stupid")', words=True)["error"])
        self.assertIn("different words", self.run_line('say("stu" + "pid")', words=True)["error"])     # what's said, not what's typed


class Room(Base):
    def setUp(self):
        super().setUp()
        self.ben = self.kid("Ben")
        self.entry = server.pixel_entry(self.ana)
        self.entry["solved"] = solved(3)
        self.spot = server.pixel_room["here"][self.ana["id"]]

    def bar(self, code, wait=True):
        if wait:
            self.spot.update(codebar_until=0, move_until=0)
        return self.do("codebar", code=code)

    def test_friends_in_the_same_place_see_it(self):
        out = self.bar("jump()")
        self.assertTrue(out["ok"])
        event = server.pixel_room["events"][-1]
        self.assertEqual((event["kind"], event["seat"], event["title"], event["codebar"], event["loc"]), ("mymove", self.spot["seat"], "jump()", True, 0))
        self.assertEqual(event["steps"], [{"do": "jump", "ms": pixel.MOVE_MS["jump"]}])

    def test_walking_moves_the_pal_and_stays_in_the_place(self):
        x = self.spot["x"]
        self.bar("right(1)")
        self.assertEqual(self.spot["x"], min(server.room_span(self.spot)[1], x + pixel.ROOM_SPOT))
        self.assertEqual(server.pixel_room["events"][-1]["steps"][0]["x"], self.spot["x"])

    def test_two_coins_the_first_time_each_command_is_used_then_nothing(self):
        before = self.entry["coins"]
        out = self.bar("jump()")
        self.assertEqual((out["new"], out["coins"]), (["jump"], pixel_codebar.CODEBAR_COINS))
        out = self.bar("jump()")
        self.assertEqual((out["new"], out["coins"]), ([], 0))
        out = self.bar('jump(); say("Hello!")')
        self.assertEqual((out["new"], out["coins"]), (["say"], pixel_codebar.CODEBAR_COINS))
        self.assertEqual(self.entry["coins"], before + 2 * pixel_codebar.CODEBAR_COINS)
        self.assertEqual(self.entry["codebar"], ["jump", "say"])

    def test_one_run_every_few_seconds(self):
        self.assertTrue(self.bar("jump()")["ok"])
        out = self.bar("jump()", wait=False)
        self.assertIn("still busy", out["error"])
        self.assertGreaterEqual(out["wait"], 1)
        n = len(server.pixel_room["events"])
        self.bar("jmp()")                               # a miss waits too
        self.assertIn("still busy", self.bar("jump()", wait=False)["error"])
        self.assertEqual(len(server.pixel_room["events"]), n)

    def test_a_mistake_shows_nothing_and_pays_nothing(self):
        before, n = self.entry["coins"], len(server.pixel_room["events"])
        self.assertIn("🔒", self.bar("dance()")["error"])
        self.assertIn("🐞", self.bar("jmp()")["error"])
        self.assertEqual((self.entry["coins"], len(server.pixel_room["events"])), (before, n))

    def test_typed_words_follow_the_teachers_switch_and_the_word_check(self):
        self.assertIn("off today", self.bar('say("good game")')["error"])
        server.pixel_room["words"] = True
        self.assertTrue(self.bar('say("good game")')["ok"])
        self.assertEqual(server.pixel_room["events"][-1]["steps"][0]["text"], "good game")
        self.assertIn("different words", self.bar('say("i hate you")')["error"])

    def test_the_state_says_what_they_can_type(self):
        view = server.pixel_state(self.ana)["hang"]["codebar"]
        self.assertEqual(view["can"], ["say", "jump", "right", "left"])
        self.assertEqual(view["hints"][0], 'say("Hello!")')
        self.assertFalse(view["loops"])
        self.assertEqual(view["coins"], pixel_codebar.CODEBAR_COINS)

    def test_lesson_time_still_locks_it(self):
        server.lesson_start(2)
        self.assertIn("lesson time", server.room_do(self.ana, {"what": "codebar", "code": "jump()"})["error"])


class Pages(unittest.TestCase):
    def read(self, name):
        with open(name, encoding="utf-8") as f:
            return f.read()

    def test_the_bar_is_on_the_page_folded_behind_its_button(self):
        html = self.read("pixel.html")
        for hook in ('id="codeBarRow"', 'id="codeBarOpen"', 'id="codeBar" class="codebar" hidden', 'id="codeBarLine"', '<script src="/pixel/codebar.js"></script>'):
            self.assertIn(hook, html)
        self.assertLess(html.index('id="codeBarRow"'), html.index('id="roomTip"'))      # the tip is inside the row
        self.assertIn("/pixel/codebar.js", server.PAGES)
        js = self.read("pixel_codebar.js")
        self.assertIn('tap("codebar", {code})', js)
        self.assertIn("fitRoomScreen()", js)
        room = self.read("pixel_room.js")
        self.assertIn('$("codeBarRow").offsetHeight', room)        # the picture makes room for the open bar
        self.assertIn("e.codebar", room)


if __name__ == "__main__":
    unittest.main()
