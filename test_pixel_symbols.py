"""⌨️ Symbol warm-up: the kid's best, coins once a day, and the class's slow keys for the teacher."""
import unittest
from unittest.mock import patch

import pixel
import server


class Symbols(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_class", {})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)

    def send(self, **data):
        return server.pixel_post("/pixel/symbols", dict(id=self.p["id"], **data))

    def test_best_and_coins_once_a_day(self):
        coins = self.entry["coins"]
        out = self.send(hits=8, ms={"(": [900, 1500], "{": [4000]}, misses={"{": 2})
        self.assertEqual((out["best"], out["new_best"], out["coins"]), (8, True, self.entry["coins"]))
        self.assertEqual(self.entry["coins"], coins + pixel.SYMBOL_COINS)
        out = self.send(hits=5, ms={}, misses={})
        self.assertEqual((out["best"], out["new_best"]), (8, False))
        self.assertNotIn("coins", out)
        self.assertEqual(server.pixel_state(self.p)["symbol_best"], 8)

    def test_few_hits_pay_nothing(self):
        self.assertNotIn("coins", self.send(hits=pixel.SYMBOL_PAID_AT - 1, ms={}, misses={}))

    def test_the_teacher_sees_slow_keys_first(self):
        self.send(hits=3, ms={"(": [900, 1100, 1000], "{": [4000, 3000]}, misses={"{": 2})
        self.assertEqual(server.symbols_class(), [{"sym": "{", "ms": 4000, "n": 2, "wrong": 2}, {"sym": "(", "ms": 1000, "n": 3, "wrong": 0}])

    def test_the_class_race(self):
        ben = {"id": "id-Ben", "name": "Ben"}
        server.players[ben["id"]] = ben
        server.pixel_entry(ben)
        race = server.pixel_teacher({"key": server.ADMIN_KEY, "action": "symbol_race", "do": "start"})["symbol_race"]
        self.assertEqual((race["total"], race["kids"], len(race["missing"])), (0, 0, len(pixel.SYMBOL_KEYS)))
        rid, left = server.hush_view()["symbol_race"][:2]
        self.assertGreater(left, 50000)
        hit = lambda p, **d: server.pixel_post("/pixel/symbol_race", dict(id=p["id"], rid=rid, **d))
        self.assertEqual(hit(self.p, hits=4, typed=["(", "(", "{", "nope"]), {"ok": True, "total": 4})
        self.assertEqual(hit(ben, hits=3, typed=[")"])["total"], 7)
        self.assertEqual(hit(self.p, hits=2, typed=[])["total"], 7)          # a late, smaller send never takes away
        view = server.symbol_race_view()
        self.assertEqual((view["total"], view["kids"]), (7, 2))
        self.assertNotIn("(", view["missing"])
        self.assertIn(":", view["missing"])
        self.assertNotIn("Ana", str(view))
        self.assertIn("error", hit(self.p, hits=-1, typed=[]))
        self.assertIn("error", server.pixel_post("/pixel/symbol_race", {"id": self.p["id"], "rid": "old", "hits": 1, "typed": []}))
        server.pixel_class["symbol_race"]["until"] -= pixel.SYMBOL_RACE_SECONDS     # the minute is up
        self.assertIsNone(server.hush_view()["symbol_race"])                        # no new page joins
        self.assertEqual(server.symbol_race_view()["left"], 0)                       # the projector keeps the total up
        server.pixel_class["symbol_race"]["until"] -= pixel.SYMBOL_RACE_STAY + 1
        self.assertIsNone(server.symbol_race_view())

    def test_a_race_starts_with_the_class_slowest_key(self):            # 🎯
        server.pixel_class["symbol_ms"] = {"(": [500, 600], "{": [3000, 4000, 3500], "_": [900]}
        clock = [1000.0]
        with patch.object(server.time, "time", lambda: clock[0]):
            server.pixel_teacher({"key": server.ADMIN_KEY, "action": "symbol_race", "do": "start"})
            race = server.pixel_class["symbol_race"]
            self.assertEqual(race["focus"], "{")
            self.assertEqual(server.symbol_race_view()["focus"], "{")
            self.assertEqual(server.hush_view()["symbol_race"][2:], ["{", pixel.SYMBOL_RACE_FOCUS * 1000])
            clock[0] += pixel.SYMBOL_RACE_FOCUS + 1
            self.assertEqual((server.symbol_race_view()["focus"], server.symbol_race_view()["next_focus"]), ("", ""))
            clock[0] = race["until"] + 1
            self.assertEqual(server.symbol_race_view()["next_focus"], "{")
        server.pixel_class.pop("symbol_ms")
        server.pixel_teacher({"key": server.ADMIN_KEY, "action": "symbol_race", "do": "start"})
        self.assertEqual(server.pixel_class["symbol_race"]["focus"], "")          # no warm-ups yet: no focus

    def test_words_the_class_misspells(self):                            # 🔤 once per student a day
        lv = pixel.LEVEL_BY_KEY["b1"]
        def run(p, code):
            server.typo_count(p, pixel.run_level(lv, code, pixel.PIP))
        ben = {"id": "id-Ben", "name": "Ben"}
        server.players[ben["id"]] = ben
        for _ in range(3):
            run(self.p, "jmup()")
        run(ben, "jmup()")
        run(ben, "sya('hi')")
        run(ben, "def hopp():\n    jump()\nhop()")            # their own def name: not counted
        run(self.p, 'say("hi")')
        self.assertEqual(server.typo_words_top(), ["jump", "say"])
        self.assertEqual(server.pixel_state(self.p)["typo_words"], ["jump", "say"])
        server.pixel_class["typo_words"]["wave"] = {"id-x": "2020-01-01"}        # too long ago
        self.assertNotIn("wave", server.typo_words_top())

    def test_the_class_races_itself(self):
        server.pixel_class["symbol_totals"] = {"2026-01-05": 200, "2026-01-06": 150}
        server.pixel_teacher({"key": server.ADMIN_KEY, "action": "symbol_race", "do": "start"})
        rid = server.pixel_class["symbol_race"]["rid"]
        with patch.object(server, "pixel_day_name", lambda: "2026-01-07"):
            server.pixel_post("/pixel/symbol_race", {"id": self.p["id"], "rid": rid, "hits": 12, "typed": []})
            view = server.symbol_race_view()
            self.assertEqual((view["last"], view["best"], view["total"]), (150, 200, 12))
            server.pixel_post("/pixel/symbol_race", {"id": self.p["id"], "rid": rid, "hits": 210, "typed": []})
            self.assertEqual(server.symbol_race_view()["best"], 200)          # earlier days: today's 210 beats it
        self.assertEqual(server.pixel_class["symbol_totals"]["2026-01-07"], 210)

    def test_bad_sends(self):
        for data in ({"hits": -1, "ms": {}, "misses": {}}, {"hits": 3, "ms": {"x": [500]}, "misses": {}},
                     {"hits": 3, "ms": [], "misses": {}}, {"hits": "3", "ms": {}, "misses": {}}):
            self.assertEqual(self.send(**data), {"error": "bad"})
        self.send(hits=1, ms={"(": [5, "a", True, 50000, 700]}, misses={")": True, ":": 3})
        self.assertEqual(server.pixel_class["symbol_ms"]["("], [700])
        self.assertEqual(server.pixel_class["symbol_miss"], {":": 3})


if __name__ == "__main__":
    unittest.main()
