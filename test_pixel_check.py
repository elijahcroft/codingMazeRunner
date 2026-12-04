"""🔮 Pip's check: every few missions, a short check opens the next one. Nobody can fail it."""
import random
import unittest

import pixel
import server
from test_pixel_more_fun import Room


def setUpModule():          # 🍀 no surprise double coins here: these count coins exactly
    global lucky
    lucky, pixel.LUCKY_CHANCE = pixel.LUCKY_CHANCE, 0


def tearDownModule():
    pixel.LUCKY_CHANCE = lucky


def good(q):
    return pixel.GUESSES[q["key"]][2] if q["kind"] == "guess" else pixel.quiz_bug_lines(q["key"])[0]


def bad(q):
    if q["kind"] == "guess":
        return (good(q) + 1) % len(pixel.GUESSES[q["key"]][1])
    return next(i for i in range(9) if i not in pixel.quiz_bug_lines(q["key"]))


class Picks(unittest.TestCase):
    def test_a_check_every_three_missions(self):
        gates = [i for i in range(len(pixel.LEVEL_ORDER)) if pixel.check_gate(i)]
        self.assertEqual(gates, list(range(pixel.CHECK_EVERY, len(pixel.LEVEL_ORDER), pixel.CHECK_EVERY)))

    def test_a_guess_and_a_bug_from_just_now_and_a_guess_from_before(self):
        for i in range(pixel.CHECK_EVERY * 2, len(pixel.LEVEL_ORDER), pixel.CHECK_EVERY):
            gate = pixel.LEVEL_ORDER[i]
            block = pixel.LEVEL_ORDER[i - pixel.CHECK_EVERY:i]
            for seed in range(10):
                with self.subTest(gate=gate, seed=seed):
                    qs = pixel.check_pick(gate, random.Random(seed))
                    self.assertEqual([k for k, _ in qs], ["guess", "bug", "guess"])
                    self.assertIn(qs[0][1], block)
                    self.assertIn(qs[1][1], block)
                    self.assertIn(qs[2][1], pixel.LEVEL_ORDER[:i - pixel.CHECK_EVERY])

    def test_the_first_check_has_no_older_missions_so_it_asks_about_this_one_twice(self):
        qs = pixel.check_pick(pixel.LEVEL_ORDER[3], random.Random(2))
        self.assertEqual(len(qs), 3)
        self.assertTrue(all(key in pixel.LEVEL_ORDER[:3] for _, key in qs))
        self.assertNotEqual(qs[0], qs[2])


class Check(Room):
    def setUp(self):
        super().setUp()
        self.e = server.pixel_entry(self.mia)
        self.e["solved"].clear()
        self.e.pop("reached", None)
        self.e.pop("given", None)
        self.e.pop("checks", None)
        server.pixel_class["open"] = 0
        for key in pixel.LEVEL_ORDER[:3]:
            self.e["solved"][key] = [True] * 3
        self.gate = pixel.LEVEL_ORDER[3]

    def qs(self):
        return self.e["checks"][self.gate]["qs"]

    def test_the_next_mission_waits_for_the_check(self):
        self.assertFalse(server.pixel_is_open(self.e, self.gate))
        self.assertEqual(server.pixel_state(self.mia)["check"], self.gate)
        self.assertTrue(server.pixel_is_open(self.e, pixel.LEVEL_ORDER[2]))     # done missions stay open

    def test_the_teacher_can_turn_checks_off_and_on(self):
        try:
            self.assertEqual(server.pixel_teacher({"key": server.ADMIN_KEY, "action": "checks", "on": False}), {"ok": True})
            self.assertTrue(server.pixel_is_open(self.e, self.gate))
            self.assertIsNone(server.pixel_state(self.mia)["check"])
            self.assertFalse(server.pixel_overview()["checks_on"])
        finally:
            server.pixel_teacher({"key": server.ADMIN_KEY, "action": "checks", "on": True})
        self.assertTrue(server.pixel_is_open(self.e, self.gate))        # back on, it never locks a mission they reached
        self.assertTrue(server.pixel_overview()["checks_on"])

    def test_a_wrong_pick_gets_a_hint_and_another_go(self):
        server.pixel_check(self.mia, {})
        q = self.qs()[1]                                     # the bug question
        out = server.pixel_check(self.mia, {"n": 1, "choice": bad(q)})
        self.assertFalse(out["right"])
        self.assertEqual(out["coins"], 0)
        row = out["check"]["questions"][1]
        self.assertTrue(row["hint"])
        self.assertNotIn("answer", row)
        self.assertNotIn("glow", row)
        out = server.pixel_check(self.mia, {"n": 1, "choice": bad(q) + 100})
        self.assertEqual(out["check"]["questions"][1]["glow"], pixel.quiz_bug_lines(q["key"]))
        out = server.pixel_check(self.mia, {"n": 1, "choice": good(q)})
        self.assertTrue(out["right"])
        self.assertEqual(out["coins"], 0)                     # coins are for right first time
        self.assertTrue(out["check"]["questions"][1]["why"])

    def test_right_first_time_pays_and_the_last_answer_opens_the_mission(self):
        server.pixel_check(self.mia, {})
        coins = self.e["coins"]
        for n, q in enumerate(self.qs()):
            out = server.pixel_check(self.mia, {"n": n, "choice": good(q)})
            self.assertEqual(out["coins"], pixel.QUIZ_COINS)
        self.assertTrue(out["passed"])
        self.assertIsNone(out["state"]["check"])
        self.assertEqual(self.e["coins"], coins + len(self.qs()) * pixel.QUIZ_COINS)
        self.assertTrue(server.pixel_is_open(self.e, self.gate))
        self.assertIn("error", server.pixel_check(self.mia, {}))

    def test_the_same_questions_come_back_after_a_reload(self):
        first = server.pixel_check(self.mia, {})["check"]["questions"]
        self.assertEqual(server.pixel_check(self.mia, {})["check"]["questions"], first)

    def test_a_question_never_gives_its_answer_away_before_it_is_found(self):
        for row in server.pixel_check(self.mia, {})["check"]["questions"]:
            self.assertNotIn("answer", row)
            self.assertNotIn("why", row)

    def test_the_same_wrong_pick_twice_counts_once(self):
        server.pixel_check(self.mia, {})
        q = self.qs()[0]
        server.pixel_check(self.mia, {"n": 0, "choice": bad(q)})
        server.pixel_check(self.mia, {"n": 0, "choice": bad(q)})
        self.assertEqual(q["picks"], [bad(q)])

    def test_nonsense_answers_are_refused(self):
        server.pixel_check(self.mia, {})
        for n, choice in ((5, 0), ("0", 0), (0, "1"), (0, None), (True, 0)):
            with self.subTest(n=n, choice=choice):
                self.assertIn("error", server.pixel_check(self.mia, {"n": n, "choice": choice}))

    def test_a_student_already_on_that_mission_is_not_sent_back(self):
        self.e["reached"] = self.gate
        self.assertTrue(server.pixel_is_open(self.e, self.gate))
        self.assertIsNone(server.pixel_state(self.mia)["check"])

    def test_missions_the_teacher_opened_stay_open(self):
        server.pixel_class["open"] = 10
        self.assertTrue(server.pixel_is_open(self.e, self.gate))
        self.assertIsNone(server.pixel_state(self.mia)["check"])

    def test_no_check_in_the_middle_of_three(self):
        self.e["solved"][self.gate] = [True] * 3
        server.pixel_frontier(self.e)
        self.assertIsNone(server.pixel_check_due(self.e))
        self.assertTrue(server.pixel_is_open(self.e, pixel.LEVEL_ORDER[4]))


if __name__ == "__main__":
    unittest.main()
