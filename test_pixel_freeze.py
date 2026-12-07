"""❄️ Freeze every student's screen, and 🕐 the hour in blocks: the teacher's switches."""
import os
import unittest

import server
import test_pixel


class Freeze(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def teacher(self, **data):
        return self.post("/pixel/teacher", dict(data, key=server.ADMIN_KEY))

    def test_freeze_and_unfreeze(self):
        self.addCleanup(server.pixel_freeze.update, on=False)
        self.assertEqual(self.get("/pixel/hush")["freeze"], False)
        self.assertTrue(self.teacher(action="freeze", on=True)["on"])
        self.assertEqual(self.get("/pixel/hush")["freeze"], True)
        self.assertTrue(self.teacher(action="overview")["freeze"])           # the teacher page shows it
        self.assertFalse(self.teacher(action="freeze", on=False)["on"])
        self.assertEqual(self.get("/pixel/hush")["freeze"], False)

    def test_only_the_teacher_can_freeze(self):
        self.addCleanup(server.pixel_freeze.update, on=False)
        self.post("/pixel/teacher", {"action": "freeze", "on": True, "key": "wrong"})
        self.assertEqual(self.get("/pixel/hush")["freeze"], False)

    def test_hour_blocks_stay_on(self):
        self.addCleanup(server.pixel_class.pop, "blocks_on", None)
        self.assertEqual(self.get("/pixel/hush")["blocks"], False)
        self.assertTrue(self.teacher(action="blocks", on=True)["ok"])
        self.assertEqual(self.get("/pixel/hush")["blocks"], True)
        self.assertTrue(server.pixel_class["blocks_on"])        # kept with the class, so a restart keeps it
        self.teacher(action="blocks", on=False)
        self.assertEqual(self.get("/pixel/hush")["blocks"], False)

    def test_the_pages_have_it(self):
        here = os.path.dirname(os.path.abspath(__file__))
        for name, bits in (("pixel_timer.js", ["freezeCover", "/pixel/hush", "hourBlocks"]),
                           ("pixel_teacher.html", ['id="freezeBtn"', 'id="blocksBtn"'])):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                text = f.read()
            for bit in bits:
                self.assertIn(bit, text, name)


if __name__ == "__main__":
    unittest.main()
