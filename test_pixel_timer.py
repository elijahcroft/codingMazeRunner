"""⏱️ The class timer: a countdown on every screen, then what comes next."""
import os
import unittest

import server
import test_pixel
from test_pixel import drawing


class Timer(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def teacher(self, **data):
        return self.post("/pixel/teacher", dict(data, key=server.ADMIN_KEY))

    def test_start_see_it_everywhere_and_stop(self):
        server.pixel_timer.update(until=0)
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        self.assertNotIn("timer", self.get(f"/pixel/rush?id={me}"))
        out = self.teacher(action="timer", mins=10, then="hang")
        self.assertEqual((out["timer"]["of"], out["timer"]["then"]), (600, "hang"))
        mine = self.get(f"/pixel/rush?id={me}")["timer"]
        self.assertTrue(598 <= mine["left"] <= 600)
        self.assertEqual(self.get("/pixel/rush")["timer"]["then"], "hang")      # the projector too
        server.pixel_timer["until"] -= 600              # time's up: still shown for a while, with 0 left
        self.assertEqual(self.get(f"/pixel/rush?id={me}")["timer"]["left"], 0)
        server.pixel_timer["until"] -= server.TIMER_AFTER + 1
        self.assertNotIn("timer", self.get(f"/pixel/rush?id={me}"))
        self.teacher(action="timer", mins=5, then="code")
        self.assertIsNone(self.teacher(action="timer", stop=True)["timer"])
        self.assertIsNone(self.get("/pixel/rush")["timer"])

    def test_bad_asks_are_refused(self):
        for bad in ({"mins": 0, "then": "hang"}, {"mins": 99, "then": "hang"}, {"mins": 5, "then": "nap"}, {"mins": True, "then": "hang"}):
            with self.subTest(bad=bad):
                self.assertIn("error", self.teacher(action="timer", **bad))

    def test_the_pages_have_it(self):
        here = os.path.dirname(os.path.abspath(__file__))
        for name, bits in (("pixel.html", ['id="timerChip"', "/pixel/timer.js"]), ("pixel_teacher.html", ['id="timerOn"', 'id="timerThen"']),
                           ("pixel_show.html", ["paintShowTimer"]), ("pixel_joy.js", ["ClassTimer.update"])):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                text = f.read()
            for bit in bits:
                self.assertIn(bit, text, name)


class CheckIn(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def test_a_feeling_is_kept_for_today_and_only_the_teacher_sees_who(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        self.assertIsNone(self.get(f"/pixel/state?id={me}")["checkin"])
        self.assertIn("error", self.post("/pixel/checkin", {"id": me, "feel": "furious"}))
        self.assertTrue(self.post("/pixel/checkin", {"id": me, "feel": "sad"})["ok"])
        self.assertEqual(self.get(f"/pixel/state?id={me}")["checkin"], "sad")
        rows = self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "overview"})["students"]
        self.assertEqual([r["feel"] for r in rows if r["name"] == "Mia"], ["sad"])
        server.players[me]["pixel"]["checkin"]["day"] = "2020-01-01"      # yesterday's doesn't count today
        self.assertIsNone(self.get(f"/pixel/state?id={me}")["checkin"])

    def test_the_teacher_can_turn_it_off(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "checkin", "on": False})
        try:
            self.assertTrue(self.get(f"/pixel/state?id={me}")["checkin_off"])
            self.assertFalse(self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "overview"})["checkin_on"])
        finally:
            self.post("/pixel/teacher", {"key": server.ADMIN_KEY, "action": "checkin", "on": True})
        self.assertFalse(self.get(f"/pixel/state?id={me}")["checkin_off"])

    def test_every_check_in_feeling_is_a_real_feel(self):
        import pixel
        for f in pixel.CHECKIN_FEELS:
            self.assertIsNone(pixel.perform(f'feel("{f}")')["error"], f)


if __name__ == "__main__":
    unittest.main()
