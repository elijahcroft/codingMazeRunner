"""💡 Understanding, not just typing: 👀 Try it first, 🤔 Which line?, and what the teacher sees."""
import unittest

import pixel
import pixel_grasp
import server
from test_pixel import StudioOverHttp


def looks(key, n):
    out = pixel_grasp.try_run(key, n, pixel.PIP)
    return out["error"], [{k: v for k, v in s.items() if k != "line"} for s in out["steps"]]


class TryFirst(unittest.TestCase):
    def test_every_choice_runs_and_the_choices_look_different(self):
        for key, (code, choices, found) in pixel_grasp.TRY_FIRST.items():
            runs = [looks(key, n) for n in range(len(choices))]
            self.assertEqual([e for e, _ in runs if e], [], key)
            for a in range(len(runs)):
                for b in range(a):
                    if key != "r1" or (a, b) != (1, 0):
                        self.assertNotEqual(runs[a][1], runs[b][1], (key, a, b))

    def test_it_never_shows_the_guides_own_code(self):
        for key, (_, choices, _) in pixel_grasp.TRY_FIRST.items():
            for n in range(len(choices)):
                self.assertNotEqual(pixel_grasp.try_code(key, n), pixel.LEVEL_BY_KEY[key]["reference"], key)

    def test_the_guide_says_few_words(self):
        for lv in pixel.LEVELS:
            for _, why in lv["coach"]:
                self.assertLessEqual(len(why.split()), 10, (lv["key"], why))

    def test_cards_stay_small(self):
        for key, (code, choices, found) in pixel_grasp.TRY_FIRST.items():
            self.assertLessEqual(len(choices), 3, key)
            self.assertLessEqual(len(found.split()), 9, key)
            for n in range(len(choices)):
                self.assertLessEqual(pixel_grasp.try_code(key, n).count("\n"), 6, key)


class WhichLine(unittest.TestCase):
    def picks(self):
        for at, key in enumerate(pixel.LEVEL_ORDER):
            pick = pixel_grasp.pick_for(key, pixel.ease_steps(key, pixel.LEVEL_ORDER[:at], {}))
            if pick:
                yield key, pick

    def test_the_right_one_is_the_guides_and_the_wrong_one_is_not(self):
        found = list(self.picks())
        self.assertGreater(len(found), 10)
        for key, p in found:
            coach = "\n".join(line for line, _ in pixel.LEVEL_BY_KEY[key]["coach"])
            bare = coach.replace("\n    ", "\n").replace("    ", "")
            self.assertNotEqual(p["choices"][0], p["choices"][1])
            self.assertIn(p["choices"][p["right"]].replace("    ", ""), bare, key)
            if p["choices"][0].count("\n"):                # a whole loop: the spaces are the question
                self.assertIn(p["choices"][p["right"]], coach, key)
                self.assertNotIn(p["choices"][1 - p["right"]] + "\n", coach + "\n", key)
            self.assertNotEqual(p["want"], p["does"])

    def test_the_right_one_is_not_always_in_the_same_place(self):
        self.assertEqual({p["right"] for _, p in self.picks()}, {0, 1})

    def test_never_for_a_new_line_or_one_from_memory(self):
        n = len(pixel.LEVEL_BY_KEY["b2"]["coach"])
        self.assertIsNone(pixel_grasp.pick_for("b2", [0] * n))
        self.assertIsNone(pixel_grasp.pick_for("b2", [3] * n))


class OverHttp(StudioOverHttp):
    def setUp(self):
        super().setUp()
        self.p = self.join("Mia")
        self.entry = server.pixel_entry(server.players[self.p])
        server.pixel_class.pop("grasp_off", None)

    def tearDown(self):
        server.pixel_class.pop("grasp_off", None)
        super().tearDown()

    def level(self, key):
        return self.get(f"/pixel/level?id={self.p}&level={key}")

    def test_trying_costs_and_counts_nothing(self):
        coins, runs = self.entry["coins"], dict(self.entry["runs"])
        out = self.post("/pixel/try", {"id": self.p, "level": "a1", "n": 1})
        self.assertEqual([s["text"] for s in out["steps"] if s["do"] == "say"], ["I like cats"])
        self.assertEqual((self.entry["coins"], self.entry["runs"], self.entry["misses"]), (coins, runs, {}))
        for n in (9, -1, "0", None, True):
            self.assertIn("error", self.post("/pixel/try", {"id": self.p, "level": "a1", "n": n}))
        self.assertIn("error", self.post("/pixel/try", {"id": self.p, "level": "b1", "n": 0}))      # not open yet

    def test_only_before_the_first_finish_and_the_switch_turns_it_off(self):
        self.assertTrue(self.level("a1")["try_first"])
        server.pixel_class["grasp_off"] = True
        off = self.level("a1")
        self.assertEqual((off["try_first"], off["pick"], off["grasp"]), (None, None, False))
        del server.pixel_class["grasp_off"]
        self.entry["solved"]["a1"] = [True, False, False]
        self.assertIsNone(self.level("a1")["try_first"])

    def test_the_teacher_sees_the_first_answer(self):
        for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("b2")]:
            self.entry["solved"][k] = [True] * 3
        pick = self.level("b2")["pick"]
        self.post("/pixel/picked", {"id": self.p, "level": "b2", "n": 1 - pick["right"]})
        self.post("/pixel/picked", {"id": self.p, "level": "b2", "n": pick["right"]})
        self.assertEqual(server.pixel_grasp_row(self.entry), [0, 1, ["Side step"]])
        code = "\n".join(c[0] for c in pixel.LEVEL_BY_KEY["b2"]["coach"])
        self.post("/pixel/run", {"id": self.p, "level": "b2", "code": code, "guess": pixel.GUESSES["b2"][2]})
        self.assertEqual(server.pixel_grasp_row(self.entry), [1, 2, ["Side step"]])
        self.assertEqual(server.pixel_grasp_class(), [])           # one student is never a class pattern


if __name__ == "__main__":
    unittest.main()
