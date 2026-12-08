"""📒 A seller's sales book and the 🏷️ Sold today! ribbon; 🌟 the Museum's theme of the week."""
import unittest

import server
from test_pixel_market import Market
from test_pixel_museum import Museum


class SalesBook(Market):
    def test_a_sale_goes_in_the_book_and_on_the_stall(self):
        key = self.selling(self.mia, price=20)
        self.assertFalse(server.sold_today(server.pixel_entry(self.mia)))
        self.assertTrue(self.do(self.ben, "buy", sale=self.sale_id(self.mia, key))["ok"])
        sales = server.pixel_entry(self.mia)["sales"]
        self.assertEqual([(s["what"], s["coins"], s["to"], s["where"]) for s in sales], [("Cake", 20, "Ben", "market")])
        self.assertTrue(server.sold_today(server.pixel_entry(self.mia)))
        stall = next(s for s in server.market_world() if s and s["by"] == "Mia")
        self.assertTrue(stall["sold_today"])
        look = server.room_view(self.mia, 0)
        self.assertEqual((look["sales_n"], look["sales_coins"]), (1, 20))


class Theme(Museum):
    def setUp(self):
        super().setUp()
        self.open_museum()
        self.addCleanup(lambda: server.pixel_class.pop("museum_theme", None))

    def teacher(self, text):
        return server.pixel_teacher({"key": server.ADMIN_KEY, "action": "museum_theme", "text": text})

    def test_one_painting_each_for_the_theme_and_it_goes_up_first(self):
        old = self.shown(self.mia)
        self.shown(self.ben)
        self.assertIn("no Museum theme", self.do(self.mia, "theme", key=old)["error"])
        self.assertEqual(self.teacher("  Under   the sea "), {"ok": True, "theme": "Under the sea"})
        self.assertEqual(server.paint_kit()["theme"], "Under the sea")
        fresh = self.shown(self.mia)
        self.assertTrue(self.do(self.mia, "theme", key=old)["ok"])
        wall = server.museum_wall()
        self.assertEqual((wall[0]["key"], wall[0]["theme"]), (old, True))   # the theme one, in place of Mia's newest
        self.assertNotIn(fresh, [w["key"] for w in wall])
        self.assertTrue(self.do(self.mia, "theme", key=fresh)["ok"])      # one each: it moves
        mine = {r["key"]: r["theme"] for r in server.paintings_out(self.mia)}
        self.assertEqual(mine, {old: False, fresh: True})
        self.assertEqual(self.teacher(""), {"ok": True, "theme": ""})
        self.assertFalse(any(w["theme"] for w in server.museum_wall()))

    def test_a_painting_out_of_the_museum_cant_be_for_it(self):
        self.teacher("Animals")
        key = self.paint(self.mia)["key"]
        self.assertIn("Museum first", self.do(self.mia, "theme", key=key)["error"])


if __name__ == "__main__":
    unittest.main()
