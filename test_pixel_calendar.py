"""❄️ The winter calendar: one door a day, after a coding mission that day, in order (nobody misses one)."""
import unittest
from pathlib import Path
from unittest.mock import patch

import pixel
import server

HERE = Path(__file__).parent


class WinterCalendar(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved)])
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        w = patch.object(server, "winter", return_value=True)
        w.start()
        self.addCleanup(w.stop)
        self.day = "2026-12-08"
        d = patch.object(server, "pixel_day_name", side_effect=lambda: self.day)
        d.start()
        self.addCleanup(d.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)

    def test_a_mission_today_opens_one_door(self):
        self.assertIn("coding mission", server.room_calendar(self.p)["error"])
        self.entry["coded_day"] = self.day
        coins = self.entry["coins"]
        out = server.room_calendar(self.p)
        self.assertTrue(out["ok"])
        self.assertEqual(out["door"], 1)
        self.assertEqual(self.entry["coins"], coins + pixel.WINTER_DOORS[0][1])
        self.assertIn("already", server.room_calendar(self.p)["error"])
        self.assertTrue(server.calendar_view(self.entry)["today"])

    def test_the_doors_go_in_order_across_days_and_hold_winter_things(self):
        for n in range(len(pixel.WINTER_DOORS)):
            self.day = f"2026-12-{n + 1:02d}"
            self.entry["coded_day"] = self.day
            self.assertTrue(server.room_calendar(self.p)["ok"])
        for kind, what in pixel.WINTER_DOORS:
            if kind == "gift":
                self.assertIn(what, self.entry["gifts"])
                self.assertNotIn(what, pixel.BOX_GIFTS)
        self.day = "2026-12-30"
        self.entry["coded_day"] = self.day
        self.assertIn("every door", server.room_calendar(self.p)["error"])
        self.assertTrue(server.calendar_view(self.entry)["done"])

    def test_closed_outside_winter(self):
        with patch.object(server, "winter", return_value=False):
            self.entry["coded_day"] = self.day
            self.assertIn("closed", server.room_calendar(self.p)["error"])

    def test_nothing_christmas_behind_the_doors(self):
        for kind, what in pixel.WINTER_DOORS:
            if kind == "gift":
                self.assertNotRegex(pixel.GIFTS[what]["name"].lower(), "christmas|santa|xmas|reindeer")

    def test_the_page_draws_it(self):
        self.assertIn("function calendarHtml", (HERE / "pixel_room.js").read_text(encoding="utf-8"))
        for kind, what in pixel.WINTER_DOORS:
            if kind == "gift" and pixel.GIFTS[what]["slot"] != "sparkle":
                self.assertIn(f"{what}: {{rows:", (HERE / "pixel_stage.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
