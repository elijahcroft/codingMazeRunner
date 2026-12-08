"""🎓 End of term: 💌 kind words picked for high-fived friends, and the yearbook / certificate rows."""
import unittest
from datetime import datetime
from unittest.mock import patch

import pixel
import server
from test_pixel_more_fun import Room


class KindWords(Room):
    def five(self, p, them):
        return server.room_do(p, {"what": "five", "seat": self.spot(them)["seat"]})

    def kind(self, p, to, word):
        return server.room_do(p, {"what": "kind", "to": to, "word": word})

    def test_only_for_friends_and_only_from_the_list(self):
        self.assertEqual(self.kind(self.mia, "Ben", "kind"), {"error": "bad"})          # not high-fived yet
        self.assertTrue(self.five(self.mia, self.ben)["ok"])
        self.assertEqual(self.kind(self.mia, "Ben", "You smell"), {"error": "bad"})
        self.assertEqual(self.kind(self.mia, "Ben", "coder"), {"ok": True, "kind_given": {"Ben": "coder"}})
        self.assertEqual(self.kind(self.mia, "Ben", "artist")["kind_given"], {"Ben": "artist"})     # one each: it changes
        row = server.yearbook_row(self.ben)
        self.assertEqual(row["kind"], [{"word": pixel.KIND_WORDS["artist"], "by": "Mia"}])
        self.assertEqual(self.kind(self.mia, "Ben", "")["kind_given"], {})
        self.assertEqual(server.yearbook_row(self.ben)["kind"], [])

    def test_the_yearbook_has_everyone_but_the_teacher(self):
        server.pixel_entry(self.zoe)["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:2]}
        server.pixel_entry(self.zoe)["code"] = {pixel.LEVEL_ORDER[1]: 'say("Hi")\njump()'}
        server.players[self.mia["id"]]["admin"] = True
        out = server.pixel_teacher({"key": server.ADMIN_KEY, "action": "yearbook"})
        names = [r["name"] for r in out["rows"]]
        self.assertEqual(names, ["Ben", "Zoe"])
        zoe = out["rows"][1]
        self.assertEqual((zoe["missions"], zoe["code"]), (2, 'say("Hi")\njump()'))
        self.assertEqual(zoe["chapters"], [])          # the first chapter has more than 2 missions


    def test_the_weekly_page(self):
        self.clock = datetime(2026, 11, 16, 12).timestamp()            # a real calendar: this week is 10-16 November
        server.time.strftime.side_effect = lambda fmt, t: f"{t.tm_year}-{t.tm_mon:02d}-{t.tm_mday:02d}"     # every date here is %Y-%m-%d
        entry = server.pixel_entry(self.zoe)
        today, long_ago = "2026-11-16", "2020-01-01"
        k1, k2, k3 = pixel.LEVEL_ORDER[:3]
        entry["finished_on"] = {k1: long_ago, k2: today, k3: "2026-11-05"}
        server.pixel_class["helps"] = [{"helper_id": self.zoe["id"], "helper": "Zoe", "helped": "Ben", "mission": "x", "day": today},
                                       {"helper_id": self.zoe["id"], "helper": "Zoe", "helped": "Ben", "mission": "x", "day": long_ago}]
        entry["thanks"] = [{"from": "Ben", "word": "Always helps", "mission": "x"}]
        with patch.object(server, "pixel_save_soon"):
            server.pixel_post("/pixel/symbols", {"id": self.zoe["id"], "hits": 3, "ms": {"(": [800], "{": [3000, 4000], "_": [2000]}, "misses": {":": 2}})
        week = server.yearbook_row(self.zoe)["week"]
        self.assertEqual(week["missions"], [pixel.LEVEL_BY_KEY[k2]["name"]])
        self.assertEqual(week["last_week"], 1)
        self.assertEqual((week["helped"], week["thanks"], week["keys"]), (1, ["Always helps"], ["{", "_", ":"]))

if __name__ == "__main__":
    unittest.main()
