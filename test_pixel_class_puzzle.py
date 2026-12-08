"""🧩 Class puzzle: one mission's lines shuffled on the projector; everyone picks the next line."""
import unittest
from unittest.mock import patch

import pixel
import server


class ClassPuzzle(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_class", {"open": 3})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        self.kids = []
        for n in ("Ana", "Ben", "Cy"):
            p = {"id": "id-" + n, "name": n}
            server.players[p["id"]] = p
            server.pixel_entry(p)
            self.kids.append(p)

    def teacher(self, **data):
        return server.pixel_teacher(dict(action="class_puzzle", **data))

    def vote(self, p, pick, view=None):
        view = view or server.class_puzzle_view()
        return server.pixel_post("/pixel/cpvote", {"id": p["id"], "cid": view["cid"], "round": view["round"], "pick": pick})

    def index_of(self, text):
        return next(t["i"] for t in server.class_puzzle_view()["tiles"] if t["text"] == text)

    def test_the_class_puts_bounce_in_order(self):
        out = self.teacher(do="start", mission="b1")["class_puzzle"]
        self.assertEqual((out["name"], out["placed"], out["done"]), ("Bounce!", [], False))
        self.assertEqual({t["text"] for t in out["tiles"]}, {"for i in range(5):", "jump()"})
        self.assertEqual(self.teacher(do="place"), {"error": "Nobody has picked yet."})
        jump, loop = self.index_of("jump()"), self.index_of("for i in range(5):")
        self.vote(self.kids[0], jump)
        self.vote(self.kids[1], jump)
        self.assertEqual(self.vote(self.kids[2], loop)["class_puzzle"]["mine"], loop)
        view = server.pixel_overview()["class_puzzle"]
        self.assertEqual({t["text"]: t["votes"] for t in view["tiles"]}, {"jump()": 2, "for i in range(5):": 1})
        self.assertNotIn("Ana", str(server.class_puzzle_view()))             # the projector: counts, no names
        out = self.teacher(do="place")
        self.assertFalse(out["right"])
        self.assertEqual((out["class_puzzle"]["wrong"], out["class_puzzle"]["round"], out["class_puzzle"]["voted"]), ("jump()", 2, 0))
        self.assertIn("error", self.vote(self.kids[0], loop, view))          # last round's vote is over
        self.vote(self.kids[0], loop)
        out = self.teacher(do="place")["class_puzzle"]
        self.assertEqual((out["placed"], out["wrong"]), (["for i in range(5):"], ""))
        self.vote(self.kids[1], self.index_of("jump()"))
        out = self.teacher(do="place")["class_puzzle"]
        self.assertEqual((out["placed"], out["done"]), (["for i in range(5):", "    jump()"], True))

    def test_lines_that_read_the_same_both_count(self):
        server.pixel_class["class_puzzle"] = {"cid": "c", "key": "b1", "lines": ["say(1)", "jump()", "jump()"], "order": [2, 0, 1],
                                              "n": 1, "votes": {"id-Ana": 2}, "round": 3, "wrong": "", "at": server.time.time()}
        self.assertTrue(self.teacher(do="place")["right"])
        self.assertEqual(server.class_puzzle_view()["placed"], ["say(1)", "jump()"])

    def test_bad_starts_and_ends(self):
        self.assertIn("error", self.teacher(do="start", mission="nope"))
        with patch.dict(pixel.LEVEL_BY_KEY, {"zz": {"key": "zz", "name": "One", "job": "Jump.", "reference": "jump()\n"}}):
            self.assertIn("error", self.teacher(do="start", mission="zz"))           # one line: nothing to put in order
        self.teacher(do="start", mission="b1")
        self.assertEqual(server.hush_view()["class_puzzle"][1], 1)
        self.assertIn("error", self.vote(self.kids[0], 99))
        self.assertIn("error", self.vote(self.kids[0], True))
        with patch.object(server.time, "time", lambda: server.pixel_class["class_puzzle"]["at"] + pixel.CLASS_PUZZLE_FOR + 1):
            self.assertIsNone(server.class_puzzle_view())
        self.teacher(do="start", mission="b1")
        self.teacher(do="end")
        self.assertIsNone(server.hush_view()["class_puzzle"])


if __name__ == "__main__":
    unittest.main()
