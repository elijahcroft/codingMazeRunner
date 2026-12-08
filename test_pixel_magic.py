"""🪄 Magic, 🏷️ titles and the 🎡 Fun Park."""
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import pixel
import pixel_magic
import server
from test_pixel_bolt import Base as BoltBase

HERE = Path(__file__).parent
CHAPTER = {ch["key"]: [lv["key"] for lv in pixel.LEVELS if lv["chapter"] == i] for i, ch in enumerate(pixel.CHAPTERS)}


ALL_BRICKS = sum(r["bricks"] for r in pixel_magic.RIDES.values()) + pixel_magic.GOLD_BRICKS * len(pixel_magic.RIDES)


class Base(BoltBase):
    def setUp(self):
        super().setUp()
        for p in (self.ana, self.ben):
            entry = server.pixel_entry(p)
            entry["solved"], entry["remixed"], entry["fixed"] = {}, [], []
        server.pixel_class.pop("park", None)
        server.pixel_class.pop("magic_off", None)

    def finish(self, keys, p=None):
        for key in keys:
            server.pixel_entry(p or self.ana)["solved"][key] = [True, True, True]

    def master(self, keys, p=None):
        self.finish(keys, p)
        entry = server.pixel_entry(p or self.ana)
        entry["remixed"] += keys
        entry["fixed"] += [k for k in keys if pixel.LEVEL_BY_KEY[k]["fix"]]

    def good(self, key):
        return {"stars": [True] * 3, "error": None, "steps": [], "line": None, "remix": False, "fix": False}

    def record(self, key, p=None, **more):
        fixing = more.pop("fixing", False)
        return server.pixel_record(p or self.ana, key, pixel.LEVEL_BY_KEY[key]["reference"], dict(self.good(key), **more), fixing=fixing)


class Magic(Base):
    def test_every_chapter_has_its_own(self):
        self.assertEqual(list(pixel_magic.SPELLS), [ch["key"] for ch in pixel.CHAPTERS])
        for what in ("name", "title", "icon"):
            self.assertEqual(len({s[what] for s in pixel_magic.SPELLS.values()}), len(pixel.CHAPTERS), what)
        drawn = re.findall(r"^    (\w+): \{", (HERE / "pixel_magic.js").read_text().split("const SPELLS = {")[1].split("const env2")[0], re.M)
        self.assertEqual(set(drawn), set(pixel_magic.SPELLS))

    def test_the_whole_chapter_wins_it_and_every_gem_makes_it_super(self):
        keys = CHAPTER["a"]
        self.finish(keys[:-1])
        self.assertEqual(server.magic_won(server.pixel_entry(self.ana)), {})
        self.finish(keys)
        self.assertEqual(server.magic_won(server.pixel_entry(self.ana)), {"a": 1})
        self.master(keys)
        self.assertEqual(server.magic_won(server.pixel_entry(self.ana)), {"a": 2})

    def test_a_run_says_when_it_wins_one_once(self):
        keys = CHAPTER["a"]
        for key in keys[:-1]:
            self.assertNotIn("spell", self.record(key))
        self.assertEqual(self.record(keys[-1])["spell"], {"key": "a", "super": False})
        self.assertNotIn("spell", self.record(keys[-1]))
        entry = server.pixel_entry(self.ana)
        entry["remixed"], entry["fixed"] = list(keys), [k for k in keys if pixel.LEVEL_BY_KEY[k]["fix"]][:-1]
        last = [k for k in keys if pixel.LEVEL_BY_KEY[k]["fix"]][-1]
        self.assertEqual(self.record(last, fix=True, fixing=True)["spell"], {"key": "a", "super": True})

    def test_only_magic_that_is_won_works_and_then_it_rests(self):
        self.assertIn("error", self.do("magic", key="a"))
        self.finish(CHAPTER["a"])
        self.assertTrue(self.do("magic", key="a")["ok"])
        event = self.last("magic")
        self.assertEqual((event["key"], event["big"]), ("a", False))
        self.assertIn("ready again", self.do("magic", key="a")["error"])
        server.pixel_room["here"][self.ana["id"]]["magic_until"] = 0
        self.master(CHAPTER["a"])
        self.do("magic", key="a")
        self.assertTrue(self.last("magic")["big"])
        self.assertGreater(self.last("magic")["ms"], event["ms"])

    def test_bad_keys_are_refused(self):
        self.finish(CHAPTER["a"])
        for key in (None, "", "zz", 3, ["a"], {"a": 1}):
            self.assertIn("error", self.do("magic", key=key))
            if key:
                self.assertIn("error", self.do("title", key=key))
            self.assertIn("error", self.do("ride", key=key))

    def test_the_teacher_can_turn_it_off(self):
        self.finish(CHAPTER["a"])
        server.pixel_class["magic_off"] = True
        self.assertIn("resting", self.do("magic", key="a")["error"])
        self.assertFalse(server.magic_view(server.pixel_entry(self.ana))["on"])

    def test_a_sleepy_pal_has_to_code_first(self):
        self.assertLessEqual({"magic", "ride"}, server.POWER_STOPS)
        self.assertNotIn("title", server.POWER_STOPS)

    def test_the_hello_is_for_those_who_had_already_won_some(self):
        new = server.magic_view(server.pixel_entry(self.ben))
        self.assertFalse(new["hello"])
        self.finish(CHAPTER["a"])
        self.assertTrue(server.magic_view(server.pixel_entry(self.ana))["hello"])


class Titles(Base):
    def test_a_title_is_won_worn_and_taken_off(self):
        self.assertIn("error", self.do("title", key="a"))
        self.finish(CHAPTER["a"])
        self.assertTrue(self.do("title", key="a")["ok"])
        row = server.room_row(server.pixel_room["here"][self.ana["id"]])
        self.assertEqual(row["title"], pixel_magic.SPELLS["a"]["title"])
        self.assertTrue(self.do("title", key="")["ok"])
        self.assertEqual(server.room_row(server.pixel_room["here"][self.ana["id"]])["title"], "")

    def test_a_hidden_name_hides_the_title(self):
        self.finish(CHAPTER["a"])
        self.do("title", key="a")
        self.do("hidename", on=True)
        self.assertEqual(server.room_row(server.pixel_room["here"][self.ana["id"]])["title"], "")
        self.assertEqual(self.last("name")["title"], "")
        self.do("hidename", on=False)
        self.assertEqual(self.last("name")["title"], "Rising Star")

    def test_it_can_be_put_on_from_the_treasure_card(self):
        self.finish(CHAPTER["a"])
        self.do("leave")
        self.assertTrue(server.room_do(self.ana, {"what": "title", "key": "a"})["ok"])
        server.room_do(self.ana, {"what": "join"})
        self.assertEqual(server.pixel_room["here"][self.ana["id"]]["title"], "Rising Star")

    def test_every_chapter_wins_the_grand_one(self):
        self.finish(pixel.LEVEL_ORDER)
        self.assertEqual(server.magic_titles(server.pixel_entry(self.ana))["all"], pixel_magic.ALL_TITLE)


class Park(Base):
    def test_stages(self):
        first, second = (pixel_magic.RIDES[k]["bricks"] for k in pixel_magic.RIDE_ORDER[:2])
        self.assertEqual(pixel_magic.stage(0), (0, 0, first))
        self.assertEqual(pixel_magic.stage(first - 1), (0, first - 1, first))
        self.assertEqual(pixel_magic.stage(first), (1, 0, second))
        self.assertEqual(pixel_magic.stage(10 ** 6), (len(pixel_magic.BUILDS), 0, 0))

    def test_a_mission_is_a_brick_once(self):
        out = self.record("a1")
        self.assertEqual((out["bricks"], out["park"]["have"], out["park"]["mine"]), (1, 1, 1))
        self.assertNotIn("bricks", self.record("a1"))
        self.assertEqual(server.park_view(self.ben)["mine"], 0)

    def test_your_turn_and_fix_it_are_bricks_too(self):
        self.record("a1")
        self.assertEqual(self.record("a1", remix=True)["bricks"], 1)
        self.assertEqual(self.record("a1", fix=True, fixing=True)["bricks"], 1)
        self.assertEqual(server.park_now()["bricks"], 3)

    def test_the_last_brick_opens_the_ride_and_names_its_builders(self):
        ride = pixel_magic.RIDE_ORDER[0]
        server.park_now()["bricks"] = pixel_magic.RIDES[ride]["bricks"] - 2
        self.assertIsNone(self.record("a1", self.ben)["ride"])
        self.assertIn("isn't built", self.do("ride", key=ride)["error"])
        self.assertEqual(self.record("a1")["ride"], ride)
        self.assertEqual(self.last("parkopen")["ride"], ride)
        view = server.park_view()
        self.assertEqual(view["open"], [ride])
        self.assertEqual(view["by"][ride], ["Ben", "Ana"])
        server.pixel_entry(self.ben)["hide_name"] = True
        self.assertEqual(server.park_view()["by"][ride], ["Ana"])

    def test_when_everything_is_built_there_are_no_more_bricks(self):
        server.park_now()["bricks"] = ALL_BRICKS
        self.record("a1")
        self.assertEqual(server.pixel_entry(self.ana)["bricks"], 0)
        self.assertIsNone(server.park_view()["next"])

    def test_after_the_last_ride_they_turn_to_gold_one_by_one(self):
        rides = sum(r["bricks"] for r in pixel_magic.RIDES.values())
        server.park_now()["bricks"] = rides
        view = server.park_view()
        self.assertEqual((len(view["open"]), view["gold"], view["next"], view["name"]), (5, [], "carousel", "Gold Carousel"))
        server.park_now()["bricks"] = rides + pixel_magic.GOLD_BRICKS - 1
        self.assertEqual(self.record("a1")["ride"], "gold:carousel")
        self.assertTrue(self.last("parkopen")["gold"])
        view = server.park_view()
        self.assertEqual((view["gold"], view["next"], view["by"]["gold:carousel"]), (["carousel"], "wheel", ["Ana"]))
        self.assertTrue(self.do("ride", key="wheel")["ok"])          # still open while it's being done up

    def test_the_teacher_can_rest_the_rides_and_everyone_gets_off(self):
        server.park_now()["bricks"] = 10 ** 4
        self.do("ride", key="wheel")
        server.pixel_teacher({"action": "magic", "on": False})
        self.assertIsNone(server.pixel_room["here"][self.ana["id"]]["rest"])
        self.assertIn("resting", self.do("ride", key="wheel")["error"])
        server.pixel_teacher({"action": "magic", "on": True})
        self.assertTrue(self.do("ride", key="wheel")["ok"])

    def test_a_ride_takes_only_as_many_as_fit(self):
        server.park_now()["bricks"] = sum(r["bricks"] for r in pixel_magic.RIDES.values())
        self.assertTrue(self.do("ride", key="tower")["ok"])
        self.assertTrue(self.do("ride", key="tower")["ok"])          # already on it
        with patch.dict(pixel_magic.RIDES["tower"], seats=1):
            self.assertIn("full", self.do("ride", self.ben, key="tower")["error"])
        spot = server.pixel_room["here"][self.ana["id"]]
        self.assertEqual(server.hang_places()[spot["x"] // pixel.PLACE_W], pixel_magic.PARK)
        self.assertEqual(server.room_person(spot)["doing"], "🎢 On a ride")
        self.do("walk", x=100, y=.5)
        self.assertIsNone(spot["rest"])

    def test_a_pal_on_a_ride_can_do_no_magic(self):
        server.park_now()["bricks"] = 10 ** 4
        self.finish(CHAPTER["a"])
        self.do("ride", key="wheel")
        self.assertIn("ride", self.do("magic", key="a")["error"])

    def test_fireworks_need_a_rest(self):
        server.park_now()["bricks"] = 10 ** 4
        server.pixel_room["fireworks"] = 0
        self.assertTrue(self.do("ride", key="fireworks")["ok"])
        self.assertIn("loading", self.do("ride", self.ben, key="fireworks")["error"])

    def test_the_place_is_always_there_before_the_ones_that_come_and_go(self):
        for winter in (False, True):
            with patch.object(server, "winter", return_value=winter):
                places = server.hang_places()
                self.assertIn(pixel_magic.PARK, places)
                if winter:
                    self.assertEqual(places[places.index(pixel_magic.PARK) + 1], pixel.VILLAGE)

    def test_drawings_left_in_the_village_move_along_with_it_once(self):
        server.pixel_class.pop("park", None)
        with patch.object(server, "winter", return_value=True):
            edge = server.hang_places().index(pixel_magic.PARK) * pixel.PLACE_W
            server.pixel_class["placed"] = [{"id": 1, "owner": self.ana["id"], "x": 100}, {"id": 2, "owner": self.ana["id"], "x": edge + 40}]
            server.park_now(), server.park_now()
        self.assertEqual([r["x"] for r in server.pixel_class["placed"]], [100, edge + 40 + pixel.PLACE_W])

    def test_the_page_knows_the_same_rides(self):
        js = (HERE / "pixel_park.js").read_text()
        seats = json.loads(re.sub(r"(\w+):", r'"\1":', re.search(r"const SEATS = (\{.*?\});", js)[1]))
        self.assertEqual(seats, {k: r["seats"] for k, r in pixel_magic.RIDES.items()})

    def test_everything_survives_a_save(self):
        self.record("a1")
        json.dumps(server.pixel_class["park"])
        json.dumps(server.park_view(self.ana))
        json.dumps(server.magic_view(server.pixel_entry(self.ana)))


class Pets(Base):
    """🍓 Grow berries: coding grows a pet up."""
    def setUp(self):
        super().setUp()
        for p in (self.ana, self.ben):
            server.pixel_entry(p).update(pets=[{"kind": "puppy", "name": "Puppy"}, {"kind": "frog", "name": "Frog"}], pet_out=0, berries_used=0, pet_ride=False)

    def feed(self, p=None, pet=0):
        return self.do("pet", p, do="feed", pet=pet)

    def test_every_finish_your_turn_and_fix_it_is_one(self):
        entry = server.pixel_entry(self.ana)
        self.assertEqual(server.pet_berries(entry), 0)
        self.assertIn("No grow berries", self.feed()["error"])
        self.assertEqual(self.record("a1")["berries"], 1)
        self.assertNotIn("berries", self.record("a1"))
        self.assertEqual(self.record("a1", remix=True)["berries"], 2)
        self.assertEqual(self.record("a1", fix=True, fixing=True)["berries"], 3)

    def test_old_coding_counts_and_a_gone_mission_does_not(self):
        self.master(CHAPTER["a"])
        entry = server.pixel_entry(self.ana)
        want = server.pet_berries(entry)
        entry["solved"]["zz9"], entry["remixed"] = [True] * 3, entry["remixed"] + ["zz9"]
        self.assertEqual(server.pet_berries(entry), want)
        self.assertGreater(want, 5)

    def test_it_grows_step_by_step_and_stops_when_grown_up(self):
        self.finish(pixel.LEVEL_ORDER)
        stages, grew = [], 0
        for _ in range(pixel_magic.PET_FULL):
            out = self.feed()
            stages.append(out["stage"])
            grew += out["grew"]
        self.assertEqual((stages[-1], grew, stages), (4, 4, sorted(stages)))
        self.assertIn("all grown up", self.feed()["error"])
        self.assertEqual(server.pet_berries(server.pixel_entry(self.ana)), len(pixel.LEVEL_ORDER) - pixel_magic.PET_FULL)
        self.assertEqual(self.last("learned")["what"], "pet")
        self.assertEqual(self.last("petgrow")["pet"]["stage"], 4)

    def test_a_pet_at_home_grows_without_a_fuss(self):
        self.finish(["a1"])
        before = sum(e["kind"] == "petgrow" for e in server.pixel_room["events"])
        self.assertTrue(self.feed(pet=1)["ok"])
        self.assertEqual(sum(e["kind"] == "petgrow" for e in server.pixel_room["events"]), before)

    def test_odd_pets_are_refused(self):
        self.finish(["a1"])
        for pet in (-1, 2, True, "0", None, 1.0, [0]):
            self.assertEqual(self.feed(pet=pet)["error"], "bad", pet)

    def test_it_works_from_code_with_the_hang_out_closed_or_in_lesson_time(self):
        self.finish(["a1", "a2", "a3"])
        out = lambda **data: server.room_do(self.ana, data)
        server.room_leave(self.ana["id"])
        self.assertTrue(out(what="pet", do="feed", pet=0)["ok"])
        with patch.object(server, "lesson_of", return_value={"need": 3, "done": 0}):
            self.assertTrue(out(what="pet", do="feed", pet=0)["ok"])
            self.assertTrue(out(what="title", key="a")["ok"])
        with patch.dict(server.pixel_room, open=False):
            self.assertTrue(out(what="pet", do="feed", pet=0)["ok"])
            self.assertTrue(out(what="title", key="")["ok"])
            self.assertIn("error", out(what="pet", do="out", pet=0))

    def test_a_sleepy_pal_can_still_feed_its_pet(self):
        self.finish(["a1"])
        with patch.object(server, "power_full", return_value=60):
            server.power_mine(server.pixel_entry(self.ana)).update(left=0, empty_at=1)
            self.assertTrue(self.do("pet", do="trick", name="hop").get("sleepy"))
            self.assertTrue(self.feed()["ok"])

    def test_only_a_giant_can_be_ridden(self):
        self.finish(pixel.LEVEL_ORDER)
        self.assertIn("Giant", self.do("pet", do="ride")["error"])
        entry = server.pixel_entry(self.ana)
        entry["pets"][0]["grown"] = pixel_magic.PET_GROW[pixel_magic.PET_RIDE][0]
        self.assertTrue(self.do("pet", do="ride")["riding"])
        self.assertTrue(self.last("pet")["pet"]["ride"])
        self.do("pet", do="out", pet=1)                    # a baby comes out instead: nobody rides it
        self.assertNotIn("ride", self.last("pet")["pet"])
        self.do("pet", do="out", pet=0)
        self.assertFalse(self.do("pet", do="ride")["riding"])

    def test_the_page_draws_every_step(self):
        js = (HERE / "pixel_stage.js").read_text()
        zooms = json.loads(re.search(r"PET_ZOOM = (\[.*?\])", js)[1])
        self.assertEqual(len(zooms), len(pixel_magic.PET_GROW))
        self.assertEqual(int(re.search(r"LEGEND = (\d)", js)[1]), len(pixel_magic.PET_GROW) - 1)


if __name__ == "__main__":
    unittest.main()
