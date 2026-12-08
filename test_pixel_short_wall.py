"""⛳ Shortest code: the shortest different answers that still win, names only when the teacher shows them."""
import unittest
from unittest.mock import patch

import pixel
import server

KEY = "a3"


class ShortWall(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_class", {})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name, code, won=True):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["code"][KEY] = code
        if won:
            entry["solved"][KEY] = [True, False, False]
        return p

    def teacher(self, **data):
        return server.pixel_teacher(dict(key=server.ADMIN_KEY, action="short_wall", **data))

    def test_shortest_working_answers_first_without_names(self):
        ref = pixel.LEVEL_BY_KEY[KEY]["reference"]
        self.kid("Ana", ref.replace("right(5)", "right(2)\nright(3)"))     # works, one line longer
        self.kid("Ben", ref)
        self.kid("Cy", ref + "\n")                              # the same as Ben's: shown once
        self.kid("Dan", "jump()")                               # says it won once, but doesn't now
        self.kid("Eve", ref, won=False)
        self.assertIn(KEY, [m["key"] for m in server.short_wall_missions()])
        wall = self.teacher(do="start", mission=KEY)["short_wall"]
        self.assertEqual([a["lines"] for a in wall["answers"]], [pixel.code_lines(ref), pixel.code_lines(ref) + 1])
        self.assertEqual({a["name"] for a in wall["answers"]}, {""})
        names = [a["name"] for a in self.teacher(do="reveal")["short_wall"]["answers"]]
        self.assertEqual(names[1], "Ana")
        self.assertIsNone(self.teacher(do="end")["short_wall"])

    def test_needs_two_different_answers(self):
        self.kid("Ana", pixel.LEVEL_BY_KEY[KEY]["reference"])
        self.assertIn("error", self.teacher(do="start", mission=KEY))
        self.assertIn("error", self.teacher(do="start", mission="nope"))


if __name__ == "__main__":
    unittest.main()
