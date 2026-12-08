"""The 8 chapters after 🏁 Big Challenge: the Python they add, and what stays out."""
import unittest
from unittest.mock import patch

import pixel
import server


def said(code, seed=0):
    out = pixel.perform(code, seed=seed)
    return [s["text"] for s in out["steps"] if s["do"] == "say"], out["error"]


class NewPython(unittest.TestCase):
    def test_word_tricks(self):
        self.assertEqual(said('say("I love cats".replace("cats", "dogs"))'), (["I love dogs"], None))
        self.assertEqual(said('for w in "a b c".split():\n    say(w)'), (["a", "b", "c"], None))
        self.assertEqual(said('say(len("x-y".split("-")))'), (["2"], None))

    def test_helpers(self):
        self.assertEqual(said("n = [3, 5, 2]\nsay(sum(n))\nsay(max(n))\nsay(min(n))"), (["10", "5", "2"], None))
        self.assertEqual(said('for n in sorted(["b", "a"]):\n    say(n)'), (["a", "b"], None))
        self.assertEqual(said("sum = 4\nsay(sum)"), (["4"], None))         # sum is still a fine variable name

    def test_defaults(self):
        self.assertEqual(said('def hi(name, word="Hi"):\n    say(word + " " + name)\nhi("Ana")\nhi("Ben", "Yo")'), (["Hi Ana", "Yo Ben"], None))
        self.assertIn("takes 1 to 2", said('def hi(name, word="Hi"):\n    say(name)\nhi()')[1])

    def test_try_catches_only_what_it_names(self):
        self.assertEqual(said('try:\n    say(int("x"))\nexcept ValueError:\n    say("no")'), (["no"], None))
        self.assertEqual(said('try:\n    say(4 // 0)\nexcept ZeroDivisionError:\n    say("zero")'), (["zero"], None))
        self.assertEqual(said('d = {}\ntry:\n    say(d["a"])\nexcept:\n    say("none")'), (["none"], None))
        self.assertIsNotNone(said('try:\n    say(int("x"))\nexcept KeyError:\n    say("no")')[1])
        self.assertIsNotNone(said('n = 0\ntry:\n    while True:\n        n = n\nexcept:\n    say("caught")')[1])     # a stuck loop is never caught

    def test_classes(self):
        code = ('class Pet:\n    def __init__(self, name):\n        self.name = name\n        self.hops = 0\n'
                '    def hop(self):\n        self.hops += 1\nrex = Pet("Rex")\nrex.hop()\nrex.hop()\nsay(rex.name)\nsay(rex.hops)')
        self.assertEqual(said(code), (["Rex", "2"], None))
        self.assertIsNotNone(said('class A:\n    pass\nsay(A().nope)')[1])

    def test_while_true_and_break(self):
        self.assertEqual(said("n = 0\nwhile True:\n    n += 1\n    if n == 3:\n        break\nsay(n)"), (["3"], None))

    def test_grids(self):
        self.assertEqual(said('g = [[1, 2], [3, 4]]\nsay(g[1][0])\nfor row in g:\n    for n in row:\n        say(n)'), (["3", "1", "2", "3", "4"], None))


class StaysOut(unittest.TestCase):
    def test_no_way_out_of_a_class(self):
        for code in ('class A(object):\n    pass', 'class A:\n    def f(self):\n        say(self.__class__)\nA().f()',
                     'class A:\n    pass\nsay(A().__dict__)', 'def f():\n    class B:\n        pass\nf()',
                     'try:\n    say(1)\nexcept ValueError as e:\n    say(e)', 'try:\n    say(1)\nfinally:\n    say(2)'):
            with self.subTest(code=code):
                self.assertIsNotNone(said(code)[1])


class TheChapters(unittest.TestCase):
    def test_eight_more_after_the_big_challenge(self):
        keys = [ch["key"] for ch in pixel.CHAPTERS]
        self.assertEqual(keys[keys.index("x") + 1:], ["wt", "hp", "df", "gr", "op", "gl", "cl", "pp"])
        self.assertEqual(len(pixel.LEVELS), 93)

    def test_every_guide_answer_wins_every_star(self):
        for lv in pixel.LEVELS[69:]:
            with self.subTest(level=lv["key"]):
                out = pixel.run_level(lv, lv["reference"], pixel.PIP)
                self.assertIsNone(out["error"])
                self.assertTrue(all(out["stars"]), out["reply"])

    def test_every_fix_it_starts_broken(self):
        for lv in pixel.LEVELS[69:]:
            with self.subTest(level=lv["key"]):
                self.assertFalse(pixel.run_level(lv, pixel.FIXES[lv["key"]][1], pixel.PIP)["fix"])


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
        self.assertEqual([ch["key"] for ch in chapters if ch["arcade"]], ["gl"])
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


if __name__ == "__main__":
    unittest.main()
