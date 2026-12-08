"""🏆 A class goal about learning: the class adds up from when the teacher sets it, then everyone who helped gets coins."""
import unittest
from unittest.mock import patch

import pixel
import server


class TeamGoal(unittest.TestCase):
    def setUp(self):
        saved, saved_class = server.players, dict(server.pixel_class)
        def back():
            server.players = saved
            server.pixel_class.clear(); server.pixel_class.update(saved_class)
        self.addCleanup(back)
        server.players = {}
        for k in ("team_goal", "team_cups"):
            server.pixel_class.pop(k, None)
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        key = patch.object(server, "ADMIN_KEY", "k")
        key.start()
        self.addCleanup(key.stop)
        server._team_seen[0] = 0.0
        self.ana, self.ben, self.cy = self.kid("Ana", 2), self.kid("Ben", 0), self.kid("Cy", 0)

    def kid(self, name, done):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:done]}
        return p

    def finish(self, p, n):
        e = server.pixel_entry(p)
        start = sum(1 for k in pixel.LEVEL_ORDER if (e["solved"].get(k) or [False])[0])
        for k in pixel.LEVEL_ORDER[start:start + n]:
            e["solved"][k] = [True, False, False]
        server._team_seen[0] = 0.0

    def set(self, **data):
        return server.pixel_teacher(dict({"key": "k", "action": "team_goal"}, **data))

    def test_it_counts_from_now_and_pays_who_helped(self):
        self.assertIn("error", self.set(what="lines", need=0))
        self.assertIn("error", self.set(what="hugs", need=5))
        out = self.set(what="missions", need=3)
        self.assertEqual((out["team_goal"]["have"], out["team_goal"]["need"]), (0, 3))     # Ana's 2 from before don't count
        self.finish(self.ana, 1)
        self.finish(self.ben, 1)
        view = server.team_goal_view()
        self.assertEqual((view["have"], view["done"]), (2, False))
        coins = {q["name"]: server.pixel_entry(q)["coins"] for q in (self.ana, self.ben, self.cy)}
        self.finish(self.ben, 1)
        view = server.team_goal_view()
        self.assertEqual((view["have"], view["done"], view["cups"]), (3, True, 1))
        got = {q["name"]: server.pixel_entry(q)["coins"] - coins[q["name"]] for q in (self.ana, self.ben, self.cy)}
        self.assertEqual(got, {"Ana": pixel.TEAM_GOAL_COINS, "Ben": pixel.TEAM_GOAL_COINS, "Cy": 0})
        self.finish(self.cy, 5)
        self.assertEqual(server.team_goal_view()["have"], 3)           # done stays done
        self.assertEqual(server.pixel_state(self.cy)["team_goal"]["done"], True)
        self.assertEqual(self.set(what=""), {"ok": True, "team_goal": None})
        self.assertIsNone(server.team_goal_view())

    def test_a_new_student_starts_at_nothing(self):
        self.set(what="missions", need=10)
        self.kid("Dee", 4)
        server._team_seen[0] = 0.0
        self.assertEqual(server.team_goal_view()["have"], 4)


if __name__ == "__main__":
    unittest.main()
