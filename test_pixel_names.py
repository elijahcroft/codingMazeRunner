"""🏷️ Kids name their paintings and the things they make, and rename them later; 🛍️ Market Street
and 🎨 Art Park give the class more stalls and more easels."""
import unittest

import pixel
import server
from test_pixel_made import Made
from test_pixel_market import Market
from test_pixel_museum import Museum


class PaintingNames(Museum):
    def test_a_typed_title(self):
        out = self.paint(self.mia, title="  My  dog Rex!  ")
        self.assertEqual(out["paintings"][0]["title"], "My dog Rex!")

    def test_an_idea_still_works(self):
        self.assertEqual(self.paint(self.mia, title=pixel.PAINT_TITLES[3])["paintings"][0]["title"], pixel.PAINT_TITLES[3])

    def test_no_name_or_a_rude_name(self):
        for title in ("", "   ", "🎨🎨", None, 5):
            self.assertIn("name first", self.paint(self.mia, title=title)["error"], title)
        for title in ("you suck", "sh1t"):
            self.assertIn("different name", self.paint(self.mia, title=title)["error"], title)
        self.assertEqual(server.pixel_entry(self.mia)["paintings"], [])

    def test_a_long_title_is_cut(self):
        title = self.paint(self.mia, title="A" * 50)["paintings"][0]["title"]
        self.assertEqual(len(title), pixel.MADE_NAME_MAX)

    def test_renaming_reaches_the_museum(self):
        self.open_museum()
        key = self.shown(self.mia)
        out = self.do(self.mia, "rename", key=key, title="Big sky")
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["paintings"][0]["title"], "Big sky")
        self.assertEqual(server.museum_wall()[0]["title"], "Big sky")

    def test_renaming_checks_the_name_and_the_owner(self):
        key = self.paint(self.mia)["key"]
        self.assertIn("different name", self.do(self.mia, "rename", key=key, title="stupid")["error"])
        self.assertEqual(self.do(self.ben, "rename", key=key, title="Mine now")["error"], "bad")
        self.assertEqual(server.pixel_entry(self.mia)["paintings"][0]["title"], "Sunset")

    def test_a_bought_copy_cant_be_renamed(self):
        self.open_museum()
        key = self.shown(self.mia)
        copy = self.do(self.ben, "buy", key=key)["key"]
        self.assertEqual(self.do(self.ben, "rename", key=copy, title="Ben's now")["error"], "bad")


class ThingNames(Made):
    def rename(self, p, item, name):
        return server.room_do(p, {"what": "rename", "item": item, "name": name})

    def test_renaming_a_thing_and_its_drawing(self):
        item = self.make(self.mia)["item"]
        out = self.rename(self.mia, item["key"], "Choco bomb")
        self.assertTrue(out["ok"], out)
        entry = server.pixel_entry(self.mia)
        self.assertEqual(server.made_any(entry, item["key"])["name"], "Choco bomb")
        self.assertEqual(server.design_of(entry, item["draw"])["name"], "Choco bomb")

    def test_renaming_a_kept_drawing(self):
        item = self.make(self.mia)["item"]
        self.assertTrue(self.rename(self.mia, item["draw"], "Choco bomb")["ok"])
        self.assertEqual(server.design_of(server.pixel_entry(self.mia), item["draw"])["name"], "Choco bomb")

    def test_bad_names_and_other_peoples_things(self):
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("Type a name", self.rename(self.mia, key, "  ")["error"])
        self.assertIn("different name", self.rename(self.mia, key, "dumb cake")["error"])
        self.assertEqual(self.rename(self.ben, key, "Mine")["error"], "bad")
        self.assertEqual(server.made_any(server.pixel_entry(self.mia), key)["name"], "Cake")


class MoreStalls(Market):
    def test_market_street_and_art_park_are_open_from_the_start(self):
        places = server.hang_places()
        self.assertEqual(places[places.index(pixel.MARKET):places.index(pixel.MARKET) + 3], [pixel.MARKET, pixel.STREET, pixel.ART_PARK])
        for place in (pixel.STREET, pixel.ART_PARK):
            self.assertNotIn(place, pixel.HANG_WORLD)

    def test_eight_stalls_stand_in_the_world(self):
        kids = [self.ben] + [self.kid(f"Kid{n}") for n in range(9)]
        for q in kids:
            server.pixel_entry(q)["coins"] = 100
        for q in kids:
            key = self.make(q)["item"]["key"]
            self.assertTrue(self.do(q, "sell", item=key, price=5).get("ok"))
        self.assertEqual(len(server.market_world()), pixel.MARKET_STALLS)
        self.assertEqual(len(self.do(self.mia, "list")["stalls"]), 10)

    def test_buying_on_market_street(self):
        key = self.selling(self.mia)
        sale = self.sale_id(self.mia, key)
        self.spot(self.ben)["x"] = server.hang_places().index(pixel.STREET) * pixel.PLACE_W + 100
        self.assertTrue(self.do(self.ben, "buy", sale=sale).get("ok"))

    def test_renaming_a_thing_on_a_stall_shows_there(self):
        key = self.selling(self.mia)
        server.room_do(self.mia, {"what": "rename", "item": key, "name": "Mega cake"})
        self.assertEqual(server.market_world()[0]["things"][0]["name"], "Mega cake")


if __name__ == "__main__":
    unittest.main()
