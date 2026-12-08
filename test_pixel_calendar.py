"""📅 The winter calendar: the first mission star on a winter day opens a door; some doors hold winter wear."""
import unittest
from unittest.mock import patch

import pixel
import server


class Calendar(unittest.TestCase):
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)
        self.day = "Mon 1"
        for name, fn in (("winter", lambda: True), ("pixel_day_name", lambda: self.day)):
            p = patch.object(server, name, fn)
            p.start()
            self.addCleanup(p.stop)

    def win(self, key="a1"):
        lv = pixel.LEVEL_BY_KEY[key]
        return server.pixel_post("/pixel/run", {"id": self.p["id"], "level": key, "code": lv["reference"]})["rewards"]

    def test_one_door_a_day_by_coding(self):
        coins = self.entry["coins"]
        self.assertEqual(self.win()["door"], {"n": 1, "coins": pixel.DOOR_COINS})
        self.assertNotIn("door", self.win())                       # same day: no second door
        self.assertEqual(self.entry["coins"] - coins >= pixel.DOOR_COINS, True)
        view = server.winter_view(self.entry)
        self.assertEqual((view["doors"], view["door_today"], view["of"]), (1, True, pixel.WINTER_DOORS))
        self.assertEqual(view["door_prizes"][3], "Snow beanie")
        self.day = "Tue 2"
        self.assertEqual(self.win()["door"]["n"], 2)

    def test_door_three_unlocks_the_snow_beanie(self):
        self.entry["doors"] = ["d1", "d2"]
        self.assertNotIn("snowbeanie", server.pixel_owned(self.entry))
        r = self.win()
        self.assertEqual(r["door"]["n"], 3)
        self.assertIn("snowbeanie", r["unlocked"])

    def test_door_five_opens_the_snowy_stall(self):
        self.assertEqual(server.winter_view(self.entry)["door_prizes"][5], "🧊 Snowy stall")
        self.entry["doors"] = ["d1", "d2", "d3", "d4"]
        self.assertIn("winter calendar", server.stall_style(self.p, {"deco": "snow"})["error"])
        self.entry["doors"].append("d5")
        out = server.stall_style(self.p, {"deco": "snow"})
        self.assertTrue(out.get("ok"), out)
        self.assertEqual(out["look"]["deco"], "snow")

    def test_door_ten_brings_a_snow_globe_home(self):
        self.entry["doors"] = [f"d{i}" for i in range(9)]
        door = self.win()["door"]
        self.assertEqual((door["n"], door["home"]["key"]), (10, "snowglobe"))
        self.assertIn("snowglobe", self.entry["stuff"])
        self.assertIn("Snow globe", server.winter_view(self.entry)["door_prizes"][10])

    def test_a_snow_globe_already_had_is_coins_instead(self):
        self.entry["doors"] = [f"d{i}" for i in range(9)]
        self.entry["stuff"].append("snowglobe")
        door = self.win()["door"]
        self.assertNotIn("home", door)
        self.assertEqual(door["coins"], pixel.DOOR_COINS + pixel.DOOR_HOME_COINS)

    def test_the_last_door_is_a_little_party(self):
        self.entry["doors"] = [f"d{i}" for i in range(pixel.WINTER_DOORS - 1)]
        with patch.object(server, "pixel_feed_add") as feed:
            self.assertTrue(self.win()["door"]["last"])
        self.assertTrue(any("every door" in c.args[0] for c in feed.call_args_list))

    def test_market_street_is_snowy_in_winter(self):
        from pathlib import Path
        hang = (Path(__file__).parent / "pixel_hangout.js").read_text(encoding="utf-8")
        for bit in ("function snowCap", "function marketSnowFall", 'deco === "snow"'):
            self.assertIn(bit, hang)

    def test_the_last_door_stays_the_last(self):
        self.entry["doors"] = [f"d{i}" for i in range(pixel.WINTER_DOORS)]
        self.assertNotIn("door", self.win())
        self.assertIn("frostcrown", server.pixel_owned(self.entry))


if __name__ == "__main__":
    unittest.main()
