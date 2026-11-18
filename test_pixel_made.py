"""✏️ Make a thing: draw a snack, a toy, a home thing, a hat or a face thing, and 🎁 hand it to a friend."""
import unittest

import pixel
import server
from test_pixel_more_fun import Room

N = pixel.MADE_GRID
# A little 4 by 2 block of red near the top left, on the 12 by 12 grid.
ROWS = ["." * N, ".1111" + "." * (N - 5), ".1111" + "." * (N - 5)] + ["." * N] * (N - 3)


class Made(Room):
    def setUp(self):
        super().setUp()
        for p in (self.mia, self.ben, self.zoe):
            server.pixel_entry(p)["coins"] = 100
        for p, x in ((self.mia, 100), (self.ben, 150), (self.zoe, 900)):
            self.spot(p)["x"] = x

    def make(self, p, kind="snack", name=None, rows=ROWS):
        return server.room_do(p, {"what": "make", "kind": kind, "name": name or pixel.MADE_NAMES[kind][0], "rows": rows})

    def give(self, p, to, item):
        return server.room_do(p, {"what": "give", "item": item, "seat": self.spot(to)["seat"]})


class Making(Made):
    def test_a_snack_costs_coins_and_goes_in_the_bag_cut_down(self):
        out = self.make(self.mia)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["coins"], 100 - pixel.MADE_KINDS["snack"]["price"])
        item = out["item"]
        self.assertEqual((item["kind"], item["name"], item["by"]), ("snack", "Cake", "Mia"))
        self.assertEqual(item["art"], {"size": N, "palette": list(pixel.DRAW_COLOURS), "rows": ["1111", "1111"]})
        self.assertEqual(server.pixel_state(self.mia)["hang"]["made"], [item])

    def test_a_hat_or_face_thing_goes_with_the_things_to_wear(self):
        out = self.make(self.mia, "hat", "Crown")
        self.assertTrue(out["item"]["key"].startswith("my:"))
        self.assertEqual(out["mywear"][0]["slot"], "hat")
        self.assertEqual(out["made"], [])
        self.assertTrue(server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": out["item"]["key"]})["ok"])

    def test_names_are_picked_not_typed(self):
        self.assertEqual(self.make(self.mia, name="Something rude")["error"], "bad")
        self.assertEqual(self.make(self.mia, "toy", "Cake")["error"], "bad")

    def test_a_blank_or_tiny_picture_says_draw_more(self):
        self.assertIn("Draw a bit more", self.make(self.mia, rows=["." * N] * N)["error"])
        self.assertIn("Draw a bit more", self.make(self.mia, rows=["1" + "." * (N - 1)] + ["." * N] * (N - 1))["error"])
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 100)

    def test_a_bad_picture_is_refused(self):
        for rows in (ROWS[:-1], ["x" * N] * N, [1] * N, "1" * N * N, ["1" * (N + 1)] * N):
            self.assertIsNotNone(self.make(self.mia, rows=rows).get("error"), rows)

    def test_not_enough_coins(self):
        server.pixel_entry(self.mia)["coins"] = 3
        self.assertIn("more coins", self.make(self.mia)["error"])

    def test_a_full_bag(self):
        server.pixel_entry(self.mia)["coins"] = 1000
        for _ in range(pixel.MADE_MAX):
            self.assertTrue(self.make(self.mia)["ok"])
        self.assertIn("bag is full", self.make(self.mia)["error"])
        self.assertTrue(self.make(self.mia, "hat")["ok"])      # things to wear are counted on their own


class Giving(Made):
    def test_handing_a_snack_to_a_friend_nearby(self):
        key = self.make(self.mia)["item"]["key"]
        out = self.give(self.mia, self.ben, key)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["made"], [])
        got = server.pixel_entry(self.ben)["made"]
        self.assertEqual([(g["name"], g["by"], g["from"]) for g in got], [("Cake", "Mia", "Mia")])
        e = self.events("give")[-1]
        self.assertEqual((e["seat"], e["other"], e["key"], e["sort"]), (self.spot(self.mia)["seat"], self.spot(self.ben)["seat"], got[0]["key"], "snack"))
        self.assertEqual(self.spot(self.mia)["x"], 150 - 24)       # walked over to Ben
        self.assertIn("Mia gave Ben a cake they drew!", server.pixel_feed[-1]["text"])

    def test_a_friend_far_away_or_somewhere_else_is_too_far(self):
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("Walk closer to Zoe", self.give(self.mia, self.zoe, key)["error"])
        self.spot(self.ben)["loc"] = 7
        self.assertIn("isn't here", self.give(self.mia, self.ben, key)["error"])
        self.assertIn("isn't here", self.give(self.mia, self.mia, key)["error"])
        self.assertEqual(len(server.pixel_entry(self.mia)["made"]), 1)

    def test_only_your_own_things(self):
        key = self.make(self.ben)["item"]["key"]
        server.pixel_entry(self.mia)["made"].clear()
        self.assertEqual(self.give(self.mia, self.ben, key)["error"], "bad")
        self.assertEqual(self.give(self.mia, self.ben, "rug")["error"], "bad")

    def test_a_worn_hat_comes_off_when_it_is_given(self):
        key = self.make(self.mia, "hat")["item"]["key"]
        server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": key})
        self.assertTrue(self.give(self.mia, self.ben, key)["ok"])
        self.assertNotIn("hat", server.pixel_entry(self.mia)["wear"])
        self.assertEqual(self.events("wear")[-1]["wear"], {})
        ben = server.pixel_entry(self.ben)
        self.assertEqual(ben["mywear"][0]["slot"], "hat")
        self.assertTrue(server.room_do(self.ben, {"what": "wear", "slot": "hat", "item": ben["mywear"][0]["key"]})["ok"])

    def test_given_again_keeps_who_drew_it(self):
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        self.clock += 10
        self.spot(self.zoe)["x"] = 200
        self.give(self.ben, self.zoe, server.pixel_entry(self.ben)["made"][0]["key"])
        got = server.pixel_entry(self.zoe)["made"][0]
        self.assertEqual((got["by"], got["from"]), ("Mia", "Ben"))
        self.assertEqual(server.pixel_feed[-1]["text"], "🎁 Ben gave Zoe a cake!")

    def test_a_full_bag_says_so(self):
        server.pixel_entry(self.ben)["made"] = [{"key": f"mk:{i}", "kind": "snack", "name": "Pie", "art": {}, "by": "Ben"} for i in range(pixel.MADE_MAX)]
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("bag is full", self.give(self.mia, self.ben, key)["error"])
        self.assertEqual(len(server.pixel_entry(self.mia)["made"]), 1)

    def test_not_too_fast(self):
        a, b = self.make(self.mia)["item"]["key"], self.make(self.mia)["item"]["key"]
        self.assertTrue(self.give(self.mia, self.ben, a)["ok"])
        self.assertEqual(self.give(self.mia, self.ben, b)["error"], "wait")

    def test_not_to_a_friend_in_a_game(self):
        key = self.make(self.mia)["item"]["key"]
        self.assertTrue(server.room_do(self.ben, {"what": "game", "action": "create", "kind": "tag"})["ok"])
        self.assertTrue(server.room_do(self.zoe, {"what": "game", "action": "join"})["ok"])
        self.assertTrue(server.room_do(self.ben, {"what": "game", "action": "start"})["ok"])
        server.pixel_room["game"]["phase"] = "playing"
        self.assertIn("playing a game", self.give(self.mia, self.ben, key)["error"])

    def test_a_hidden_name_stays_hidden(self):
        server.room_do(self.mia, {"what": "hidename", "on": True})
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        got = server.pixel_entry(self.ben)["made"][0]
        self.assertEqual((got["by"], got["from"]), ("Secret pal", "Secret pal"))


class Using(Made):
    def test_eating_a_snack_says_thank_you_to_who_gave_it(self):
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        mine = server.pixel_entry(self.ben)["made"][0]["key"]
        out = server.room_do(self.ben, {"what": "eat", "item": mine})
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["made"], [])
        e = self.events("eat")[-1]
        self.assertTrue(e["word"].endswith("Thank you, Mia!"))
        self.assertIn(e["word"].split(" Thank")[0], pixel.SNACK_WORDS)
        self.assertEqual(e["art"]["rows"], ["1111", "1111"])

    def test_only_a_snack_can_be_eaten(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        self.assertEqual(server.room_do(self.mia, {"what": "eat", "item": key})["error"], "bad")

    def test_holding_a_toy_shows_for_everyone_even_after_coming_back(self):
        key = self.make(self.mia, "toy", "Kite")["item"]["key"]
        self.assertTrue(server.room_do(self.mia, {"what": "hold", "item": key})["ok"])
        self.assertEqual(self.events("hold")[-1]["art"]["rows"], ["1111", "1111"])
        self.assertEqual(server.room_row(self.spot(self.mia))["hold"]["rows"], ["1111", "1111"])
        self.assertTrue(server.room_do(self.mia, {"what": "toss"})["ok"])
        self.assertEqual(server.room_do(self.mia, {"what": "toss"})["error"], "wait")
        server.room_do(self.mia, {"what": "leave"})
        server.room_do(self.mia, {"what": "join"})
        self.assertEqual(self.spot(self.mia)["hold"]["rows"], ["1111", "1111"])
        server.room_do(self.mia, {"what": "hold", "item": None})
        self.assertIsNone(self.events("hold")[-1]["art"])
        self.assertEqual(server.room_do(self.mia, {"what": "toss"})["error"], "Hold a toy first.")

    def test_giving_away_a_held_toy_empties_your_hands(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        server.room_do(self.mia, {"what": "hold", "item": key})
        self.give(self.mia, self.ben, key)
        self.assertIsNone(self.spot(self.mia)["hold"])
        self.assertIsNone(server.pixel_entry(self.mia)["holding"])

    def test_a_home_thing_goes_out_in_a_home_once(self):
        key = self.make(self.mia, "home", "Lamp")["item"]["key"]
        self.assertEqual(server.room_do(self.mia, {"what": "hold", "item": key})["error"], "bad")
        home = server.home_of(server.pixel_entry(self.mia))
        server.room_do(self.mia, {"what": "home", "who": "mine"})
        self.assertEqual(self.spot(self.mia)["loc"], home["id"])
        out = server.room_do(self.mia, {"what": "furnish", "key": key, "x": 200, "y": .5})
        self.assertTrue(out["ok"], out)
        self.assertEqual(home["items"][0]["art"]["rows"], ["1111", "1111"])
        self.assertIn("out already", server.room_do(self.mia, {"what": "furnish", "key": key, "x": 250, "y": .5})["error"])
        view = server.home_view(self.mia, self.ben)
        self.assertEqual(view["items"][0]["name"], "Lamp")
        self.assertTrue(server.room_do(self.mia, {"what": "toy", "name": "admire", "x": 200, "y": .5})["ok"])
        # Thrown away, it's gone from the home too.
        self.assertTrue(server.room_do(self.mia, {"what": "unmake", "item": key})["ok"])
        self.assertEqual(home["items"], [])

    def test_a_toy_or_snack_is_not_furniture(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        server.room_do(self.mia, {"what": "home", "who": "mine"})
        self.assertEqual(server.room_do(self.mia, {"what": "furnish", "key": key, "x": 200, "y": .5})["error"], "bad")

    def test_throwing_away(self):
        key = self.make(self.mia, "face")["item"]["key"]
        self.assertTrue(server.room_do(self.mia, {"what": "unmake", "item": key})["ok"])
        self.assertEqual(server.pixel_entry(self.mia)["mywear"], [])
        self.assertEqual(server.room_do(self.mia, {"what": "unmake", "item": key})["error"], "bad")

    def test_the_bag(self):
        self.make(self.mia)
        out = server.room_do(self.mia, {"what": "bag"})
        self.assertEqual([m["name"] for m in out["made"]], ["Cake"])


if __name__ == "__main__":
    unittest.main()
