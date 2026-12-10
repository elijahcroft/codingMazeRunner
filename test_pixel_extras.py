"""✨ Extras: the little-used buttons stay hidden until the teacher's switch is on,
or the student has used them before. Nothing is deleted."""
import unittest
from unittest.mock import patch

import pixel
import pixel_extras
import server


class Extras(unittest.TestCase):
    def setUp(self):
        saved, klass = server.players, dict(server.pixel_class)
        self.addCleanup(lambda: setattr(server, "players", saved))
        self.addCleanup(lambda: (server.pixel_class.clear(), server.pixel_class.update(klass)))
        server.players = {}
        server.pixel_class.pop("extras_on", None)
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)

    def test_off_by_default_hides_all_five(self):
        self.assertEqual(server.extras_of(self.entry), dict.fromkeys(pixel_extras.EXTRAS, False))
        self.assertEqual(server.pixel_state(self.p)["extras"], dict.fromkeys(pixel_extras.EXTRAS, False))

    def test_teacher_switch_shows_all_and_is_kept(self):
        self.assertFalse(server.pixel_overview()["extras_on"])
        self.assertEqual(server.pixel_teacher({"action": "extras", "on": True}), {"ok": True})
        self.assertTrue(server.pixel_overview()["extras_on"])
        self.assertEqual(server.extras_of(self.entry), dict.fromkeys(pixel_extras.EXTRAS, True))
        server.pixel_teacher({"action": "extras", "on": False})
        self.assertFalse(any(server.extras_of(self.entry).values()))

    def test_a_student_keeps_what_they_used(self):
        for name, key, value in (("toy", "toy_code", {"drum": "x"}), ("show_off", "show_offs", ["hello"]),
                                 ("fewer", "fewer", {"m1": "done"}), ("free", "free_runs", 2), ("try", "tried_line", True)):
            entry = dict(self.entry, **{key: value})
            view = server.extras_of(entry)
            self.assertTrue(view[name], name)
            self.assertEqual(sum(view.values()), 1, name)

    def test_only_asked_for_fewer_lines_is_not_using_it(self):
        self.entry["fewer"] = {"m1": "asked"}
        self.assertFalse(server.extras_of(self.entry)["fewer"])

    def test_free_stage_shows_once_every_mission_is_done(self):
        self.entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:-1]}
        self.assertFalse(server.extras_of(self.entry)["free"])
        self.entry["solved"][pixel.LEVEL_ORDER[-1]] = [True, False, False]
        view = server.extras_of(self.entry)
        self.assertTrue(view["free"])
        self.assertFalse(view["show_off"])

    def test_try_a_line_still_answers_and_is_remembered(self):
        out = server.pixel_post("/pixel/tryline", {"id": self.p["id"], "line": "3 * 4", "code": ""})
        self.assertEqual(out["said"], "12")
        self.assertTrue(server.extras_of(self.entry)["try"])

    def test_fewer_lines_is_not_asked_when_hidden(self):
        with patch.object(server, "pixel_is_open", lambda entry, key: True):
            for lv in pixel.LEVELS:
                code = lv["reference"].rstrip() + "\nwave()"
                out = pixel.run_level(lv, code, pixel.PIP)
                if not out["error"] and out["stars"][0] and "wave" in pixel.commands_for(lv["key"]):
                    break
            at = pixel.LEVEL_ORDER.index(lv["key"])
            self.entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:at]}
            rewards = server.pixel_post("/pixel/run", {"id": self.p["id"], "level": lv["key"], "code": code})["rewards"]
        self.assertNotIn("fewer", rewards)
        self.assertNotIn(lv["key"], self.entry.get("fewer", {}))


class ExtrasPages(unittest.TestCase):
    def read(self, name):
        with open(name, encoding="utf-8") as f:
            return f.read()

    def test_student_page_hooks(self):
        html, page = self.read("pixel.html"), self.read("pixel_page.js")
        self.assertIn('<script src="/pixel/extras.js"></script>', html)
        self.assertLess(html.index("/pixel/extras.js"), html.index("/pixel/page.js"))
        self.assertIn("body.no-extra-try #tryOpen", html)
        self.assertIn("extrasPaint();", page)
        self.assertIn('extraOn("free")', page)
        self.assertIn('extraOn("show_off")', page)
        self.assertIn('extraOn("toy")', self.read("pixel_power.js"))
        self.assertIn("function extraOn(", self.read("pixel_extras.js"))
        self.assertIn("/pixel/extras.js", server.PAGES)

    def test_teacher_switch_is_on_the_page(self):
        html = self.read("pixel_teacher.html")
        self.assertIn('id="extrasOn"', html)
        self.assertIn('action: "extras"', html)
        self.assertIn("✨ Extras", html)


if __name__ == "__main__":
    unittest.main()
