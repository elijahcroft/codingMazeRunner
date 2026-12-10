"""🐲 The Bug monster: the teacher lets it in, every mission, Your turn or Fix it is one hit from the whole
class, and when it falls every student who hit it gets the prize. One health bar, no names."""
import unittest
from unittest.mock import patch

import pixel
import server


class BugMonster(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed, server.pixel_online
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed", "pixel_online"), saved)])
        server.pixel_room = dict(server.room_empty(), open=False, words=False)
        server.players, server.pixel_feed, server.pixel_online = {}, [], {}
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)
        server.pixel_online_touch(p, "stage")
        return p

    def win(self, p, key):
        lv = pixel.LEVEL_BY_KEY[key]
        return server.pixel_record(p, key, lv["reference"], pixel.run_level(lv, lv["reference"], pixel.PIP))

    def test_hits_from_the_class_beat_it_and_helpers_are_paid(self):
        ana, ben, cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        self.assertIsNone(server.monster_view())
        out = server.pixel_teacher({"action": "monster", "do": "start"})
        self.assertEqual((out["monster"]["max"], out["monster"]["left"]), (9, 9))          # 3 for each student here
        keys = pixel.LEVEL_ORDER[:5]
        for key in keys:
            self.win(ana, key)
        self.assertEqual(server.monster_view(ana)["left"], 4)
        self.win(ana, keys[0])                                    # a mission done again is no hit
        self.assertEqual(server.monster_view(ana)["left"], 4)
        before = {p["id"]: server.pixel_entry(p)["coins"] for p in (ana, ben, cy)}
        for key in keys[:3]:
            self.win(ben, key)
        coins_before_last = server.pixel_entry(ana)["coins"]
        self.win(ben, keys[3])
        view = server.monster_view(ben)
        self.assertTrue(view["beaten"])
        self.assertEqual((view["left"], view["helpers"], view["mine"]), (0, 2, 4))
        self.assertEqual(server.pixel_entry(ana)["coins"], coins_before_last + server.MONSTER_PRIZE)
        self.assertEqual(server.pixel_entry(cy)["coins"], before[cy["id"]])         # no hit, no prize
        self.assertEqual(server.pixel_entry(cy).get("tickets", 0), 0)
        self.assertGreaterEqual(server.pixel_entry(ana)["tickets"], 1)             # 🎟️ a golden ticket too
        self.win(ben, keys[4])                                    # a beaten monster takes no more hits
        self.assertEqual(server.monster_view()["left"], 0)
        self.assertNotIn("name", str(server.monster_view()))

    def test_the_win_says_how_many_to_go(self):
        ana = self.kid("Ana")
        server.pixel_teacher({"action": "monster", "do": "start"})
        lv = pixel.LEVEL_BY_KEY[pixel.LEVEL_ORDER[0]]
        with patch.object(server, "monster_hit", wraps=server.monster_hit) as hit:
            self.win(ana, lv["key"])
        self.assertEqual(hit.call_args[0][1]["monster"], {"left": server.MONSTER_MIN - 1})

    def test_it_goes_away(self):
        self.kid("Ana")
        server.pixel_teacher({"action": "monster", "do": "start"})
        server.pixel_class["monster"]["day"] = "2000-01-01"      # yesterday's monster is gone
        self.assertIsNone(server.monster_view())
        server.pixel_teacher({"action": "monster", "do": "start"})
        self.assertIsNone(server.pixel_teacher({"action": "monster", "do": "end"})["monster"])
        self.assertIn("error", server.pixel_teacher({"action": "monster", "do": "boo"}))

    def test_the_pages_show_it(self):
        for name, words in (("pixel_show.html", ("paintMonster(over.monster)", 'id="monsterBar"')),
                            ("pixel_teacher.html", ('id="monsterStart"', 'action: "monster"')),
                            ("pixel_page.js", ("monsterWin(r)", "function monsterNews")), ("pixel_joy.js", ("monsterNews(o.monster)",))):
            with open(name, encoding="utf-8") as f:
                page = f.read()
            for word in words:
                self.assertIn(word, page)


if __name__ == "__main__":
    unittest.main()
