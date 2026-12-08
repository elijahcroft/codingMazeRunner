"""🖼️ A grid of colour numbers in a student's code comes back as a picture to show."""
import unittest

import pixel


class GridPicture(unittest.TestCase):
    def test_grid_world_missions_show_theirs(self):
        lv = pixel.LEVEL_BY_KEY["gr1"]
        pic = pixel.run_level(lv, lv["reference"], pixel.PIP)["grid_pic"]
        self.assertEqual((pic["name"], pic["rows"]), ("grid", [[1, 0, 1], [0, 1, 0]]))
        self.assertEqual(len(pic["ink"]), 10)

    def test_only_rows_of_colour_numbers(self):
        pic = lambda code: pixel.grid_picture(pixel.perform(code)["report"].values)
        self.assertEqual(pic("face = [[0, 5, 5, 0], [5, 1, 1, 5]]")["name"], "face")
        for code in ("g = [[1, 2], [3]]",                 # rows of different lengths
                     "g = [[1, 2], [3, 10]]",             # 10 isn't a colour
                     "g = [[0, 0], [0, 0]]",              # nothing to see
                     'g = [["cat", "dog"], ["a", "b"]]',
                     "g = [[1, 2]]",                      # one row is a line, not a picture
                     "g = [[True, 1], [1, 1]]",
                     "g = [[1] * 30] * 3", "n = [1, 2, 3]"):
            with self.subTest(code=code):
                self.assertIsNone(pic(code))


if __name__ == "__main__":
    unittest.main()
