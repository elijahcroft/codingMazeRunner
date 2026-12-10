"""🙋 The teacher's "Needs you now" card: who is on Pixel Pals right now (every page asks
/pixel/rush every 15 s, with its id), and which of them look stuck."""
import unittest

import pixel
import server


class NeedsYouNow(unittest.TestCase):
    def setUp(self):
        self.saved = server.players, server.pixel_room, server.pixel_class, server.pixel_feed, server.pixel_online, server.pixel_notes
        server.players = {}
        server.pixel_room = dict(server.room_empty(), open=False, words=False)
        server.pixel_class = {"open": 0}
        server.pixel_feed = []
        server.pixel_online = {}
        server.pixel_notes = {}
        self.addCleanup(self.restore)

    def restore(self):
        server.players, server.pixel_room, server.pixel_class, server.pixel_feed, server.pixel_online, server.pixel_notes = self.saved

    def kid(self, name, solved=(), runs=()):
        p = {"id": "kid-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        for key in solved:
            entry["solved"][key] = [True, False, False]
        for key in runs:
            entry["runs"][key] = entry["runs"].get(key, 0) + 1
        return p

    def ask(self, p, view, at):
        """The page's 15 s ask, at a made-up time."""
        server.pixel_online_touch(p, view, now=at)

    def row(self, name, now):
        real = server.time.time
        server.time.time = lambda: now
        try:
            return next(r for r in server.pixel_overview()["students"] if r["name"] == name)
        finally:
            server.time.time = real

    def stay(self, p, view, start, minutes):
        for t in range(0, minutes * 60 + 1, 15):
            self.ask(p, view, start + t)

    def test_a_hand_up_line_reaches_the_teacher_after_a_minute(self):
        p = self.kid("Hana", runs=("a1",))
        server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": ["stage"], "m": ["a1"]})
        t = server.pixel_online[p["id"]]["seen"]
        server.pixel_online_touch(p, "stage", "a1", now=t + 15, hand=True)
        self.assertIsNone(self.row("Hana", t + 30)["need"])                 # not straight away: they may get it
        for dt in range(30, 91, 15):
            server.pixel_online_touch(p, "stage", "a1", now=t + dt, hand=True)
        need = self.row("Hana", t + 95)["need"]
        self.assertEqual(need["why"], "hand")
        self.assertIn("put a hand up", need["text"])
        server.pixel_online_touch(p, "stage", "a1", now=t + 105)            # they wrote the line: it goes
        self.assertIsNone(self.row("Hana", t + 110)["need"])
        with open("pixel_joy.js", encoding="utf-8") as f:
            self.assertIn('"&h=1"', f.read())
        with open("pixel_page.js", encoding="utf-8") as f:
            self.assertIn('dataset.hand = "1"', f.read())

    def test_the_rush_ask_with_an_id_marks_the_student_online(self):
        p = self.kid("Noa")
        out = server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": ["draw"]})
        self.assertIn("left", out)
        row = self.row("Noa", server.time.time())
        self.assertTrue(row["online"])
        self.assertIsNone(row["need"])          # only just arrived

    def test_the_ask_without_an_id_or_a_made_up_id_changes_nothing(self):
        server.pixel_get("/pixel/rush", {})
        server.pixel_get("/pixel/rush", {"id": ["nobody"]})
        self.assertEqual(server.pixel_online, {})

    def test_drawing_for_six_minutes_without_running_code(self):
        p = self.kid("Noa")
        self.stay(p, "draw", 1000, 5)
        self.assertIsNone(self.row("Noa", 1000 + 5 * 60)["need"])
        self.stay(p, "draw", 1000 + 5 * 60, 2)
        need = self.row("Noa", 1000 + 7 * 60)["need"]
        self.assertEqual(need["why"], "nocode")
        self.assertEqual(need["min"], 7)
        self.assertIn("drawing", need["text"])

    def test_gone_quiet_is_not_online_and_not_listed(self):
        p = self.kid("Noa")
        self.stay(p, "draw", 1000, 8)
        row = self.row("Noa", 1000 + 8 * 60 + server.ONLINE_GONE + 1)
        self.assertFalse(row["online"])
        self.assertIsNone(row["need"])

    def test_a_page_that_went_quiet_is_away_for_ten_minutes(self):
        p = self.kid("Noa")
        self.ask(p, "draw", 1000)
        self.assertIsNone(self.row("Noa", 1030)["away"])                       # still on
        self.assertEqual(self.row("Noa", 1000 + 4 * 60 + 5)["away"], 4)
        self.assertEqual(self.row("Noa", 1000 + server.ONLINE_GONE + 5)["away"], 1)
        self.assertIsNone(self.row("Noa", 1000 + server.AWAY_SHOWN + 60)["away"])   # long gone: not listed

    def test_coming_back_after_a_gap_starts_the_clock_again(self):
        p = self.kid("Noa")
        self.stay(p, "draw", 1000, 8)
        back = 1000 + 8 * 60 + 5 * 60
        self.stay(p, "draw", back, 1)
        self.assertIsNone(self.row("Noa", back + 60)["need"])

    def test_ten_minutes_without_a_new_mission(self):
        p = self.kid("Mia", solved=["a1", "a2", "a3"], runs=["a1", "a2", "a3"])
        self.stay(p, "hang", 1000, 9)
        self.assertIsNone(self.row("Mia", 1000 + 9 * 60)["need"])
        self.stay(p, "hang", 1000 + 9 * 60, 2)
        need = self.row("Mia", 1000 + 11 * 60)["need"]
        self.assertEqual(need["why"], "slow")
        self.assertIn("in the Hang out", need["text"])
        self.assertIn(pixel.LEVEL_BY_KEY["h1"]["name"], need["text"])

    def test_finishing_a_mission_resets_the_slow_clock(self):
        p = self.kid("Mia", solved=["a1", "a2"], runs=["a1", "a2"])
        self.stay(p, "stage", 1000, 9)
        server.pixel_entry(p)["solved"]["a3"] = [True, False, False]
        self.stay(p, "stage", 1000 + 9 * 60, 3)
        self.assertIsNone(self.row("Mia", 1000 + 12 * 60)["need"])

    def test_three_misses_come_first_and_right_away(self):
        p = self.kid("Ben", solved=["a1"], runs=["a1"])
        server.pixel_entry(p)["misses"]["a2"] = 3
        self.ask(p, "stage", 1000)
        need = self.row("Ben", 1000)["need"]
        self.assertEqual(need["why"], "misses")
        self.assertIn("3 tries", need["text"])

    def test_every_mission_done_is_never_slow(self):
        p = self.kid("Eli", solved=pixel.LEVEL_ORDER, runs=["a1"])
        self.stay(p, "stage", 1000, 20)
        self.assertIsNone(self.row("Eli", 1000 + 20 * 60)["need"])

    def test_a_strange_view_is_not_repeated_back(self):
        p = self.kid("Noa")
        self.stay(p, "<b>hi</b>", 1000, 7)
        need = self.row("Noa", 1000 + 7 * 60)["need"]
        self.assertEqual(need["text"], "🌱 No code run yet · on for 7 min")

    def test_look_shows_the_open_mission_and_the_code_from_its_last_show_time(self):
        p = self.kid("Ben", solved=["a1", "a2", "a3", "h1", "h3", "h4"], runs=["a1"])
        entry = server.pixel_entry(p)
        entry["code"]["b1"] = "for i in range(5):\njump()"
        entry["runs"]["b1"], entry["misses"]["b1"] = 4, 3
        entry["last_error"], entry["active"] = "Line 2: push it in", 1000
        self.ask(p, "stage", 1100)
        real = server.time.time
        server.time.time = lambda: 1120
        try:
            out = server.pixel_teacher({"action": "look", "name": "Ben"})
        finally:
            server.time.time = real
        look = out["look"]
        self.assertEqual((look["mission"], look["number"]), (pixel.LEVEL_BY_KEY["b1"]["name"], pixel.LEVEL_ORDER.index("b1") + 1))
        self.assertEqual(look["code"], "for i in range(5):\njump()")
        self.assertEqual((look["runs"], look["misses"], look["ago"]), (4, 3, 120))
        self.assertEqual(look["answer"], pixel.LEVEL_BY_KEY["b1"]["reference"])
        self.assertEqual(look["hint"], pixel.LEVEL_BY_KEY["b1"]["hints"][0])
        self.assertTrue(look["online"])
        self.assertEqual(look["view"], "coding")

    def test_look_says_when_the_last_problem_was_on_another_mission(self):
        p = self.kid("Ana")
        server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": "say(Hello there)"})
        self.assertEqual(server.pixel_teacher({"action": "look", "name": "Ana"})["look"]["last_on"], "")
        server.pixel_entry(p)["last_key"] = "a2"            # as if that problem was on another mission
        self.assertEqual(server.pixel_teacher({"action": "look", "name": "Ana"})["look"]["last_on"], pixel.LEVEL_BY_KEY["a2"]["name"])

    def test_look_for_someone_who_never_ran(self):
        self.kid("Noa")
        look = server.pixel_teacher({"action": "look", "name": "Noa"})["look"]
        self.assertEqual(look["code"], "")
        self.assertIsNone(look["ago"])
        self.assertFalse(look["online"])
        self.assertIn("error", server.pixel_teacher({"action": "look", "name": "Nobody"}))

    def test_the_same_problem_for_several_students_right_now(self):
        for name, err, when in [("Ana", "Line 1: Add a  :  at the very end of this line", 1000),
                                ("Ben", "Line 3: Add a  :  at the very end of this line", 1100),
                                ("Cy", "Line 2: I don't know 'jmup'. Did you mean  jump()  ?", 1100),
                                ("Dee", "Line 1: I don't know 'Wave'. Did you mean  wave()  ?", 1100),
                                ("Eve", "Line 1: Add a  :  at the very end of this line", 1100 - server.SAME_PROBLEM_SECONDS - 100),
                                ("Fay", "", 1100)]:
            entry = server.pixel_entry(self.kid(name, runs=["a1"]))
            entry["last_error"], entry["active"] = err, when
        rows = server.pixel_overview()["students"]
        same = server.pixel_same_problems(rows, now=1200)
        self.assertEqual([sorted(g["names"]) for g in same], [["Ana", "Ben"], ["Cy", "Dee"]])     # Eve's was long ago
        self.assertEqual(same[0]["text"], "Add a  :  at the very end of this line")

    def test_different_words_for_one_lesson_count_together(self):
        for name, err in [("Ana", 'Line 1: Words need quotes round them, like  say("Hi")'),
                          ("Ben", 'Line 2: Words need a  "  at both ends. Write  say("I am happy")'),
                          ("Cy", "Line 1: Add a  :  at the very end of this line")]:
            entry = server.pixel_entry(self.kid(name, runs=["a1"]))
            entry["last_error"], entry["active"] = err, 1000
        same = server.pixel_same_problems(server.pixel_overview()["students"], now=1100)
        self.assertEqual([sorted(g["names"]) for g in same], [["Ana", "Ben"]])

    def test_one_student_alone_is_not_a_same_problem(self):
        entry = server.pixel_entry(self.kid("Ana", runs=["a1"]))
        entry["last_error"], entry["active"] = "Line 1: oops", 1000
        self.assertEqual(server.pixel_same_problems(server.pixel_overview()["students"], now=1010), [])

    def test_a_same_problem_goes_on_the_board_with_no_names(self):
        self.addCleanup(setattr, server, "pixel_lesson", server.pixel_lesson)
        server.pixel_lesson = {"n": 0, "lesson": None}
        self.assertEqual(server.pixel_get("/pixel/lesson", {"after": ["0"]}), {"n": 0})
        self.assertIn("error", server.pixel_teacher({"action": "lesson", "text": "  "}))
        out = server.pixel_teacher({"action": "lesson", "text": "Add a  :  at the very end of this line", "count": 4})
        self.assertTrue(out["ok"])
        got = server.pixel_get("/pixel/lesson", {"after": ["0"]})
        self.assertEqual((got["lesson_id"], got["count"], got["text"]), (1, 4, "Add a  :  at the very end of this line"))
        self.assertEqual(set(got), {"lesson_id", "text", "count", "line"})          # no names reach the projector
        self.assertEqual(server.pixel_get("/pixel/lesson", {"after": ["1"]}), {"n": 1})
        server.pixel_teacher({"action": "lesson", "text": "x" * 900, "count": True})
        got = server.pixel_get("/pixel/lesson", {"after": ["1"]})
        self.assertEqual((len(got["text"]), got["count"]), (300, 0))

    def test_a_wrong_line_is_kept_and_a_same_problem_carries_one_to_the_board(self):
        for name in ("Ana", "Ben"):
            p = self.kid(name)
            out = server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": 'say("Hi")\nsay(Hello there)'})
            self.assertTrue(out.get("error"), out)
            self.assertEqual(server.pixel_entry(p)["last_line"], "say(Hello there)")
        same = server.pixel_same_problems(server.pixel_overview()["students"])
        self.assertEqual(same[0]["line"], "say(Hello there)")
        p = self.kid("Cy")
        server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": 'say("Hi")'})
        self.assertEqual(server.pixel_entry(p)["last_line"], "")

    def test_an_error_then_a_run_that_works_is_a_bug_squashed_for_the_recap(self):
        p = self.kid("Ana")
        before = server.pixel_recap_view()["squashed"]
        server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": "say(Hello there)"})
        self.assertEqual(server.pixel_recap_view()["squashed"], before)
        server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.assertEqual(server.pixel_recap_view()["squashed"], before + 1)
        server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.assertEqual(server.pixel_recap_view()["squashed"], before + 1)        # only after an error

    def test_a_note_from_the_teacher_reaches_that_students_next_ask_once(self):
        ana, ben = self.kid("Ana", solved=["a1"], runs=["a1"]), self.kid("Ben")
        out = server.pixel_teacher({"action": "note", "name": "Ana", "kind": "hint"})
        self.assertEqual(out, {"ok": True, "online": False})
        self.assertNotIn("note", server.pixel_get("/pixel/rush", {"id": [ben["id"]]}))
        got = server.pixel_get("/pixel/rush", {"id": [ana["id"]], "v": ["stage"]})
        self.assertIn(pixel.LEVEL_BY_KEY["a2"]["hints"][0], got["note"])
        self.assertNotIn("note", server.pixel_get("/pixel/rush", {"id": [ana["id"]]}))          # once
        self.assertTrue(server.pixel_teacher({"action": "note", "name": "Ana", "kind": "coming"})["online"])
        self.assertIn("coming", server.pixel_get("/pixel/rush", {"id": [ana["id"]]})["note"])
        server.pixel_teacher({"action": "note", "name": "Ana", "kind": "praise"})
        self.assertIn("Well done", server.pixel_get("/pixel/rush", {"id": [ana["id"]]})["note"])
        self.assertIn("error", server.pixel_teacher({"action": "note", "name": "Ana", "kind": "anything"}))

    def test_a_note_for_everyone_on_now(self):
        ana, ben, cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        for p in (ana, ben):
            server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": ["stage"]})
        self.assertIn("error", server.pixel_teacher({"action": "note_all", "text": "  "}))
        out = server.pixel_teacher({"action": "note_all", "text": "⏰ 5 minutes   left!" + "x" * 300})
        self.assertEqual(out["sent"], 2)
        got = server.pixel_get("/pixel/rush", {"id": [ana["id"]]})["note"]
        self.assertTrue(got.startswith("⏰ 5 minutes left!"))
        self.assertLessEqual(len(got), 140)
        self.assertIn("note", server.pixel_get("/pixel/rush", {"id": [ben["id"]]}))
        self.assertNotIn("note", server.pixel_get("/pixel/rush", {"id": [cy["id"]]}))          # wasn't on

    def test_an_old_note_is_dropped(self):
        ana = self.kid("Ana")
        server.pixel_teacher({"action": "note", "name": "Ana", "kind": "coming"})
        server.pixel_notes[ana["id"]]["at"] -= server.NOTE_KEEP + 1
        self.assertNotIn("note", server.pixel_get("/pixel/rush", {"id": [ana["id"]]}))

    def test_look_shows_the_mission_open_on_their_screen(self):
        done = pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("d1")]
        p = self.kid("Mia", solved=done, runs=done)
        server.pixel_entry(p)["code"]["b1"] = "for i in range(5):\n    jump()"
        server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": ["stage"], "m": ["b1"]})      # back on an old mission
        look = server.pixel_teacher({"action": "look", "name": "Mia"})["look"]
        self.assertEqual((look["mission"], look["code"]), (pixel.LEVEL_BY_KEY["b1"]["name"], "for i in range(5):\n    jump()"))
        server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": ["stage"], "m": ["g3"]})      # not open for her: the furthest one
        self.assertEqual(server.pixel_teacher({"action": "look", "name": "Mia"})["look"]["mission"], pixel.LEVEL_BY_KEY["d1"]["name"])

    def test_a_rude_line_never_goes_to_the_board(self):
        self.addCleanup(setattr, server, "pixel_lesson", server.pixel_lesson)
        server.pixel_lesson = {"n": 0, "lesson": None}
        rude = sorted(pixel.NAME_WORDS)[0]
        for name in ("Ana", "Ben"):
            p = self.kid(name)
            server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": f"say({rude} you)"})
        same = server.pixel_same_problems(server.pixel_overview()["students"])
        self.assertEqual(same[0]["line"], "")
        server.pixel_teacher({"action": "lesson", "text": "x", "count": 2, "line": f"say({rude})"})
        self.assertEqual(server.pixel_get("/pixel/lesson", {"after": ["0"]})["line"], "")

    def test_the_student_who_squashed_most_bugs_gets_a_shout_out(self):
        p = self.kid("Ana")
        for i in range(3):
            server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": "say(Hello there)"})
            server.pixel_post("/pixel/run", {"id": p["id"], "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        shouts = [s["text"] for s in server.pixel_recap_view()["shoutouts"]]
        self.assertTrue(any("squashed 3 bugs" in t and "Ana" in t for t in shouts), shouts)

    def test_today_student_by_student_for_the_teacher(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        server.pixel_post("/pixel/run", {"id": ana["id"], "level": "a1", "code": "say(Hello there)"})
        server.pixel_post("/pixel/run", {"id": ana["id"], "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        server.pixel_day_touch(ben)
        out = server.pixel_teacher({"action": "today"})
        rows = {r["name"]: r for r in out["students"]}
        self.assertEqual((rows["Ana"]["missions"], rows["Ana"]["squashed"], rows["Ana"]["coded"]), (1, 1, True))
        self.assertEqual((rows["Ben"]["missions"], rows["Ben"]["coded"]), (0, False))
        self.assertEqual(rows["Ben"]["now"], pixel.LEVEL_BY_KEY["a1"]["name"])
        server.pixel_class["open"] = len(pixel.LEVEL_ORDER) - 1            # the teacher opened everything
        rows = {r["name"]: r for r in server.pixel_teacher({"action": "today"})["students"]}
        self.assertEqual(rows["Ana"]["now"], pixel.LEVEL_BY_KEY["a2"]["name"])

    def test_a_class_goal_counts_todays_students_past_it(self):
        ana, ben, cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        for p, keys in ((ana, ["a1", "a2", "a3"]), (ben, ["a1"])):
            for k in keys:
                server.pixel_post("/pixel/run", {"id": p["id"], "level": k, "code": pixel.LEVEL_BY_KEY[k]["reference"]})
        server.pixel_day_touch(cy)
        self.assertIsNone(server.pixel_overview()["goal"])
        out = server.pixel_teacher({"action": "goal", "level": "a2"})
        self.assertEqual((out["goal"]["done"], out["goal"]["of"]), (1, 3))
        self.assertEqual(server.pixel_get("/pixel/overview", {})["goal"]["done"], 1)
        self.assertNotIn("Ana", str(server.pixel_get("/pixel/overview", {})["goal"]))
        self.assertEqual(server.pixel_recap_view()["goal"]["done"], 1)            # the recap tells the class too
        self.assertIn("error", server.pixel_teacher({"action": "goal", "level": "zz"}))
        server.pixel_teacher({"action": "goal", "level": ""})
        self.assertIsNone(server.pixel_get("/pixel/overview", {})["goal"])


if __name__ == "__main__":
    unittest.main()
