"""🌊 Under the sea, ⛄ Snowy hill and 🍭 Candy land left the Hang out on Dec 10 (ej swapped them for the
play-pretend places). The Bubble helmet is still a class party gift, and old saves keep working."""
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_more_fun import Room

GONE = ("snowy", "candy", "sea")


class Gone(unittest.TestCase):
    def test_they_are_in_no_list_of_places(self):
        for place in GONE:
            self.assertNotIn(place, pixel.HANG_WORLD)
            self.assertNotIn(place, pixel.CHEST_SPOTS)
            self.assertNotIn(place, pixel.CHEST_TIER)
            self.assertFalse([key for key in pixel.HANG_FINDS if key.startswith(place)])
            self.assertFalse([r for r in pixel.HANG_REWARDS if r["key"] == place])

    def test_the_bubble_helmet_is_still_a_class_gift(self):
        self.assertIn({"kind": "gift", "key": "bubblehelmet", "name": "Bubble helmet"}, pixel.HANG_REWARDS)
        self.assertTrue(pixel.GIFTS["bubblehelmet"].get("class"))
        self.assertEqual(pixel.HANG_REWARDS[-1], {"kind": "place", "key": "petpark", "name": "🐾 Pet Park"})


class OldSaves(Room):
    def test_a_class_that_had_filled_every_meter_still_has_a_world(self):
        server.hang_meter().update(level=23, museum=True)
        places = server.hang_places()
        for place in GONE:
            self.assertNotIn(place, places)
            self.assertEqual(server.room_do(self.mia, {"what": "go", "name": place})["error"], "bad")
        self.assertIn("space", places)
        self.assertIn("petpark", places)

    def test_gems_found_there_stay_in_the_save_but_are_not_counted(self):
        entry = server.pixel_entry(self.mia)
        entry["found"] = ["sea0", "candy1", "park0"]
        self.assertEqual(server.pixel_state(self.mia)["hang"]["found"], ["park0"])
        out = server.room_do(self.mia, {"what": "find", "key": "park1"})
        self.assertEqual(out["found"], 2)
        self.assertEqual(server.room_do(self.mia, {"what": "find", "key": "sea1"}).get("error"), "bad")
        self.assertIn("sea0", entry["found"])


if __name__ == "__main__":
    unittest.main()
