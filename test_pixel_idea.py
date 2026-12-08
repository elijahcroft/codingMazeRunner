"""📅 Today's idea: the teacher picks one chapter; the projector shows it big with an example,
and every student's Missions map marks that chapter."""
import unittest
from pathlib import Path
from unittest.mock import patch

import pixel
import server

HERE = Path(__file__).parent


class TodaysIdea(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed, dict(server.pixel_lesson)
        def undo():
            for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved[:4]):
                setattr(server, k, v)
            server.pixel_lesson.clear()
            server.pixel_lesson.update(saved[4])
        self.addCleanup(undo)
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def idea(self, chapter):
        return server.pixel_teacher({"action": "idea", "chapter": chapter})

    def test_the_projector_gets_the_chapter_in_kid_words_with_an_example(self):
        self.assertTrue(self.idea("b")["ok"])
        card = server.pixel_lesson["lesson"]
        self.assertEqual(card["kind"], "idea")
        self.assertEqual(card["name"], "Again! Again!")
        self.assertEqual(card["learn"], pixel.CHAPTER_LEARN["b"])
        self.assertIn("for i in range", card["code"])

    def test_students_see_it_on_their_map_until_it_is_cleared(self):
        p = {"id": "id-Ana", "name": "Ana"}
        server.players[p["id"]] = p
        server.pixel_entry(p)
        self.idea("gr")
        self.assertEqual(server.pixel_state(p)["idea"], "gr")
        self.assertTrue(self.idea("")["ok"])
        self.assertIsNone(server.pixel_state(p)["idea"])

    def test_a_chapter_that_is_not_there_is_refused(self):
        self.assertIn("error", self.idea("nope"))
        self.assertIn("error", self.idea(5))

    def test_every_chapter_has_a_short_example(self):
        for ch in pixel.CHAPTERS:
            with self.subTest(chapter=ch["key"]):
                code = pixel.idea_example(ch["key"])
                self.assertTrue(code.strip())
                self.assertLessEqual(code.count("\n"), 5)

    def test_the_pages_show_it(self):
        self.assertIn('data.kind === "idea"', (HERE / "pixel_show.html").read_text(encoding="utf-8"))
        self.assertIn('action: "idea"', (HERE / "pixel_teacher.html").read_text(encoding="utf-8"))
        self.assertIn("Today's idea", (HERE / "pixel_page.js").read_text(encoding="utf-8"))


class Certificates(TodaysIdea):
    """🎓 End of term: the teacher prints a certificate per student from the class rows."""

    def test_a_chapter_counts_when_all_its_missions_have_a_star(self):
        p = {"id": "id-Ana", "name": "Ana"}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        for k in ("a1", "a2", "a3", "h1"):
            entry["solved"][k] = [True, False, False]
        self.assertEqual(server.chapters_done(entry), ["a"])
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertEqual((row["chapters_done"], row["missions_done"]), (["a"], 4))

    def test_the_teacher_page_prints_them(self):
        page = (HERE / "pixel_teacher.html").read_text(encoding="utf-8")
        self.assertIn('id="certs"', page)
        self.assertIn("Coding Certificate", page)
        self.assertIn('"py": pixel.CHAPTER_PY', (HERE / "server.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
