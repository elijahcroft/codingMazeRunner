"""✏️ Make a thing: draw a snack, a toy, a home thing, a hat or a face thing, and 🎁 hand it to a friend."""
import unittest

import pixel
import server
from test_pixel_more_fun import Room

N = pixel.MADE_GRID
# A little 4 by 2 block of red near the top left, on the 12 by 12 grid.
ROWS = ["." * N, ".1111" + "." * (N - 5), ".1111" + "." * (N - 5)] + ["." * N] * (N - 3)


class Made(Room):
    def setUp(self):
        super().setUp()
        for p in (self.mia, self.ben, self.zoe):
            server.pixel_entry(p)["coins"] = 100
        for p, x in ((self.mia, 100), (self.ben, 150), (self.zoe, 900)):
            self.spot(p)["x"] = x

    def make(self, p, kind="snack", name=None, rows=ROWS):
        return server.room_do(p, {"what": "make", "kind": kind, "name": name or pixel.MADE_NAMES[kind][0], "rows": rows})

    def give(self, p, to, item):
        return server.room_do(p, {"what": "give", "item": item, "seat": self.spot(to)["seat"]})


class MakingAnother(Made):
    def again(self, p, key):
        return server.room_do(p, {"what": "make_again", "design": key})

    def test_another_costs_5_even_when_the_first_is_gone(self):
        first = self.make(self.mia)["item"]
        server.room_do(self.mia, {"what": "eat", "item": first["key"]})
        before = server.pixel_entry(self.mia)["coins"]
        out = self.again(self.mia, first["draw"])
        self.assertTrue(out.get("ok"), out)
        self.assertEqual(before - out["coins"], 5)
        self.assertNotEqual(out["item"]["key"], first["key"])
        self.assertEqual((out["item"]["name"], out["item"]["art"], out["item"]["by"]), ("Cake", first["art"], "Mia"))
        self.assertEqual(len(out["designs"]), 1)

    def test_selling_one_keeps_the_drawing_with_the_artist_only(self):
        item = self.make(self.mia)["item"]
        self.assertTrue(server.room_do(self.ben, {"what": "go", "name": pixel.MARKET})["ok"])
        server.room_do(self.mia, {"what": "market", "action": "sell", "item": item["key"], "price": 42})
        sale = server.made_any(server.pixel_entry(self.mia), item["key"])["sale"]["id"]
        out = server.room_do(self.ben, {"what": "market", "action": "buy", "sale": sale})
        self.assertNotIn("draw", out["item"])
        self.assertEqual(out["designs"], [])
        self.assertTrue(self.again(self.mia, item["draw"])["ok"])
        self.assertEqual(self.again(self.ben, item["draw"])["error"], "bad")

    def test_too_few_coins_or_a_full_bag(self):
        key = self.make(self.mia)["item"]["draw"]
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 3
        self.assertIn("2 more coins", self.again(self.mia, key)["error"])
        entry["coins"] = 100
        while len(entry["made"]) < pixel.MADE_MAX:
            self.assertTrue(self.again(self.mia, key)["ok"])
        coins = entry["coins"]
        self.assertIn("full", self.again(self.mia, key)["error"])
        self.assertEqual(entry["coins"], coins)

    def test_code_comes_along(self):
        item = self.make(self.mia, "home")["item"]
        server.made_code_save(self.mia, {"key": item["key"], "code": "def on_click():\n    jump()"})
        self.assertEqual(self.again(self.mia, item["draw"])["item"]["code"], "def on_click():\n    jump()")

    def test_a_teachers_new_name_sticks_and_drawings_are_listed(self):
        item = self.make(self.mia, name="Odd thing")["item"]
        server.room_do(self.mia, {"what": "eat", "item": item["key"]})
        listed = server.pixel_teacher({"action": "made_list"})["things"]
        self.assertEqual([t["key"] for t in listed if t["name"] == "Odd thing"], [item["draw"]])
        server.pixel_teacher({"action": "made_rename", "id": self.mia["id"], "thing": item["draw"], "name": "Pie"})
        self.assertEqual(self.again(self.mia, item["draw"])["item"]["name"], "Pie")

    def test_things_made_before_drawings_were_kept(self):
        entry = server.pixel_entry(self.mia)
        mine = server.made_new(entry, "snack", "Pie", {"size": N, "palette": [], "rows": ["111"]}, "Mia")
        gift = server.made_new(entry, "toy", "Ball", {"size": N, "palette": [], "rows": ["111"]}, "Ben")
        gift["from"] = "Ben"
        del entry["designs"]
        self.assertEqual([d["name"] for d in server.pixel_entry(self.mia)["designs"]], ["Pie"])
        self.assertTrue(self.again(self.mia, mine["draw"])["ok"])

    def test_deleting_a_drawing(self):
        key = self.make(self.mia)["item"]["draw"]
        self.assertEqual(server.room_do(self.mia, {"what": "design_forget", "design": key})["designs"], [])
        self.assertEqual(self.again(self.mia, key)["error"], "bad")


class Making(Made):
    def test_a_snack_costs_coins_and_goes_in_the_bag_cut_down(self):
        out = self.make(self.mia)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["coins"], 100 - pixel.MADE_KINDS["snack"]["price"])
        item = out["item"]
        self.assertEqual((item["kind"], item["name"], item["by"]), ("snack", "Cake", "Mia"))
        self.assertEqual(item["art"], {"size": N, "palette": list(pixel.PAINT_COLOURS), "rows": ["1111", "1111"]})
        self.assertEqual(server.pixel_state(self.mia)["hang"]["made"], [item])

    def test_a_hat_or_face_thing_goes_with_the_things_to_wear(self):
        out = self.make(self.mia, "hat", "Crown")
        self.assertTrue(out["item"]["key"].startswith("my:"))
        self.assertEqual(out["mywear"][0]["slot"], "hat")
        self.assertEqual(out["made"], [])
        self.assertTrue(server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": out["item"]["key"]})["ok"])

    def test_a_name_can_be_typed_and_is_tidied(self):
        self.assertEqual(self.make(self.mia, name="  Super   <Cake>  🍰 ")["item"]["name"], "Super Cake")
        self.assertEqual(self.make(self.mia, "toy", "Cake")["item"]["name"], "Cake")    # an idea from another kind is fine
        self.assertEqual(len(self.make(self.mia, name="A" * 40)["item"]["name"]), pixel.MADE_NAME_MAX)

    def test_a_blank_or_rude_name_is_refused_and_costs_nothing(self):
        self.assertIn("Give it a name", self.make(self.mia, name="   ")["error"])
        self.assertIn("Give it a name", self.make(self.mia, name="🍰🍰")["error"])
        for rude in ("sh1t pie", "F U C K", "stupid Ben", "My butt"):
            self.assertIn("different name", self.make(self.mia, name=rude)["error"], rude)
        for fine in ("Glass lamp", "Hello kitty", "Peacock", "Grape", "Butter", "Seashell"):
            self.assertTrue(pixel.made_name_ok(fine), fine)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 100)

    def test_the_grid_is_32_with_every_easel_colour_and_older_things_still_show(self):
        """🎨 The bigger canvas: 32 squares across, and all of the Art studio easel's colours."""
        self.assertEqual(N, 32)
        inks = pixel.PAINT_INKS + "." * (2 * N - len(pixel.PAINT_INKS))     # every colour, over two rows
        every = [inks[:N], inks[N:]] + ["." * N] * (N - 2)
        out = self.make(self.mia, rows=every)
        self.assertTrue(out.get("ok"), out)
        self.assertEqual("".join(out["item"]["art"]["rows"]).replace(".", ""), pixel.PAINT_INKS)
        past = chr(ord(pixel.PAINT_INKS[-1]) + 1)       # one ink past the last colour
        refused = self.make(self.mia, rows=[past * 4 + "." * (N - 4)] * 2 + ["." * N] * (N - 2))
        self.assertTrue(refused.get("error") and "item" not in refused, refused)
        for size in (12, 16):       # things made on the old grids keep their own colours
            old = {"size": size, "palette": list(pixel.DRAW_COLOURS), "rows": ["111", "1.."]}
            self.assertEqual(server.made_pal(old), {"size": 3, "palette": list(pixel.DRAW_COLOURS), "frames": ["...1111.."]})

    def test_a_blank_or_tiny_picture_says_draw_more(self):
        self.assertIn("Draw a bit more", self.make(self.mia, rows=["." * N] * N)["error"])
        self.assertIn("Draw a bit more", self.make(self.mia, rows=["1" + "." * (N - 1)] + ["." * N] * (N - 1))["error"])
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 100)

    def test_a_bad_picture_is_refused(self):
        for rows in (ROWS[:-1], ["~" * N] * N, [1] * N, "1" * N * N, ["1" * (N + 1)] * N):
            self.assertIsNotNone(self.make(self.mia, rows=rows).get("error"), rows)

    def test_not_enough_coins(self):
        server.pixel_entry(self.mia)["coins"] = 3
        self.assertIn("more coins", self.make(self.mia)["error"])

    def test_a_full_bag(self):
        server.pixel_entry(self.mia)["coins"] = 1000
        for _ in range(pixel.MADE_MAX):
            self.assertTrue(self.make(self.mia)["ok"])
        self.assertIn("bag is full", self.make(self.mia)["error"])
        self.assertTrue(self.make(self.mia, "hat")["ok"])      # things to wear are counted on their own


class Giving(Made):
    def test_handing_a_snack_to_a_friend_nearby(self):
        key = self.make(self.mia)["item"]["key"]
        out = self.give(self.mia, self.ben, key)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["made"], [])
        got = server.pixel_entry(self.ben)["made"]
        self.assertEqual([(g["name"], g["by"], g["from"]) for g in got], [("Cake", "Mia", "Mia")])
        e = self.events("give")[-1]
        self.assertEqual((e["seat"], e["other"], e["key"], e["sort"]), (self.spot(self.mia)["seat"], self.spot(self.ben)["seat"], got[0]["key"], "snack"))
        self.assertEqual(self.spot(self.mia)["x"], 150 - 24)       # walked over to Ben
        self.assertIn("Mia gave Ben a cake they drew!", server.pixel_feed[-1]["text"])

    def test_a_friend_far_away_or_somewhere_else_is_too_far(self):
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("Walk closer to Zoe", self.give(self.mia, self.zoe, key)["error"])
        self.spot(self.ben)["loc"] = 7
        self.assertIn("isn't here", self.give(self.mia, self.ben, key)["error"])
        self.assertIn("isn't here", self.give(self.mia, self.mia, key)["error"])
        self.assertEqual(len(server.pixel_entry(self.mia)["made"]), 1)

    def test_only_your_own_things(self):
        key = self.make(self.ben)["item"]["key"]
        server.pixel_entry(self.mia)["made"].clear()
        self.assertEqual(self.give(self.mia, self.ben, key)["error"], "bad")
        self.assertEqual(self.give(self.mia, self.ben, "rug")["error"], "bad")

    def test_a_worn_hat_comes_off_when_it_is_given(self):
        key = self.make(self.mia, "hat")["item"]["key"]
        server.room_do(self.mia, {"what": "wear", "slot": "hat", "item": key})
        self.assertTrue(self.give(self.mia, self.ben, key)["ok"])
        self.assertNotIn("hat", server.pixel_entry(self.mia)["wear"])
        self.assertEqual(self.events("wear")[-1]["wear"], {})
        ben = server.pixel_entry(self.ben)
        self.assertEqual(ben["mywear"][0]["slot"], "hat")
        self.assertTrue(server.room_do(self.ben, {"what": "wear", "slot": "hat", "item": ben["mywear"][0]["key"]})["ok"])

    def test_given_again_keeps_who_drew_it(self):
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        self.clock += 10
        self.spot(self.zoe)["x"] = 200
        self.give(self.ben, self.zoe, server.pixel_entry(self.ben)["made"][0]["key"])
        got = server.pixel_entry(self.zoe)["made"][0]
        self.assertEqual((got["by"], got["from"]), ("Mia", "Ben"))
        self.assertEqual(server.pixel_feed[-1]["text"], "🎁 Ben gave Zoe a cake!")

    def test_a_full_bag_says_so(self):
        server.pixel_entry(self.ben)["made"] = [{"key": f"mk:{i}", "kind": "snack", "name": "Pie", "art": {}, "by": "Ben"} for i in range(pixel.MADE_MAX)]
        key = self.make(self.mia)["item"]["key"]
        self.assertIn("bag is full", self.give(self.mia, self.ben, key)["error"])
        self.assertEqual(len(server.pixel_entry(self.mia)["made"]), 1)

    def test_not_too_fast(self):
        a, b = self.make(self.mia)["item"]["key"], self.make(self.mia)["item"]["key"]
        self.assertTrue(self.give(self.mia, self.ben, a)["ok"])
        self.assertEqual(self.give(self.mia, self.ben, b)["error"], "wait")

    def test_not_to_a_friend_in_a_game(self):
        key = self.make(self.mia)["item"]["key"]
        self.assertTrue(server.room_do(self.ben, {"what": "game", "action": "create", "kind": "tag"})["ok"])
        self.assertTrue(server.room_do(self.zoe, {"what": "game", "action": "join"})["ok"])
        self.assertTrue(server.room_do(self.ben, {"what": "game", "action": "start"})["ok"])
        server.pixel_room["game"]["phase"] = "playing"
        self.assertIn("playing a game", self.give(self.mia, self.ben, key)["error"])

    def test_a_hidden_name_stays_hidden(self):
        server.room_do(self.mia, {"what": "hidename", "on": True})
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        got = server.pixel_entry(self.ben)["made"][0]
        self.assertEqual((got["by"], got["from"]), ("Secret pal", "Secret pal"))


class Using(Made):
    def test_eating_a_snack_says_thank_you_to_who_gave_it(self):
        key = self.make(self.mia)["item"]["key"]
        self.give(self.mia, self.ben, key)
        mine = server.pixel_entry(self.ben)["made"][0]["key"]
        out = server.room_do(self.ben, {"what": "eat", "item": mine})
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["made"], [])
        e = self.events("eat")[-1]
        self.assertTrue(e["word"].endswith("Thank you, Mia!"))
        self.assertIn(e["word"].split(" Thank")[0], pixel.SNACK_WORDS)
        self.assertEqual(e["art"]["rows"], ["1111", "1111"])

    def test_only_a_snack_can_be_eaten(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        self.assertEqual(server.room_do(self.mia, {"what": "eat", "item": key})["error"], "bad")

    def test_holding_a_toy_shows_for_everyone_even_after_coming_back(self):
        key = self.make(self.mia, "toy", "Kite")["item"]["key"]
        self.assertTrue(server.room_do(self.mia, {"what": "hold", "item": key})["ok"])
        self.assertEqual(self.events("hold")[-1]["art"]["rows"], ["1111", "1111"])
        self.assertEqual(server.room_row(self.spot(self.mia))["hold"]["rows"], ["1111", "1111"])
        self.assertTrue(server.room_do(self.mia, {"what": "toss"})["ok"])
        self.assertEqual(server.room_do(self.mia, {"what": "toss"})["error"], "wait")
        server.room_do(self.mia, {"what": "leave"})
        server.room_do(self.mia, {"what": "join"})
        self.assertEqual(self.spot(self.mia)["hold"]["rows"], ["1111", "1111"])
        server.room_do(self.mia, {"what": "hold", "item": None})
        self.assertIsNone(self.events("hold")[-1]["art"])
        self.assertEqual(server.room_do(self.mia, {"what": "toss"})["error"], "Hold a toy first.")

    def test_giving_away_a_held_toy_empties_your_hands(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        server.room_do(self.mia, {"what": "hold", "item": key})
        self.give(self.mia, self.ben, key)
        self.assertIsNone(self.spot(self.mia)["hold"])
        self.assertIsNone(server.pixel_entry(self.mia)["holding"])

    def test_a_home_thing_goes_out_in_a_home_once(self):
        key = self.make(self.mia, "home", "Lamp")["item"]["key"]
        self.assertEqual(server.room_do(self.mia, {"what": "hold", "item": key})["error"], "bad")
        home = server.home_of(server.pixel_entry(self.mia))
        server.room_do(self.mia, {"what": "home", "who": "mine"})
        self.assertEqual(self.spot(self.mia)["loc"], home["id"])
        out = server.room_do(self.mia, {"what": "furnish", "key": key, "x": 200, "y": .5})
        self.assertTrue(out["ok"], out)
        self.assertEqual(home["items"][0]["art"]["rows"], ["1111", "1111"])
        self.assertIn("out already", server.room_do(self.mia, {"what": "furnish", "key": key, "x": 250, "y": .5})["error"])
        view = server.home_view(self.mia, self.ben)
        self.assertEqual(view["items"][0]["name"], "Lamp")
        self.assertTrue(server.room_do(self.mia, {"what": "toy", "name": "admire", "x": 200, "y": .5})["ok"])
        # Thrown away, it's gone from the home too.
        self.assertTrue(server.room_do(self.mia, {"what": "unmake", "item": key})["ok"])
        self.assertEqual(home["items"], [])

    def test_a_toy_or_snack_is_not_furniture(self):
        key = self.make(self.mia, "toy")["item"]["key"]
        server.room_do(self.mia, {"what": "home", "who": "mine"})
        self.assertEqual(server.room_do(self.mia, {"what": "furnish", "key": key, "x": 200, "y": .5})["error"], "bad")

    def test_throwing_away(self):
        key = self.make(self.mia, "face")["item"]["key"]
        self.assertTrue(server.room_do(self.mia, {"what": "unmake", "item": key})["ok"])
        self.assertEqual(server.pixel_entry(self.mia)["mywear"], [])
        self.assertEqual(server.room_do(self.mia, {"what": "unmake", "item": key})["error"], "bad")

    def test_the_bag(self):
        self.make(self.mia)
        out = server.room_do(self.mia, {"what": "bag"})
        self.assertEqual([m["name"] for m in out["made"]], ["Cake"])


if __name__ == "__main__":
    unittest.main()


class Coded(Made):
    """💻 A home thing can have code: clicking it at home runs its on_click."""
    CODE = 'def on_click():\n    jump()\n    say("Hi")\n'

    def lamp_at_home(self):
        key = self.make(self.mia, "home", "Lamp")["item"]["key"]
        server.room_do(self.mia, {"what": "home", "who": "mine"})
        self.assertTrue(server.room_do(self.mia, {"what": "furnish", "key": key, "x": 200, "y": .5})["ok"])
        home = server.home_of(server.pixel_entry(self.mia))
        return key, next(i for r in server.home_rooms(home) for i in r["items"] if i["key"] == key)

    def save(self, p, key, code):
        return server.made_code_save(p, {"key": key, "code": code})

    def test_only_a_home_thing_takes_code(self):
        snack = self.make(self.mia)["item"]["key"]
        self.assertEqual(self.save(self.mia, snack, self.CODE)["error"], "bad")
        key, _ = self.lamp_at_home()
        self.assertEqual(self.save(self.ben, key, self.CODE)["error"], "bad")      # not Ben's
        self.assertTrue(self.save(self.mia, key, self.CODE)["ok"])
        self.assertEqual(server.made_item(server.pixel_entry(self.mia), key)["code"], self.CODE)
        self.assertTrue(self.save(self.mia, key, "  ")["ok"])
        self.assertNotIn("code", server.made_item(server.pixel_entry(self.mia), key))

    def test_the_home_marks_it_coded_and_a_click_plays_it_for_everyone_there(self):
        key, item = self.lamp_at_home()
        view = lambda: server.home_view(self.mia, self.mia)["items"]
        self.assertNotIn("coded", view()[0])
        self.save(self.mia, key, self.CODE)
        self.assertTrue(view()[0]["coded"])
        out = server.room_do(self.mia, {"what": "poke", "piece": server.MADE_ROW + item["id"]})
        self.assertTrue(out["ok"], out)
        poke = self.events("poke")[-1]
        self.assertEqual(poke["piece"], server.MADE_ROW + item["id"])
        # say("Hi") isn't on the tap list, and typing is off, so friends don't see the words.
        self.assertEqual([s["do"] for s in poke["steps"]], ["jump"])
        self.assertEqual(item["clicks"], 1)

    def test_a_bug_tells_the_owner_the_line(self):
        key, item = self.lamp_at_home()
        self.save(self.mia, key, "def on_click():\n    jumpp()\n")
        out = server.room_do(self.mia, {"what": "poke", "piece": server.MADE_ROW + item["id"]})
        self.assertEqual(out["line"], 2)

    def test_try_runs_the_code_without_saving(self):
        key, _ = self.lamp_at_home()
        out = server.pixel_post("/pixel/thing/try", {"id": self.mia["id"], "key": key, "code": self.CODE, "clicks": 1})
        self.assertEqual([s["do"] for s in out["steps"]], ["jump", "say"])
        self.assertNotIn("code", server.made_item(server.pixel_entry(self.mia), key))

    def test_the_code_goes_with_it_as_a_present(self):
        key, _ = self.lamp_at_home()
        self.save(self.mia, key, self.CODE)
        self.spot(self.mia).update(loc=0, x=100)
        self.assertTrue(self.give(self.mia, self.ben, key)["ok"])
        self.assertEqual(server.pixel_entry(self.ben)["made"][0]["code"], self.CODE)


class TeacherNames(Made):
    def test_the_teacher_sees_typed_names_and_can_rename_or_hide_one(self):
        typed = self.make(self.mia, "toy", "Zoomy")["item"]
        self.make(self.ben, "toy", "Ball")            # an idea from the list isn't shown
        listed = server.pixel_teacher({"action": "made_list"})["things"]
        self.assertEqual([(t["student"], t["name"]) for t in listed], [("Mia", "Zoomy")])
        out = server.pixel_teacher({"action": "made_rename", "id": self.mia["id"], "thing": typed["key"], "name": "Rocket car"})
        self.assertEqual(out["name"], "Rocket car")
        out = server.pixel_teacher({"action": "made_rename", "id": self.mia["id"], "thing": typed["key"], "name": ""})
        self.assertEqual(out["name"], "Toy")
        self.assertEqual(server.made_item(server.pixel_entry(self.mia), typed["key"])["name"], "Toy")
        self.assertEqual(server.pixel_teacher({"action": "made_list"})["things"], [])
