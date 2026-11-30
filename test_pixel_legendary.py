"""👑 Legendary: the dearest thing of every kind in the Shop, for saving up a long time.
Walls and floors that move, and the class hears when someone gets one."""
import re
import unittest
from unittest.mock import patch

import pixel
import pixel_items
import server
from test_pixel_fun import Fun
from test_pixel_more_fun import Room


def legends(group):
    return {key: item for key, item in group.items() if item.get("legend")}


# Every kind in the Shop, as {key: item}. Pets' eggs and collars have their own shops.
KINDS = {
    "hats": {k: g for k, g in pixel.GIFTS.items() if g["slot"] == "hat"},
    "faces": {k: g for k, g in pixel.GIFTS.items() if g["slot"] == "face"},
    "sparkles": {k: g for k, g in pixel.GIFTS.items() if g["slot"] == "sparkle"},
    "rides": {k: g for k, g in pixel.GIFTS.items() if g["slot"] == "ride"},
    "backs": {k: g for k, g in pixel.GIFTS.items() if g["slot"] == "back"},
    "furniture": pixel.FURNITURE, "walls": pixel.HOME_WALLS, "floors": pixel.HOME_FLOORS,
    "rooms": pixel.HOME_ROOMS, "eggs": pixel.EGGS, "collars": pixel.PET_COLLARS,
}


def read(name):
    with open(name, encoding="utf-8") as f:
        return f.read()


class Catalogue(unittest.TestCase):
    def test_every_kind_has_legendary_things_dearer_than_the_rest(self):
        for kind, group in KINDS.items():
            top = legends(group)
            self.assertTrue(top, kind)
            rest = [item.get("price", 0) for item in group.values() if not item.get("legend")]
            self.assertGreater(min(item["price"] for item in top.values()), max(rest), kind)

    def test_they_get_dearer_and_the_dearest_is_a_long_save(self):
        prices = sorted(item["price"] for group in KINDS.values() for item in legends(group).values())
        self.assertGreaterEqual(prices[-1], 2000)
        for kind in ("walls", "floors", "rides", "backs", "furniture"):
            mine = [item["price"] for item in legends(KINDS[kind]).values()]
            self.assertEqual(len(mine), len(set(mine)), kind)      # a ladder: no two the same

    def test_they_are_only_bought(self):
        for group in KINDS.values():
            for key, item in legends(group).items():
                self.assertFalse({"level", "goal", "prize", "set_prize", "dream"} & set(item), key)
                self.assertNotIn(key, pixel.BOX_GIFTS)

    def test_the_shop_has_them_with_the_mark(self):
        for kind in ("hats", "faces", "sparkles", "rides", "backs", "furniture", "walls", "floors", "rooms"):
            for key in legends(KINDS[kind]):
                self.assertTrue(pixel.SHOP[key]["legend"], key)

    def test_every_one_is_drawn(self):
        items, hang, stage, pets = read("pixel_items.js"), read("pixel_hangout.js"), read("pixel_stage.js"), read("pixel_pets.js")
        for key in legends(KINDS["hats"]) | legends(KINDS["faces"]):
            self.assertIn(f"\n    {key}: [", items)
        for key in legends(KINDS["sparkles"]):
            self.assertRegex(items, rf"\b{key}: \[\"#")
        for key in legends(KINDS["furniture"]):
            self.assertIn(f"\n    {key}(g, x, y, p = 0)", items)
        for key in legends(KINDS["rooms"]):
            self.assertRegex(hang, rf"\n    {key}\(g\)")
        for key, pet in pixel.PETS.items():
            if pet["egg"] == "legend":
                self.assertIn(f'"{key}":{{"rows":', stage)
        for key in legends(KINDS["collars"]):
            self.assertRegex(stage, rf"\b{key}: \[\"#")
            self.assertIn(f".collar-{key} ", read("pixel.html"))
        self.assertIn("legend: [", pets)

    def test_the_walls_and_floors_that_move_are_the_same_list_on_both_sides(self):
        js = read("pixel_items.js")
        live = re.findall(r'"(\w+)"', re.search(r"const LIVE = \[(.*?)\];", js, re.S).group(1))
        self.assertEqual(sorted(live), sorted(pixel_items.LIVE_LOOKS))
        for key in live:
            args = "g, W, top, at, down, p = 0" if key.startswith("w_") else "g, W, top, H, at, down, p = 0"
            self.assertIn(f"\n    {key}({args})", js)
        for key in legends(pixel.HOME_WALLS) | legends(pixel.HOME_FLOORS):
            self.assertIn(key, live)
        for room in legends(pixel.HOME_ROOMS).values():
            self.assertIn(room["wall"], live)

    def test_only_the_legend_egg_has_the_legend_pets(self):
        mine = [k for k, pet in pixel.PETS.items() if pet["egg"] == "legend"]
        self.assertGreaterEqual(len(mine), 3)
        self.assertGreater(pixel.EGGS["legend"]["price"], pixel.EGGS["golden"]["price"])


class Buying(Fun):
    def build(self, p, key):
        self.entry(p)["coins"] += pixel.HOME_ROOMS[key]["price"]
        return self.do(p, "buy", key=key)

    def buy(self, p, key):
        self.entry(p)["coins"] += pixel.SHOP[key]["price"]
        return self.do(p, "buy", key=key)

    def test_buying_one_tells_the_class(self):
        self.assertTrue(self.buy(self.mia, "w_galaxylive")["ok"])
        self.assertIn("👑 Mia got the LEGENDARY Living galaxy!", [f["text"] for f in server.pixel_feed])

    def test_too_dear_is_too_dear(self):
        self.entry(self.mia)["coins"] = pixel.SHOP["wishstar"]["price"] - 1
        self.assertIn("1 more coins", self.do(self.mia, "buy", key="wishstar")["error"])
        self.assertEqual(server.pixel_feed, [])

    def test_a_legendary_room_comes_with_its_moving_walls(self):
        self.assertTrue(self.build(self.mia, "r_throne")["ok"])
        self.assertIn("w_throne", self.entry(self.mia)["stuff"])
        self.assertIn("error", self.build(self.mia, "r_lair"))       # underground: the Basement first
        self.assertTrue(self.build(self.mia, "r_basement")["ok"])
        self.assertTrue(self.build(self.mia, "r_lair")["ok"])

    def test_a_moving_wall_goes_up_like_any_other(self):
        self.do(self.mia, "home")
        self.assertTrue(self.buy(self.mia, "w_fireflies")["ok"])
        self.assertTrue(self.buy(self.mia, "f_koi")["ok"])
        self.assertTrue(self.do(self.mia, "look", key="w_fireflies", room=0)["ok"])
        self.assertTrue(self.do(self.mia, "look", key="f_koi", room=0)["ok"])
        home = self.view(self.mia)["home"]
        self.assertEqual((home["rooms"][0]["wall"], home["rooms"][0]["floor"]), ("w_fireflies", "f_koi"))


class LegendPets(Room):
    def setUp(self):
        super().setUp()
        shiny = patch.object(server.random, "randrange", return_value=1)       # no shiny pets
        shiny.start()
        self.addCleanup(shiny.stop)

    def pet(self, p, **data):
        return server.room_do(p, dict(data, what="pet"))

    def hatch(self, p, egg=0):
        for _ in range(pixel.PET_WARM):
            self.pet(p, do="warm", egg=egg)

    def test_the_legend_egg_hatches_a_legend_pet_and_tells_the_class(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = pixel.EGGS["legend"]["price"]
        self.assertTrue(self.pet(self.mia, do="buy", egg="legend")["ok"])
        self.assertEqual(entry["coins"], 0)
        self.assertIn("👑 Mia got the LEGENDARY Legend egg!", [f["text"] for f in server.pixel_feed])
        self.hatch(self.mia, egg=1)
        self.assertEqual(pixel.PETS[entry["pets"][-1]["kind"]]["egg"], "legend")

    def test_a_legend_collar_tells_the_class_once(self):
        entry = server.pixel_entry(self.mia)
        self.hatch(self.mia)
        entry["coins"] = pixel.PET_COLLARS["galaxy"]["price"]
        self.assertTrue(self.pet(self.mia, do="collar", pet=0, collar="galaxy")["ok"])
        self.assertTrue(self.pet(self.mia, do="collar", pet=0, collar="galaxy")["ok"])     # on again: no second buy
        self.assertEqual([f["text"] for f in server.pixel_feed].count("👑 Mia got the LEGENDARY Galaxy collar!"), 1)


if __name__ == "__main__":
    unittest.main()
