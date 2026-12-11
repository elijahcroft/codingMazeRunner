"""The Hang out's deeper ground (Nov 2026): the server and the pages agree on it, and
things saved before it keep their spot on the screen."""

import os
import re
import unittest

import pixel
import server

HERE = os.path.dirname(os.path.abspath(__file__))


def source(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class DeeperGround(unittest.TestCase):
    def setUp(self):
        self.saved = server.pixel_class, server.players
        server.pixel_class = {"placed": [{"id": 1, "y": .5}]}
        server.players = {"p0": {"pixel": {"home": {"items": [{"id": 1, "y": 0}], "art": [{"id": 2, "y": 1}],
                                                      "rooms": [{"items": [{"id": 3, "y": .25}], "art": []}]}}}}

    def tearDown(self):
        server.pixel_class, server.players = self.saved

    def test_old_saves_move_once_to_the_same_spot_on_the_screen(self):
        server.pixel_deeper_ground({})
        home = server.players["p0"]["pixel"]["home"]
        screen = lambda y: 104 + 66 * y          # pixel_stage.js GROUND_TOP and GROUND_DEEP
        self.assertAlmostEqual(screen(server.pixel_class["placed"][0]["y"]), 128 + 42 * .5, delta=.5)
        self.assertAlmostEqual(screen(home["items"][0]["y"]), 128, delta=.5)
        self.assertAlmostEqual(screen(home["art"][0]["y"]), 170, delta=.5)
        self.assertAlmostEqual(screen(home["rooms"][0]["items"][0]["y"]), 128 + 42 * .25, delta=.5)
        before = home["items"][0]["y"]
        server.pixel_deeper_ground({"deep66": True})          # a save from after the change is left alone
        self.assertEqual(home["items"][0]["y"], before)

    def test_a_new_class_never_moves_things(self):
        self.assertIn('pixel_class = {"open": 0, "deep66": True, "world_dec10": True}', source("server.py"))     # it starts done, so its saves say so

    def test_drawings_put_out_move_once_with_their_place(self):
        """Dec 10: three places left and three came in before the Court room, so places after the Night moved."""
        saved = {"hang": {"level": 4, "points": 0}}          # the old world: park wedding beach night snowy candy market street artpark court funpark
        server.pixel_class = {"hang": dict(saved["hang"]), "placed": [{"x": 1205, "y": .5}, {"x": 4 * 320 + 30, "y": .5}, {"x": 6 * 320 + 40, "y": .5},
                                                                      {"x": 9 * 320 + 50, "y": .5}, {"x": 10 * 320 + 60, "y": .5}]}
        server.pixel_world_moved(saved)
        places = server.hang_places()
        where = [(places[int(row["x"] // 320)], row["x"] % 320) for row in server.pixel_class["placed"]]
        self.assertEqual(where, [("night", 245), ("park", 30), ("market", 40), ("court", 50), ("funpark", 60)])
        before = [row["x"] for row in server.pixel_class["placed"]]
        server.pixel_world_moved({"world_dec10": True})
        self.assertEqual([row["x"] for row in server.pixel_class["placed"]], before)
        self.assertTrue(server.pixel_class["world_dec10"])


class Agree(unittest.TestCase):
    def test_the_server_and_the_stage_have_the_same_ground(self):
        stage = source("pixel_stage.js")
        self.assertIn(f"GROUND_DEEP = {pixel.GROUND_DEEP}", stage)

    def test_the_house_plan_numbers_match(self):
        hang = source("pixel_hangout.js")
        self.assertIn(f"HOUSE_W = {pixel.HOUSE_W}, STAIRS_X = [{pixel.STAIRS_X[0]}, {pixel.STAIRS_X[1]}]", hang)

    def test_every_place_has_its_layers(self):
        hang = source("pixel_hangout.js")
        for place in pixel.HANG_WORLD + (pixel.VILLAGE,):
            body = re.search(rf"\n    {place}: {{\n(.*?)\n    }},\n", hang, re.S)
            self.assertIsNotNone(body, place)
            for layer in ("back(g)", "floor(g)", "props: [", "front: {"):
                self.assertIn(layer, body.group(1), f"{place} has no {layer}")


if __name__ == "__main__":
    unittest.main()
