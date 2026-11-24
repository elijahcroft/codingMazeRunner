"""Homes to work towards: rooms with their own look, furniture bought more than once,
levels with prizes, hearts from visitors, and things at home to play with."""
import unittest

import pixel
import server
from test_pixel_fun import Fun


class Homes(Fun):
    def build(self, p, key):
        self.entry(p)["coins"] += pixel.HOME_ROOMS[key]["price"]
        return self.do(p, "buy", key=key)

    def buy(self, p, key):
        self.entry(p)["coins"] += pixel.SHOP[key]["price"]
        return self.do(p, "buy", key=key)

    def items(self, p):
        return self.view(p)["home"]["items"]

    def test_furniture_can_be_bought_again_and_each_copy_goes_out(self):
        self.do(self.mia, "home")
        self.assertTrue(self.buy(self.mia, "balloons")["ok"])
        self.assertTrue(self.buy(self.mia, "balloons")["ok"])
        self.assertEqual(self.entry(self.mia)["stuff"].count("balloons"), 2)
        self.assertTrue(self.do(self.mia, "furnish", key="balloons", x=60, y=.5)["ok"])
        self.assertTrue(self.do(self.mia, "furnish", key="balloons", x=260, y=.5)["ok"])
        self.assertIn("all of yours are out", self.do(self.mia, "furnish", key="balloons", x=160, y=.5)["error"])
        ids = [i["id"] for i in self.items(self.mia)]
        self.assertEqual(len(set(ids)), 2)
        self.do(self.mia, "unfurnish", piece=ids[0])
        self.assertEqual([i["x"] for i in self.items(self.mia)], [260])
        self.assertTrue(self.do(self.mia, "furnish", key="balloons", x=160, y=.5)["ok"])     # put away, so it can go out again

    def test_free_things_come_one_each_and_the_rest_buy_once(self):
        self.do(self.mia, "home")
        self.do(self.mia, "furnish", key="rug", x=60, y=.5)
        self.assertIn("error", self.do(self.mia, "furnish", key="rug", x=200, y=.5))
        self.assertTrue(self.buy(self.mia, "w_pink")["ok"])
        self.assertIn("error", self.buy(self.mia, "w_pink"))
        self.assertTrue(self.build(self.mia, "r_kitchen")["ok"])
        self.assertIn("error", self.build(self.mia, "r_kitchen"))

    def test_a_room_holds_only_so_many_things(self):
        self.do(self.mia, "home")
        self.entry(self.mia)["stuff"] += ["lamp"] * (pixel.HOME_ITEMS + 1)
        for i in range(pixel.HOME_ITEMS):
            self.assertTrue(self.do(self.mia, "furnish", key="lamp", x=20 + i * 20, y=.5)["ok"])
        self.assertIn("full", self.do(self.mia, "furnish", key="lamp", x=100, y=.5)["error"])
        first = self.items(self.mia)[0]["id"]
        self.assertTrue(self.do(self.mia, "furnish", piece=first, x=300, y=.1)["ok"])     # moving one inside a full room is fine

    def test_a_room_comes_with_its_own_walls_and_floor(self):
        self.build(self.mia, "r_secret")
        rooms = server.home_rooms(server.home_of(self.entry(self.mia)))
        self.assertEqual((rooms[1]["wall"], rooms[1]["floor"]), ("w_castle", "f_sand"))
        self.assertTrue(server.pixel_has(self.entry(self.mia), "w_castle"))
        self.assertFalse(server.pixel_has(self.entry(self.ben), "w_castle"))
        self.assertNotIn("w_castle", pixel.SHOP)
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "look", key="w_castle", room=0)["ok"])          # and can use them anywhere
        self.assertEqual(self.view(self.mia)["home"]["rooms"][0]["kind"], "living")

    def test_rooms_bought_before_get_their_look_unless_already_changed(self):
        entry = self.entry(self.mia)
        entry["stuff"] += ["r_bed", "r_attic"]
        entry["home"] = {"id": 50, "wall": "w_cream", "floor": "f_wood", "items": [{"key": "rug", "x": 10, "y": .5}], "art": [], "rooms": [
            {"key": "r_bed", "id": 51, "wall": "w_cream", "floor": "f_wood", "items": [], "art": []},
            {"key": "r_attic", "id": 52, "wall": "w_pink", "floor": "f_wood", "items": [], "art": []}]}
        home = server.home_of(entry)
        self.assertEqual([(r["wall"], r["floor"]) for r in home["rooms"]], [("w_blue", "f_carpet"), ("w_pink", "f_wood")])
        self.assertEqual(home["items"][0]["id"], 1)
        self.assertTrue(server.pixel_has(entry, "w_attic"))
        home["rooms"][0]["wall"] = "w_cream"
        self.assertEqual(server.home_of(entry)["rooms"][0]["wall"], "w_cream")            # only once

    def test_a_home_grows_and_wins_prizes(self):
        self.do(self.mia, "home")
        self.entry(self.mia)["stuff"] += ["lamp", "teddy"]
        for key, x in (("rug", 100), ("plant", 120), ("lamp", 140)):
            self.assertNotIn("grew", self.do(self.mia, "furnish", key=key, x=x, y=.5))
        self.assertFalse(server.pixel_has(self.entry(self.mia), "trophy"))
        self.assertEqual(self.do(self.mia, "furnish", key="teddy", x=160, y=.5)["grew"], "Cozy cottage")
        self.assertTrue(server.pixel_has(self.entry(self.mia), "trophy"))
        self.assertIn("Cozy cottage", server.pixel_feed[-1]["text"])
        home = self.view(self.mia)["home"]
        self.assertEqual((home["points"], home["level"], home["next"]), (4, 1, 9))
        self.do(self.mia, "unfurnish", piece=home["items"][-1]["id"])                       # a level, once reached, is kept
        self.assertEqual(server.home_of(self.entry(self.mia))["level"], 1)
        self.assertNotIn("grew", self.do(self.mia, "furnish", key="teddy", x=160, y=.5))

    def test_drawings_count_and_code_counts_more(self):
        self.entry(self.mia)["drawings"].append(dict(pixel.PIP, key="d1", title="Cat"))
        self.do(self.mia, "home")
        self.do(self.mia, "place", key="d1", x=100, y=.5)
        self.assertEqual(server.home_points(self.entry(self.mia)), 1)
        self.assertTrue(server.thing_save(self.mia, {"key": "d1", "code": "def on_click():\n    jump()\n"})["ok"])
        self.assertEqual(server.home_points(self.entry(self.mia)), 2)

    def test_an_old_full_home_catches_up_when_its_owner_walks_in(self):
        self.entry(self.mia)["home"] = {"id": 7, "wall": "w_cream", "floor": "f_wood", "art": [],
                                        "items": [{"key": k, "x": 100, "y": .5} for k in ("rug", "plant", "lamp", "teddy")]}
        self.assertEqual(self.do(self.mia, "home")["grew"], "Cozy cottage")

    def test_prizes_cant_be_bought_or_used_before_they_are_won(self):
        for key in pixel.home_prizes(len(pixel.HOME_LEVELS) - 1):
            self.assertNotIn(key, pixel.SHOP)
        self.do(self.mia, "home")
        self.assertIn("error", self.do(self.mia, "furnish", key="unicornpal", x=100, y=.5))
        self.assertIn("error", self.do(self.mia, "look", key="f_gold"))
        self.assertEqual({item["prize"] for item in {**pixel.FURNITURE, **pixel.HOME_WALLS, **pixel.HOME_FLOORS}.values() if item.get("prize")},
                         set(range(1, len(pixel.HOME_LEVELS))))                              # a prize for every level

    def test_a_visitor_gives_one_heart_and_the_owner_gets_coins(self):
        self.do(self.mia, "home")
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])
        coins = self.entry(self.mia)["coins"]
        self.assertIn("error", self.do(self.mia, "heart"))                  # not your own
        self.assertTrue(self.do(self.ben, "heart")["ok"])
        self.assertIn("already", self.do(self.ben, "heart")["error"])
        self.assertEqual(self.entry(self.mia)["coins"], coins + pixel.COINS_HEART)
        home = self.view(self.ben)["home"]
        self.assertEqual((home["hearts"], home["hearted"], home["points"]), (1, True, 1))
        self.assertFalse(self.view(self.mia)["home"]["hearted"])
        self.assertNotIn("private-", repr(self.view(self.ben)) + repr(self.view(self.mia)))
        self.do(self.ben, "home", out=True)
        self.assertIn("error", self.do(self.ben, "heart"))                  # outside

    def test_things_at_home_are_toys(self):
        self.build(self.mia, "r_bed")
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "toy", name="notes", x=500, y=.5)["ok"])     # in the second room
        self.assertEqual(server.pixel_room["events"][-1]["kind"], "toy")
        self.advance(2)
        self.assertIn("error", self.do(self.mia, "toy", name="coconut", x=100, y=.5))     # a toy from outside
        self.do(self.mia, "home", out=True)
        self.advance(2)
        self.assertIn("error", self.do(self.mia, "toy", name="notes", x=100, y=.5))

    def test_furniture_can_hang_on_the_wall_and_come_back_to_the_floor(self):
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "furnish", key="rug", x=100, y=.4, wall=True)["ok"])
        item = self.items(self.mia)[0]
        self.assertTrue(item["onwall"])
        self.assertTrue(self.do(self.mia, "furnish", piece=item["id"], x=200, y=.6)["ok"])     # no wall flag: back on the floor
        self.assertNotIn("onwall", self.items(self.mia)[0])

    def test_a_room_and_a_bag_hold_more_as_the_pal_levels_up(self):
        self.do(self.mia, "home")
        self.entry(self.mia)["stuff"] += ["lamp"] * 40
        for i in range(pixel.HOME_ITEMS):
            self.do(self.mia, "furnish", key="lamp", x=20 + i * 20, y=.5)
        full = self.do(self.mia, "furnish", key="lamp", x=100, y=.5)["error"]
        self.assertIn("level 2", full)                 # it says how to get more
        self.entry(self.mia)["earned"] = pixel.LEVEL_FIRST     # level 2
        self.assertTrue(self.do(self.mia, "furnish", key="lamp", x=100, y=.5)["ok"])
        self.assertEqual(server.pixel_state(self.mia)["hang"]["item_max"], pixel.cap_at("items", 2))

    def test_shop_furniture_has_a_copy_limit_that_grows_with_level(self):
        most = pixel.cap_at("copies", 1)
        for _ in range(most):
            self.assertTrue(self.buy(self.mia, "balloons")["ok"])
        coins = self.entry(self.mia)["coins"]
        out = self.do(self.mia, "buy", key="balloons")
        self.assertIn("level 2", out["error"])
        self.entry(self.mia)["earned"] = pixel.LEVEL_FIRST
        self.assertTrue(self.buy(self.mia, "balloons")["ok"])

    def test_a_piece_can_be_painted_flipped_and_sized(self):
        self.do(self.mia, "home")
        self.do(self.mia, "furnish", key="rug", x=60, y=.5)
        piece = self.items(self.mia)[0]["id"]
        self.assertTrue(self.do(self.mia, "style", piece=piece, paint=3, flip=True)["ok"])
        self.assertTrue(self.do(self.mia, "style", piece=piece, size=2)["ok"])     # the rest stays as it was
        item = self.items(self.mia)[0]
        self.assertEqual((item["paint"], item["flip"], item["size"]), (3, True, 2))
        self.do(self.mia, "furnish", piece=piece, x=200, y=.3)     # moving keeps the look
        self.assertEqual(self.items(self.mia)[0]["paint"], 3)
        self.assertTrue(self.do(self.mia, "style", piece=piece, paint=0, flip=False, size=1)["ok"])
        self.assertNotIn("paint", self.items(self.mia)[0])     # back how it came, with nothing kept
        for bad in ({"paint": pixel.FURN_PAINTS}, {"paint": 1.0}, {"size": True}, {"flip": 1}, {"paint": -1}):
            self.assertIn("error", self.do(self.mia, "style", piece=piece, **bad), bad)
        self.assertIn("error", self.do(self.mia, "style", piece=999, paint=1))
        self.do(self.mia, "home", seat=self.spot(self.ben)["seat"])     # not in someone else's home
        self.assertIn("error", self.do(self.mia, "style", piece=piece, paint=1))

    def test_a_wish_is_kept_until_it_is_bought(self):
        self.assertTrue(self.do(self.mia, "wish", key="piano")["ok"])
        self.assertEqual(server.pixel_state(self.mia)["hang"]["wish"], "piano")
        self.assertIn("error", self.do(self.mia, "wish", key="nothing"))
        self.buy(self.mia, "piano")
        self.assertIsNone(self.entry(self.mia)["wish"])
        self.buy(self.mia, "r_bed")
        self.assertIn("error", self.do(self.mia, "wish", key="r_bed"))     # built already
        self.assertTrue(self.do(self.mia, "wish", key="piano")["ok"])     # furniture can be bought again
        self.assertTrue(self.do(self.mia, "wish", key=None)["ok"])

    def test_every_room_can_be_built_and_the_home_reaches_the_top(self):
        for key in pixel.HOME_ROOMS:
            self.assertTrue(self.build(self.mia, key)["ok"], key)
        self.do(self.mia, "home")
        view = self.view(self.mia)["home"]
        self.assertEqual(len(view["rooms"]), len(pixel.HOME_ROOMS) + 2)     # and the Treetop, up the Treehouse's ladder
        self.assertFalse(view["more"])
        self.assertEqual([r["wall"] for r in view["rooms"][1:-1]], [r["wall"] for r in pixel.HOME_ROOMS.values()])
        entry = self.entry(self.mia)
        for i, key in enumerate([k for k in pixel.FURNITURE if pixel.FURNITURE[k]["price"]] + ["lamp"] * 80):     # lamps: enough for the top level
            entry["stuff"].append(key)
            self.assertTrue(self.do(self.mia, "furnish", key=key, x=40 + (i // 12) * pixel.PLACE_W + i % 12 * 20, y=.5)["ok"], key)
        self.assertEqual(self.entry(self.mia)["home"]["level"], len(pixel.HOME_LEVELS) - 1)
        for key in pixel.home_prizes(len(pixel.HOME_LEVELS) - 1):
            self.assertIn(key, entry["stuff"])

    def test_every_thing_and_room_is_drawn_and_every_toy_works(self):
        for room in pixel.HOME_ROOMS.values():
            self.assertIn(room["wall"], pixel.HOME_WALLS)
            self.assertIn(room["floor"], pixel.HOME_FLOORS)
            self.assertTrue(room["icon"])
        with open("pixel_stage.js", encoding="utf-8") as f:
            stage = f.read()
        with open("pixel_hangout.js", encoding="utf-8") as f:
            hang = f.read()
        with open("pixel_items.js", encoding="utf-8") as f:
            hang += f.read()
        for toy in pixel.HOME_TOYS:
            self.assertRegex(stage, rf"\b{toy}: {{ink:")
        for key in pixel.FURNITURE:
            self.assertRegex(hang, rf"\n    {key}\(g, x, y(, p = 0)?\)")
        for key in list(pixel.HOME_WALLS) + list(pixel.HOME_FLOORS):
            self.assertIn(f"{key}:", hang)
        for kind in list(pixel.HOME_ROOMS) + ["living"]:
            self.assertRegex(hang, rf"\n    {kind}\(g")

    def test_the_treetop_starts_on_top_of_the_treehouse_with_stairs_up(self):
        self.do(self.mia, "home")
        self.assertIn("error", self.do(self.mia, "climb"))      # one room: no stairs
        self.build(self.mia, "r_tree")
        self.build(self.mia, "r_bed")       # bought after, it still comes before the Treetop
        self.do(self.mia, "home")
        rooms = self.view(self.mia)["home"]["rooms"]
        self.assertEqual([(r["name"], r["at"]) for r in rooms],
                         [(pixel.HOME_FIRST, [0, 0]), ("Treehouse", [1, 0]), ("Bedroom", [2, 0]), ("Treetop", [1, 1])])
        spot, W, up = self.spot(self.mia), pixel.PLACE_W, pixel.HOUSE_W * pixel.PLACE_W     # the Treetop's screen is a floor up
        self.do(self.mia, "walk", x=5 * W, y=.5)            # along the ground floor, to the end of it
        self.assertEqual(spot["x"], 3 * W - 8)
        self.do(self.mia, "walk", x=W + 100, y=.5)
        self.assertEqual(self.do(self.mia, "climb", way="up")["name"], "Treetop")
        self.assertEqual(spot["x"], up + W + pixel.STAIRS_X[0] - 30)     # beside the top of the stairs
        self.do(self.mia, "walk", x=10, y=.5)               # the Treetop is the only room up there
        self.assertEqual(spot["x"], up + W + 8)
        self.assertTrue(self.do(self.mia, "furnish", key="rug", x=up + W + 200, y=.5)["ok"])
        self.assertEqual(server.home_of(self.entry(self.mia))["top"]["items"][0]["x"], 200)
        self.assertEqual(self.do(self.mia, "climb", way="down")["name"], "Treehouse")
        self.assertEqual(spot["x"], W + pixel.STAIRS_X[0] - 30)
        self.do(self.mia, "climb", room=2)                  # a room button: straight to the Bedroom
        self.assertEqual(spot["x"], 2 * W + W // 2)
        self.do(self.ben, "home", seat=self.spot(self.mia)["seat"])     # a visitor can go up too
        self.do(self.ben, "walk", x=W + 100, y=.5)
        self.assertTrue(self.do(self.ben, "climb", way="up")["up"])

    def test_old_homes_in_a_row_go_into_the_house_plan(self):
        home = server.home_of(self.entry(self.mia))
        for key in ("r_bed", "r_bath", "r_kitchen", "r_play", "r_art", "r_garden", "r_music"):
            home["rooms"].append({"key": key, "id": 900 + len(home["rooms"]), "wall": "w_cream", "floor": "f_wood", "items": [], "art": []})
        server.home_plan_fill(home)
        spots = [r["at"] for r in server.home_rooms(home)]
        self.assertEqual(spots[:6], [[c, 0] for c in range(6)])      # the row, along the ground
        self.assertEqual(spots[6:], [[0, 1], [1, 1]])               # and the rest upstairs, on top of the first rooms
        self.assertIsNone(server.home_plan_problem(spots))

    def test_rooms_settle_like_blocks(self):
        settle = server.home_plan_settle
        self.assertEqual(settle([[0, 0], [3, 2]]), [[0, 0], [1, 0]])                  # it drops, then slides over
        self.assertEqual(settle([[0, 0], [1, 0], [0, 1], [3, 0], [3, 1]]),            # a gap on the ground closes,
                         [[0, 0], [1, 0], [0, 1], [2, 0], [2, 1]])                    # and what's on top comes along
        self.assertEqual(settle([[2, 0], [2, 3], [3, 0]]), [[2, 0], [2, 1], [3, 0]])
        self.do(self.mia, "home")
        for key in ("r_bed", "r_bath", "r_kitchen"):
            self.build(self.mia, key)
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "plan", room=2, at=[0, 3])["ok"])             # the Bathroom, from the middle, up top
        self.assertEqual([r["at"] for r in self.view(self.mia)["home"]["rooms"]], [[0, 0], [1, 0], [0, 1], [2, 0]])

    def test_the_house_plan_rules(self):
        problem = server.home_plan_problem
        self.assertIsNone(problem([[2, 0], [3, 0], [3, 1], [3, 2]]))
        self.assertIn("ground", problem([[0, 0], [2, 0]]))                  # a gap on the ground
        self.assertIn("under it", problem([[0, 0], [1, 1]]))                # nothing to stand on
        self.assertIn("front door", problem([[0, 1], [0, 0]]))              # the Living room stays down
        self.assertIn("same spot", problem([[0, 0], [0, 0]]))
        self.assertIn("edge", problem([[0, 0], [pixel.HOUSE_W, 0]]))
        self.assertEqual(problem([[0, 0], ["1", 0]]), "bad")

    def test_rooms_move_and_swap_in_the_house_plan_and_pals_go_with_them(self):
        self.build(self.mia, "r_bed")
        self.build(self.mia, "r_bath")
        self.do(self.mia, "home")
        W = pixel.PLACE_W
        self.entry(self.mia)["stuff"].append("lamp")
        self.do(self.mia, "furnish", key="lamp", x=W + 100, y=.5)         # in the Bedroom
        self.assertTrue(self.do(self.mia, "plan", room=2, at=[1, 1])["ok"])     # the Bathroom goes upstairs
        self.assertEqual([r["at"] for r in self.view(self.mia)["home"]["rooms"]], [[0, 0], [1, 0], [1, 1]])
        self.assertEqual(self.view(self.mia)["places"][pixel.HOUSE_W + 1], "home")     # its screen is a floor up
        lamp = next(i for i in self.items(self.mia) if i["key"] == "lamp")
        self.assertEqual(lamp["x"], W + 100)
        self.do(self.mia, "walk", x=W + 150, y=.5)
        spot = self.spot(self.mia)
        self.assertTrue(self.do(self.mia, "plan", room=0, at=[1, 0])["ok"])     # swap the Living room and the Bedroom
        self.assertEqual(spot["x"], 150)                                         # Mia was in the Bedroom, and went with it
        lamp = next(i for i in self.items(self.mia) if i["key"] == "lamp")
        self.assertEqual(lamp["x"], 100)                                         # and so did its lamp
        self.assertIn("front door", self.do(self.mia, "plan", room=0, at=[0, 1])["error"])
        self.do(self.ben, "home", seat=spot["seat"])
        self.assertIn("error", self.do(self.ben, "plan", room=1, at=[2, 0]))      # only the owner moves rooms

    def test_a_home_shows_the_level_it_has_earned_and_keeps_it(self):
        self.do(self.mia, "home")
        self.assertEqual(self.view(self.mia)["home"]["level"], 0)
        self.entry(self.mia)["stuff"] += ["lamp", "teddy"]
        for key, x in (("rug", 60), ("plant", 90), ("lamp", 120), ("teddy", 150)):
            self.do(self.mia, "furnish", key=key, x=x, y=.5)
        self.assertEqual(self.view(self.mia)["home"]["level"], 1)
        piece = next(i["id"] for i in self.items(self.mia) if i["key"] == "teddy")
        self.do(self.mia, "unfurnish", piece=piece)
        home = self.view(self.mia)["home"]
        self.assertEqual((home["level"], home["points"], home["next"]), (1, 3, 9))

    def test_a_level_prize_is_on_the_next_look_without_a_reload(self):
        self.do(self.mia, "home")
        self.assertNotIn("trophy", self.view(self.mia)["stuff"])
        for key, x in (("rug", 60), ("plant", 90), ("lamp", 120), ("teddy", 150)):
            self.entry(self.mia)["stuff"] += [key] if key in ("lamp", "teddy") else []
            self.do(self.mia, "furnish", key=key, x=x, y=.5)
        look = self.view(self.mia)
        self.assertEqual(look["home"]["level"], 1)
        self.assertIn("trophy", look["stuff"])
        self.assertIn("trophy", self.entry(self.mia)["stuff"])

    def test_things_and_drawings_keep_clear_of_the_front_door(self):
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "furnish", key="rug", x=20, y=.5)["ok"])
        self.assertGreaterEqual(self.items(self.mia)[0]["x"], pixel.HOME_FRONT)
        self.build(self.mia, "r_bed")
        self.assertTrue(self.do(self.mia, "furnish", key="plant", x=pixel.PLACE_W + 20, y=.5)["ok"])
        plant = next(i for i in self.items(self.mia) if i["key"] == "plant")
        self.assertEqual(plant["x"], pixel.PLACE_W + 20)          # a back room has no outside door
        self.entry(self.mia)["drawings"].append(dict(pixel.PIP, key="d1", title="Cat"))
        self.do(self.mia, "place", key="d1", x=20, y=.5)
        drawings = self.view(self.mia)["placed"]
        self.assertEqual(len(drawings), 1)
        self.assertGreaterEqual(drawings[0]["x"], pixel.HOME_FRONT)


if __name__ == "__main__":
    unittest.main()
