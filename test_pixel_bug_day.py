"""🐛 Bug of the day: a Fix it on the projector, everyone votes for the bug's line, then the answer."""
import unittest
from unittest.mock import patch

import pixel
import server


class BugDay(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_class", {})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name, upto=0):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:upto]}
        return p

    def teacher(self, do):
        return server.pixel_teacher({"key": server.ADMIN_KEY, "action": "bug_day", "do": do})

    def test_the_teacher_starts_reveals_and_ends_it(self):
        self.kid("Ana", 10)
        bd = self.teacher("start")["bug_day"]
        self.assertFalse(bd["reveal"])
        shown = self.teacher("reveal")["bug_day"]
        self.assertTrue(shown["reveal"])
        self.assertTrue(shown["steps"])                                  # 🎬 the fixed program, for the projector to play
        self.assertNotIn("steps", server.bug_day_view(server.players["id-Ana"]))
        self.assertIsNone(self.teacher("end")["bug_day"])
        self.assertIn("error", self.teacher("nope"))

    def test_picks_a_fix_it_most_of_the_class_has_done(self):
        upto = pixel.LEVEL_ORDER.index("d3") + 1
        for n in "ABC":
            self.kid(n, upto)
        self.kid("D")
        pick = server.bug_day_pick()
        self.assertTrue(server.bug_day_ok(pick))
        self.assertLess(pixel.LEVEL_ORDER.index(pick), upto)
        server.pixel_class["bug_days_shown"] = [pick]
        self.assertNotEqual(server.bug_day_pick(), pick)

    def test_vote_change_reveal_and_counts(self):
        ana, ben = self.kid("Ana", 20), self.kid("Ben", 20)
        server.pixel_class["bug_day"] = {"bid": "b1", "key": "h4", "at": server.time.time(), "votes": {}, "reveal": False}
        self.assertEqual(server.hush_view()["bug_day"], ["b1", False])
        view = server.bug_day_view()
        self.assertEqual((view["lines"], view["voted"], view["reveal"]), (3, 0, False))
        self.assertNotIn("line", view)                                  # no answer before the reveal
        self.assertEqual(server.bug_day_vote(ana, {"bid": "b1", "line": 2})["bug_day"]["mine"], 2)
        server.bug_day_vote(ana, {"bid": "b1", "line": 1})               # changed her mind
        server.bug_day_vote(ben, {"bid": "b1", "line": 3})
        for bad in (0, 4, "1", True, None):
            self.assertIn("error", server.bug_day_vote(ben, {"bid": "b1", "line": bad}))
        self.assertIn("error", server.bug_day_vote(ben, {"bid": "old", "line": 1}))
        server.pixel_class["bug_day"]["reveal"] = True
        view = server.bug_day_view(ana)
        self.assertEqual((view["line"], view["answer"], view["counts"], view["mine"]), (1, "dance()", [1, 0, 1], 1))
        self.assertNotIn("Ana", str(server.bug_day_view()))            # the projector names nobody
        self.assertIn("error", server.bug_day_vote(ben, {"bid": "b1", "line": 1}))      # voting is over

    def test_old_ones_go_away(self):
        server.pixel_class["bug_day"] = {"bid": "b1", "key": "h4", "at": server.time.time() - pixel.BUG_DAY_FOR - 1, "votes": {}, "reveal": False}
        self.assertIsNone(server.bug_day_view())
        self.assertIsNone(server.hush_view()["bug_day"])


if __name__ == "__main__":
    unittest.main()
