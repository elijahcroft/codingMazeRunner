"""✍️ Class missions: a student turns a Free stage show into a mission, the teacher approves it, classmates do it."""
import unittest
from unittest.mock import patch

import pixel
import server

SHOW = 'for i in range(3):\n    jump()\nsay("Hi!")'


class ClassMissions(unittest.TestCase):
    def setUp(self):
        saved, saved_class = server.players, dict(server.pixel_class)
        def back():
            server.players = saved
            server.pixel_class.clear(); server.pixel_class.update(saved_class)
        self.addCleanup(back)
        server.players = {}
        server.pixel_class.pop("kid_missions", None)
        on = patch.object(pixel, "KID_MISSIONS_ON", True)      # ej switched them off (Dec 8); these tests check they still work if turned on
        on.start()
        self.addCleanup(on.stop)
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        key = patch.object(server, "ADMIN_KEY", "k")
        key.start()
        self.addCleanup(key.stop)
        self.ana, self.ben = self.kid("Ana"), self.kid("Ben")

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("m1") + 1]}
        return p

    def make(self, **more):
        return server.kid_mission_new(self.ana, dict({"goal": "Jump 3 times and say hi", "checks": ["jump3", "say"], "code": SHOW}, **more))

    def test_pip_checks_the_makers_own_code_and_the_words(self):
        self.assertIn("didn't see", self.make(code='say("Hi!")')["error"])
        self.assertIn("error", self.make(checks=[]))
        self.assertIn("error", self.make(checks=["jump3", "say", "for", "if"]))
        self.assertIn("error", self.make(goal="hi"))
        self.assertTrue(self.make()["ok"])

    def test_nobody_sees_it_until_the_teacher_approves(self):
        self.make()
        mid = server.kid_missions()[0]["mid"]
        self.assertEqual(server.kid_missions_view(self.ben)["list"], [])
        self.assertEqual(server.kid_missions_view(self.ana)["list"][0]["ok"], False)
        self.assertIsNone(server.kid_mission_open(self.ben, mid))
        self.assertEqual(server.pixel_teacher({"key": "k", "action": "class_mission_ok", "mid": mid}), {"ok": True})
        self.assertEqual(server.kid_missions_view(self.ben)["list"][0]["goal"], "Jump 3 times and say hi")
        self.assertIsNone(server.kid_mission_open(self.ana, mid))         # not your own

    def test_finishing_it_pays_both_once(self):
        self.make()
        mid = server.kid_missions()[0]["mid"]
        server.pixel_teacher({"key": "k", "action": "class_mission_ok", "mid": mid})
        ana, ben = server.pixel_entry(self.ana), server.pixel_entry(self.ben)
        a, b = ana["coins"], ben["coins"]
        run = lambda code: server.pixel_post("/pixel/run", {"id": self.ben["id"], "level": "free", "code": code, "class_mission": mid})
        out = run("jump()")
        self.assertEqual(out["stars"], [False, False])
        self.assertNotIn("class_mission", out["rewards"])
        out = run('say("Yo")\nfor i in range(4):\n    jump()')
        self.assertEqual(out["rewards"]["class_mission"], {"mid": mid, "coins": pixel.KID_SOLVE_COINS})
        self.assertEqual((ana["coins"] - a, ben["coins"] - b), (pixel.KID_MAKER_COINS, pixel.KID_SOLVE_COINS))
        self.assertNotIn("class_mission", run(SHOW)["rewards"])
        self.assertEqual(server.pixel_overview()["class_missions"][0]["done"], 1)

    def test_three_at_most_and_the_teacher_can_take_one_off(self):
        for _ in range(pixel.KID_MISSION_MAX):
            self.assertTrue(self.make()["ok"])
        self.assertIn("error", self.make())
        mid = server.kid_missions()[0]["mid"]
        self.assertEqual(server.pixel_teacher({"key": "k", "action": "class_mission_del", "mid": mid}), {"ok": True})
        self.assertTrue(self.make()["ok"])


if __name__ == "__main__":
    unittest.main()


class TurnedOff(unittest.TestCase):
    def test_off_unless_turned_on(self):
        self.assertFalse(pixel.KID_MISSIONS_ON)
        p = {"id": "id-Ana", "name": "Ana"}
        self.assertTrue(server.kid_missions_view(p)["off"])
        self.assertIn("error", server.kid_mission_new(p, {"goal": "x", "code": SHOW}))
        self.assertIsNone(server.kid_mission_open(p, "abc"))

