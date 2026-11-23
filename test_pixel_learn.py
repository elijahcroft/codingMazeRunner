"""🧠 From memory: guide lines a student has typed the shape of before lose their keys."""
import random
import re
import json
import subprocess
import unittest

import pixel
import server
from test_pixel import StudioOverHttp, drawing
from test_pixel_more_fun import Room
from test_pixel_turn import CHANGED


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

    def test_the_teacher_can_turn_it_off_and_on(self):
        me = self.join()
        self.assertTrue(self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "memory", "on": False})["ok"])
        try:
            self.assertEqual(self.get(f"/pixel/level?id={me}&level=a2")["memory"], [])
            self.assertIs(self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "overview"})["memory"], False)
            self.assertNotIn("memory", self.run_a2(me, 1)["rewards"])
        finally:
            self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "memory", "on": True})
        self.assertIs(self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "overview"})["memory"], True)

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


class PlayMore(Room):
    def finish(self, p, key):
        out = pixel.run_level(pixel.LEVEL_BY_KEY[key], pixel.LEVEL_BY_KEY[key]["reference"], pixel.PIP)
        return server.pixel_record(p, key, pixel.LEVEL_BY_KEY[key]["reference"], out)

    def used(self, p):
        return server.pixel_play_today(server.pixel_entry(p))

    def test_a_mission_finished_today_lets_the_games_pay_more_today(self):
        self.assertEqual(server.pixel_pay(self.mia, 100), pixel.PLAY_COINS_DAY)
        self.assertEqual(server.pixel_pay(self.mia, 5), 0)
        rewards = self.finish(self.mia, "h1")             # (its "earn a star" job pays a few play coins too)
        self.assertEqual(rewards["play_more"], pixel.PLAY_PER_MISSION)
        left = pixel.PLAY_COINS_DAY + pixel.PLAY_PER_MISSION - self.used(self.mia)
        self.assertGreater(left, 0)
        self.assertEqual(server.pixel_pay(self.mia, 100), left)
        self.assertEqual(server.pixel_pay(self.mia, 5), 0)

    def test_finishing_a_mission_again_opens_nothing_more(self):
        self.finish(self.mia, "h1")
        self.assertNotIn("play_more", self.finish(self.mia, "h1"))
        self.assertEqual(server.pixel_play_cap(server.pixel_entry(self.mia)), pixel.PLAY_COINS_DAY + pixel.PLAY_PER_MISSION)

    def test_the_extra_is_for_today_only(self):
        self.finish(self.mia, "h1")
        self.day = "2026-11-17"
        self.assertEqual(server.pixel_play_cap(server.pixel_entry(self.mia)), pixel.PLAY_COINS_DAY)
        self.assertEqual(server.pixel_pay(self.mia, 100), pixel.PLAY_COINS_DAY)

    def test_an_old_save_with_two_numbers_still_works(self):
        server.pixel_entry(self.mia)["play_day"] = [self.day, 30]
        self.assertEqual(server.pixel_pay(self.mia, 100), pixel.PLAY_COINS_DAY - 30)
        self.finish(self.mia, "h1")
        day = server.pixel_entry(self.mia)["play_day"]
        self.assertEqual((day[0], day[2]), (self.day, 1))

    def test_the_hang_out_says_how_many_play_coins_are_left(self):
        server.pixel_pay(self.mia, 100)
        self.finish(self.mia, "h1")
        view = server.room_view(self.mia, -1)
        self.assertEqual(view["play_left"], pixel.PLAY_COINS_DAY + pixel.PLAY_PER_MISSION - self.used(self.mia))
        self.assertGreater(view["play_left"], 0)


class QuizPicks(unittest.TestCase):
    def test_every_bug_is_on_a_line_you_can_tap(self):
        for key in pixel.FIXES:
            with self.subTest(level=key):
                lines = pixel.quiz_bug_lines(key)
                self.assertTrue(lines)
                self.assertLess(max(lines), len(pixel.FIXES[key][1].split("\n")))

    def test_too_few_missions_means_no_quiz(self):
        self.assertEqual(pixel.quiz_pick(["a1", "a2"], random.Random(1)), [])

    def test_two_what_will_it_do_and_one_bug_all_from_finished_missions(self):
        done = pixel.LEVEL_ORDER[:10]
        for seed in range(30):
            keys = pixel.quiz_pick(done, random.Random(seed))
            self.assertEqual([k for k, _ in keys], ["guess", "guess", "bug"])
            self.assertTrue(all(key in done for _, key in keys))
            self.assertEqual(len({key for _, key in keys}), 3)

    def test_a_question_never_gives_its_answer_away(self):
        for kind, key in [["guess", "a2"], ["bug", "a3"]]:
            q = pixel.quiz_question(kind, key)
            self.assertNotIn("right", q)
            self.assertNotIn("answer", q)


class Quiz(Room):
    def setUp(self):
        super().setUp()
        server.pixel_entry(self.mia)["solved"].update({k: [True] * 3 for k in ("h1", "h3")})

    def answer(self, p, n, right=True):
        q = server.pixel_entry(p)["quiz"]
        kind, key = q["keys"][n]
        good = pixel.GUESSES[key][2] if kind == "guess" else pixel.quiz_bug_lines(key)[0]
        bad = (good + 1) % (len(pixel.GUESSES[key][1]) if kind == "guess" else 99)
        if kind == "bug":
            bad = next(i for i in range(9) if i not in pixel.quiz_bug_lines(key))
        return server.pixel_quiz(p, {"n": n, "choice": good if right else bad})

    def test_the_same_questions_all_day_and_new_ones_tomorrow(self):
        first = server.pixel_quiz(self.mia, {})["quiz"]["questions"]
        self.assertEqual(server.pixel_quiz(self.mia, {})["quiz"]["questions"], first)
        self.assertEqual(len(first), pixel.QUIZ_GUESSES + pixel.QUIZ_BUGS)
        self.day = "2026-11-17"
        self.assertEqual(server.pixel_quiz(self.mia, {})["quiz"]["got"], [None] * 3)

    def test_a_right_answer_pays_once_and_all_right_pays_a_bonus(self):
        server.pixel_quiz(self.mia, {})
        coins = server.pixel_entry(self.mia)["coins"]
        out = self.answer(self.mia, 0)
        self.assertTrue(out["right"])
        self.assertEqual(out["coins"], pixel.QUIZ_COINS)
        self.assertIn("error", self.answer(self.mia, 0))           # once only
        self.answer(self.mia, 1)
        last = self.answer(self.mia, 2)
        self.assertTrue(last["perfect"])
        self.assertEqual(last["coins"], pixel.QUIZ_COINS + pixel.QUIZ_ALL)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], coins + 3 * pixel.QUIZ_COINS + pixel.QUIZ_ALL)
        self.assertTrue([f for f in server.pixel_feed if "Pip's Quiz" in str(f)])

    def test_a_wrong_answer_says_the_right_one_and_pays_nothing(self):
        server.pixel_quiz(self.mia, {})
        out = self.answer(self.mia, 2, right=False)
        self.assertFalse(out["right"])
        self.assertEqual(out["coins"], 0)
        self.assertTrue(out["why"])
        self.assertEqual(out["quiz"]["got"], [None, None, False])

    def test_quiz_coins_are_coding_coins_with_no_daily_limit(self):
        server.pixel_pay(self.mia, 999)
        server.pixel_quiz(self.mia, {})
        self.assertEqual(self.answer(self.mia, 0)["coins"], pixel.QUIZ_COINS)

    def test_nonsense_answers_are_refused(self):
        server.pixel_quiz(self.mia, {})
        for n, choice in ((5, 0), ("0", 0), (0, "1"), (0, None), (True, 0)):
            with self.subTest(n=n, choice=choice):
                self.assertIn("error", server.pixel_quiz(self.mia, {"n": n, "choice": choice}))

    def test_a_student_with_too_few_missions_is_told_how_to_get_one(self):
        ben = self.kid("Ben2")
        server.pixel_entry(ben)["solved"].clear()
        self.assertIn("error", server.pixel_quiz(ben, {}))
        self.assertEqual(server.pixel_quiz_left(ben), 0)

    def test_the_state_says_how_many_are_left(self):
        self.assertEqual(server.pixel_state(self.mia)["quiz_left"], 3)
        server.pixel_quiz(self.mia, {})
        self.answer(self.mia, 1)
        self.assertEqual(server.pixel_state(self.mia)["quiz_left"], 2)


class Mastered(Room):
    def record(self, p, key, code, fixing=False):
        out = pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)
        return server.pixel_record(p, key, code, out, fixing=fixing)

    def master(self, p, key):
        self.record(p, key, pixel.LEVEL_BY_KEY[key]["reference"])
        self.record(p, key, CHANGED[key])
        return self.record(p, key, pixel.LEVEL_BY_KEY[key]["reference"], fixing=True)

    def test_stars_your_turn_and_fix_it_make_a_gem_with_a_bonus(self):
        self.assertNotIn("mastered", self.record(self.mia, "h1", pixel.LEVEL_BY_KEY["h1"]["reference"]))
        turn = self.record(self.mia, "h1", CHANGED["h1"])
        self.assertTrue(turn["remixed"])
        self.assertNotIn("mastered", turn)
        last = self.record(self.mia, "h1", pixel.LEVEL_BY_KEY["h1"]["reference"], fixing=True)
        self.assertTrue(last["fixed"])
        self.assertTrue(last["mastered"])
        self.assertEqual(last["coins"], pixel.FIX_COINS + pixel.MASTER_COINS)
        self.assertTrue(server.pixel_mastered(server.pixel_entry(self.mia), "h1"))
        self.assertTrue([f for f in server.pixel_feed if "mastered" in str(f)])
        said = self.events("learned")
        self.assertEqual([(e["what"], e["about"], e["by"]) for e in said], [("master", "Big wave", "Mia")])

    def test_the_fix_first_then_the_turn_works_too(self):
        self.record(self.mia, "h1", pixel.LEVEL_BY_KEY["h1"]["reference"])
        self.record(self.mia, "h1", pixel.LEVEL_BY_KEY["h1"]["reference"], fixing=True)
        self.assertTrue(self.record(self.mia, "h1", CHANGED["h1"])["mastered"])

    def test_a_gem_comes_once(self):
        self.master(self.mia, "h1")
        self.assertNotIn("mastered", self.record(self.mia, "h1", CHANGED["h1"]))

    def test_my_move_has_no_fix_so_its_turn_is_enough(self):
        entry = server.pixel_entry(self.mia)
        entry["solved"]["m1"] = [True] * 3
        entry["remixed"].append("m1")
        self.assertTrue(server.pixel_mastered(entry, "m1"))

    def test_five_gems_earn_the_code_master_trophy(self):
        keys = ["a1", "a2", "a3", "h1", "h3"]
        for key in keys[:-1]:
            self.master(self.mia, key)
        self.assertNotIn("master", server.pixel_entry(self.mia)["badges"])
        last = self.master(self.mia, keys[-1])
        self.assertIn("Code Master", [b["name"] for b in last["badges"]])


class Recap(Quiz):
    def test_the_recap_counts_memory_quizzes_and_gems_and_cheers_them(self):
        out = pixel.run_level(pixel.LEVEL_BY_KEY["b2"], pixel.LEVEL_BY_KEY["b2"]["reference"], pixel.PIP)
        server.pixel_entry(self.mia)["solved"].update({k: [True] * 3 for k in pixel.LEVEL_ORDER[:7]})
        self.assertEqual(server.pixel_record(self.mia, "b2", pixel.LEVEL_BY_KEY["b2"]["reference"], out, memory=2)["memory"], 1)
        server.pixel_quiz(self.mia, {})
        for n in range(3):
            self.answer(self.mia, n)
        Mastered.master(self, self.ben, "h1")
        r = server.pixel_recap_view()
        self.assertGreaterEqual(r["memory"], 1)
        self.assertEqual((r["quizzes"], r["quiz_perfect"], r["mastered"]), (1, 1, 1))
        said = " ".join(s["text"] for s in r["shoutouts"])
        self.assertIn("Pip's Quiz", said)
        self.assertIn("mastered", said)

    record = Mastered.record


class LinesOfCode(Room):
    def finish(self, p, key, code=None):
        code = code or pixel.LEVEL_BY_KEY[key]["reference"]
        out = pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)
        return server.pixel_record(p, key, code, out)

    def test_blank_lines_and_notes_do_not_count(self):
        self.assertEqual(pixel.code_lines('say("hi")\n\n# a note\n  jump()\n'), 2)
        self.assertEqual(pixel.code_lines("jump()\n" * 99), pixel.LINES_MAX)

    def test_an_old_save_counts_the_code_it_kept(self):
        entry = server.pixel_entry(self.mia)
        entry["code"].update({k: pixel.LEVEL_BY_KEY[k]["reference"] for k in ("a1", "a2", "a3")})
        self.assertEqual(server.pixel_lines(entry), 2 + 3 + 3)

    def test_each_first_finish_adds_its_lines_once(self):
        entry = server.pixel_entry(self.mia)
        entry["lines"] = 5
        out = self.finish(self.mia, "h1")
        self.assertEqual(out["lines"], 5 + 3)
        self.assertNotIn("lines", self.finish(self.mia, "h1"))
        self.assertEqual(entry["lines"], 8)

    def test_passing_a_milestone_is_a_moment_and_100_is_a_trophy(self):
        entry = server.pixel_entry(self.mia)
        entry["lines"] = 8
        self.assertEqual(self.finish(self.mia, "h1")["lines_milestone"], 10)
        entry["lines"] = 98
        out = self.finish(self.mia, "h3")
        self.assertEqual(out["lines_milestone"], 100)
        self.assertIn("Real Coder", [b["name"] for b in out["badges"]])
        self.assertTrue([f for f in server.pixel_feed if "100 lines of code" in str(f)])

    def test_an_old_save_finishing_one_more_counts_it_once(self):
        entry = server.pixel_entry(self.mia)
        entry["code"].update({k: pixel.LEVEL_BY_KEY[k]["reference"] for k in ("a1", "a2", "a3")})
        self.assertEqual(self.finish(self.mia, "h1")["lines"], 8 + 3)


class ThePage(unittest.TestCase):
    def test_the_page_sends_the_count_and_shows_it_on_the_win_card(self):
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        self.assertIn("memory: memDone.size", js)
        self.assertIn("memoryWin(r)", js)
        self.assertIn('data-coach="peek"', js)

    def test_a_drawing_that_never_coded_asks_to_talk_once(self):
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        with open("pixel_studio.js", encoding="utf-8") as f:
            studio = f.read()
        self.assertIn("function maybeTalkNudge()", js)
        self.assertIn("if (talkNudged || !S || S.stars", js)
        self.assertIn("maybeTalkNudge()", studio)

    def test_a_student_who_wont_draw_can_code_with_pip_from_the_welcome_screen(self):
        # 15 of the class never ran a line; 7 of them never drew one either. The welcome screen was
        # a wall of pictures with no other way on.
        with open("pixel.html", encoding="utf-8") as f:
            page = f.read()
        with open("pixel_studio.js", encoding="utf-8") as f:
            studio = f.read()
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        self.assertLess(page.index('id="codeFirst"'), page.index("Pick a pal to start from"))     # no scrolling to find it
        self.assertIn('$("codeFirst").hidden = !!shelfList.length;', studio)
        self.assertIn('$("codeFirst").addEventListener("click", () => { closeShelf(); showView("stage"); });', studio)
        self.assertIn("else if (!drewSomething()) openShelf();", js)      # back on Draw, pick a pal
        self.assertEqual(server.pixel_pal(server.pixel_entry({"id": "pip-kid", "name": "Pip kid"})), pixel.PIP)

    def test_the_hang_out_and_draw_buttons_open_the_next_mission_not_the_one_just_won(self):
        # Nine of the class stopped at exactly 3 missions. Right after winning the third, the Hang out's
        # only coding button ("My Move in 5 missions") opened the third again, already done.
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        steps = js[js.index("function paintSteps"):js.index("function flashToast")]
        self.assertIn('`💻 Next: ${to.name} →`, "stage", to.key]', steps)
        self.assertIn('["💻 Keep coding →", "stage", to.key]', steps)
        self.assertLess(js.index("const to = d.mission;"), js.index("showView(d.view).then(() => { if (to) openMission(to); })"))

    def test_pip_asks_once_out_loud_and_never_over_a_game_or_typing(self):
        with open("pixel_room.js", encoding="utf-8") as f:
            js = f.read()
        ask = js[js.index("const PIP_ASKS_MS"):js.index("// ---- 🔮 Pip's Quiz")]
        for part in ("Joy.busy()", '"input, textarea"', "if (note && !note.hidden) hangSince = performance.now();", ".playing, .racing, .chesting, .decorating", "next.turn || next.fix || next.free",
                     "pipAsked = true;"):
            self.assertIn(part, ask)
        with open("pixel_joy.js", encoding="utf-8") as f:
            self.assertIn("return {busy,", f.read())

    def test_the_win_card_says_what_your_turn_is(self):
        # "Your turn +15" gave nothing to go on: 20 of the 24 who finished a mission never tried one.
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        self.assertIn("<small>${fmt(view.remix.ask)}</small>", js[js.index("function winTurnButton"):js.index("function extraButton")])
        self.assertIn("${winTurnButton()}", js[js.index("function winButtons"):js.index("let winRow")])

    def test_show_me_and_show_time_stay_on_a_small_screen(self):
        # At 1024 wide half of "Show me step by step" was under the result box, and on the Free stage
        # at 1024x600 Show time! was pushed off the bottom.
        with open("pixel.html", encoding="utf-8") as f:
            page = f.read()
        self.assertIn('🖐 Show me<span class="w"> step by step</span></button>', page)
        self.assertIn("#coachBack .w { display: none; }", page)
        self.assertIn(".playing #coachBack { display: none; }", page)
        self.assertIn(".mission:has(#yourTurn.on) #goals { display: none; }", page)
        # Six missions' guides (My Move and the long ones) pushed it 7 to 40 px off at 1024x600.
        self.assertIn("@media (min-height: 586px) and (max-height: 640px) {", page)
        # With the intro and the won stars in the way, 157 of the 240 Your turn and Fix it screens were cut off at 1024x600.
        self.assertIn("#goals:not(:has(li:not(.got))) { display: none; }", page)
        # And a 🧰 chest's Run my code was below the fold on 44 of 58 puzzles at 1024x600, and all of them at 1093x530.
        self.assertIn('.room-buttons [data-race="run"] { position: sticky; bottom: 0; z-index: 2; }', page)
        self.assertIn(".mission:has(.show-row) { min-height: 0; overflow-y: auto; }", page)

    def test_a_lost_class_computer_is_said_on_every_tab_and_so_is_its_coming_back(self):
        # With the server down the Hang out just stopped, with nothing to say why, and Draw's own
        # "Not saved yet" is hidden under 1440 wide.
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        with open("pixel.html", encoding="utf-8") as f:
            page = f.read()
        self.assertIn('<div id="lost" role="status" hidden></div>', page)
        lost = js[js.index("const askServer"):js.index('addEventListener("offline"')]
        self.assertIn("window.fetch = (...args) => askServer(...args)", lost)
        self.assertIn('if (e.name !== "AbortError") serverLost();', lost)      # the page stopping its own wait isn't a lost server
        self.assertIn("throw e;", lost)                                        # whoever asked still hears about it
        self.assertIn("Keep this page open", lost)

    def test_a_forgotten_word_gets_its_first_letter_and_a_slip_gets_a_spelling_check(self):
        # A student back after three days typed hello for say("Hello") and was told to check its spelling.
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        code = js[js.index("const MEM_PYTHON"):js.index("function memCheck")]
        script = ('const KNOWN = new Set(["say", "jump", "right", "wave"]), KEYWORDS = new Set(["for", "in", "def"]);' + code +
                  "process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).map(([a, b]) => memMatch(a, b))));")
        cases = {("hello", 'say("Hello")'): "The word you need looks like this:  s _ _",
                 ("i dont know", 'say("Hello")'): "The word you need looks like this:  s _ _",
                 ('"Hello"', 'say("Hello")'): "The word you need looks like this:  s _ _",
                 ("repeat 4", "for i in range(4):"): "The word you need looks like this:  f _ _",
                 ('sya("Hi")', 'say("Hello")'): "Check the word  sya  . Is it spelled right?",
                 ("jumpp()", "jump()"): "Check the word  jumpp  . Is it spelled right?",
                 ("for x in range(4):", "for i in range(4):"): "Use  i  here, not  x",
                 ("say(nam)", "say(name)"): "Check the word  nam  . Is it spelled right?",
                 ('Say("Hi")', 'say("Hello")'): "Python cares about big and small letters. Look at  Say",
                 ('say("Hi")', 'say("Hello")'): ""}
        out = json.loads(subprocess.check_output(["node", "-e", script, json.dumps(list(cases))], timeout=30))
        self.assertEqual(dict(zip(cases, out)), cases)

    def test_a_window_covers_everything_in_the_hang_out(self):
        # Pip's Mission! button, the daily gift and wedding cards (layers 20 to 28) sat on top of Code your thing.
        with open("pixel.html", encoding="utf-8") as f:
            page = f.read()
        layer = lambda css: int(re.search(r"\n  " + re.escape(css) + r" \{[^}]*?z-index: (\d+)", page)[1])
        for css in ("#pipQuest", "#questCard", "#giftCard", "#dailyGift", "#weddingCard"):
            self.assertGreater(layer(".sheet"), layer(css), css)
        self.assertLess(layer(".sheet"), layer(".win"))

    def test_the_talk_card_waits_a_while_and_never_follows_a_student_off_draw(self):
        # Picking a starter pal saves straight away: the card used to pop up then and stay over
        # the It's Alive buttons.
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        nudge = js[js.index("function maybeTalkNudge"):js.index("function missionsWord")]
        self.assertIn("Date.now() - drawingSince < TALK_AFTER_MS", nudge)
        show = js[js.index("async function showView"):js.index("function drewSomething")]
        self.assertIn('querySelectorAll(".talk-nudge").forEach(c => c.remove())', show)

    def test_which_line_did_that_only_asks_about_one_line_and_never_squashes_the_box(self):
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        ask = js[js.index("function lineAskFor"):js.index("function lineAskAnswer")]
        self.assertIn(".size === 1", ask)
        self.assertIn("scrollHeight > v.clientHeight", ask)
        # It's asked after the 🔮 guess line goes in, or the fit check misses that line and at
        # 1024x600 the answer buttons end up scrolled out of the box.
        self.assertGreater(js.index("lineAskFor(out.steps)"), js.index("guessLine(out.rewards.guess))"))

    def test_a_peek_starts_the_memory_combo_again(self):
        with open("pixel_page.js", encoding="utf-8") as f:
            js = f.read()
        self.assertIn("memCombo = 0;", js[js.index("function memPeekLine"):])


if __name__ == "__main__":
    unittest.main()
