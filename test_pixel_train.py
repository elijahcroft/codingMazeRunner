"""🚂 The Code train: friends hop on and each gets a car behind the engine."""
import unittest
import unittest.mock

import server
from test_pixel_bolt import Base


class Train(Base):
    def setUp(self):
        super().setUp()
        self.cy = self.kid("Cy")
        server.pixel_room["here"][self.ana["id"]]["wear"]["ride"] = "codetrain"
        server.pixel_entry(self.ana)["wear"]["ride"] = "codetrain"

    def spot(self, p):
        return server.pixel_room["here"][p["id"]]

    def hop(self, p, driver=None):
        return self.do("hop", p, seat=self.seat(driver or self.ana))

    def test_friends_hop_on_and_ride_along(self):
        self.assertTrue(self.hop(self.ben)["ok"])
        self.assertTrue(self.hop(self.cy)["ok"])
        self.assertEqual(self.spot(self.ben)["rest"], f"train:{self.seat(self.ana)}")
        self.assertEqual(len(server.train_riders(self.spot(self.ana))), 2)
        self.do("walk", x=200, y=.4)
        self.assertEqual((self.spot(self.cy)["x"], self.spot(self.cy)["y"]), (200, .4))
        self.do("walk", self.ben, x=50, y=.5)          # a click on the ground gets you off
        self.assertIsNone(self.spot(self.ben)["rest"])
        self.assertEqual(len(server.train_riders(self.spot(self.ana))), 1)

    def test_only_a_train_can_be_hopped_on_and_it_fills_up(self):
        self.assertIn("isn't driving", self.hop(self.ana, self.ben)["error"])
        with unittest.mock.patch.object(server, "TRAIN_CARS", 1):
            self.assertTrue(self.hop(self.ben)["ok"])
            self.assertIn("full", self.hop(self.cy)["error"])

    def test_everyone_gets_off_when_the_train_goes(self):
        self.hop(self.ben)
        self.assertTrue(self.do("wear", slot="ride", item=None)["ok"])
        self.assertIsNone(self.spot(self.ben)["rest"])
        self.hop(self.cy)       # not a train any more
        self.assertIsNone(self.spot(self.cy)["rest"])

    def test_leaving_drops_the_riders(self):
        self.hop(self.ben)
        server.room_leave(self.ana["id"])
        self.assertIsNone(self.spot(self.ben)["rest"])


if __name__ == "__main__":
    unittest.main()
