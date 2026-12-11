"""🎄 The Christmas event: missions open to everyone in winter, prizes for doing them, and a Christmas shelf in the Shop."""
import os
import unittest
from unittest.mock import patch

import pixel
import pixel_items
import server
from test_pixel_more_fun import Room

HERE = os.path.dirname(os.path.abspath(__file__))


def source(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class Missions(Room):
    winter = True

    def setUp(self):
        super().setUp()
        p = patch.object(server, "pixel_feed_add")
        p.start()
        self.addCleanup(p.stop)

    def run_it(self, p, key, code):
        return server.pixel_post("/pixel/run", {"id": p["id"], "level": "free", "xmas": key, "code": code})

    def test_every_mission_starts_with_code_that_runs_and_ends_with_code_that_wins(self):
        for m in pixel.XMAS_MISSIONS:
            lv = dict(pixel.FREE, commands=pixel.xmas_commands(pixel.LEVEL_ORDER[0]), goals=m["goals"])
            start, done = pixel.run_level(lv, m["start"], pixel.PIP, seed=1), pixel.run_level(lv, m["hint"], pixel.PIP, seed=1)
            self.assertIsNone(start["error"], m["key"])
            self.assertFalse(all(start["stars"]), m["key"])         # there is something left to do
            self.assertTrue(start["reply"], m["key"])               # and Pip says what
            self.assertEqual(done["stars"], [True] * 3, m["key"])

    def test_a_beginner_can_open_and_win_one(self):
        entry = server.pixel_entry(self.mia)          # Mia has only finished the first three missions
        self.assertFalse(server.pixel_free_open(entry))
        view = server.pixel_get("/pixel/level", {"id": [self.mia["id"]], "level": ["free"], "xmas": ["x1"]})
        self.assertEqual((view["xmas"], view["name"], view["code"]), ("x1", "Let it snow", pixel.XMAS_BY_KEY["x1"]["start"]))
        self.assertEqual(len(view["goals"]), 3)
        coins = entry["coins"]
        out = self.run_it(self.mia, "x1", pixel.XMAS_BY_KEY["x1"]["start"])
        self.assertEqual(out["stars"], [True, False, False])
        self.assertNotIn("xmas", out["rewards"])
        out = self.run_it(self.mia, "x1", pixel.XMAS_BY_KEY["x1"]["hint"])
        self.assertEqual(out["rewards"]["xmas"]["coins"], pixel.XMAS_COINS)
        self.assertEqual(out["rewards"]["xmas"]["prizes"], ["Gingerbread hat"])
        self.assertEqual(entry["coins"], coins + pixel.XMAS_COINS)
        self.assertIn("gingerhat", server.pixel_owned(entry))
        self.assertEqual(entry["free_code"], "")                    # the Free stage's own code is left alone
        again = self.run_it(self.mia, "x1", pixel.XMAS_BY_KEY["x1"]["hint"])
        self.assertNotIn("xmas", again["rewards"])                  # paid once
        self.assertEqual(entry["coins"], coins + pixel.XMAS_COINS)
        self.assertEqual(server.pixel_get("/pixel/level", {"id": [self.mia["id"]], "level": ["free"], "xmas": ["x1"]})["code"], pixel.XMAS_BY_KEY["x1"]["hint"])

    def test_every_mission_done_wins_every_prize(self):
        for m in pixel.XMAS_MISSIONS:
            self.clock += 30
            self.assertTrue(self.run_it(self.mia, m["key"], m["hint"])["rewards"]["xmas"], m["key"])
        view = server.pixel_state(self.mia)["xmas"]
        self.assertEqual((view["on"], view["done"]), (True, len(pixel.XMAS_MISSIONS)))
        self.assertTrue(all(m["done"] for m in view["missions"]))
        owned = server.pixel_owned(server.pixel_entry(self.mia))
        for key in ("gingerhat", "jinglespark", "ribbonwings", "penguinride"):
            self.assertIn(key, owned)
        self.assertEqual([p["at"] for p in view["prizes"]], [1, 2, 4, 6])

    def test_closed_when_winter_is_over(self):
        self.winter = False
        self.assertFalse(server.pixel_state(self.mia)["xmas"]["on"])
        self.assertIn("error", self.run_it(self.mia, "x1", pixel.XMAS_BY_KEY["x1"]["hint"]))       # the Free stage isn't open for Mia yet
        self.assertNotIn("x1", server.pixel_entry(self.mia).get("xmas", []))


class Shop(Room):
    winter = True

    def test_things_for_every_purse(self):
        xmas = {k: v for k, v in pixel.SHOP.items() if v.get("xmas")}
        self.assertGreaterEqual(len(xmas), 20)
        prices = sorted(v["price"] for v in xmas.values())
        self.assertLessEqual(prices[0], 30)
        self.assertGreaterEqual(prices[-1], 500)
        self.assertGreaterEqual(sum(p <= 60 for p in prices), 8)       # plenty a child can get in a lesson or two
        self.assertEqual({v["kind"] for v in xmas.values()}, {"wear", "furniture"})

    def test_bought_in_winter_only(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 100
        self.assertTrue(server.room_do(self.mia, {"what": "buy", "key": "elfhat"}).get("ok"))
        self.assertIn("elfhat", entry["gifts"])
        self.winter = False
        out = server.room_do(self.mia, {"what": "buy", "key": "rednose"})
        self.assertIn("next winter", out["error"])
        self.assertTrue(server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": "elfhat"})["ok"])      # what you have, you keep

    def test_the_christmas_set_wins_the_train(self):
        self.assertEqual(pixel.set_prizes(list(pixel_items.SETS["xmas"]["pieces"])), ["toytrain"])

    def test_the_pages_can_say_how_to_win_the_prizes(self):
        self.assertIn('xmas: ["🎄", n => `Do ${n} Christmas mission', source("pixel_room.js"))       # GOAL_WORDS: without it the Me pane throws

    def test_everything_has_a_picture(self):
        items = source("pixel_items.js")
        for key, item in pixel_items.GIFTS.items():
            if item.get("xmas") or item.get("goal", [""])[0] == "xmas":
                self.assertRegex(items, rf"\b{key}: [\[{{]", key)
        for key in list(pixel_items.SETS["xmas"]["pieces"]) + ["toytrain"]:
            self.assertIn(f"    {key}(g, x, y", items)
        self.assertIn('"toytrain"', items.split("const MOVING")[1].split("];")[0])


if __name__ == "__main__":
    unittest.main()
