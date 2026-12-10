"""⏱️ The 📝 Today table says where each student's lesson went: minutes on each screen (from the page's
15 s ask), and the mission they were on longest with how many tries went wrong."""
import unittest

import pixel
import server


class LessonClock(unittest.TestCase):
    def setUp(self):
        self.saved = server.players, server.pixel_room, server.pixel_class, server.pixel_feed, server.pixel_online
        server.players = {}
        server.pixel_room = dict(server.room_empty(), open=False, words=False)
        server.pixel_class = {"open": 0}
        server.pixel_feed = []
        server.pixel_online = {}
        self.addCleanup(self.restore)

    def restore(self):
        server.players, server.pixel_room, server.pixel_class, server.pixel_feed, server.pixel_online = self.saved

    def kid(self, name):
        p = {"id": "kid-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)
        return p

    def today(self, name):
        out = server.pixel_teacher({"action": "today"})
        return out, next(s for s in out["students"] if s["name"] == name)

    def test_minutes_go_to_the_screen_they_were_on(self):
        p = self.kid("Ana")
        for i in range(9):                              # 2 minutes on Code, mission a1
            server.pixel_online_touch(p, "stage", "a1", now=1000 + 15 * i)
        for i in range(9, 13):                          # then a minute in the Hang out
            server.pixel_online_touch(p, "hang", now=1000 + 15 * i)
        out, row = self.today("Ana")
        self.assertEqual(row["mins"], {"stage": 2, "draw": 0, "hang": 1, "bake": 0, "other": 0})
        self.assertEqual(row["hard"], {"name": pixel.LEVEL_BY_KEY["a1"]["name"], "min": 2, "misses": 0})
        self.assertEqual(out["coding"], 67)

    def test_a_long_gap_is_not_counted(self):
        p = self.kid("Ben")
        server.pixel_day_kid(p)                         # here today
        server.pixel_online_touch(p, "stage", "a1", now=1000)
        server.pixel_online_touch(p, "stage", "a1", now=1000 + 30 * 60)        # the lid was shut for half an hour
        out, row = self.today("Ben")
        self.assertEqual(sum(row["mins"].values()), 0)
        self.assertIsNone(row["hard"])
        self.assertIsNone(out["coding"])

    def test_tries_that_went_wrong_stay_for_the_day(self):
        p = self.kid("Cy")
        lv = pixel.LEVEL_BY_KEY["a1"]
        bad = pixel.run_level(lv, "jump()", pixel.PIP)
        self.assertFalse(bad["stars"][0])
        server.pixel_record(p, "a1", "jump()", bad)
        server.pixel_record(p, "a1", "jump()", bad)
        good = pixel.run_level(lv, lv["reference"], pixel.PIP)
        self.assertTrue(good["stars"][0])
        server.pixel_record(p, "a1", lv["reference"], good)
        self.assertNotIn("a1", server.pixel_entry(p)["misses"])              # the in-a-row count empties at the win
        self.assertEqual(self.today("Cy")[1]["hard"], {"name": lv["name"], "min": 0, "misses": 2})
        server.lesson_clock(p, "stage", "a2", 5)                               # a few seconds on the next one doesn't hide it
        self.assertEqual(self.today("Cy")[1]["hard"], {"name": lv["name"], "min": 0, "misses": 2})

    def test_the_page_shows_them(self):
        with open("pixel_teacher.html", encoding="utf-8") as f:
            page = f.read()
        self.assertIn("s.mins.stage", page)
        self.assertIn("todayHard(s.hard)", page)
        self.assertIn("Minutes coding", page)


if __name__ == "__main__":
    unittest.main()
