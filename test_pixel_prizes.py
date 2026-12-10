"""🏆 Things to work towards (pixel_items.py): rides, the back, the ⭐ Level road, 🏅 coding prizes and 🧩 furniture sets."""
import re
import time
import unittest

import pixel
import pixel_items
import server
from test_pixel_more_fun import Room


class Catalogue(unittest.TestCase):
    def test_everything_is_got_in_exactly_one_way(self):
        for key, item in {**pixel_items.GIFTS, **pixel_items.FURNITURE, **pixel_items.WALLS, **pixel_items.FLOORS}.items():
            ways = [bool(item.get("price")), "level" in item, "goal" in item, "set_prize" in item, "admin" in item, "tickets" in item]     # 👑 admin: only the teacher's button; 🎟️ tickets: the Ticket booth
            self.assertEqual(sum(ways), 1, key)
            self.assertEqual(key in pixel.SHOP, bool(item.get("price")), key)
            self.assertNotIn(key, pixel.BOX_GIFTS)
            if key in pixel.FURNITURE:
                self.assertFalse(pixel.home_free(item) and not item["price"], key)

    def test_no_key_means_two_things(self):
        groups = [pixel.GIFTS, pixel.HOME_WALLS, pixel.HOME_FLOORS, pixel.HOME_ROOMS, pixel_items.FURNITURE]
        for i, one in enumerate(groups):
            for other in groups[i + 1:]:
                self.assertFalse(set(one) & set(other))

    def test_only_hats_faces_and_sparkles_can_be_worn_in_code(self):
        self.assertEqual(pixel.WEAR_SLOTS, ("hat", "face", "sparkle"))
        self.assertFalse(set(pixel.WEAR_KEYS) & (set(pixel_items.RIDES) | set(pixel_items.BACKS)))
        self.assertTrue(set(pixel_items.WEARS) <= set(pixel.WEAR_KEYS))

    def test_every_set_has_five_pieces_and_a_prize_that_moves(self):
        with open("pixel_items.js", encoding="utf-8") as f:
            js = f.read()
        moving = re.findall(r'"(\w+)"', re.search(r"const MOVING = \[(.*?)\];", js, re.S).group(1))
        for name, row in pixel_items.SETS.items():
            self.assertEqual(len(row["pieces"]), 5, name)
            self.assertIn(row["prize"], moving)
            self.assertEqual(pixel.FURNITURE[row["prize"]]["set_prize"], name)
        for key in moving:
            self.assertRegex(js, rf"\n    {key}\(g, x, y, p = 0\)")

    def test_the_level_road_is_in_order_with_one_thing_at_each_stop(self):
        at = [level for level, _ in pixel_items.LEVEL_ROAD]
        self.assertEqual(at, sorted(set(at)))
        self.assertEqual(at[0], 2)

    def test_every_ride_and_back_is_drawn(self):
        with open("pixel_items.js", encoding="utf-8") as f:
            js = f.read()
        rides, backs = js[js.index("const RIDES"):js.index("const BACKS")], js[js.index("const BACKS"):js.index("const WEAR =")]
        golden = dict(re.findall(r'(tk_\w+): "(\w+)"', re.search(r"const TICKET_GOLD = \{(.*?)\};", js).group(1)))     # 🎟️ a golden copy of a thing that's drawn
        tickets = lambda things: {k for k, item in things.items() if "tickets" in item}
        self.assertEqual(set(re.findall(r"\n    (\w+): \{w:", rides)) - {"traincar"}, set(pixel_items.RIDES) - tickets(pixel_items.RIDES))     # 🚂 a car behind a Code train isn't sold
        self.assertEqual(set(re.findall(r"\n    (\w+): \{kind:", backs)), set(pixel_items.BACKS) - tickets(pixel_items.BACKS))
        for key in tickets(pixel_items.RIDES) | tickets(pixel_items.BACKS):
            self.assertIn(golden[key], {**pixel_items.RIDES, **pixel_items.BACKS})
        for key in [*pixel_items.WALLS, *pixel_items.FLOORS]:
            self.assertRegex(js, rf"\n    {key}\(g, W, top")

    def test_the_pages_load_the_pictures_before_the_stage(self):
        for page in ("pixel.html", "pixel_show.html", "pixel_teacher.html"):
            with open(page, encoding="utf-8") as f:
                html = f.read()
            self.assertLess(html.index("/pixel/items.js"), html.index("/pixel/stage.js"), page)


class Prizes(Room):
    def entry(self, p):
        return server.pixel_entry(p)

    def do(self, p, what, **more):
        return server.room_do(p, dict(more, what=what))

    def test_buying_and_riding_a_ride(self):
        self.assertIn("error", self.do(self.mia, "wear", slot="ride", item="skateboard"))      # not theirs yet
        self.entry(self.mia)["coins"] = 60
        self.assertTrue(self.do(self.mia, "buy", key="skateboard")["ok"])
        self.assertEqual(self.entry(self.mia)["coins"], 0)
        self.assertIn("error", self.do(self.mia, "wear", slot="hat", item="skateboard"))       # not on the head
        self.assertTrue(self.do(self.mia, "wear", slot="ride", item="skateboard")["ok"])
        event = server.pixel_room["events"][-1]
        self.assertEqual((event["kind"], event["wear"]["ride"]), ("wear", "skateboard"))
        self.assertTrue(self.do(self.mia, "wear", slot="ride", item=None)["ok"])
        self.assertNotIn("ride", self.entry(self.mia)["wear"])

    def test_a_won_thing_can_be_put_on_from_outside_the_hang_out(self):
        self.do(self.mia, "leave")
        self.entry(self.mia)["gifts"].append("redcape")
        self.assertTrue(self.do(self.mia, "wear", slot="back", item="redcape")["ok"])
        self.assertEqual(self.entry(self.mia)["wear"]["back"], "redcape")
        self.assertIn("error", self.do(self.mia, "wear", slot="back", item="dragonwings"))

    def test_the_level_road_hands_things_over(self):
        self.assertNotIn("starcap", server.pixel_owned(self.entry(self.mia)))
        server.pixel_pay(self.mia, 30, play=False)                  # level 2
        self.assertIn("starcap", server.pixel_owned(self.entry(self.mia)))
        self.assertNotIn("bouncyball", server.pixel_owned(self.entry(self.mia)))
        server.pixel_pay(self.mia, 300, play=False)                 # level 6 and more
        self.assertIn("lavalamp", server.pixel_prizes(self.mia))
        self.assertEqual(server.pixel_prizes(self.mia), [])          # just once
        self.assertEqual(self.entry(self.mia)["stuff"].count("lavalamp"), 1)
        self.assertNotIn("w_code", self.entry(self.mia)["stuff"])

    def test_the_last_piece_of_a_set_wins_its_prize(self):
        pieces = list(pixel_items.SETS["sports"]["pieces"])
        self.entry(self.mia)["coins"] = 1000
        for key in pieces[:4]:
            self.assertNotIn("set_won", self.do(self.mia, "buy", key=key))
        self.assertNotIn("set_won", self.do(self.mia, "buy", key=pieces[0]))     # two of one isn't five
        self.assertNotIn("jumbotron", self.entry(self.mia)["stuff"])
        out = self.do(self.mia, "buy", key=pieces[4])
        self.assertEqual(out["set_won"]["key"], "jumbotron")
        self.assertIn("jumbotron", out["stuff"])
        self.assertIn("error", self.do(self.mia, "buy", key="jumbotron"))
        self.do(self.mia, "home")
        self.assertTrue(self.do(self.mia, "furnish", key="jumbotron", x=200, y=.5)["ok"])
        self.assertTrue(any("jumbotron" == i["key"] for i in self.entry(self.mia)["home"]["items"]))

    def test_a_set_prize_cant_be_put_out_before_its_won(self):
        self.do(self.mia, "home")
        self.assertIn("error", self.do(self.mia, "furnish", key="kraken", x=200, y=.5))
        self.assertIn("error", self.do(self.mia, "furnish", key="levelcrystal", x=200, y=.5))
        self.assertIn("error", self.do(self.mia, "look", key="w_code"))

    def test_coding_counts_win_coding_prizes(self):
        entry = self.entry(self.mia)
        for key, what in (("bughat", "fixed"), ("brushhat", "remixed")):
            self.assertNotIn(key, server.pixel_owned(entry))
            entry[what].append(pixel.LEVEL_ORDER[0])
            self.assertIn(key, server.pixel_owned(entry))
        entry["memory"] = 1
        self.assertIn("brainhat", server.pixel_owned(entry))
        entry["solved"][pixel.LEVEL_ORDER[0]] = [True] * 3
        self.assertIn("gemwings", server.pixel_owned(entry))      # 3 stars, Your turn and Fix it
        entry["lines"] = 100
        self.assertIn("codetrain", server.pixel_owned(entry))

    def test_looking_at_the_progress_never_saves_a_line_count(self):
        entry = self.entry(self.mia)
        entry.pop("lines", None)
        server.pixel_progress(entry)
        self.assertNotIn("lines", entry)

    def test_the_win_card_says_what_a_run_won(self):
        key = next(k for k in pixel.LEVEL_ORDER if pixel.LEVEL_BY_KEY[k]["fix"])
        entry = self.entry(self.mia)
        entry["solved"][key] = [True] * 3
        out = {"stars": [True] * 3, "error": None, "fix": True, "remix": False, "steps": []}
        rewards = server.pixel_record(self.mia, key, "jump()", out, fixing=True)
        self.assertIn("bughat", rewards["unlocked"])
        self.assertIn("bughat", rewards["gifts"])
        self.assertEqual(rewards["progress"]["fixed"], 1)
        again = server.pixel_record(self.mia, key, "jump()", out, fixing=True)
        self.assertNotIn("bughat", again.get("unlocked", []))

    def test_the_page_is_sent_what_there_is_to_win(self):
        hang = server.pixel_state(self.mia)["hang"]
        self.assertEqual(hang["road"][0], [2, "starcap"])
        self.assertEqual(len(hang["sets"]["space"]["pieces"]), 5)
        for what in pixel_items.CODE_GOALS:
            self.assertIn(what, hang["progress"])


class Hello(unittest.TestCase):
    def entry(self, **more):
        p = {"id": "x", "name": "Ana"}
        entry = server.pixel_entry(p)
        entry.update(more)
        return entry

    def test_a_student_with_levels_sees_what_they_already_won_until_they_have_seen_it(self):
        entry = self.entry(earned=1500)
        keys = server.prize_hello(entry)
        self.assertEqual(pixel.GIFTS[keys[0]]["slot"], "ride")
        self.assertEqual(server.prize_hello(entry), keys)
        entry["prize_hello"] = True
        self.assertEqual(server.prize_hello(entry), [])

    def test_a_new_student_never_gets_it(self):
        entry = self.entry()
        self.assertEqual(server.prize_hello(entry), [])
        entry["earned"] = 1500
        self.assertEqual(server.prize_hello(entry), [])


if __name__ == "__main__":
    unittest.main()
