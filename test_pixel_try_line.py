"""🧪 Try a line: one line of Python on its own, answered straight away."""
import unittest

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

    def test_one_short_line_only(self):
        p = {"id": "id-Ana", "name": "Ana"}
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {p["id"]: p}
        server.pixel_entry(p)
        for line in ("", "   ", "jump()\njump()", "x" * 200, 5):
            self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": line}), {"error": "Type one line."})
        self.assertEqual(server.pixel_post("/pixel/tryline", {"id": p["id"], "line": "2 + 2"})["said"], "4")


if __name__ == "__main__":
    unittest.main()
