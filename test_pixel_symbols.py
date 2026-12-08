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

    def test_bad_sends(self):
        for data in ({"hits": -1, "ms": {}, "misses": {}}, {"hits": 3, "ms": {"x": [500]}, "misses": {}},
                     {"hits": 3, "ms": [], "misses": {}}, {"hits": "3", "ms": {}, "misses": {}}):
            self.assertEqual(self.send(**data), {"error": "bad"})
        self.send(hits=1, ms={"(": [5, "a", True, 50000, 700]}, misses={")": True, ":": 3})
        self.assertEqual(server.pixel_class["symbol_ms"]["("], [700])
        self.assertEqual(server.pixel_class["symbol_miss"], {":": 3})


if __name__ == "__main__":
    unittest.main()
