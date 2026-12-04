"""🏝️ My island: growing it, building on it, shells from missions, creatures, hearts and trophies."""
import re
import unittest
from unittest.mock import patch

import pixel_island
import server
from test_pixel_fun import Fun


def read(name):
    with open(name, encoding="utf-8") as f:
        return f.read()


class Island(Fun):
    def isle(self, p):
        return server.island_of(self.entry(p))

    def rich(self, p, coins=5000):
        self.entry(p)["coins"] = coins

    def island(self, p, **data):
        return self.do(p, "island", **data)

    def go_island(self, p, **data):
        return self.do(p, "home", island=True, **data)

    def test_everyone_starts_with_a_sandbar(self):
        isle = self.isle(self.mia)
        self.assertEqual((isle["size"], isle["parts"], isle["shells"]), (1, [], 0))
        self.assertNotEqual(isle["id"], server.home_of(self.entry(self.mia))["id"])

    def test_going_out_the_front_door_and_back_in(self):
        self.do(self.mia, "home")
        self.assertTrue(self.go_island(self.mia)["ok"])
        view = self.view(self.mia)
        self.assertEqual(view["places"], ["isle"])
        self.assertTrue(view["island"]["mine"])
        self.assertIsNone(view["home"])
        self.assertEqual(view["placed"], [])          # the world's drawings stay in the world
        self.assertTrue(self.do(self.mia, "home", house=True)["ok"])
        self.assertTrue(self.view(self.mia)["home"]["mine"])

    def test_a_friends_front_door_goes_to_their_island(self):
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        self.go_island(self.ben)
        self.assertEqual(self.spot(self.ben)["loc"], self.isle(self.mia)["id"])
        self.assertFalse(self.view(self.ben)["island"]["mine"])

    def test_buying_a_piece_takes_coins_and_puts_it_on_a_free_spot_of_its_kind(self):
        self.rich(self.mia, 100)
        out = self.island(self.mia, do="buy", key="palm")
        self.assertTrue(out["ok"])
        self.assertEqual(self.entry(self.mia)["coins"], 100 - pixel_island.PARTS["palm"]["price"])
        part = self.isle(self.mia)["parts"][0]
        self.assertEqual(pixel_island.spots(1)[part["at"]][1], "small")
        self.assertIn("no small spot", self.island(self.mia, do="buy", key="palm")["error"])

    def test_decorations_can_be_bought_again_but_homes_and_legends_are_one_each(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.assertTrue(self.island(self.mia, do="buy", key="palm")["ok"])
        self.assertTrue(self.island(self.mia, do="buy", key="palm")["ok"])
        self.assertEqual([x["key"] for x in self.isle(self.mia)["parts"]], ["palm", "palm"])
        self.assertTrue(self.island(self.mia, do="buy", key="meadow")["ok"])
        self.assertIn("already", self.island(self.mia, do="buy", key="meadow")["error"])
        self.assertTrue(pixel_island.one_only("rainbow") and pixel_island.one_only("trophies") and not pixel_island.one_only("bench"))

    def test_some_pieces_open_at_an_island_level(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.assertIn("Sunny isle", self.island(self.mia, do="buy", key="carousel")["error"])
        self.isle(self.mia)["level"] = 4
        self.assertTrue(self.island(self.mia, do="buy", key="carousel")["ok"])

    def test_no_coins_no_piece(self):
        self.rich(self.mia, 10)
        self.assertIn("more coins", self.island(self.mia, do="buy", key="volcano")["error"])
        self.assertEqual(self.isle(self.mia)["parts"], [])

    def test_a_full_island_has_to_grow_first(self):
        self.rich(self.mia)
        self.assertTrue(self.island(self.mia, do="buy", key="forest")["ok"])       # the sandbar's one big spot
        self.assertIn("Grow your island", self.island(self.mia, do="buy", key="volcano")["error"])
        self.assertTrue(self.island(self.mia, do="grow")["ok"])
        self.assertEqual(self.isle(self.mia)["size"], 2)
        self.assertTrue(self.island(self.mia, do="buy", key="volcano")["ok"])

    def test_growing_costs_coins_and_stops_at_the_biggest(self):
        self.rich(self.mia)
        for size in range(2, pixel_island.MAX_SIZE + 1):
            before = self.entry(self.mia)["coins"]
            self.assertTrue(self.island(self.mia, do="grow")["ok"])
            self.assertLessEqual(self.entry(self.mia)["coins"], before - pixel_island.SIZES[size] + 15 * len(pixel_island.LEVELS))
        self.assertIn("as big", self.island(self.mia, do="grow")["error"])
        self.assertIn("isle_big", self.entry(self.mia)["badges"])

    def test_a_piece_moves_only_to_a_spot_of_its_kind_and_swaps(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.island(self.mia, do="buy", key="palm")
        self.island(self.mia, do="buy", key="flowers")
        spots = pixel_island.spots(2)
        big = next(n for n, (_, kind) in enumerate(spots) if kind == "big")
        self.assertIn("spot is for big", self.island(self.mia, do="move", key="palm", at=big)["error"])
        palm, flowers = [next(x["at"] for x in self.isle(self.mia)["parts"] if x["key"] == k) for k in ("palm", "flowers")]
        self.assertTrue(self.island(self.mia, do="move", key="palm", at=flowers)["ok"])
        self.assertEqual({x["key"]: x["at"] for x in self.isle(self.mia)["parts"]}, {"palm": flowers, "flowers": palm})

    def test_the_lava_spring_needs_the_volcano(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.assertIn("volcano", self.island(self.mia, do="buy", key="lava")["error"])
        self.island(self.mia, do="buy", key="volcano")
        self.assertTrue(self.island(self.mia, do="buy", key="lava")["ok"])

    def test_a_first_finish_washes_up_one_shell_and_a_repeat_does_not(self):
        out = server.pixel_record(self.mia, "a1", "x", {"stars": [True, False, False], "error": None, "steps": []})
        self.assertTrue(out["shell"])
        server.pixel_record(self.mia, "a1", "x", {"stars": [True, True, True], "error": None, "steps": []})
        self.assertEqual(self.isle(self.mia)["shells"], 1)

    def test_shells_wait_up_to_the_most(self):
        for _ in range(pixel_island.SHELLS_MAX + 3):
            server.island_shell(self.mia)
        self.assertEqual(self.isle(self.mia)["shells"], pixel_island.SHELLS_MAX)

    def test_the_teacher_can_turn_shells_off(self):
        server.pixel_teacher({"key": server.ADMIN_KEY, "action": "shells", "on": False})
        out = server.pixel_record(self.mia, "a1", "x", {"stars": [True, False, False], "error": None, "steps": []})
        self.assertNotIn("shell", out)
        self.assertEqual(self.isle(self.mia)["shells"], 0)

    def test_a_first_shell_with_no_home_for_it_builds_a_free_tide_pool(self):
        self.isle(self.mia)["shells"] = 2
        self.entry(self.mia)["coins"] = 0
        self.go_island(self.mia)
        out = self.island(self.mia, do="shell")
        self.assertEqual(out["gift"], "pool")
        self.assertEqual(out["creature"]["habitat"], "Sea friends")
        self.assertEqual([x["key"] for x in self.isle(self.mia)["parts"]], ["pool"])
        self.assertNotIn("gift", self.island(self.mia, do="shell"))      # only the once

    def test_a_shell_with_no_room_for_a_tide_pool_says_what_to_build(self):
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="palm")      # the only small spot on a sandbar
        self.isle(self.mia)["shells"] = 1
        self.go_island(self.mia)
        self.assertIn("Tide pool", self.island(self.mia, do="shell")["error"])
        self.assertEqual(self.isle(self.mia)["shells"], 1)

    def test_a_bottle_washes_up_once_a_day(self):
        self.go_island(self.mia)
        self.assertTrue(self.view(self.mia)["island"]["bottle"])
        coins = self.entry(self.mia)["coins"]
        out = self.island(self.mia, do="bottle")
        self.assertIn(out["note"], pixel_island.BOTTLE_NOTES)
        self.assertEqual(self.entry(self.mia)["coins"], coins + pixel_island.BOTTLE_COINS)
        self.assertFalse(self.view(self.mia)["island"]["bottle"])
        self.assertIn("tomorrow", self.island(self.mia, do="bottle")["error"])
        with patch.object(server, "pixel_day_name", return_value="another day"):
            self.assertTrue(self.island(self.mia, do="bottle")["ok"])

    def test_the_bottle_opens_only_on_your_own_island(self):
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        self.go_island(self.ben)
        self.assertIn("Go to your island", self.island(self.ben, do="bottle")["error"])
        self.assertNotIn("bottle", self.view(self.ben)["island"])

    def test_an_island_can_be_named_kindly(self):
        self.go_island(self.mia)
        self.assertTrue(self.island(self.mia, do="name", name="  Sparkle   Bay<3 ")["ok"])
        self.assertEqual(self.view(self.mia)["island"]["title"], "Sparkle Bay3")
        self.assertIn("different name", self.island(self.mia, do="name", name="stupid island")["error"])
        self.assertEqual(self.view(self.mia)["island"]["title"], "Sparkle Bay3")
        self.assertTrue(self.island(self.mia, do="name", name="")["ok"])
        self.assertEqual(self.view(self.mia)["island"]["title"], "")
        self.assertTrue(all(server.pixel.made_name_ok(n) and len(n) <= server.pixel.MADE_NAME_MAX for n in pixel_island.NAME_IDEAS))

    def test_painting_the_house_is_free_and_shows_on_the_island(self):
        self.go_island(self.mia)
        self.assertTrue(self.island(self.mia, do="paint", part="roof", colour="blue")["ok"])
        self.assertTrue(self.island(self.mia, do="paint", part="wall", colour="pink")["ok"])
        self.assertEqual(self.island(self.mia, do="paint", part="roof", colour="plaid")["error"], "bad")
        self.assertEqual(self.island(self.mia, do="paint", part="window", colour="blue")["error"], "bad")
        self.assertTrue(self.island(self.mia, do="paint", part="door", colour="pink")["ok"])
        house = self.view(self.mia)["island"]["house"]
        self.assertEqual((house["wall"], house["roof"], house["door"]), ("pink", "blue", "pink"))

    def test_the_house_grows_with_the_rooms_in_the_home(self):
        self.go_island(self.mia)
        self.assertEqual(self.view(self.mia)["island"]["house"]["tier"], 0)
        self.entry(self.mia)["stuff"] += ["r_bed", "r_bath", "r_kitchen"]
        house = self.view(self.mia)["island"]["house"]
        self.assertEqual((house["rooms"], house["tier"]), (4, 2))
        self.assertEqual([pixel_island.house_tier(n) for n in (1, 2, 3, 4, 7, 8, 30)], [0, 1, 1, 2, 2, 3, 3])

    def test_a_shell_opens_into_a_creature_for_a_habitat_you_have(self):
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="pool")
        self.isle(self.mia)["shells"] = 2
        self.go_island(self.mia)
        with patch.object(server.random, "random", return_value=.5):
            out = self.island(self.mia, do="shell")
        self.assertTrue(out["ok"])
        self.assertEqual(pixel_island.CREATURES[out["creature"]["key"]][2], "sea")
        self.assertFalse(out["creature"]["gold"])
        self.assertTrue(out["creature"]["new"])
        self.assertIn({"icon": "🐚", "name": "Shell Opener", "how": server.PIXEL_BADGES["isle_friend"][2]}, out["badges"])
        self.assertEqual(self.isle(self.mia)["shells"], 1)
        self.assertEqual(self.view(self.mia)["island"]["creatures"][0]["key"], out["creature"]["key"])

    def test_a_low_roll_is_golden(self):
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="pool")
        self.isle(self.mia)["shells"] = 1
        self.go_island(self.mia)
        with patch.object(server.random, "random", return_value=.01):
            out = self.island(self.mia, do="shell")
        self.assertTrue(out["creature"]["gold"])
        self.assertIn("isle_gold", self.entry(self.mia)["badges"])
        self.assertTrue(any("GOLDEN" in line for line in str(server.pixel_feed).split("',")))

    def test_shells_open_only_on_your_own_island(self):
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="pool")
        self.isle(self.mia)["shells"] = 1
        self.assertIn("Go to your island", self.island(self.mia, do="shell")["error"])

    def test_pick_creature_keeps_to_the_habitats_and_follows_the_weights(self):
        self.assertEqual(pixel_island.pick_creature(["land"], 0, .9), ("bunny", False))
        self.assertEqual(pixel_island.pick_creature(["land"], .9999, .9)[0], "unicorn")
        self.assertTrue(pixel_island.pick_creature(["sky"], .5, 0)[1])

    def test_a_visitor_gives_one_heart_and_cannot_build(self):
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        self.go_island(self.ben)
        coins = self.entry(self.mia)["coins"]
        self.assertTrue(self.island(self.ben, do="heart")["ok"])
        self.assertIn("already", self.island(self.ben, do="heart")["error"])
        self.assertGreaterEqual(self.entry(self.mia)["coins"], coins + pixel_island.COINS_HEART)
        self.rich(self.ben)
        self.island(self.ben, do="buy", key="palm")           # builds on Ben's own island, not Mia's
        self.assertEqual(self.isle(self.mia)["parts"], [])
        self.assertIn("friend's island", self.island(self.mia, do="heart")["error"])

    def test_the_trophy_pier_shows_only_badges_you_have(self):
        self.entry(self.mia)["badges"] += ["first", "loop"]
        self.assertTrue(self.island(self.mia, do="show", keys=["loop", "first"])["ok"])
        self.assertEqual([b["key"] for b in server.island_view(self.mia, self.mia)["show"]], ["loop", "first"])
        self.assertEqual(self.island(self.mia, do="show", keys=["angler"])["error"], "bad")

    def test_island_levels_pay_and_go_in_the_feed(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")      # 10 points: a Little isle
        self.assertEqual(self.isle(self.mia)["level"], 1)
        self.assertTrue(any("Little isle" in line["text"] if isinstance(line, dict) else "Little isle" in str(line) for line in server.pixel_feed))

    def test_walking_keeps_to_the_island(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.go_island(self.mia)
        self.assertEqual(server.room_width(self.spot(self.mia)), 2 * pixel_island.PLACE_W)
        lo, hi = server.room_span(self.spot(self.mia))
        self.assertGreater(lo, pixel_island.DOCK_X)
        self.assertEqual(hi, 2 * pixel_island.PLACE_W - 8)

    def test_every_piece_and_creature_can_be_drawn(self):
        js = read("pixel_island.js")
        art = set(re.findall(r"^    (\w+)\(g", js[js.index("const PARTS_ART"):], re.M))
        self.assertEqual(set(pixel_island.PARTS) - art, set())
        self.assertTrue(all(len(c[0]) <= 3 for c in pixel_island.CREATURES.values()))     # each is one emoji
        poke = js[js.index("const POKE = {"):js.index("const POKE_MS")]
        self.assertEqual(set(pixel_island.PARTS) - set(re.findall(r"(\w+): \[", poke)), set())     # 👆 each does something when clicked

    def test_house_paints_and_tiers_line_up(self):
        for colours in (pixel_island.HOUSE_WALLS, pixel_island.HOUSE_ROOFS):
            self.assertTrue(all(len(c) == 2 and all(re.fullmatch(r"#[0-9a-f]{6}", x) for x in c) for c in colours.values()))
        self.assertEqual(pixel_island.house_tier(1), 0)
        self.assertEqual(pixel_island.house_tier(100), len(pixel_island.HOUSE_TIERS) - 1)

    def test_a_pink_island_is_free_from_the_start(self):
        self.go_island(self.mia)
        self.assertEqual(self.view(self.mia)["island"]["look"], {"sky": "day", "sea": "blue", "sand": "gold", "grass": "green"})
        for part in ("sky", "sea", "sand", "grass"):
            self.assertTrue(self.island(self.mia, do="look", part=part, key="pink")["ok"])
        self.assertEqual(self.view(self.mia)["island"]["look"], {"sky": "pink", "sea": "pink", "sand": "pink", "grass": "pink"})
        self.assertTrue(self.island(self.mia, do="look", part="sand", key="gold")["ok"])      # back to how it started
        self.assertIsNone(self.isle(self.mia)["look"]["sand"])
        self.assertEqual(self.island(self.mia, do="look", part="sand", key="plaid")["error"], "bad")
        self.assertEqual(self.island(self.mia, do="look", part="roof", key="pink")["error"], "bad")

    def test_special_looks_open_at_island_levels(self):
        self.go_island(self.mia)
        self.assertIn("Sunny isle", self.island(self.mia, do="look", part="sky", key="night")["error"])
        self.isle(self.mia)["level"] = 4
        self.assertTrue(self.island(self.mia, do="look", part="sky", key="night")["ok"])
        for part, looks in pixel_island.LOOKS.items():
            first = next(iter(looks.values()))
            self.assertNotIn("level", first)
            self.assertIn("pink" if part != "sky" or "pink" in looks else "day", looks)
            self.assertTrue(all(0 <= look.get("level", 0) < len(pixel_island.LEVELS) for look in looks.values()))
            self.assertTrue(all(re.fullmatch(r"#[0-9a-f]{6}", c) for look in looks.values() for c in look["c"]))
            self.assertEqual({len(look["c"]) for look in looks.values()}, {len(first["c"])})

    def test_a_piece_can_be_painted_and_flipped(self):
        self.go_island(self.mia)
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="palm")
        at = self.isle(self.mia)["parts"][0]["at"]
        self.assertTrue(self.island(self.mia, do="edit", **{"from": at, "paint": 3})["ok"])
        self.assertTrue(self.island(self.mia, do="edit", **{"from": at, "flip": True})["ok"])
        self.assertEqual(self.view(self.mia)["island"]["parts"][0], {"key": "palm", "x": pixel_island.spots(1)[at][0], "at": at, "paint": 3, "flip": True})
        self.assertEqual(self.island(self.mia, do="edit", **{"from": at, "paint": 8})["error"], "bad")
        self.assertEqual(self.island(self.mia, do="edit", **{"from": 99, "paint": 1})["error"], "bad")

    def test_a_piece_put_away_goes_back_out_free(self):
        self.go_island(self.mia)
        self.rich(self.mia, 200)
        self.island(self.mia, do="buy", key="pool")
        at = self.isle(self.mia)["parts"][0]["at"]
        self.assertTrue(self.island(self.mia, do="store", **{"from": at})["ok"])
        self.assertEqual((self.isle(self.mia)["parts"], self.isle(self.mia)["stored"]), ([], {"pool": 1}))
        self.assertEqual(self.view(self.mia)["island"]["stored"], {"pool": 1})
        coins = self.entry(self.mia)["coins"]
        self.assertTrue(self.island(self.mia, do="buy", key="pool")["ok"])
        self.assertEqual(self.entry(self.mia)["coins"], coins)
        self.assertEqual(self.isle(self.mia)["stored"], {"pool": 0})
        self.assertIn("already", self.island(self.mia, do="buy", key="pool")["error"])

    def test_a_shell_asks_for_a_put_away_home_back_out(self):
        self.rich(self.mia)
        self.island(self.mia, do="buy", key="pool")
        self.island(self.mia, do="store", **{"from": self.isle(self.mia)["parts"][0]["at"]})
        self.isle(self.mia)["shells"] = 1
        self.go_island(self.mia)
        self.assertIn("back out", self.island(self.mia, do="shell")["error"])
        self.assertEqual(self.isle(self.mia)["parts"], [])

    def test_two_of_a_kind_move_by_their_spot(self):
        self.rich(self.mia)
        self.island(self.mia, do="grow")
        self.island(self.mia, do="buy", key="palm")
        self.island(self.mia, do="buy", key="palm")
        first, second = [x["at"] for x in self.isle(self.mia)["parts"]]
        free = next(n for n, (_, kind) in enumerate(pixel_island.spots(2)) if kind == "small" and n not in (first, second))
        self.assertTrue(self.island(self.mia, do="move", **{"from": second, "at": free})["ok"])
        self.assertEqual(sorted(x["at"] for x in self.isle(self.mia)["parts"]), sorted([first, free]))

    def test_island_goals_pay_once_when_done(self):
        self.go_island(self.mia)
        self.assertIn("Not yet", self.island(self.mia, do="goal", key="name")["error"])
        self.island(self.mia, do="name", name="Shell Island")
        goal = next(g for g in self.view(self.mia)["island"]["goals"] if g["key"] == "name")
        self.assertEqual((goal["done"], goal["got"]), (True, False))
        coins = self.entry(self.mia)["coins"]
        self.assertTrue(self.island(self.mia, do="goal", key="name")["ok"])
        self.assertEqual(self.entry(self.mia)["coins"], coins + goal["coins"])
        self.assertIn("already", self.island(self.mia, do="goal", key="name")["error"])
        self.assertEqual(self.island(self.mia, do="goal", key="nope")["error"], "bad")
        counts = server.island_goal_counts(self.isle(self.mia))
        self.assertEqual({g[3] for g in pixel_island.GOALS} - set(counts), set())
        self.assertTrue(all(g[4] or g[3] in server.ISLE_GOAL_ALL for g in pixel_island.GOALS))

    def test_bottles_count_for_a_goal(self):
        self.go_island(self.mia)
        self.island(self.mia, do="bottle")
        self.assertEqual(server.island_goal_counts(self.isle(self.mia))["bottles"], 1)

    def test_bug_friends_live_in_the_butterfly_garden(self):
        self.assertEqual(pixel_island.HABITATS["bug"]["part"], "garden")
        self.assertEqual(pixel_island.pick_creature(["bug"], 0, .9), ("ladybug", False))
        self.assertTrue(all(len([c for c in pixel_island.CREATURES.values() if c[2] == h]) == 6 for h in pixel_island.HABITATS))
        self.assertTrue(all(pixel_island.PARTS[h["part"]].get("habitat") for h in pixel_island.HABITATS.values()))

    def test_an_old_island_save_still_loads(self):
        entry = self.entry(self.mia)
        entry["island"] = {"id": 999, "size": 2, "parts": [{"key": "palm", "at": 0}], "shells": 0, "creatures": {}, "hearts": [],
                           "show": [], "level": 1, "paint": {"wall": "pink", "roof": "blue"}}
        isle = server.island_of(entry)
        self.assertEqual((isle["paint"]["door"], isle["stored"], isle["look"], isle["goals"], isle["bottles"]), ("wood", {}, {}, [], 0))
        view = server.island_view(self.mia, self.mia)
        self.assertEqual(view["parts"][0]["paint"], 0)

    def test_the_island_button_opens_with_the_other_late_ones(self):
        self.assertEqual(server.HANG_TABS["island"], server.HANG_TABS["make"])


if __name__ == "__main__":
    unittest.main()
