"""🔁 Remember this?: Pip's Quiz brings back one idea from a week ago or more, and the teacher sees what's forgotten."""
import random
import time
import unittest
from unittest.mock import patch

import pixel
import server


class Picking(unittest.TestCase):
    def test_the_first_question_is_an_old_one(self):
        done = pixel.LEVEL_ORDER[:12]
        for seed in range(20):
            keys = pixel.quiz_pick(done, random.Random(seed), old=["a2"])
            self.assertEqual(keys[0], ["guess", "a2"])
            self.assertEqual(len(keys), pixel.QUIZ_GUESSES + pixel.QUIZ_BUGS)
            self.assertNotIn(["guess", "a2"], keys[1:])

    def test_with_nothing_old_it_is_as_before(self):
        done = pixel.LEVEL_ORDER[:12]
        self.assertEqual(pixel.quiz_pick(done, random.Random(3)), pixel.quiz_pick(done, random.Random(3), old=()))


class Server(unittest.TestCase):
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add", "room_event"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:12]}
        return p, entry

    def test_missions_finished_this_week_are_not_old(self):
        p, entry = self.kid("Ana")
        long_ago = time.strftime("%Y-%m-%d", time.localtime(time.time() - 9 * 86400))
        entry["finished_on"] = {k: server.pixel_day_name() for k in pixel.LEVEL_ORDER[:11]}
        entry["finished_on"]["a1"] = long_ago
        old = server.quiz_old(entry, list(entry["solved"]))
        self.assertEqual(old, {"a1", pixel.LEVEL_ORDER[11]})         # no date kept: it was finished before dates were

    def test_an_old_answer_is_tallied_by_chapter_for_the_teacher(self):
        p, entry = self.kid("Ben")
        q = server.pixel_quiz_today(p)
        self.assertTrue(q["old"][0])
        self.assertTrue(server.pixel_quiz_view(q)["questions"][0]["old"])
        kind, key = q["keys"][0]
        wrong = next(i for i in range(len(pixel.GUESSES[key][1])) if i != pixel.GUESSES[key][2])
        server.pixel_quiz(p, {"n": 0, "choice": wrong})
        ch = pixel.CHAPTERS[pixel.LEVEL_BY_KEY[key]["chapter"]]["key"]
        self.assertEqual(entry["remember"], {ch: [0, 1]})
        self.assertEqual([(f["key"], f["wrong"], f["asked"]) for f in server.quiz_forgets()], [(ch, 1, 1)])

    def test_a_first_finish_keeps_its_day(self):
        p, entry = self.kid("Cy")
        key = pixel.LEVEL_ORDER[12]
        out = {"stars": [True, False, False], "error": None, "steps": [], "line": None, "remix": False, "fix": False}
        server.pixel_record(p, key, pixel.LEVEL_BY_KEY[key]["reference"], out)
        self.assertEqual(entry["finished_on"][key], server.pixel_day_name())


if __name__ == "__main__":
    unittest.main()
