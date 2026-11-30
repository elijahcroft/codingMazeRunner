"""🛒 The Market: put a thing from ✏️ Make on your stall with a price, and buy a friend's thing
(it moves to your bag, and the coins go to them)."""
import unittest

import pixel
import server
from test_pixel_made import ROWS, Made


class Market(Made):
    def setUp(self):
        super().setUp()
        self.go_market(self.ben)

    def go_market(self, p):
        self.assertTrue(server.room_do(p, {"what": "go", "name": pixel.MARKET})["ok"])

    def do(self, p, action, **more):
        return server.room_do(p, dict({"what": "market", "action": action}, **more))

    def selling(self, p, kind="snack", price=10, name=None):
        key = self.make(p, kind, name)["item"]["key"]
        out = self.do(p, "sell", item=key, price=price)
        self.assertTrue(out.get("ok"), out)
        return key

    def sale_id(self, p, key):
        return server.made_any(server.pixel_entry(p), key)["sale"]["id"]


class Selling(Market):
    def test_the_market_is_open_from_the_start(self):
        self.assertIn(pixel.MARKET, server.hang_places())
        self.assertNotIn(pixel.MARKET, pixel.HANG_WORLD)

    def test_putting_a_thing_on_your_stall(self):
        key = self.selling(self.mia, price=15)
        stalls = self.do(self.mia, "list")["stalls"]
        self.assertEqual(len(stalls), 1)
        self.assertEqual((stalls[0]["by"], stalls[0]["mine"]), ("Mia", True))
        thing = stalls[0]["things"][0]
        self.assertEqual((thing["name"], thing["kind"], thing["price"], thing["drew"]), ("Cake", "snack", 15, "Mia"))
        self.assertEqual(thing["id"], self.sale_id(self.mia, key))
        self.assertFalse(self.do(self.ben, "list")["stalls"][0]["mine"])

    def test_only_a_whole_price_in_range(self):
        key = self.make(self.mia)["item"]["key"]
        for price in (0, -5, pixel.MARKET_MAX + 1, "10", 10.0, 7.5, True, None):
            self.assertEqual(self.do(self.mia, "sell", item=key, price=price)["error"], "bad", price)

    def test_a_price_of_your_own(self):
        """Besides the quick picks, a student can type any whole price from MARKET_MIN to MARKET_MAX."""
        key = self.make(self.mia)["item"]["key"]
        for price in (pixel.MARKET_MIN, 7, 42, pixel.MARKET_MAX):
            self.assertTrue(self.do(self.mia, "sell", item=key, price=price).get("ok"), price)
            self.assertEqual(self.do(self.ben, "list")["stalls"][0]["things"][0]["price"], price)

    def test_changing_the_price(self):
        key = self.selling(self.mia)
        before = self.sale_id(self.mia, key)
        self.assertTrue(self.do(self.mia, "sell", item=key, price=30)["ok"])
        self.assertEqual(self.do(self.ben, "list")["stalls"][0]["things"][0]["price"], 30)
        self.assertEqual(self.sale_id(self.mia, key), before)

    def test_at_most_market_each(self):
        for _ in range(pixel.MARKET_EACH):
            self.selling(self.mia)
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("already", self.do(self.mia, "sell", item=key, price=10)["error"])

    def test_taking_it_back(self):
        key = self.selling(self.mia)
        self.assertTrue(self.do(self.mia, "unsell", item=key)["ok"])
        self.assertEqual(self.do(self.ben, "list")["stalls"], [])
        self.assertNotIn("sale", server.made_item(server.pixel_entry(self.mia), key))

    def test_a_thing_on_the_stall_is_put_away_and_cant_be_used(self):
        toy = self.make(self.mia, "toy")["item"]["key"]
        hat = self.make(self.mia, "hat", "Crown")["item"]["key"]
        server.room_do(self.mia, {"what": "hold", "item": toy})
        server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": hat})
        for key in (toy, hat):
            self.assertTrue(self.do(self.mia, "sell", item=key, price=10)["ok"])
        entry = server.pixel_entry(self.mia)
        self.assertIsNone(entry["holding"])
        self.assertNotIn("hat", entry["wear"])
        self.assertEqual(server.room_do(self.mia, {"what": "hold", "item": toy})["error"], server.ON_STALL)
        self.assertEqual(server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": hat})["error"], server.ON_STALL)

    def test_eating_or_giving_it_takes_it_off_the_stall(self):
        key = self.selling(self.mia)
        server.room_do(self.mia, {"what": "eat", "item": key})
        self.assertEqual(self.do(self.ben, "list")["stalls"], [])

    def test_the_world_shows_the_newest_stalls(self):
        kids = [self.kid(f"Kid{n}") for n in range(pixel.MARKET_STALLS + 1)]
        for n, p in enumerate(kids):
            server.pixel_entry(p)["coins"] = 100
            self.clock += 1
            self.selling(p)
        world = server.market_world()
        self.assertEqual([s["by"] for s in world], [f"Kid{n}" for n in range(pixel.MARKET_STALLS, 0, -1)])
        self.assertNotIn("mine", world[0])
        self.assertEqual(server.room_view(self.zoe, -1)["market"], world)

    def test_hidden_names_stay_hidden(self):
        server.room_do(self.mia, {"what": "hidename", "on": True})
        self.selling(self.mia)
        self.assertNotIn("Mia", str(server.market_world()))
        self.assertNotIn("private-", str(self.do(self.ben, "list")))


class Buying(Market):
    def test_through_the_page(self):
        """The page sends the player's id as "id", so the thing to buy goes as "sale"."""
        key = self.selling(self.mia)
        out = server.pixel_post("/pixel/room/do", {"id": self.ben["id"], "what": "market", "action": "buy", "sale": self.sale_id(self.mia, key)})
        self.assertTrue(out.get("ok"), out)

    def test_buying_moves_the_thing_and_pays_the_seller(self):
        key = self.selling(self.mia, price=20)
        mia_coins = server.pixel_entry(self.mia)["coins"]
        out = self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["coins"], 80)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], mia_coins + 20)
        self.assertIsNone(server.made_any(server.pixel_entry(self.mia), key))
        got = out["item"]
        self.assertEqual((got["name"], got["kind"], got["by"], got["shop"]), ("Cake", "snack", "Mia", "Mia"))
        self.assertNotIn("sale", got)
        self.assertEqual(server.pixel_entry(self.ben)["made"], [got])
        self.assertEqual(self.do(self.ben, "list")["stalls"], [])
        self.assertEqual(server.pixel_entry(self.mia)["market_news"], [{"who": "Ben", "name": "Cake", "coins": 20}])

    def test_selling_is_not_capped_like_play_coins(self):
        server.pixel_entry(self.mia)["play_day"] = [self.day, pixel.PLAY_COINS_DAY]
        key = self.selling(self.mia, price=30)
        before = server.pixel_entry(self.mia)["coins"]
        self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))
        self.assertEqual(server.pixel_entry(self.mia)["coins"], before + 30)

    def test_the_news_waits_and_goes_once_seen(self):
        key = self.selling(self.mia)
        self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))
        self.assertEqual(server.room_view(self.mia, -1)["market_news"][0]["who"], "Ben")
        self.assertTrue(self.do(self.mia, "seen")["ok"])
        self.assertNotIn("market_news", server.room_view(self.mia, -1))

    def test_a_bought_thing_can_be_sold_again(self):
        key = self.selling(self.mia)
        got = self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["item"]
        self.assertTrue(self.do(self.ben, "sell", item=got["key"], price=15)["ok"])
        self.assertEqual(self.do(self.mia, "list")["stalls"][0]["things"][0]["drew"], "Mia")

    def test_a_hat_goes_with_the_things_to_wear(self):
        key = self.selling(self.mia, "hat", name="Crown")
        got = self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["item"]
        self.assertTrue(got["key"].startswith("my:"))
        self.assertTrue(server.room_do(self.ben, {"what": "wear", "slot": "hat", "item": got["key"]})["ok"])

    def test_only_at_the_market(self):
        key = self.selling(self.mia)
        server.room_do(self.ben, {"what": "go", "name": "park"})
        self.assertIn("Walk to the 🛒 Market", self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["error"])
        self.go_market(self.ben)
        self.assertTrue(self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["ok"])

    def test_not_your_own(self):
        self.go_market(self.mia)
        key = self.selling(self.mia)
        self.assertIn("your own stall", self.do(self.mia, "buy", sale=self.sale_id(self.mia, key))["error"])

    def test_not_enough_coins(self):
        key = self.selling(self.mia, price=30)
        server.pixel_entry(self.ben)["coins"] = 12
        self.assertIn("18 more coins", self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["error"])
        self.assertIsNotNone(server.made_any(server.pixel_entry(self.mia), key))

    def test_a_full_bag(self):
        key = self.selling(self.mia)
        server.pixel_entry(self.ben)["made"] = [{"key": f"mk:{n}", "kind": "toy", "name": "Ball", "art": None, "by": "Ben"} for n in range(pixel.MADE_MAX)]
        self.assertIn("bag is full", self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["error"])

    def test_gone_already(self):
        key = self.selling(self.mia)
        sale = self.sale_id(self.mia, key)
        self.assertTrue(self.do(self.ben, "buy", sale=sale)["ok"])
        self.go_market(self.zoe)
        self.assertIn("Someone else bought", self.do(self.zoe, "buy", sale=sale)["error"])
        self.assertIn("Someone else bought", self.do(self.zoe, "buy", sale="sl:999")["error"])

    def test_a_home_thing(self):
        key = self.make(self.mia, "home")["item"]["key"]
        self.assertTrue(self.do(self.mia, "sell", item=key, price=5)["ok"])
        out = self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))
        self.assertEqual(out["item"]["kind"], "home")



class CodedThings(Market):
    """👀 A coded home thing at a stall says so, and a buyer can click it to try it first."""
    CODE = 'def on_click():\n    say("Hello!")\n    jump()\n'

    def coded_on_stall(self):
        key = self.make(self.mia, "home")["item"]["key"]
        self.assertTrue(server.made_code_save(self.mia, {"key": key, "code": self.CODE})["ok"])
        self.assertTrue(self.do(self.mia, "sell", item=key, price=5)["ok"])
        return key

    def try_it(self, sale, clicks=1):
        return server.pixel_post("/pixel/market/try", {"id": self.ben["id"], "sale": sale, "clicks": clicks})

    def test_the_stall_says_it_has_code(self):
        self.coded_on_stall()
        self.selling(self.mia, "snack")
        things = self.do(self.ben, "list")["stalls"][0]["things"]
        self.assertEqual(sorted((t["kind"], t["coded"]) for t in things), [("home", True), ("snack", False)])

    def test_trying_it_plays_its_code_and_costs_nothing(self):
        key = self.coded_on_stall()
        coins = server.pixel_entry(self.ben)["coins"]
        out = self.try_it(self.sale_id(self.mia, key))
        self.assertFalse(out.get("error"), out)
        self.assertIn({"do": "say", "text": "Hello!"}, [{k: s[k] for k in ("do", "text") if k in s} for s in out["steps"] if s.get("do") == "say"])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins)
        self.assertEqual(server.made_any(server.pixel_entry(self.mia), key).get("clicks", 0), 0)

    def test_only_a_coded_thing_on_a_stall(self):
        snack = self.selling(self.mia, "snack")
        self.assertEqual(self.try_it(self.sale_id(self.mia, snack))["error"], "bad")
        self.assertEqual(self.try_it("sl:nope")["error"], "bad")
        key = self.coded_on_stall()
        for clicks in (None, "1", True):
            self.assertEqual(self.try_it(self.sale_id(self.mia, key), clicks)["error"], "bad", clicks)

    def test_a_bought_thing_keeps_its_code(self):
        key = self.coded_on_stall()
        out = self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["item"]["code"], self.CODE)
        self.assertEqual(server.made_code(server.pixel_entry(self.ben), out["item"]["key"]), self.CODE)


if __name__ == "__main__":
    unittest.main()
