"""⚖️ The Court room in the Hang out: open from the start, a gavel to bang, a case board that
hands the same silly case to everyone, and court words to say."""
import unittest

import pixel
import server
from test_pixel_more_fun import Room


class Court(Room):
    def toy(self, p, name, x=None):
        left = server.hang_places().index(pixel.COURT) * pixel.PLACE_W
        self.clock += 2          # toys have a gap between them
        return server.room_do(p, {"what": "toy", "name": name, "x": left + (x or 100), "y": .2})

    def last(self):
        return server.pixel_room["events"][-1]

    def test_open_from_the_start_after_the_play_pretend_places(self):
        places = server.hang_places()
        self.assertEqual(places[places.index(pixel.DOCTOR) + 1], pixel.COURT)
        self.assertNotIn(pixel.COURT, pixel.HANG_WORLD)       # no gems or chests wait there
        self.assertTrue(server.room_do(self.mia, {"what": "go", "name": pixel.COURT})["ok"])

    def test_the_gavel(self):
        self.assertTrue(self.toy(self.mia, "gavel")["ok"])
        self.assertEqual((self.last()["kind"], self.last()["name"]), ("toy", "gavel"))
        self.assertNotIn("text", self.last())

    def test_the_case_board_hands_out_a_case(self):
        seen = set()
        for _ in range(40):
            self.assertTrue(self.toy(self.mia, "case")["ok"])
            seen.add(self.last()["text"])
        self.assertLessEqual(seen, set(pixel.COURT_CASES))
        self.assertGreater(len(seen), 1)

    def test_court_words_can_be_said(self):
        for text in pixel.ROOM_WORDS["Court"]:
            self.clock += 5
            self.assertTrue(server.room_do(self.mia, {"what": "say", "text": text})["ok"], text)

    def test_cases_are_short_enough_to_say(self):
        for case in pixel.COURT_CASES:
            self.assertLessEqual(len("📜 " + case), pixel.LIVE_WORDS_MAX, case)


if __name__ == "__main__":
    unittest.main()
