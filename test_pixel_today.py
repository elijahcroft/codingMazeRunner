"""📅 Today's idea: the teacher picks a chapter; the projector shows it big for a few minutes; each map points the way."""
import unittest
from unittest.mock import patch

import pixel
import server


class TodayIdea(unittest.TestCase):
    def setUp(self):
        saved, saved_class = server.players, dict(server.pixel_class)
        def back():
            server.players = saved
            server.pixel_class.clear(); server.pixel_class.update(saved_class)
        self.addCleanup(back)
        server.players = {}
        server.pixel_class.pop("today_idea", None)
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        key = patch.object(server, "ADMIN_KEY", "k")
        key.start()
        self.addCleanup(key.stop)

    def kid(self, name, upto):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index(upto)]}
        return p

    def set(self, ch):
        return server.pixel_teacher({"key": "k", "action": "today_idea", "ch": ch})

    def test_it_points_each_student_the_right_way(self):
        self.assertIn("error", self.set("zz"))
        out = self.set("m")
        self.assertEqual((out["today_idea"]["ch"], out["today_idea"]["big"]), ("m", True))
        self.assertLessEqual(out["today_idea"]["example"].count("\n") + 1, pixel.TODAY_IDEA_LINES)
        first_m = next(lv["key"] for lv in pixel.LEVELS if pixel.CHAPTERS[lv["chapter"]]["key"] == "m")
        after_m = next(lv["key"] for lv in pixel.LEVELS if pixel.CHAPTERS[lv["chapter"]]["key"] == "d")
        cases = {"Ana": ("a1", "behind", False), "Ben": (first_m, "here", False), "Cy": (after_m, "done", True)}
        for name, (upto, me, build) in cases.items():
            view = server.pixel_state(self.kid(name, upto))["today_idea"]
            self.assertEqual((view["me"], view["show_off"]), (me, build), name)

    def test_big_for_five_minutes_and_gone_tomorrow(self):
        self.set("b")
        server.pixel_class["today_idea"]["at"] -= pixel.TODAY_IDEA_BIG + 1
        self.assertFalse(server.today_idea_view()["big"])
        with patch.object(server, "pixel_day_name", lambda: "another day"):
            self.assertIsNone(server.today_idea_view())
        self.assertEqual(self.set(""), {"ok": True, "today_idea": None})


if __name__ == "__main__":
    unittest.main()
