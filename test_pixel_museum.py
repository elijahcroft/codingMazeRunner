"""🎨 Paintings and the 🏛️ Museum: paint a picture, hang it at home, put it in the Museum
with a price, and buy a copy of a friend's painting (the coins go to the painter)."""
import unittest

import pixel
import server
from test_pixel_more_fun import Room

CELLS = pixel.PAINT_W * pixel.PAINT_H
ART = "1" * 40 + "." * (CELLS - 40)        # a grey stripe along the top


class Museum(Room):
    def setUp(self):
        super().setUp()
        for p in (self.mia, self.ben, self.zoe):
            server.pixel_entry(p)["coins"] = 100

    def open_museum(self):
        server.hang_meter().update(level=len(pixel.HANG_REWARDS), museum=True)

    def paint(self, p, art=ART, title="Sunset", frame=1, **more):
        return server.room_do(p, dict({"what": "paint", "action": "save", "art": art, "title": title, "frame": frame}, **more))

    def do(self, p, action, **more):
        return server.room_do(p, dict({"what": "paint", "action": action}, **more))

    def shown(self, p, price=10):
        key = self.paint(p)["key"]
        self.assertTrue(self.do(p, "show", key=key, price=price)["ok"])
        return key


class Painting(Museum):
    def test_a_painting_is_free_and_kept(self):
        out = self.paint(self.mia)
        self.assertTrue(out["ok"], out)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 100)
        row = out["paintings"][0]
        self.assertEqual((row["key"], row["title"], row["art"], row["frame"], row["show"], row["sold"]), (out["key"], "Sunset", ART, 1, False, 0))
        self.assertEqual(server.pixel_state(self.mia)["hang"]["paintings"], out["paintings"])
        self.assertEqual(server.pixel_state(self.mia)["hang"]["paint"]["w"], pixel.PAINT_W)

    def test_keys_are_numbered_across_the_class(self):
        self.assertEqual([self.paint(p)["key"] for p in (self.mia, self.ben, self.mia)], ["pa:1", "pa:2", "pa:3"])

    def test_a_bad_painting_is_refused(self):
        for art in (ART[:-1], ART + "1", "~" * CELLS, None, list(ART)):
            self.assertEqual(self.paint(self.mia, art=art)["error"], "bad", art)
        for frame in (-1, len(pixel.PAINT_FRAMES), "1", True, 1.0):
            self.assertEqual(self.paint(self.mia, frame=frame)["error"], "bad", frame)

    def test_an_almost_blank_painting_says_paint_more(self):
        self.assertIn("Paint a bit more", self.paint(self.mia, art="1" * 5 + "." * (CELLS - 5))["error"])

    def test_painting_more_on_your_own_painting(self):
        key = self.paint(self.mia)["key"]
        out = self.paint(self.mia, art="5" * CELLS, title="The sea", frame=4, key=key)
        self.assertTrue(out["ok"], out)
        self.assertEqual([(r["key"], r["title"], r["frame"], r["art"][0]) for r in out["paintings"]], [(key, "The sea", 4, "5")])
        self.assertEqual(self.paint(self.ben, key=key)["error"], "bad")       # only your own

    def test_at_most_paint_max(self):
        for _ in range(pixel.PAINT_MAX):
            self.assertTrue(self.paint(self.mia)["ok"])
        self.assertIn(f"{pixel.PAINT_MAX} paintings already", self.paint(self.mia)["error"])

    def test_throwing_one_away(self):
        key = self.paint(self.mia)["key"]
        self.assertEqual(self.do(self.mia, "bin", key=key)["paintings"], [])
        self.assertEqual(self.do(self.mia, "bin", key=key)["error"], "bad")


class Unlocking(Museum):
    def test_the_museum_opens_at_the_party_after_the_last_reward(self):
        meter = server.hang_meter()
        meter["level"] = len(pixel.HANG_REWARDS) - 1
        self.assertNotIn(pixel.MUSEUM, server.hang_places())
        server.hang_fill(pixel.party_goal(meter["level"]))          # 🐾 the Pet Park
        self.assertNotIn(pixel.MUSEUM, server.hang_places())
        self.assertEqual(server.hang_view()["next"], "🏛️ Museum")
        server.hang_fill(pixel.party_goal(meter["level"]))
        self.assertIn(pixel.MUSEUM, server.hang_places())
        self.assertEqual(self.events("party")[-1]["reward"]["key"], pixel.MUSEUM)
        self.assertIn("🥚", server.hang_view()["next"])              # then eggs, as before
        server.hang_fill(pixel.party_goal(meter["level"]))
        self.assertEqual(server.hang_places().count(pixel.MUSEUM), 1)

    def test_a_class_past_every_reward_gets_it_at_the_next_party(self):
        meter = server.hang_meter()
        meter.update(level=11, eggs=3)        # where the class was when the Museum went in
        self.assertEqual(server.hang_view()["next"], "🏛️ Museum")
        server.hang_fill(pixel.party_goal(11))
        self.assertIn(pixel.MUSEUM, server.hang_places())
        self.assertEqual(meter["eggs"], 3)       # this party was the Museum, not an egg

    def test_the_museum_never_holds_up_gems_or_chests(self):
        self.assertNotIn(pixel.MUSEUM, pixel.HANG_WORLD)
        self.assertNotIn(pixel.MUSEUM, pixel.CHEST_SPOTS)

    def test_going_there(self):
        self.open_museum()
        self.assertTrue(server.room_do(self.mia, {"what": "go", "name": pixel.MUSEUM})["ok"])
        left = server.hang_places().index(pixel.MUSEUM) * pixel.PLACE_W
        self.assertTrue(left <= self.spot(self.mia)["x"] < left + pixel.PLACE_W)

    def test_nothing_goes_in_before_it_opens(self):
        key = self.paint(self.mia)["key"]
        self.assertIn("isn't open yet", self.do(self.mia, "show", key=key, price=10)["error"])
        self.assertIn("isn't open yet", self.do(self.ben, "buy", key=key)["error"])


class Selling(Museum):
    def setUp(self):
        super().setUp()
        self.open_museum()

    def test_putting_a_painting_in_the_museum(self):
        key = self.shown(self.mia, 15)
        row = self.do(self.ben, "list")["works"][0]
        self.assertEqual((row["key"], row["by"], row["price"], row["sold"], row["mine"], row["have"]), (key, "Mia", 15, 0, False, False))
        self.assertTrue(self.do(self.mia, "list")["works"][0]["mine"])
        self.assertEqual(self.events("museum")[-1]["wall"][0]["key"], key)
        self.assertIn("put “Sunset” in the Museum", server.pixel_feed[-1]["text"])

    def test_only_a_price_from_the_list(self):
        key = self.paint(self.mia)["key"]
        for price in (0, 7, 1000, "10", None, 10.0):
            self.assertEqual(self.do(self.mia, "show", key=key, price=price)["error"], "bad", price)

    def test_at_most_museum_each(self):
        for _ in range(pixel.MUSEUM_EACH):
            self.shown(self.mia)
        key = self.paint(self.mia)["key"]
        self.assertIn("in the Museum already", self.do(self.mia, "show", key=key, price=10)["error"])
        first = self.do(self.mia, "list")["works"][-1]["key"]
        self.assertTrue(self.do(self.mia, "show", key=first, price=20)["ok"])      # a new price is fine
        self.do(self.mia, "unshow", key=first)
        self.assertTrue(self.do(self.mia, "show", key=key, price=10)["ok"])

    def test_buying_a_copy_pays_the_painter(self):
        key = self.shown(self.mia, 20)
        out = self.do(self.ben, "buy", key=key)
        self.assertTrue(out["ok"], out)
        self.assertEqual((out["coins"], server.pixel_entry(self.mia)["coins"]), (80, 120))
        copy = out["paintings"][0]
        self.assertEqual((copy["title"], copy["art"], copy["by"], copy["copy"], copy["paid"]), ("Sunset", ART, "Mia", True, 20))
        self.assertNotIn("painter", copy)                  # nobody's id goes to a browser
        mine = server.paintings_out(self.mia)[0]
        self.assertEqual((mine["key"], mine["sold"]), (key, 1))    # Mia keeps it
        self.assertIn("gallery", server.pixel_entry(self.mia)["badges"])
        self.assertEqual(server.pixel_entry(self.mia)["paint_news"], [{"who": "Ben", "title": "Sunset", "coins": 20}])
        self.assertEqual(server.room_view(self.mia, -1)["paint_news"][0]["who"], "Ben")
        self.assertTrue(self.do(self.mia, "seen")["ok"])
        self.assertNotIn("paint_news", server.room_view(self.mia, -1))
        self.assertTrue(self.events("sold"))
        self.assertTrue(self.do(self.ben, "list")["works"][0]["have"])

    def test_selling_is_not_capped_like_play_coins(self):
        server.pixel_entry(self.mia)["play_day"] = [self.day, pixel.PLAY_COINS_DAY]
        key = self.shown(self.mia, 30)
        self.do(self.ben, "buy", key=key)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 130)

    def test_one_copy_each_and_not_your_own(self):
        key = self.shown(self.mia)
        self.assertIn("your own painting", self.do(self.mia, "buy", key=key)["error"])
        self.assertTrue(self.do(self.ben, "buy", key=key)["ok"])
        self.assertIn("copy of this one already", self.do(self.ben, "buy", key=key)["error"])
        self.assertTrue(self.do(self.zoe, "buy", key=key)["ok"])
        self.assertEqual(server.paintings_out(self.mia)[0]["sold"], 2)

    def test_not_enough_coins(self):
        key = self.shown(self.mia, 30)
        server.pixel_entry(self.ben)["coins"] = 12
        self.assertIn("18 more coins", self.do(self.ben, "buy", key=key)["error"])
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 100)

    def test_a_painting_taken_out_cant_be_bought(self):
        key = self.shown(self.mia)
        self.do(self.mia, "unshow", key=key)
        self.assertIn("isn't in the Museum", self.do(self.ben, "buy", key=key)["error"])
        self.assertEqual(self.do(self.ben, "list")["works"], [])

    def test_a_copy_cant_be_sold_again(self):
        copy = self.do(self.ben, "buy", key=self.shown(self.mia))["key"]
        self.assertEqual(self.do(self.ben, "show", key=copy, price=10)["error"], "bad")
        self.assertEqual(self.paint(self.ben, key=copy)["error"], "bad")

    def test_at_most_bought_max(self):
        server.pixel_entry(self.ben)["coins"] = 1000
        kids = [self.kid(f"Kid{i}") for i in range(pixel.PAINT_BOUGHT_MAX + 1)]
        keys = [self.shown(k, 5) for k in kids]
        for key in keys[:-1]:
            self.assertTrue(self.do(self.ben, "buy", key=key)["ok"])
        self.assertIn("from the Museum already", self.do(self.ben, "buy", key=keys[-1])["error"])

    def test_the_wall_has_the_newest_painting_of_each_painter(self):
        a = self.shown(self.mia)
        self.clock += 1
        b = self.shown(self.ben)
        self.clock += 1
        c = self.shown(self.mia)
        self.assertEqual([w["key"] for w in server.museum_wall()], [c, b])
        self.assertEqual(server.room_view(self.zoe, -1)["museum"][0]["key"], c)
        self.assertEqual({w["key"] for w in self.do(self.zoe, "list")["works"]}, {a, b, c})

    def test_hidden_names_stay_hidden(self):
        server.pixel_entry(self.mia)["hide_name"] = True
        key = self.shown(self.mia)
        self.assertEqual(self.do(self.ben, "list")["works"][0]["by"], "Secret pal")
        self.assertEqual(server.museum_wall()[0]["by"], "Secret pal")
        self.do(self.ben, "buy", key=key)
        self.assertEqual(server.paintings_out(self.ben)[0]["by"], "Secret pal")
        self.assertEqual(server.museum_teacher_list()[0]["by"], "Mia")      # the teacher sees who


class Hanging(Museum):
    def go_home(self, p):
        self.assertTrue(server.room_do(p, {"what": "home"})["ok"])

    def hang(self, p, key, x=150, y=.4):
        return server.room_do(p, {"what": "furnish", "key": key, "x": x, "y": y})

    def items(self, p):
        return [i for r in server.home_rooms(server.home_of(server.pixel_entry(p))) for i in r["items"]]

    def test_hanging_your_painting_at_home(self):
        key = self.paint(self.mia)["key"]
        self.go_home(self.mia)
        self.assertTrue(self.hang(self.mia, key)["ok"])
        item = self.items(self.mia)[0]
        self.assertEqual((item["key"], item["wall"], item["pic"], item["name"]), (key, True, {"art": ART, "frame": 1}, "Sunset"))
        self.assertIn("on your wall already", self.hang(self.mia, key)["error"])
        self.assertEqual(server.home_view(self.mia, self.mia)["items"][0]["pic"]["art"], ART)

    def test_a_frame_stays_on_the_wall(self):
        key = self.paint(self.mia)["key"]
        self.go_home(self.mia)
        self.hang(self.mia, key, x=pixel.PLACE_W - 3)
        self.assertLessEqual(self.items(self.mia)[0]["x"], pixel.PLACE_W - 22)

    def test_painting_more_changes_it_on_the_wall(self):
        key = self.paint(self.mia)["key"]
        self.go_home(self.mia)
        self.hang(self.mia, key)
        self.paint(self.mia, art="5" * CELLS, title="The sea", key=key)
        self.assertEqual((self.items(self.mia)[0]["name"], self.items(self.mia)[0]["pic"]["art"][0]), ("The sea", "5"))

    def test_throwing_it_away_takes_it_off_the_wall(self):
        key = self.paint(self.mia)["key"]
        self.go_home(self.mia)
        self.hang(self.mia, key)
        self.do(self.mia, "bin", key=key)
        self.assertEqual(self.items(self.mia), [])

    def test_a_bought_copy_hangs_too(self):
        self.open_museum()
        copy = self.do(self.ben, "buy", key=self.shown(self.mia))["key"]
        self.go_home(self.ben)
        self.assertTrue(self.hang(self.ben, copy)["ok"])
        self.assertEqual(self.items(self.ben)[0]["key"], copy)

    def test_someone_elses_painting_cant_be_hung(self):
        key = self.paint(self.mia)["key"]
        self.go_home(self.ben)
        self.assertEqual(self.hang(self.ben, key)["error"], "bad")


class Teacher(Museum):
    def test_taking_a_painting_down_everywhere(self):
        self.open_museum()
        key = self.shown(self.mia)
        copy = self.do(self.ben, "buy", key=key)["key"]
        server.room_do(self.ben, {"what": "home"})
        server.room_do(self.ben, {"what": "furnish", "key": copy, "x": 150, "y": .4})
        other = self.shown(self.zoe)
        listed = server.pixel_teacher({"action": "museum_list"})
        self.assertEqual({w["key"] for w in listed["works"]}, {key, other})
        self.assertTrue(server.pixel_teacher({"action": "museum_remove", "key": key})["removed"])
        self.assertEqual(server.paintings_out(self.mia), [])
        self.assertEqual(server.paintings_out(self.ben), [])
        self.assertEqual(server.home_view(self.ben, self.ben)["items"], [])
        self.assertEqual([w["key"] for w in server.museum_wall()], [other])
        self.assertFalse(server.pixel_teacher({"action": "museum_remove", "key": key})["removed"])

    def test_the_teacher_page_counts_them(self):
        self.open_museum()
        self.shown(self.mia)
        self.assertEqual(server.pixel_overview()["museum"], {"open": True, "count": 1})


class ThemeWeek(Museum):
    """🏷️ The teacher's theme for the week: paintings put up after it hang first, with a ribbon."""

    def theme(self, name):
        return server.pixel_teacher({"action": "theme", "name": name})

    def test_paintings_put_up_after_the_theme_hang_first(self):
        self.open_museum()
        old = self.shown(self.mia)
        server.museum_works()[0][1]["shown_at"] -= 100        # put up before the theme
        self.assertEqual(self.theme("Animals")["theme"], "Animals")
        new = self.shown(self.ben)
        wall = server.museum_wall()
        self.assertEqual([(w["key"], w["theme"]) for w in wall], [(new, True), (old, False)])
        works = server.gallery_view()["works"]
        self.assertTrue(works[0]["theme"])
        self.assertEqual(server.gallery_view()["theme"], "Animals")
        self.assertEqual(server.paint_kit()["theme"], "Animals")

    def test_ending_it_takes_the_ribbons_off(self):
        self.open_museum()
        self.theme("Animals")
        self.shown(self.mia)
        self.assertTrue(self.theme("")["ok"])
        self.assertFalse(any(w["theme"] for w in server.museum_wall()))
        self.assertEqual(server.paint_kit()["theme"], "")

    def test_a_theme_has_to_be_words(self):
        self.assertIn("error", self.theme(None))
        self.assertIn("error", self.theme(5))


class Pages(unittest.TestCase):
    def test_the_pages_know_the_museum(self):
        for page, needle in (("pixel_hangout.js", "    museum: {"), ("pixel_room.js", "museum: ["), ("pixel_show.html", "museum:"),
                             ("pixel_teacher.html", "museum:"), ("pixel_stage.js", "museum:"), ("pixel.html", "/pixel/paint.js")):
            with open(page, encoding="utf-8") as f:
                self.assertIn(needle, f.read(), page)
        self.assertIn("museum", server.PLACE_WORDS)

    def test_the_world_paints_with_the_same_colours(self):
        with open("pixel_hangout.js", encoding="utf-8") as f:
            js = f.read()
        self.assertIn("const PAINT_W = %d, PAINT_H = %d" % (pixel.PAINT_W, pixel.PAINT_H), js)
        start = js.index("const PAINT_COLOURS = [")
        colours = js[start:js.index("];", start)]
        self.assertEqual([c.strip(' "\n') for c in colours.split("[", 1)[1].split(",")], list(pixel.PAINT_COLOURS))
        self.assertIn('PAINT_INKS = "%s"' % pixel.PAINT_INKS, js)
        self.assertIn('PAINT_PAPER = "%s"' % pixel.PAINT_PAPER, js)
        self.assertEqual(js.count("FRAME_INK = ["), 1)
        self.assertEqual(len(pixel.PAINT_INKS), len(pixel.PAINT_COLOURS))

    def test_the_wall_has_a_frame_for_each_spot(self):
        with open("pixel_hangout.js", encoding="utf-8") as f:
            js = f.read()
        spots = js[js.index("const MUSEUM_SPOTS = [") + 22:]
        self.assertEqual(len(spots[:spots.index("]")].split(",")), pixel.MUSEUM_WALL)


if __name__ == "__main__":
    unittest.main()
