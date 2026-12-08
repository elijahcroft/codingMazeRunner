"""🧪 Try a line: one line of Python on its own, answered straight away."""
import unittest
from unittest.mock import patch

import pixel
import server


class TryLine(unittest.TestCase):
    def test_values_commands_and_mistakes(self):
        self.assertEqual(server.try_line('len("Luna")'), {"ok": True, "said": "4", "value": True})
        self.assertEqual(server.try_line("3 * 4")["said"], "12")
        self.assertEqual(server.try_line('say("hi")')["said"], "hi")
        self.assertEqual(server.try_line("jump()")["said"], "Your pal would: jump.")
        self.assertIn("works", server.try_line("n = 3")["said"])
        self.assertIn("can't be joined", server.try_line('"a" + 1')["error"])
        self.assertIn(":", server.try_line("for i in range(3):")["said"])

    def test_names_from_the_code_in_the_box(self):
        code = 'pets = ["cat", "dog"]\ncount = 0\nfor p in pets:\n    count += 1\n    jump()'
        self.assertEqual(server.try_line("count", code), {"ok": True, "said": "2", "value": True, "after": True})
        self.assertEqual(server.try_line("pets[1]", code)["said"], "dog")
        self.assertEqual(server.try_line("jump()", code)["said"], "Your pal would: jump.")     # a command is still a command
        self.assertIn("error", server.try_line("count", "jump("))                              # code with a bug: no names from it

    def test_one_short_line_only(self):
        p = {"id": "id-Ana", "name": "Ana"}
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {p["id"]: p}
        server.pixel_entry(p)
        for line in ("", "   ", "jump()\njump()", "x" * 200, 5):
            self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": line}), {"error": "Type one line."})
        self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": "2 + 2"})["said"], "4")
        self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": "n * 2", "code": "n = 5"})["said"], "10")
        self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": "2 + 2", "code": 7})["said"], "4")


class Ranges(unittest.TestCase):            # 🔢 what a range gives a for loop
    def test_the_numbers(self):
        said = lambda l: server.try_line(l).get("said")
        self.assertEqual(said("range(1, 4)"), "1, 2, 3   (a for loop visits these, one at a time)")
        self.assertTrue(said("list(range(3))").startswith("0, 1, 2 "))
        self.assertTrue(said("range(99)").startswith("0, 1, 2") and "19, …" in said("range(99)"))
        self.assertIn("No numbers", said("range(3, 1)"))
        self.assertIn("error", server.try_line("range(1, 4))"))

class LineShow(unittest.TestCase):          # 🧪 the teacher tries a line on the projector
    def setUp(self):
        saved = server.pixel_class
        self.addCleanup(lambda: setattr(server, "pixel_class", saved))
        server.pixel_class = {"open": 3}

    def show(self, **data):
        return server.pixel_teacher(dict(action="line_show", **data))

    def test_shows_the_line_and_its_answer_then_goes(self):
        clock = [1000.0]
        with patch.object(server.time, "time", lambda: clock[0]):
            self.assertEqual(self.show(line=' len("Luna") ')["line_show"], {"line": 'len("Luna")', "said": "4", "value": True})
            self.assertEqual(server.pixel_overview()["line_show"]["said"], "4")
            clock[0] += pixel.LINE_SHOW_FOR + 1
            self.assertIsNone(server.line_show_view())
            self.assertIn("error", self.show(line="x =")["line_show"])
            self.assertEqual(self.show(do="clear"), {"ok": True, "line_show": None})
            self.assertIsNone(server.line_show_view())

    def test_one_short_line_only(self):
        for bad in ("", "jump()\njump()", "x" * (pixel.TRY_LINE_MAX + 1)):
            self.assertIn("error", self.show(line=bad))
        self.assertNotIn("line_show", server.pixel_class)

if __name__ == "__main__":
    unittest.main()
