"""🗺️ The Missions map (what each chapter teaches and wins, where friends are) and 🏗️ Show it off builds."""
import unittest
from unittest.mock import patch

import pixel
import server


class TheMap(unittest.TestCase):
    """🗺️ The Missions map: what each chapter teaches and wins, and where friends are."""
    def setUp(self):
        saved = server.players
        self.addCleanup(lambda: setattr(server, "players", saved))
        server.players = {}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)

    def kid(self, name, at=None, **more):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        if at:
            entry["solved"] = {"a1": [True, False, False]}
            entry["reached"] = at
        entry.update(more)
        return p

    def test_every_chapter_says_what_it_teaches(self):
        self.assertEqual(set(pixel.CHAPTER_LEARN), {ch["key"] for ch in pixel.CHAPTERS})
        chapters = server.pixel_state(self.kid("Ana"))["chapters"]
        self.assertEqual([ch["key"] for ch in chapters if ch["arcade"]], ["x"])      # 🕹️ ARCADE_WON_AT
        self.assertEqual(chapters[-1]["egg"], "golden")
        self.assertTrue(all(ch["learn"] for ch in chapters))

    def test_friends_show_by_name_only_and_never_yourself(self):
        me = self.kid("Ana", at="b1")
        for name in ("Ben", "Cy", "Dan", "Eve"):
            self.kid(name, at="b2")
        self.kid("Fay", at="b1", hide_name=True)      # a hidden name is never on the map
        self.kid("Gus", at="b1", admin=True)
        self.kid("Hal")                               # hasn't started
        self.assertEqual(server.map_friends(me), {"b": {"names": ["Ben", "Cy", "Dan"], "more": 1}})
        self.assertEqual(server.map_friends(server.players["id-Ben"])["b"], {"names": ["Ana", "Cy", "Dan"], "more": 1})


class ShowItOff(TheMap):
    """🏗️ An open build per chapter on the Free stage: Pip only checks the idea is in it."""
    def test_every_chapter_has_one_and_an_empty_show_is_not_it(self):
        self.assertEqual(list(pixel.SHOW_OFF), [ch["key"] for ch in pixel.CHAPTERS])
        empty = pixel.perform("")["report"]
        for key, (ask, check) in pixel.SHOW_OFF.items():
            with self.subTest(chapter=key):
                self.assertFalse(check(empty))
                self.assertLessEqual(len(ask.split()), 16)

    def test_some_builds_pass(self):
        for key, code in (("b", "for i in range(2):\n    jump()\nfor i in range(2):\n    spin()"),
                          ("cl", 'class Pet:\n    def __init__(self, name):\n        self.name = name\na = Pet("A")\nb = Pet("B")'),
                          ("gl", "n = 0\nwhile True:\n    n += 1\n    jump()\n    if n == 2:\n        break")):
            with self.subTest(chapter=key):
                self.assertTrue(pixel.SHOW_OFF[key][1](pixel.perform(code)["report"]))

    def run_free(self, p, code, show_off):
        with patch.object(server, "pixel_feed_add"):
            return server.pixel_post("/pixel/run", {"id": p["id"], "level": "free", "code": code, "show_off": show_off})

    def test_it_pays_once_and_only_after_the_chapter(self):
        p = self.kid("Ana")
        entry = server.pixel_entry(p)
        entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("m1") + 1]}
        dance = "for i in range(2):\n    jump()\nfor i in range(2):\n    spin()"
        self.assertNotIn("show_off", self.run_free(p, dance, "n")["rewards"])         # 🪆 not finished yet
        coins = entry["coins"]
        out = self.run_free(p, "jump()", "b")
        self.assertEqual(out["stars"], [False])
        self.assertNotIn("show_off", out["rewards"])
        out = self.run_free(p, dance, "b")
        self.assertEqual(out["rewards"]["show_off"], {"key": "b", "coins": pixel.SHOW_OFF_COINS})
        self.assertEqual(entry["coins"], coins + pixel.SHOW_OFF_COINS)
        self.assertNotIn("show_off", self.run_free(p, dance, "b")["rewards"])
        self.assertEqual(out["state"]["show_offs"], ["b"])
        self.assertEqual(server.pixel_shows["list"][-1]["icon"], "🏗️")



class Belts(TheMap):
    """🪐 A planet (a "belt" in the code) is a group of chapters: every mission finished and a 💎 in each chapter, in order."""
    def master(self, entry, keys):
        for k in keys:
            entry["solved"][k] = [True, True, True]
            entry["remixed"].append(k)
            if pixel.LEVEL_BY_KEY[k]["fix"]:
                entry["fixed"].append(k)

    def keys(self, chapters):
        return [lv["key"] for lv in pixel.LEVELS if pixel.CHAPTERS[lv["chapter"]]["key"] in chapters]

    def test_every_chapter_is_in_one_belt_in_order(self):
        order = [ch["key"] for ch in pixel.CHAPTERS]
        self.assertEqual([c for b in pixel.BELTS for c in b["chapters"]], order)
        self.assertEqual(len({b["icon"] for b in pixel.BELTS}), len(pixel.BELTS))
        self.assertFalse({"🔵", "🟠"} & {b["icon"] for b in pixel.BELTS})        # never a team colour

    def test_finishing_is_not_enough_it_needs_a_gem_in_each_chapter(self):
        p = self.kid("Ana")
        entry = server.pixel_entry(p)
        for k in self.keys(["a", "h"]):
            entry["solved"][k] = [True, False, False]
        self.assertEqual(server.belt_view(entry), {"have": 0, "next": {"missions": 0, "gems": ["a", "h"]}})
        self.master(entry, ["a1"])
        self.assertEqual(server.belt_view(entry)["next"]["gems"], ["h"])
        self.master(entry, [self.keys(["h"])[0]])
        self.assertEqual(server.belt_view(entry)["have"], 1)
        self.assertEqual(server.belt_icon(entry), "🌙")
        self.assertEqual(server.pixel_state(p)["belt"]["have"], 1)

    def test_a_run_that_earns_one_says_so_once(self):
        p = self.kid("Ben")
        entry = server.pixel_entry(p)
        keys = self.keys(["a", "h"])
        self.master(entry, keys[:-1])
        last = keys[-1]
        lv = pixel.LEVEL_BY_KEY[last]
        out = {"stars": [True] * 3, "error": None, "steps": [], "line": None, "remix": True, "fix": True}
        with patch.object(server, "pixel_feed_add") as feed:
            got = server.pixel_record(p, last, lv["reference"], out)
            got2 = server.pixel_record(p, last, lv["reference"], dict(out, fix=False), fixing=True)
        rewards = [g for g in (got, got2) if "belt" in g]
        self.assertEqual(len(rewards), 1)
        self.assertEqual(rewards[0]["belt"]["icon"], "🌙")
        self.assertTrue(any("🌙 Moon Planet" in c.args[0] for c in feed.call_args_list))


if __name__ == "__main__":
    unittest.main()
