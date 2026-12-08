"""🐾 Pets: tap an egg to hatch it, a pet follows your pal, friends pat it."""
import re
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_more_fun import Room


class Pets(Room):
    def setUp(self):
        super().setUp()
        shiny = patch.object(server.random, "randrange", return_value=1)       # no surprise shiny pets, unless a test asks
        shiny.start()
        self.addCleanup(shiny.stop)

    def pet(self, p, **data):
        return server.room_do(p, dict(data, what="pet"))

    def hatch(self, p, egg=0):
        out = None
        for _ in range(pixel.PET_WARM):
            out = self.pet(p, do="warm", egg=egg)
        return out

    def test_everyone_starts_with_one_free_egg(self):
        entry = server.pixel_entry(self.mia)
        self.assertEqual(entry["eggs"], [{"egg": "egg", "warm": 0}])
        self.assertEqual(entry["pets"], [])
        self.assertIsNone(self.spot(self.mia)["pet"])

    def test_taps_warm_an_egg_and_the_last_one_hatches_it(self):
        for n in range(1, pixel.PET_WARM):
            out = self.pet(self.mia, do="warm", egg=0)
            self.assertEqual((out["warm"], out["hatched"]), (n, None))
        out = self.pet(self.mia, do="warm", egg=0)
        kind = out["hatched"]["kind"]
        self.assertEqual(pixel.PETS[kind]["egg"], "egg")
        self.assertTrue(out["hatched"]["new"])
        self.assertEqual(out["eggs"], [])
        self.assertEqual(out["pets"], [{"kind": kind, "name": pixel.PETS[kind]["name"]}])
        self.assertEqual(out["out"], 0)       # straight out with you
        self.assertEqual(self.spot(self.mia)["pet"]["kind"], kind)
        self.assertEqual(self.events("pet")[-1]["pet"]["kind"], kind)
        self.assertEqual(self.events("hatched")[-1]["pet"], kind)
        self.assertEqual(server.room_row(self.spot(self.mia))["pet"]["kind"], kind)

    def test_the_class_screen_counts_pets_and_names_the_most_loved(self):
        self.assertIsNone(server.room_view(None, -1)["pets"])
        self.hatch(self.mia)
        self.assertEqual(server.room_view(None, -1)["pets"], {"count": 1, "kinds": 1, "top": None})
        self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])
        top = server.room_view(None, -1)["pets"]["top"]
        self.assertEqual((top["owner"], top["love"]), ("Mia", 1))
        self.assertNotIn("pets", server.room_view(self.mia, -1))          # only on the class screen

    def test_the_teacher_overview_has_each_pet_for_the_class_poster(self):
        self.hatch(self.mia)
        rows = {r["name"]: r for r in server.pixel_overview()["students"]}
        self.assertEqual(rows["Mia"]["pet"]["kind"], server.pixel_entry(self.mia)["pets"][0]["kind"])
        self.assertIsNone(rows["Ben"]["pet"])
        with open("pixel_teacher.html", encoding="utf-8") as f:
            self.assertIn('<script src="/pixel/stage.js">', f.read())

    def test_hatching_counts_for_the_recap(self):
        self.hatch(self.mia)
        self.assertEqual(server.pixel_recap_view()["hatched"], 1)

    def test_hatching_earns_trophies(self):
        out = self.hatch(self.mia)
        self.assertEqual([b["name"] for b in out["hatched"]["badges"]], ["Pet Pal"])
        self.assertIn("hatch", server.pixel_entry(self.mia)["badges"])
        server.pixel_entry(self.mia)["eggs"].append({"egg": "egg", "warm": 0})
        self.assertEqual(self.hatch(self.mia)["hatched"]["badges"], [])      # once

    def test_a_rare_hatch_is_shiny(self):
        with patch.object(server.random, "randrange", return_value=0):
            out = self.hatch(self.mia)
        self.assertTrue(out["hatched"]["shiny"])
        self.assertTrue(self.spot(self.mia)["pet"]["shiny"])
        self.assertTrue(any("SHINY" in f["text"] for f in server.pixel_feed))
        self.assertTrue(self.events("hatched")[-1]["shiny"])
        self.assertTrue(server.room_moment(self.events("hatched")[-1]))          # the class screen hears about it
        day = server.pixel_day()
        self.assertTrue(any("SHINY" in o["text"] for o in server.pixel_recap_shoutouts(day, day["kids"])))
        server.pixel_entry(self.ben)["eggs"] = [{"egg": "egg", "warm": 0}]
        with patch.object(server.random, "randrange", return_value=1):
            self.assertFalse(self.hatch(self.ben)["hatched"]["shiny"])

    def test_an_egg_gives_every_pet_once_before_any_twice(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 10_000
        pool = [k for k, p in pixel.PETS.items() if p["egg"] == "spotty"]
        got = []
        for _ in pool:
            self.assertTrue(self.pet(self.mia, do="buy", egg="spotty")["ok"])
            got.append(self.hatch(self.mia, len(entry["eggs"]) - 1)["hatched"]["kind"])
        self.assertEqual(sorted(got), sorted(pool))

    def test_buying_costs_coins_and_says_how_many_more(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 50
        out = self.pet(self.mia, do="buy", egg="egg")
        self.assertEqual((out["coins"], len(out["eggs"])), (10, 2))
        self.assertIn("80 more coins", self.pet(self.mia, do="buy", egg="spotty")["error"])
        self.assertEqual(self.pet(self.mia, do="buy", egg="dino")["error"], "bad")
        self.assertEqual(entry["coins"], 10)

    def test_the_snow_egg_is_only_sold_in_winter(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 500
        self.winter = False
        self.assertIn("Snow Village", self.pet(self.mia, do="buy", egg="snow")["error"])
        self.winter = True
        self.assertTrue(self.pet(self.mia, do="buy", egg="snow")["ok"])
        kind = self.hatch(self.mia, 1)["hatched"]["kind"]
        self.assertEqual(pixel.PETS[kind]["egg"], "snow")

    def test_eggs_waiting_have_a_limit(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 10_000
        while len(entry["eggs"]) < pixel.EGG_MAX:
            self.assertTrue(self.pet(self.mia, do="buy", egg="egg")["ok"])
        self.assertIn("Hatch", self.pet(self.mia, do="buy", egg="egg")["error"])

    def test_take_out_switch_and_leave_at_home(self):
        entry = server.pixel_entry(self.mia)
        entry["eggs"].append({"egg": "egg", "warm": 0})
        self.hatch(self.mia)
        self.hatch(self.mia)
        self.assertEqual(entry["pet_out"], 1)
        self.assertEqual(self.pet(self.mia, do="out", pet=0)["out"], 0)
        self.assertEqual(self.spot(self.mia)["pet"]["kind"], entry["pets"][0]["kind"])
        self.assertEqual(self.pet(self.mia, do="out", pet=0)["out"], -1)      # the same one again: leave it at home
        self.assertIsNone(self.spot(self.mia)["pet"])
        self.assertEqual(self.pet(self.mia, do="out", pet=5)["error"], "bad")
        self.assertEqual(self.pet(self.mia, do="out", pet="0")["error"], "bad")

    def test_names_are_picked_not_typed(self):
        self.hatch(self.mia)
        out = self.pet(self.mia, do="name", pet=0, name="Mochi")
        self.assertEqual(out["pets"][0]["name"], "Mochi")
        self.assertEqual(self.spot(self.mia)["pet"]["name"], "Mochi")
        self.assertEqual(self.pet(self.mia, do="name", pet=0, name="Something rude")["error"], "bad")
        kind = out["pets"][0]["kind"]
        self.assertTrue(self.pet(self.mia, do="name", pet=0, name=pixel.PETS[kind]["name"])["ok"])     # back to its own name

    def test_a_friend_pats_a_pet_nearby(self):
        self.hatch(self.mia)
        out = self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])
        self.assertTrue(out["ok"])
        self.assertEqual(self.events("patted")[-1]["seat"], self.spot(self.mia)["seat"])
        self.assertEqual(self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])["error"], "wait")
        self.clock += pixel.PAT_GAP
        self.assertTrue(self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])["ok"])
        self.assertEqual(self.pet(self.mia, do="pat", seat=self.spot(self.ben)["seat"])["error"], "bad")     # Ben has no pet out
        self.spot(self.ben)["loc"] = 99
        self.clock += pixel.PAT_GAP
        self.assertEqual(self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])["error"], "bad")     # not in the same place

    def test_tricks_need_a_pet_out_and_a_short_gap(self):
        self.assertEqual(self.pet(self.mia, do="trick", name="hop")["error"], "bad")
        self.hatch(self.mia)
        self.assertTrue(self.pet(self.mia, do="trick", name="hop")["ok"])
        self.assertEqual(self.events("pettrick")[-1]["name"], "hop")
        self.assertEqual(self.pet(self.mia, do="trick", name="spin")["error"], "wait")
        self.clock += pixel.PAT_GAP
        self.assertEqual(self.pet(self.mia, do="trick", name="fly")["error"], "bad")

    def test_pets_at_home_live_in_rooms_and_the_one_out_is_with_you(self):
        entry = server.pixel_entry(self.mia)
        entry["eggs"] += [{"egg": "egg", "warm": 0}, {"egg": "egg", "warm": 0}]
        for _ in range(3):
            self.hatch(self.mia)
        view = server.home_view(self.mia, self.ben)
        self.assertEqual(len(view["pets"]), 2)                 # the third is out with Mia
        self.assertTrue(all(0 <= p["room"] < len(view["rooms"]) for p in view["pets"]))
        server.room_do(self.mia, {"what": "leave"})
        self.assertEqual(len(server.home_view(self.mia, self.ben)["pets"]), 3)     # Mia went home: all three are there

    def test_pats_and_tricks_give_love_up_to_a_daily_limit_and_win_a_bow(self):
        self.hatch(self.mia)
        seat = self.spot(self.mia)["seat"]
        for _ in range(9):
            self.clock += pixel.PAT_GAP
            self.pet(self.ben, do="pat", seat=seat)
        self.assertEqual(server.pixel_entry(self.mia)["pets"][0]["love"], 9)
        self.assertEqual(self.spot(self.mia)["pet"]["dress"], [])
        self.clock += pixel.PAT_GAP
        self.pet(self.mia, do="trick", name="love")
        self.assertEqual(self.spot(self.mia)["pet"]["dress"], ["bow"])
        self.assertIn("won a bow", self.events("float")[-1]["text"])
        self.assertIn("won a bow", server.pixel_feed[-1]["text"])
        for _ in range(20):
            self.clock += pixel.PAT_GAP
            self.spot(self.mia)["seen"] = self.clock        # Mia is still here (quiet pals leave after a while)
            self.pet(self.zoe, do="pat", seat=seat)
        self.assertEqual(server.pixel_entry(self.mia)["pets"][0]["love"], pixel.PET_LOVE_DAY)     # full for today
        self.day = "2026-11-17"
        self.clock += pixel.PAT_GAP
        self.spot(self.mia)["seen"] = self.clock
        self.pet(self.zoe, do="pat", seat=seat)
        self.assertEqual(server.pixel_entry(self.mia)["pets"][0]["love"], pixel.PET_LOVE_DAY + 1)

    def test_a_snack_from_the_bag_feeds_the_pet(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 100
        rows = ["." * pixel.MADE_GRID] + [".1111" + "." * (pixel.MADE_GRID - 5)] * 2 + ["." * pixel.MADE_GRID] * (pixel.MADE_GRID - 3)
        item = server.room_do(self.mia, {"what": "make", "kind": "snack", "name": "Cake", "rows": rows})["item"]
        self.assertEqual(self.pet(self.mia, do="snack", item=item["key"])["error"], "bad")      # no pet out yet
        self.hatch(self.mia)
        out = self.pet(self.mia, do="snack", item=item["key"])
        self.assertEqual(out["made"], [])
        self.assertEqual(entry["pets"][0]["love"], pixel.PET_SNACK_LOVE)
        self.assertEqual(self.pet(self.mia, do="snack", item=item["key"])["error"], "bad")      # it's eaten

    def test_a_pet_wears_a_hat_its_owner_has(self):
        entry = server.pixel_entry(self.mia)
        self.hatch(self.mia)
        self.assertEqual(self.pet(self.mia, do="hat", pet=0, hat="tophat")["error"], "bad")      # not Mia's
        entry["gifts"].append("tophat")
        self.assertTrue(self.pet(self.mia, do="hat", pet=0, hat="tophat")["ok"])
        self.assertEqual(self.spot(self.mia)["pet"]["hat"], "tophat")
        self.assertEqual(self.pet(self.mia, do="hat", pet=0, hat="shades")["error"], "bad")      # not a hat
        self.assertTrue(self.pet(self.mia, do="hat", pet=0, hat=None)["ok"])
        self.assertIsNone(self.spot(self.mia)["pet"]["hat"])

    def test_patting_friends_pets_is_a_recap_shout_out(self):
        self.hatch(self.mia)
        for _ in range(3):
            self.clock += pixel.PAT_GAP
            self.pet(self.ben, do="pat", seat=self.spot(self.mia)["seat"])
        day = server.pixel_day()
        self.assertEqual(day["kids"][self.ben["id"]]["pats"], 3)
        texts = [s["text"] for s in server.pixel_recap_shoutouts(day, day["kids"])]
        self.assertTrue(any("Ben gave friends' pets 3 pats" in t for t in texts), texts)

    def test_the_hoop_in_the_pet_park_sends_where_it_is(self):
        self.hatch(self.mia)
        self.assertTrue(self.pet(self.mia, do="trick", name="hop", at=500, deep=.18)["ok"])
        e = self.events("pettrick")[-1]
        self.assertEqual((e["at"], e["deep"]), (500, .18))
        self.clock += pixel.PAT_GAP
        self.pet(self.mia, do="trick", name="hop", at=10 ** 9, deep=5)       # off the world: just a hop
        self.assertNotIn("at", self.events("pettrick")[-1])

    def test_the_hoop_is_a_job_on_days_it_comes_up(self):
        jobs = server.day_jobs(server.pixel_entry(self.mia))
        jobs["keys"] = ["hoop", "clap", "visit"]
        self.hatch(self.mia)
        self.pet(self.mia, do="trick", name="hop", at=500, deep=.18)
        self.assertEqual(jobs["have"].get("hoop"), 1)

    def test_forged_requests_are_turned_away_not_crashing(self):
        self.hatch(self.mia)
        for data in ({"do": "buy", "egg": ["egg"]}, {"do": "buy", "egg": {"a": 1}}, {"do": "hat", "pet": 0, "hat": ["tophat"]},
                     {"do": "trick", "name": ["hop"]}, {"do": "name", "pet": 0, "name": ["Mochi"]}, {"do": "pat", "seat": [1]},
                     {"do": "snack", "item": ["x"]}, {"do": "out", "pet": [0]}, {"do": ["warm"]}):
            self.assertIn("error", self.pet(self.mia, **data), data)

    def test_collars_are_bought_once_then_free_to_swap(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = 40
        self.hatch(self.mia)
        out = self.pet(self.mia, do="collar", pet=0, collar="bell")
        self.assertEqual((out["coins"], out["collars"]), (10, ["bell"]))
        self.assertEqual(self.spot(self.mia)["pet"]["collar"], "bell")
        self.assertIn("more coins", self.pet(self.mia, do="collar", pet=0, collar="rainbow")["error"])
        self.assertTrue(self.pet(self.mia, do="collar", pet=0, collar=None)["ok"])
        self.assertEqual(self.pet(self.mia, do="collar", pet=0, collar="bell")["coins"], 10)      # already hers: free
        self.assertEqual(self.pet(self.mia, do="collar", pet=0, collar="sock")["error"], "bad")
        self.assertEqual(self.pet(self.mia, do="collar", pet=0, collar=["red"])["error"], "bad")

    def test_bad_requests(self):
        for data in ({"do": "warm", "egg": 3}, {"do": "warm", "egg": "0"}, {"do": "warm"}, {"do": "fly"}, {},
                     {"do": "name", "pet": 0, "name": "Mochi"}):
            self.assertEqual(self.pet(self.mia, **data)["error"], "bad", data)

    def test_the_page_gets_everything_it_needs(self):
        hang = server.pixel_state(self.mia)["hang"]
        for key in ("pets", "pet_out", "eggs", "pet_kinds", "egg_kinds", "pet_names", "pet_warm"):
            self.assertIn(key, hang)

    def test_every_pet_and_egg_has_a_picture_and_a_place(self):
        with open("pixel_stage.js", encoding="utf-8") as f:
            stage = f.read()
        art = set(re.findall(r'"([a-z]+)":\{"rows"', stage))
        self.assertEqual(art, set(pixel.PETS))
        for pet in pixel.PETS.values():
            self.assertIn(pet["egg"], pixel.EGGS)
        for egg in pixel.EGGS:
            self.assertTrue(any(p["egg"] == egg for p in pixel.PETS.values()), egg)
        with open("pixel_pets.js", encoding="utf-8") as f:
            panel = f.read()
        for egg in pixel.EGGS:
            self.assertIn(egg + ":", panel.split("EGG_INK")[1].split(";")[0])


    def test_hatching_different_pets_unlocks_paw_sparkles(self):
        entry = server.pixel_entry(self.mia)
        entry["pets"] = [{"kind": "puppy", "name": "Puppy"}, {"kind": "puppy", "name": "Puppy"}, {"kind": "frog", "name": "Frog"}]
        self.assertEqual(server.pixel_progress(entry)["pets"], 2)
        self.assertNotIn("pawspark", server.pixel_owned(entry))
        entry["pets"].append({"kind": "fox", "name": "Fox"})
        self.assertIn("pawspark", server.pixel_owned(entry))

    def test_a_child_who_saw_last_weeks_new_card_sees_the_pets_one(self):
        entry = server.pixel_entry(self.mia)
        entry["news"] = 1
        self.assertEqual(server.pixel_state(self.mia)["news"], 0)
        self.assertTrue(server.pixel_post("/pixel/news", {"id": self.mia["id"]})["ok"])
        self.assertEqual(server.pixel_state(self.mia)["news"], 1)


class ChapterEgg(Room):
    def test_the_last_mission_of_a_chapter_gives_an_egg(self):
        entry = server.pixel_entry(self.mia)
        first = [lv for lv in pixel.LEVELS if lv["chapter"] == 2]        # every third chapter has an egg
        entry["solved"] = {}
        server.pixel_class["open"] = len(pixel.LEVELS)
        with patch.object(server, "save_state"):
            outs = [server.pixel_post("/pixel/run", {"id": self.mia["id"], "level": lv["key"], "code": lv["reference"]}) for lv in first]
        self.assertTrue(all("egg" not in out["rewards"] for out in outs[:-1]))
        self.assertEqual(outs[-1]["rewards"]["egg"], "egg")
        self.assertEqual(entry["eggs"][-1], {"egg": "egg", "warm": 0})

    def test_every_third_chapter_has_an_egg_and_the_last_is_golden(self):
        self.assertEqual(list(pixel.CHAPTER_EGGS.values()), ["egg", "egg", "spotty", "spotty", "spotty", "spotty", "spotty", "spotty", "spotty", "spotty", "golden"])     # 33 chapters since 🐣 My Own Kind of Thing
        self.assertEqual(pixel.CHAPTER_EGGS["e"], "egg")         # 🐾 Pet Tricks gives a pet egg
        self.assertEqual(pixel.CHAPTER_EGGS[pixel.CHAPTERS[-1]["key"]], "golden")
        out = server.pixel_post("/pixel/run", {"id": self.mia["id"], "level": "a1", "code": pixel.LEVEL_BY_KEY["a1"]["reference"]})
        self.assertNotIn("egg", out.get("rewards", {}))


class PartyEggs(Room):
    def test_after_the_last_reward_each_party_is_an_egg_for_everyone(self):
        meter = server.hang_meter()
        meter.update(level=len(pixel.HANG_REWARDS), points=0, museum=True)     # 🏛️ the Museum is the party after the last reward
        self.assertEqual(server.hang_view()["next"], "🥚 A spotty egg for everyone")
        mia, ben = server.pixel_entry(self.mia), server.pixel_entry(self.ben)
        server.hang_fill(pixel.party_goal(meter["level"]))
        self.assertEqual(meter["eggs"], 1)
        self.assertEqual(self.events("party")[-1]["reward"]["kind"], "egg")
        self.assertEqual(self.pet(self.mia, do="list")["eggs"][-1], {"egg": "spotty", "warm": 0})
        self.assertEqual(len(self.pet(self.mia, do="list")["eggs"]), 2)        # only once
        for _ in range(2):
            server.hang_fill(pixel.party_goal(meter["level"]))
        self.assertEqual(server.hang_view()["next"], "🥚 A spotty egg for everyone")
        server.pixel_state(self.ben)              # Ben was away for all three: he gets the last two
        self.assertEqual([e["egg"] for e in ben["eggs"]], ["egg", "spotty", "golden"])

    def test_the_teacher_gives_everyone_an_egg(self):
        out = server.pixel_teacher({"key": server.ADMIN_KEY, "action": "eggs"})
        self.assertEqual(out, {"ok": True, "egg": "spotty"})
        self.assertEqual(self.events("party")[-1]["reward"]["kind"], "egg")
        self.assertEqual(server.pixel_state(self.zoe)["hang"]["eggs"][-1], {"egg": "spotty", "warm": 0})

    def pet(self, p, **data):
        return server.room_do(p, dict(data, what="pet"))


class PetChapterOrder(unittest.TestCase):
    def setUp(self):
        self.saved = server.players, server.pixel_class
        self.addCleanup(lambda: setattr(server, "players", self.saved[0]) or setattr(server, "pixel_class", self.saved[1]))

    def test_the_teachers_open_index_moves_past_the_pet_missions(self):
        old = [k for k in pixel.LEVEL_ORDER if k not in pixel.PET_KEYS]      # a class saved after Dress Up, before pets
        for key in ("h3", "d3", "t1", "g3"):
            with self.subTest(open=key):
                server.players = {"kid": {"id": "kid", "name": "Mia"}}
                server.pixel_class = {"open": old.index(key), "dressup": 1}
                with patch.object(server, "pixel_save_soon"):
                    entry = server.pixel_entry(server.players["kid"])
                    self.assertEqual(pixel.LEVEL_ORDER[server.pixel_frontier(entry)], key)
                    self.assertEqual(server.pixel_class["petch"], 1)

    def test_a_save_past_the_new_chapter_keeps_its_mission_and_sees_pets_open(self):
        server.players = {"kid": {"id": "kid", "name": "Mia", "pixel": {"solved": {k: [True] * 3 for k in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("l2")] if k not in pixel.PET_KEYS},
                                                                        "reached": "l2"}}}
        server.pixel_class = {"open": 0, "dressup": 1}
        with patch.object(server, "pixel_save_soon"):
            entry = server.pixel_entry(server.players["kid"])
            self.assertEqual(pixel.LEVEL_ORDER[server.pixel_frontier(entry)], "l2")
            self.assertTrue(server.pixel_is_open(entry, "e1"))


class PetPark(unittest.TestCase):
    def test_the_pet_park_is_a_place_in_every_list(self):
        self.assertEqual(pixel.HANG_REWARDS[-1], {"kind": "place", "key": "petpark", "name": "🐾 Pet Park"})
        self.assertIn("petpark", pixel.HANG_WORLD)
        self.assertIn("petpark", pixel.CHEST_SPOTS)
        self.assertIn("petpark", pixel.CHEST_TIER)
        self.assertIn("petpark", server.PLACE_WORDS)
        self.assertEqual([k for k in pixel.HANG_FINDS if k.startswith("petpark")], ["petpark0", "petpark1", "petpark2"])
        for page, needle in (("pixel_hangout.js", "    petpark: {"), ("pixel_room.js", "petpark: ["), ("pixel_show.html", "petpark:"),
                             ("pixel_teacher.html", "petpark:"), ("pixel_stage.js", "petpark:")):
            with open(page, encoding="utf-8") as f:
                self.assertIn(needle, f.read(), page)

    def test_a_class_past_every_reward_has_it_already_and_still_gets_eggs(self):
        saved = server.pixel_class
        self.addCleanup(lambda: setattr(server, "pixel_class", saved))
        server.pixel_class = {"hang": {"points": 6, "level": 11}}       # your class
        self.assertIn("petpark", server.hang_places())
        self.assertEqual(server.hang_view()["next"], "🏛️ Museum")       # the Museum first, then eggs again
        server.pixel_class["hang"]["museum"] = True
        self.assertEqual(server.hang_view()["next"], "🥚 A spotty egg for everyone")


class PetChest(unittest.TestCase):
    def test_the_pet_park_chest_wants_pet_code_and_each_answer_opens_it(self):
        for job in pixel.PET_CHEST_JOBS:
            with self.subTest(job=job["job"]):
                self.assertTrue(pixel.race_check(job, job["answer"])["ok"])
                self.assertTrue(pixel.chest_chips(job))
        self.assertIn(pixel.chest_job("petpark", "2026-11-20"), pixel.PET_CHEST_JOBS)
        self.assertNotIn(pixel.chest_job("park", "2026-11-20"), pixel.PET_CHEST_JOBS)

    def test_a_pet_chest_says_what_is_missing_in_words(self):
        job = pixel.PET_CHEST_JOBS[1]
        out = pixel.race_check(job, 'pet("kitten")\npet_trick("fetch")')
        self.assertFalse(out["ok"])
        self.assertIn("Next is 🎾 pet fetch", out["message"])
        self.assertIn("loop", pixel.race_check(job, 'pet("kitten")\npet_trick("fetch")\npet_trick("fetch")\npet_trick("fetch")')["message"])

    def test_other_chests_still_turn_pets_away(self):
        self.assertIn("Code race uses", pixel.race_check(pixel.RACE_JOBS[0][0], 'pet("cat")')["message"])


class PetRace(Room):
    def setUp(self):
        super().setUp()
        for kid in (self.mia, self.ben):
            for _ in range(pixel.PET_WARM):
                server.room_do(kid, {"what": "pet", "do": "warm", "egg": 0})

    def game(self, p, **data):
        return server.room_do(p, dict(data, what="game"))

    def start(self):
        self.assertTrue(self.game(self.mia, action="create", kind="petrace").get("ok", True))
        self.game(self.ben, action="join")
        self.game(self.mia, action="start")
        return server.pixel_room["game"]

    def test_you_need_a_pet_out_to_race(self):
        self.assertIn("Take a pet out", self.game(self.zoe, action="create", kind="petrace")["error"])
        self.game(self.mia, action="create", kind="petrace")
        self.assertIn("Take a pet out", self.game(self.zoe, action="join")["error"])

    def test_the_pets_run_on_their_own_and_one_wins(self):
        game = self.start()
        self.assertEqual(game["phase"], "playing")
        self.assertEqual(set(server.game_view(None)["pos"]), set(game["joined"]))
        for _ in range(80):
            self.clock += 1
            for kid in (self.mia, self.ben):
                self.spot(kid)["seen"] = self.clock
            server.game_tick(self.clock)
            if game["phase"] == "results":
                break
        self.assertEqual(game["phase"], "results")
        self.assertEqual(len(game["done"]), 2)
        winner = game["done"][0]
        self.assertTrue(game["rewards"][winner]["won"])
        self.assertIn("play_petrace", server.pixel_entry(self.mia)["badges"])

    def test_a_cheer_helps_a_little_and_mashing_doesnt_help_more(self):
        game = self.start()
        seat = self.spot(self.mia)["seat"]
        self.game(self.mia, action="cheer")
        self.assertAlmostEqual(game["pos"][seat], server.PETRACE_CHEER)
        self.game(self.mia, action="cheer")                 # too soon: no more
        self.assertAlmostEqual(game["pos"][seat], server.PETRACE_CHEER)
        self.assertEqual(self.events("pettrick")[-1]["seat"], seat)
        self.clock += server.PETRACE_CHEER_GAP
        server.game_tick(self.clock)                         # the pets run on their own in the meantime
        before = game["pos"][seat]
        self.game(self.mia, action="cheer")
        self.assertGreaterEqual(game["pos"][seat] - before, server.PETRACE_CHEER - 1e-9)


class Daily(Room):
    def daily(self, p):
        return server.room_do(p, {"what": "daily"})

    def test_once_a_day(self):
        self.assertTrue(server.pixel_state(self.mia)["hang"]["daily"]["ready"])
        out = self.daily(self.mia)
        self.assertIn(out["prize"]["kind"], ("coins", "egg", "wear"))
        self.assertFalse(out["daily"]["ready"])
        self.assertIn("tomorrow", self.daily(self.mia)["error"])
        self.day = "2026-11-17"
        self.assertTrue(self.daily(self.mia)["ok"])

    def test_every_fifth_day_is_a_golden_egg_and_days_off_lose_nothing(self):
        entry = server.pixel_entry(self.mia)
        prizes = []
        for day in ("2026-11-16", "2026-11-17", "2026-11-20", "2026-11-24", "2026-11-30"):
            self.day = day
            entry["eggs"] = []
            prizes.append(self.daily(self.mia)["prize"])
        self.assertEqual(prizes[-1], {"kind": "egg", "egg": "golden", "name": "Golden egg"})
        self.assertEqual(entry["eggs"], [{"egg": "golden", "warm": 0}])

    def test_each_kind_of_prize_lands(self):
        entry = server.pixel_entry(self.mia)
        seen = set()
        for n in range(60):
            self.day = f"2026-12-{n % 28 + 1:02d}-{n}"
            coins, gifts, eggs = entry["coins"], list(entry["gifts"]), len(entry["eggs"])
            prize = self.daily(self.mia)["prize"]
            seen.add(prize["kind"])
            if prize["kind"] == "coins":
                self.assertTrue(pixel.DAILY_COINS[0] <= entry["coins"] - coins <= pixel.DAILY_COINS[1])
            elif prize["kind"] == "wear":
                self.assertNotIn(prize["key"], gifts)
                self.assertIn(prize["key"], server.pixel_owned(entry))
            else:
                self.assertEqual(len(entry["eggs"]), eggs + 1)
            entry["eggs"] = []
        self.assertEqual(seen, {"coins", "egg", "wear"})

    def test_a_full_nest_gets_coins_instead_of_an_egg(self):
        entry = server.pixel_entry(self.mia)
        entry["eggs"] = [{"egg": "egg", "warm": 0}] * pixel.EGG_MAX
        entry["daily"] = ["", pixel.DAILY_EVERY - 1]
        self.assertNotEqual(self.daily(self.mia)["prize"]["kind"], "egg")



class StagePet(unittest.TestCase):
    def run_code(self, code):
        return pixel.public(pixel.perform(code, commands=pixel.free_commands("m1"), setup=pixel.free_setup(0)))

    def test_a_pet_on_the_free_stage_does_tricks(self):
        out = self.run_code('pet("dog")\npet_trick("fetch")\npet("none")')
        self.assertIsNone(out["error"])
        self.assertEqual([(s["do"], s.get("kind") or s.get("name")) for s in out["steps"]],
                         [("pet", "puppy"), ("pet_trick", "fetch"), ("pet", "none")])

    def test_kind_errors_say_what_to_type(self):
        self.assertIn('pet("puppy")', self.run_code('pet("dino")')["error"])
        self.assertIn("no pet on stage", self.run_code('pet_trick("hop")')["error"])
        self.assertIn('pet_trick("hop")', self.run_code('pet("cat")\npet_trick("dance")')["error"])

    def test_pet_is_a_stage_toy_with_words(self):
        self.assertIn("pet", pixel.STAGE_TOYS)
        with open("pixel_page.js", encoding="utf-8") as f:
            page = f.read()
        self.assertIn("pet_trick:", page)
        with open("pixel_stage.js", encoding="utf-8") as f:
            self.assertIn("async pet_trick(", f.read())


if __name__ == "__main__":
    unittest.main()
