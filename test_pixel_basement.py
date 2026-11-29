"""⛏️ The basement under a home, digging for treasure, the 🎯 Home goals book, the new
rooms and levels, and the 🌟 dream buys."""
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_fun import Fun


class Basement(Fun):
    def build(self, p, key):
        self.entry(p)["coins"] += pixel.HOME_ROOMS[key]["price"]
        return self.do(p, "buy", key=key)

    def buy(self, p, key):
        self.entry(p)["coins"] += pixel.SHOP[key]["price"]
        return self.do(p, "buy", key=key)

    def rooms(self, p):
        return server.home_rooms(server.home_of(self.entry(p)))

    def basement(self, p):
        """Builds the Basement and walks Mia's pal into it. Returns its screen's left."""
        self.build(p, "r_basement")
        self.do(p, "home")
        n = next(k for k, r in enumerate(self.rooms(p)) if r.get("key") == "r_basement")
        self.do(p, "climb", room=n)
        return server.room_left(server.home_of(self.entry(p)), n)

    def test_no_second_underground_room_without_a_ground_room_over_it(self):
        self.build(self.mia, "r_basement")           # under the Living room: the only spot underground
        coins = self.entry(self.mia)["coins"] = pixel.HOME_ROOMS["r_lab"]["price"]
        out = self.do(self.mia, "buy", key="r_lab")
        self.assertIn("no space under your house", out["error"])
        self.assertEqual(self.entry(self.mia)["coins"], coins)        # nothing spent
        self.build(self.mia, "r_bed")
        self.assertTrue(self.build(self.mia, "r_lab")["ok"])          # now there's a room on the ground to dig under
        self.assertEqual(self.rooms(self.mia)[-1]["at"], [1, -1])

    def test_an_old_home_with_a_room_that_had_no_spot_still_opens(self):
        self.build(self.mia, "r_basement")
        home = server.home_of(self.entry(self.mia))
        home["rooms"].append({"key": "r_lab", "id": 999, "wall": "w_lab", "floor": "f_tile", "items": [], "art": []})
        server.home_plan_fill(home)
        self.assertTrue(all(r.get("at") for r in server.home_rooms(home)))
        self.assertTrue(self.do(self.mia, "home")["ok"])

    def test_the_basement_goes_under_the_living_room_and_its_screen_comes_after_the_floors(self):
        self.build(self.mia, "r_bed")
        self.build(self.mia, "r_basement")
        rooms = self.rooms(self.mia)
        self.assertEqual([r["at"] for r in rooms], [[0, 0], [1, 0], [0, -1]])
        self.assertEqual(server.room_slot(rooms[2]), pixel.HOUSE_W * pixel.HOUSE_H)
        self.do(self.mia, "home")
        view = self.view(self.mia)
        self.assertEqual(len(view["places"]), pixel.HOUSE_SLOTS)
        self.assertEqual(view["places"][pixel.HOUSE_W * pixel.HOUSE_H], "home")
        self.assertEqual(view["home"]["house"], [pixel.HOUSE_W, pixel.HOUSE_H, 1])

    def test_stairs_go_down_to_the_basement_and_back_up(self):
        self.build(self.mia, "r_basement")
        self.do(self.mia, "home")
        spot, under = self.spot(self.mia), pixel.HOUSE_W * pixel.HOUSE_H * pixel.PLACE_W
        self.do(self.mia, "walk", x=200, y=.5)
        out = self.do(self.mia, "climb", way="down")
        self.assertEqual(out["name"], "Basement")
        self.assertFalse(out["up"])
        self.assertEqual(spot["x"], under + pixel.BASEMENT_STAIRS_X - 30)
        self.do(self.mia, "walk", x=under + 5 * pixel.PLACE_W, y=.5)      # the only room down there
        self.assertEqual(spot["x"], under + pixel.PLACE_W - 8)
        self.assertEqual(self.do(self.mia, "climb", way="up")["name"], pixel.HOME_FIRST)
        self.assertIn("error", self.do(self.mia, "climb", way="up"))

    def test_underground_rooms_need_the_basement_and_stay_down_there(self):
        self.assertIn("Basement first", self.build(self.mia, "r_cave")["error"])
        self.assertEqual(self.entry(self.mia)["coins"], pixel.HOME_ROOMS["r_cave"]["price"])     # nothing taken
        self.build(self.mia, "r_basement")
        self.build(self.mia, "r_kitchen")
        self.assertTrue(self.build(self.mia, "r_cave")["ok"])
        self.assertEqual([r["at"] for r in self.rooms(self.mia)], [[0, 0], [0, -1], [1, 0], [1, -1]])
        self.do(self.mia, "home")
        self.assertIn("basement", self.do(self.mia, "plan", room=3, at=[2, 0])["error"])     # the cave can't come up
        self.assertIn("basement", self.do(self.mia, "plan", room=2, at=[1, -1])["error"])    # nor by swapping with the kitchen
        self.assertIn("ground", self.do(self.mia, "plan", room=3, at=[4, -1])["error"])      # nor hang under nothing
        self.build(self.mia, "r_bed")
        self.build(self.mia, "r_bath")
        self.assertTrue(self.do(self.mia, "plan", room=5, at=[2, -1])["ok"])                 # any room can go down there
        self.assertEqual([r["at"] for r in self.rooms(self.mia)], [[0, 0], [0, -1], [1, 0], [1, -1], [2, 0], [2, -1]])
        self.assertIn("ground", self.do(self.mia, "plan", room=2, at=[2, 1])["error"])       # the cave would lose its roof

    def test_without_a_basement_nothing_goes_underground(self):
        self.build(self.mia, "r_bed")
        self.do(self.mia, "home")
        self.assertIn("edge", self.do(self.mia, "plan", room=1, at=[0, -1])["error"])

    def test_every_room_fits_with_the_basement(self):
        for key in pixel.HOME_ROOMS:
            self.assertTrue(self.build(self.mia, key)["ok"], key)
        rooms = self.rooms(self.mia)
        spots = [r["at"] for r in rooms]
        self.assertIsNone(server.home_plan_problem(spots, **server.home_plan_rules(rooms)))
        self.assertTrue(all(r["at"][1] < 0 for r in rooms if pixel.HOME_ROOMS.get(r.get("key"), {}).get("deep")))
        self.assertEqual(len({server.room_slot(r) for r in rooms}), len(rooms))

    def test_digging_finds_treasure_three_times_a_day(self):
        self.do(self.mia, "home")
        self.assertIn("Basement", self.do(self.mia, "dig")["error"])
        self.basement(self.mia)
        with patch.object(server.random, "choices", side_effect=[["dig_bone"], ["dig_bone"], ["dig_bone"], ["dig_shell"]]):
            first = self.do(self.mia, "dig")
            again = self.do(self.mia, "dig")         # a bone twice: no new thing, coins instead
            third = self.do(self.mia, "dig")         # a bone, then the second go finds a shell
        self.assertEqual((first["key"], first["new"], first["found"], first["left"]), ("dig_bone", True, 1, 2))
        self.assertEqual((again["new"], again["coins"]), (False, pixel.DIG_COINS))
        self.assertEqual((third["key"], third["new"], third["found"]), ("dig_shell", True, 2))
        self.assertIn("rest", self.do(self.mia, "dig")["error"])
        self.assertEqual(self.entry(self.mia)["digs"], 3)
        self.assertTrue(self.do(self.mia, "furnish", key="dig_bone", x=self.spot(self.mia)["x"], y=.5)["ok"])     # a find goes out like furniture
        self.entry(self.mia)["dig_day"][0] = "2000-01-01"
        self.assertTrue(self.do(self.mia, "dig")["ok"])       # a new day, a rested spade

    def test_a_visitor_cant_dig_in_a_friends_basement(self):
        self.basement(self.mia)
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        self.do(self.ben, "climb", room=1)
        self.assertIn("own", self.do(self.ben, "dig")["error"])

    def test_finds_and_prizes_are_never_free_or_sold(self):
        for key, item in pixel.FURNITURE.items():
            if item.get("dig") or item.get("goal"):
                self.assertFalse(pixel.home_free(item), key)
                self.assertNotIn(key, pixel.SHOP)
        self.assertFalse(server.pixel_has(self.entry(self.mia), "dig_egg"))

    def test_goals_are_collected_once_when_done(self):
        goals = {g["key"]: g for g in self.view_goals(self.mia)}
        self.assertEqual(goals["rooms_all"]["need"], len(pixel.HOME_ROOMS))
        self.assertIn("Not yet", self.do(self.mia, "goal", key="rooms_2")["error"])
        self.build(self.mia, "r_bed")
        self.build(self.mia, "r_bath")
        coins = self.entry(self.mia)["coins"]
        out = self.do(self.mia, "goal", key="rooms_2")
        self.assertEqual(out["coins"], 15)
        self.assertEqual(self.entry(self.mia)["coins"], coins + 15)
        self.assertIn("already", self.do(self.mia, "goal", key="rooms_2")["error"])
        self.assertIn("error", self.do(self.mia, "goal", key="nothing"))

    def test_a_goal_can_win_a_thing_you_cant_buy(self):
        self.entry(self.mia)["stuff"] += list(pixel.DIG_FINDS)
        out = self.do(self.mia, "goal", key="finds_all")
        self.assertEqual(out["prize"], "dinoskel")
        self.assertTrue(server.pixel_has(self.entry(self.mia), "dinoskel"))

    def test_buying_a_dream_thing_is_a_goal_and_tells_the_class(self):
        self.assertTrue(self.buy(self.mia, "coaster")["ok"])
        self.assertTrue(any("rollercoaster" in line[1] if isinstance(line, (list, tuple)) else "rollercoaster" in str(line) for line in server.pixel_feed))
        self.assertTrue(self.do(self.mia, "goal", key="dream")["ok"])

    def test_every_goal_counts_something(self):
        counts = server.home_goal_counts(self.entry(self.mia))
        for key, icon, words, what, need, coins in pixel.HOME_GOALS:
            self.assertIn(what, counts, key)
            self.assertTrue(need or what in server.GOAL_ALL, key)
        self.assertEqual(len({g[0] for g in pixel.HOME_GOALS}), len(pixel.HOME_GOALS))
        for key, item in pixel.FURNITURE.items():
            if item.get("goal"):
                self.assertIn(item["goal"], {g[0] for g in pixel.HOME_GOALS}, key)

    def secret_home(self):
        """Mia's home: Living room, Secret room, Bedroom in a row. Ben visits. Returns the Secret room's left."""
        self.build(self.mia, "r_secret")
        self.build(self.mia, "r_bed")
        self.do(self.mia, "home")
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        return pixel.PLACE_W

    def test_the_secret_room_is_open_until_its_owner_gives_it_a_password(self):
        W = self.secret_home()
        self.do(self.ben, "walk", x=W + 100, y=.5)
        self.assertEqual(self.spot(self.ben)["x"], W + 100)
        self.assertEqual(self.do(self.mia, "secret", password="  Pink   UNICORN ")["password"], "pink unicorn")
        self.assertNotIn("password", str(self.view(self.ben)["home"]))         # a visitor never sees it
        self.assertEqual(self.view(self.mia)["home"]["rooms"][1]["password"], "pink unicorn")
        self.assertTrue(self.do(self.mia, "secret", password="")["ok"])          # and it can come off again
        self.assertNotIn("locked", self.view(self.ben)["home"]["rooms"][1])

    def test_a_visitor_needs_the_password_to_go_in(self):
        W = self.secret_home()
        self.do(self.mia, "secret", password="pink unicorn")
        ben = self.spot(self.ben)
        self.assertTrue(self.view(self.ben)["home"]["rooms"][1]["locked"])
        self.assertNotIn("locked", self.view(self.mia)["home"]["rooms"][1])      # never for its owner
        self.do(self.ben, "walk", x=2 * W + 100, y=.5)                           # stops at the door
        self.assertEqual(ben["x"], W - 8)
        self.assertEqual(self.do(self.ben, "climb", room=1)["secret"], 1)
        self.assertNotIn("error", self.do(self.ben, "climb", room=2))            # a room button to the Bedroom...
        self.do(self.ben, "walk", x=100, y=.5)                                   # ...but walking back stops at the door
        self.assertEqual(ben["x"], 2 * W + 8)
        self.do(self.ben, "climb", room=0)
        wrong = server.room_do(self.ben, {"what": "secret", "try": True, "password": "blue"})
        self.assertIn("Mia", wrong["error"])
        self.assertEqual(ben["x"], W // 2)          # still in the Living room
        right = server.room_do(self.ben, {"what": "secret", "try": True, "password": "Pink Unicorn"})
        self.assertTrue(right["opened"])
        self.assertEqual(ben["x"], W + W // 2)
        self.do(self.ben, "walk", x=2 * W + 100, y=.5)                           # and on through it
        self.assertEqual(ben["x"], 2 * W + 100)
        self.do(self.mia, "walk", x=2 * W + 50, y=.5)
        self.assertEqual(self.spot(self.mia)["x"], 2 * W + 50)

    def test_too_many_wrong_guesses_have_to_wait(self):
        self.secret_home()
        self.do(self.mia, "secret", password="cake")
        for _ in range(pixel.SECRET_TRIES):
            self.assertIn("not it", server.room_do(self.ben, {"what": "secret", "try": True, "password": "pie"})["error"])
        self.assertIn("Wait", server.room_do(self.ben, {"what": "secret", "try": True, "password": "cake"})["error"])
        spot = self.spot(self.ben)
        spot["secret_tries"] = [t - 61 for t in spot["secret_tries"]]          # a minute later
        self.assertTrue(server.room_do(self.ben, {"what": "secret", "try": True, "password": "cake"})["ok"])

    def test_only_the_owner_of_a_secret_room_sets_its_password(self):
        self.assertIn("Secret room first", self.do(self.ben, "secret", password="x")["error"])
        self.assertIn("up to", self.do(self.ben, "secret", password="x" * (pixel.SECRET_MAX + 1))["error"])

    def view_goals(self, p):
        self.do(p, "home")
        return self.view(p)["home"]["goals"]


if __name__ == "__main__":
    unittest.main()
