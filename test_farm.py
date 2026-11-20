"""The Rover Farm (planet_farm.py and its routes in server.py)."""
import copy
import json
import os
import tempfile
import threading
import unittest
from unittest import mock
from urllib.request import Request, urlopen

import planet_farm as farm_rules
import server

DAY = "2026-11-11"   # a day when the wanted crop (star melon) isn't one a new farm has
ROW = 'for i in range(3):\n    harvest()\n    plant("berry")\n    east()\n'


def fresh(**changes):
    """A farm past its teaching jobs, so a test sees only what it asks about."""
    f = farm_rules.new_farm(1)
    f["job"] = len(farm_rules.JOBS)
    f.update(changes)
    return f


def day(f, code, stars=0):
    return farm_rules.run_day(f, code, stars, DAY)


class Rules(unittest.TestCase):
    def test_a_day_picks_plants_and_grows_overnight(self):
        f = fresh()
        out = day(f, ROW)
        self.assertEqual(out["picked"], {"berry": 3})
        self.assertEqual(f["day"], 1)
        # Planted today, ripe in the morning.
        self.assertTrue(all(cell[0] == "berry" and cell[1] == 1 for cell in f["field"][0]))
        self.assertEqual(sum(day(f, ROW)["picked"].values()), 3)

    def test_nothing_is_lost_by_picking_too_early(self):
        f = fresh(crops=["berry", "carrot"], field=[[["carrot", 1, 0], None, None]])
        out = day(f, "harvest()\n")
        self.assertEqual(out["picked"], {})
        self.assertEqual(f["field"][0][0][:2], ["carrot", 2])   # still there, and it grew
        self.assertIn("if ripe():", " ".join(out["say"]))

    def test_the_battery_ends_the_day_and_keeps_what_was_picked(self):
        f = fresh()
        out = day(f, "while True:\n    harvest()\n    east()\n")
        self.assertEqual(out["end"], "flat")
        self.assertEqual(out["ticks"], farm_rules.BATTERIES[0][0])
        self.assertIsNone(out["error"])
        self.assertEqual(sum(out["picked"].values()), 3)
        self.assertGreaterEqual(f["coins"], 3)

    def test_code_that_cannot_run_does_not_use_up_a_day(self):
        f = fresh()
        for code in ("harvest(", "pick()", 'plant("melon")', "\n".join(["east()"] * 11)):
            out = day(f, code)
            self.assertTrue(out["error"], code)
            self.assertFalse(out["counted"], code)
        self.assertEqual(f["day"], 0)
        self.assertEqual(f["field"][0][0][:2], ["berry", 1])

    def test_an_error_part_way_keeps_the_day_so_far(self):
        f = fresh()
        out = day(f, "harvest()\nfly()\n")
        self.assertEqual(out["line"], 2)
        self.assertTrue(out["counted"])
        self.assertEqual(out["picked"], {"berry": 1})

    def test_memory_is_a_line_limit_that_more_memory_lifts(self):
        f = fresh(coins=1000)
        long = "\n".join(["wait()"] * 11)
        self.assertTrue(day(f, long)["memory_full"])
        self.assertEqual(farm_rules.buy(f, "upgrade", "memory", DAY)["bought"], "More memory")
        self.assertFalse(day(f, long)["memory_full"])

    def test_stars_from_the_levels_make_the_farm_earn_more(self):
        plain, starry = fresh(), fresh()
        a, b = day(plain, ROW), day(starry, ROW, stars=100)
        self.assertEqual(b["bonus"], a["income"])
        self.assertEqual(starry["coins"] - plain["coins"], a["income"])

    def test_printing_with_no_moves_is_not_called_doing_nothing(self):
        out = day(fresh(), 'print("hi")\n')
        self.assertTrue(out["prints"])
        self.assertFalse(any("didn't do anything" in line for line in out["say"]))

    def test_the_wanted_crop_pays_double_and_gold_pays_five_times(self):
        hot = farm_rules.hot_crop(DAY)
        f = fresh(crops=["berry", hot], field=[[[hot, 9, 0], [hot, 9, 1], ["berry", 1, 0]]])
        out = day(f, "harvest()\neast()\nharvest()\neast()\nharvest()\n")
        pay = farm_rules.CROPS[hot]["pay"]
        self.assertEqual(out["income"], pay * 2 + pay * 2 * 5 + (1 if hot != "berry" else 2))
        self.assertEqual(out["golden"], 1)

    def test_a_bigger_field_keeps_its_plants(self):
        f = fresh(coins=100)
        farm_rules.buy(f, "upgrade", "field", DAY)
        self.assertEqual([len(f["field"]), len(f["field"][0])], [2, 3])
        self.assertEqual(f["field"][0][0][0], "berry")
        self.assertEqual(f["field"][1], [None, None, None])

    def test_sun_blooms_only_grow_apart(self):
        f = fresh(crops=["berry", "bloom"], field=[[["bloom", 0, 0], ["bloom", 0, 0], None]])
        self.assertEqual(farm_rules.grow(f), 2)
        self.assertEqual([cell[1] for cell in f["field"][0][:2]], [0, 0])
        f["field"][0][1] = None
        self.assertEqual(farm_rules.grow(f), 0)
        self.assertEqual(f["field"][0][0][1], 1)

    def test_buying_needs_the_coins_and_happens_once(self):
        f = fresh(coins=5)
        self.assertIn("costs", farm_rules.buy(f, "crop", "carrot", DAY)["error"])
        f["coins"] = 500
        self.assertEqual(farm_rules.buy(f, "crop", "carrot", DAY)["bought"], "Moon carrot")
        self.assertIn("already", farm_rules.buy(f, "crop", "carrot", DAY)["error"])
        self.assertIn("crate", farm_rules.buy(f, "decor", "dino", DAY)["error"])
        self.assertEqual(f["coins"], 500 - farm_rules.CROPS["carrot"]["cost"])

    def test_part_of_the_year_things_come_and_go(self):
        turkey, snowman = farm_rules.DECOR_BY_KEY["turkey"], farm_rules.DECOR_BY_KEY["snowman"]
        self.assertTrue(farm_rules.in_season(turkey, "2026-11-10"))
        self.assertFalse(farm_rules.in_season(turkey, "2026-12-10"))
        self.assertTrue(farm_rules.in_season(snowman, "2026-12-25"))   # a season that crosses new year
        self.assertTrue(farm_rules.in_season(snowman, "2027-01-10"))
        self.assertFalse(farm_rules.in_season(snowman, "2027-02-01"))
        f = fresh(coins=10 ** 6)
        self.assertIn("today", farm_rules.buy(f, "decor", "snowman", "2026-11-10")["error"])

    def test_mistakes_get_the_farms_own_words(self):
        f = fresh()
        for code, part in (("pick()", "harvest()"), ("plant(berry)", None), ('plant("apple")', "isn't a crop"),
                           ('jump("east")', "On the farm"), ('if look("east") == "wall":\n    east()', '"fence"'),
                           ("smash()", 'drill("east")'),
                           ("harvest", "brackets"), ("water()", "Water tank"),
                           ("while True:\n    ripe()", "something inside it that changes")):
            out = day(f, code)
            if part is None:
                self.assertIsNone(out["error"], code)
            else:
                self.assertIn(part, out["error"], code)

    def test_every_sensor_answers(self):
        f = fresh()
        out = day(f, 'print(ripe(), empty(), crop(), x(), y(), width(), height(), battery(), coins(), day(), look("west"))')
        self.assertIsNone(out["error"])
        self.assertEqual(out["prints"][0]["text"], "True False berry 1 1 3 1 14 0 1 fence")


class Meteors(unittest.TestCase):
    def test_a_rock_stops_the_rover_and_drill_cracks_it_for_coins(self):
        f = fresh(field=[[["berry", 1, 0], [farm_rules.ROCK, 0, 0], ["berry", 1, 0]]])
        stuck = day(copy.deepcopy(f), ROW)
        self.assertEqual(stuck["picked"], {"berry": 1})   # the loop never got past the rock
        self.assertIn('drill("east")', " ".join(stuck["say"]))
        smart = ('for i in range(3):\n    if look("east") == "rock":\n        drill("east")\n'
                 '    harvest()\n    plant("berry")\n    east()\n')
        out = day(f, smart)
        self.assertEqual((out["drilled"], out["picked"]), (1, {"berry": 2}))
        self.assertEqual(out["income"], 2 + farm_rules.rock_pay(["berry"]))
        self.assertFalse(any(c and c[0] == farm_rules.ROCK for c in f["field"][0]))

    def test_a_gem_rock_pays_more_and_drilling_nothing_is_wasted(self):
        f = fresh(crops=["berry", "carrot"], field=[[None, [farm_rules.ROCK, 0, 1], None]])
        out = day(f, 'drill("east")\ndrill("east")\n')
        self.assertEqual(out["gems"], 1)
        self.assertEqual(out["income"], farm_rules.ROCK_PAYS * 3 * farm_rules.GEM_PAYS)
        self.assertEqual(out["wasted"], 1)

    def test_meteors_fall_only_after_the_lesson_and_never_fill_a_field(self):
        f = fresh(field_level=4, field=[[None] * 5 for _ in range(4)])
        f["job"] = farm_rules.METEOR_JOB
        self.assertEqual(farm_rules.meteors(f), [])
        f["job"] = len(farm_rules.JOBS)
        landed = []
        for n in range(200):
            f["day"] = n
            landed += farm_rules.meteors(f)
        rocks = [(x, y) for y, row in enumerate(f["field"]) for x, c in enumerate(row) if c]
        self.assertTrue(landed)
        self.assertEqual(len(rocks), 5 * 4 // 5)
        self.assertNotIn((0, 0), rocks)

    def test_the_meteor_job_puts_a_rock_where_the_rover_will_meet_it(self):
        f = farm_rules.new_farm(5)
        f["job"] = farm_rules.METEOR_JOB
        view = farm_rules.view(f, 0, DAY)
        self.assertEqual(view["field"][0][1][0], farm_rules.ROCK)
        self.assertEqual(view["job"]["title"], "A meteor!")


class Perfect(unittest.TestCase):
    def test_a_day_with_nothing_wasted_pays_half_as_much_again(self):
        clean = 'for i in range(2):\n    harvest()\n    plant("berry")\n    east()\nharvest()\nplant("berry")\n'
        f = fresh()
        out = day(f, clean)
        self.assertEqual((out["wasted"], out["perfect"]), (0, 1))
        out = day(f, ROW)   # the loop's last east() bumps the fence
        self.assertEqual((out["wasted"], out["perfect"]), (1, 0))

    def test_too_few_picks_is_not_a_perfect_day(self):
        self.assertEqual(day(fresh(), "harvest()\n")["perfect"], 0)


class Jobs(unittest.TestCase):
    def test_every_job_can_be_done_by_typing_what_its_card_shows(self):
        """A student who types each card's code, and buys what a card says to
        buy, finishes every job, and never runs out of coins for the next one."""
        f = farm_rules.new_farm(5)
        code, days = f["code"], 0
        buys = {"field": ("upgrade", "field"), "battery": ("upgrade", "battery"),
                "carrot": ("crop", "carrot"), "memory": ("upgrade", "memory"), "bloom": ("crop", "bloom")}
        saving = 0
        while f["job"] < len(farm_rules.JOBS):
            job = farm_rules.JOBS[f["job"]]
            if job["key"] in buys:
                cost, _ = farm_rules.price(*buys[job["key"]], f, DAY)
                if f["coins"] < cost:   # the sun bloom seeds take saving up for, on 🔁 Auto
                    day(f, code)
                    saving += 1
                    continue
                out = farm_rules.buy(f, *buys[job["key"]], DAY)
                self.assertNotIn("error", out, job["key"])
                continue
            code = job.get("code", code)
            before = f["job"]
            for _ in range(6):   # a slow crop needs a few days to come ripe
                out = day(f, code)
                days += 1
                self.assertIsNone(out["error"], (job["key"], out["error"]))
                if f["job"] > before:
                    break
            self.assertGreater(f["job"], before, job["key"])
        self.assertLess(days, 45)
        self.assertLess(saving, 60)
        self.assertIsNotNone(f["order"])

    def test_a_day_counts_for_one_job(self):
        f = farm_rules.new_farm(5)
        out = day(f, farm_rules.JOBS[2]["code"])   # picks 3 and plants 3 on day one
        # The first job, and the second because nothing is left to drive to: but
        # planting has to be done on a day of its own.
        self.assertEqual([j["title"] for j in out["jobs"]], ["Pick your first berry", "Drive and pick"])
        self.assertEqual(farm_rules.JOBS[f["job"]]["key"], "plant")
        self.assertEqual(len(day(f, farm_rules.JOBS[2]["code"])["jobs"]), 1)

    def test_picking_ahead_never_leaves_a_job_that_cannot_be_done(self):
        """Whatever a student picks on the first days, the job on the card can
        still be done with what's in the field (or the game moves them on)."""
        for first in ("harvest()\neast()\nharvest()\n", "east(2)\nharvest()\n", "east()\nharvest()\neast()\nharvest()\n"):
            f = farm_rules.new_farm(5)
            day(f, first)
            for _ in range(3):
                if farm_rules.JOBS[f["job"]]["key"] != "drive":
                    break
                day(f, "harvest()\neast()\nharvest()\neast()\nharvest()\n")
            self.assertNotEqual(farm_rules.JOBS[f["job"]]["key"], "drive", first)

    def test_the_code_is_offered_after_two_days_that_miss(self):
        f = farm_rules.new_farm(5)
        day(f, "harvest()\n")
        self.assertFalse(farm_rules.view(f, 0, DAY)["job"]["give"])
        day(f, "wait()\n"); day(f, "wait()\n")
        self.assertTrue(farm_rules.view(f, 0, DAY)["job"]["give"])

    def test_a_day_says_how_close_it_came_to_the_job(self):
        f = farm_rules.new_farm(5)
        day(f, "harvest()\n")
        out = day(f, "wait()\n")
        self.assertEqual(out["say"][0], "📋 Job: 0 of 2 berries picked today.")
        f["job"] = next(i for i, j in enumerate(farm_rules.JOBS) if j["key"] == "loop")
        f["field"] = [[["berry", 1, 0] for _ in range(3)]]
        out = day(f, 'harvest()\nplant("berry")\neast()\nharvest()\nplant("berry")\neast()\nharvest()\nplant("berry")\n')
        self.assertIn("✓, but the job wants  for  in your code.", out["say"][0])

    def test_the_same_code_missing_a_job_stops_auto_and_says_what_to_do(self):
        """conrad ran harvest() on 🔁 Auto for 40 days on the second job."""
        f = farm_rules.new_farm(5)
        day(f, "harvest()\n")
        self.assertIsNone(day(f, "harvest()\n")["stuck"])
        out = day(f, "harvest()\n")
        self.assertIn("Same code, same result", out["stuck"])
        self.assertIn("Type this", out["stuck"])
        self.assertTrue(out["say"][0].startswith("📋 Job:"), "the job line was lost when Auto stopped")
        self.assertIsNone(day(f, "wait()\n")["stuck"], "new code starts the count again")

    def test_a_shop_job_says_what_to_buy_and_only_stops_auto_with_the_coins(self):
        f = farm_rules.new_farm(5)
        f["job"] = next(i for i, j in enumerate(farm_rules.JOBS) if j["key"] == "field")
        f["coins"] = 0
        for _ in range(3):
            out = day(f, "wait()\n")
        self.assertIn("🌾 Bigger field", out["say"][0])
        self.assertIn("you need 15 more", out["say"][0])
        self.assertIsNone(out["stuck"])
        f["coins"] = 100
        out = day(f, "wait()\n")
        self.assertIn("you have the coins", out["stuck"])
        # The stuck line is the job line itself: it must not be shown twice.
        self.assertNotIn(out["stuck"], out["say"])

    def test_buying_a_job_that_finishes_starts_the_next_job_count_again(self):
        """A new job must get its own try before Auto is stopped for the same code."""
        f = farm_rules.new_farm(5)
        f["job"] = next(i for i, j in enumerate(farm_rules.JOBS) if j["key"] == "field")
        f["coins"] = 0
        for _ in range(3):
            day(f, "wait()\n")
        self.assertGreaterEqual(f["same_days"], farm_rules.STUCK_SAME)
        f["coins"] = 100
        self.assertTrue(farm_rules.buy(f, "upgrade", "field", DAY)["jobs"])
        self.assertEqual(f["same_days"], 0, "the job counter carried on to the next job")
        self.assertIsNone(day(f, "wait()\n")["stuck"])

    def test_ripe_carrots_the_code_did_not_reach_are_not_called_still_growing(self):
        f = farm_rules.new_farm(5)
        f["job"] = next(i for i, j in enumerate(farm_rules.JOBS) if j["key"] == "if")
        f["crops"].append("carrot")
        f["field"] = [[None, ["carrot", 2, 0], None]]
        out = day(f, "harvest()\n")
        self.assertIn("0 of 1 carrot picked", out["say"][0])
        self.assertNotIn("still growing", out["say"][0])

    def test_growing_carrots_say_to_run_another_day(self):
        f = farm_rules.new_farm(5)
        f["job"] = next(i for i, j in enumerate(farm_rules.JOBS) if j["key"] == "if")
        f["crops"].append("carrot")
        f["field"] = [[None, None, None]]
        out = day(f, 'for i in range(3):\n    if ripe():\n        harvest()\n    if empty():\n        plant("carrot")\n    east()\n')
        self.assertIn("still growing: run another day", out["say"][0])

    def test_the_perfect_job_says_how_close_a_perfect_day_came(self):
        f = farm_rules.new_farm(5)
        f["job"] = next(i for i, job in enumerate(farm_rules.JOBS) if job["key"] == "perfect")
        out = day(f, ROW)
        self.assertIn("📋 Job: 3 of 3 picked today", out["say"][0])
        self.assertIn("1 tick wasted", out["say"][0])
        self.assertIn("Perfect day", out["say"][0])
        for _ in range(2):
            out = day(f, ROW)
        self.assertIn("Same code, same result", out["stuck"])

    def test_an_order_the_code_never_grows_stops_auto(self):
        f = farm_rules.new_farm(5)
        f["job"] = len(farm_rules.JOBS)
        f["crops"].append("carrot")
        f["order"] = {"crop": "carrot", "need": 6, "have": 0, "pay": 36, "crate": False}
        berries = 'for i in range(3):\n    harvest()\n    plant("berry")\n    east()\n'
        outs = [day(f, berries) for _ in range(3)]
        self.assertIsNone(outs[1]["stuck"])
        self.assertIn('plant("carrot")', outs[2]["stuck"])
        self.assertIn("Different order", outs[2]["stuck"])
        # Carrots in the ground are on their way: no nudge while they grow.
        carrots = 'for i in range(3):\n    if ripe():\n        harvest()\n    if empty():\n        plant("carrot")\n    east()\n'
        outs = [day(f, carrots) for _ in range(4)]
        self.assertFalse(any(o["stuck"] for o in outs))

    def test_auto_comes_with_the_job_that_runs_the_same_code_again(self):
        f = farm_rules.new_farm(5)
        self.assertFalse(farm_rules.view(f, 0, DAY)["job"]["auto"])
        f["job"] = farm_rules.AUTO_FROM
        self.assertEqual(farm_rules.JOBS[f["job"]]["key"], "again")
        self.assertTrue(farm_rules.view(f, 0, DAY)["job"]["auto"])

    def test_orders_fill_pay_and_bring_a_crate_every_third(self):
        f = fresh()
        f["order"] = farm_rules.next_order(f)
        f["quota"] = dict(farm_rules.new_quota(f, DAY), done=True)   # its crate isn't this test's
        crates = 0
        for _ in range(200):
            out = day(f, ROW)
            if out["order"]:
                self.assertGreater(out["order"]["pay"], 0)
                crates += bool(out["order"]["crate"])
            if f["orders"] >= 6:
                break
        self.assertEqual(f["orders"], 6)
        self.assertEqual(crates, 2)
        self.assertEqual(len(f["decor"]), 2)
        self.assertTrue(all(farm_rules.DECOR_BY_KEY[k].get("crate") for k in f["decor"]))

    def test_a_different_order_is_free(self):
        f = fresh(crops=list(farm_rules.CROPS))
        f["order"] = farm_rules.next_order(f)
        seen = set()
        for n in range(12):
            seen.add(f["order"]["crop"])
            self.assertIsNone(farm_rules.skip_order(f, f"2026-11-{n + 1:02d}"))
        self.assertGreater(len(seen), 1)
        self.assertEqual(f["orders"], 0)

    def test_an_order_can_be_swapped_once_a_day(self):
        f = fresh(crops=list(farm_rules.CROPS))
        f["order"] = farm_rules.next_order(f)
        self.assertTrue(farm_rules.view(f, 0, DAY)["order"]["swap"])
        self.assertIsNone(farm_rules.skip_order(f, DAY))
        order = dict(f["order"])
        self.assertIn("tomorrow", farm_rules.skip_order(f, DAY))
        self.assertEqual(f["order"], order)
        self.assertFalse(farm_rules.view(f, 0, DAY)["order"]["swap"])
        self.assertIsNone(farm_rules.skip_order(f, "2026-11-12"))

    def test_a_different_order_really_looks_different(self):
        """The hash can land on the same order twice; 🔄 must still change it."""
        for seed in range(1, 20):
            f = fresh(seed=seed, crops=["berry", "carrot"], field_level=1,
                      order=None)
            f["order"] = farm_rules.next_order(f)
            for n in range(12):
                old = (f["order"]["crop"], f["order"]["need"], f["order"]["pay"])
                farm_rules.skip_order(f, f"2026-11-{n + 1:02d}")
                new = (f["order"]["crop"], f["order"]["need"], f["order"]["pay"])
                self.assertNotEqual(new, old, seed)

    def test_crates_turn_to_coins_once_they_are_all_found(self):
        f = fresh(decor=[d["key"] for d in farm_rules.DECOR if d.get("crate")])
        self.assertGreater(farm_rules.open_crate(f)["coins"], 0)


class Pumpkins(unittest.TestCase):
    def test_ripe_pumpkins_in_a_square_join_into_a_giant_that_pays_eight_times(self):
        f = fresh(field_level=2, crops=["berry", "pumpkin"])
        f["field"] = [[["pumpkin", 3, 0], ["pumpkin", 3, 0], None, None],
                      [["pumpkin", 3, 0], ["pumpkin", 3, 0], None, None], [None] * 4]
        self.assertEqual(farm_rules.join_giants(f), [[1, 1, 2]])
        self.assertEqual(f["giants"], 1)
        out = day(f, "east()\nsouth()\nharvest()\n")   # any square of it picks all of it
        self.assertEqual(out["picked"], {"pumpkin": 4})
        self.assertEqual(out["income"], 8 * farm_rules.CROPS["pumpkin"]["pay"])
        self.assertTrue(all(cell is None for row in f["field"][:2] for cell in row))

    def test_a_three_by_three_comes_before_two_by_twos(self):
        f = fresh(field_level=2, crops=["berry", "pumpkin"])
        f["field"] = [[["pumpkin", 3, 0] for _ in range(4)] for _ in range(3)]
        self.assertEqual(farm_rules.join_giants(f), [[1, 1, 3]])

    def test_some_pumpkins_go_bad_and_harvest_clears_them_without_waste(self):
        f = fresh(field_level=5, crops=["berry", "pumpkin"])
        w, h = farm_rules.FIELDS[5][:2]
        f["field"] = [[["pumpkin", 2, 0] for _ in range(w)] for _ in range(h)]
        farm_rules.grow(f)
        bad = sum(cell[0] == "rotten" for row in f["field"] for cell in row)
        self.assertTrue(0 < bad < w * h // 2, bad)
        f = fresh(crops=["berry", "pumpkin"])
        f["field"] = [[["rotten", 0, 0], None, None]]
        out = day(f, 'if look("east") == "empty":\n    print(crop())\nharvest()\nplant("pumpkin")\n')
        self.assertEqual([fr["do"] for fr in out["frames"]], ["rotten", "plant"])
        self.assertEqual(out["prints"][0]["text"], "rotten")
        self.assertEqual(out["wasted"], 0)


class Water(unittest.TestCase):
    def test_water_needs_a_tank_and_grows_a_plant_two_days(self):
        f = fresh(crops=["berry", "melon"])
        f["field"] = [[["melon", 0, 0], None, None]]
        self.assertIn("Water tank", day(f, "water()")["error"])
        f = fresh(tank_level=1, crops=["berry", "melon"])
        f["field"] = [[["melon", 0, 0], ["melon", 0, 0], None]]
        out = day(f, "water()\n")
        self.assertEqual(out["frames"][0]["do"], "water")
        self.assertEqual([row[1] for row in f["field"][0][:2]], [2, 1])

    def test_watering_twice_nothing_or_past_the_tank_is_wasted(self):
        f = fresh(tank_level=1, crops=["berry", "melon"])
        f["field"] = [[["melon", 0, 0], ["melon", 3, 0], None]]
        out = day(f, "water()\nwater()\neast()\nwater()\neast()\nwater()\n")
        self.assertEqual([fr["do"] for fr in out["frames"] if fr["do"] != "move"], ["water", "dry", "dry", "dry"])
        self.assertIn("💧", out["say"][0])
        f = fresh(tank_level=1, crops=["berry", "melon"], field_level=6, battery_level=3)
        f["field"] = [[["melon", 0, 0] for _ in range(8)] for _ in range(7)]
        out = day(f, "for i in range(7):\n    water()\n    east()\n")
        self.assertEqual(sum(fr["do"] == "water" for fr in out["frames"]), farm_rules.TANKS[1][0])
        self.assertTrue(out["frames"][-2]["empty"])


class Levels(unittest.TestCase):
    def test_a_crop_level_needs_that_crop_picked_and_pays_more(self):
        f = fresh(coins=100000, picked={"berry": 5})
        self.assertIn("15 more 🍓 glowberries", farm_rules.buy(f, "level", "berry", DAY)["error"])
        f["picked"]["berry"] = 20
        self.assertNotIn("error", farm_rules.buy(f, "level", "berry", DAY))
        self.assertEqual(farm_rules.crop_pay(f["crop_levels"], "berry"), 2)
        self.assertEqual(day(f, "harvest()")["income"], 2)
        self.assertIn("Buy the seeds", farm_rules.buy(f, "level", "melon", DAY)["error"])
        levels = [farm_rules.crop_pay({"gem": n}, "gem") for n in range(len(farm_rules.LEVEL_PRICE) + 1)]
        self.assertEqual(levels, sorted(set(levels)))

    def test_big_unlocks_wait_for_the_crops_they_need(self):
        f = fresh(coins=100000, crops=["berry", "bloom"], picked={"bloom": 12})
        rover = next(g for g in farm_rules.view(f, 0, DAY)["shop"]["upgrades"] if g["key"] == "rover")
        self.assertFalse(rover["can"])
        self.assertEqual(rover["needs"], [{"crop": "bloom", "icon": "🌻", "have": 12, "need": 30}])
        self.assertIn("18 more 🌻 sun blooms", farm_rules.buy(f, "upgrade", "rover", DAY)["error"])
        f["picked"]["bloom"] = 30
        self.assertNotIn("error", farm_rules.buy(f, "upgrade", "rover", DAY))
        pumpkin = next(g for g in farm_rules.view(fresh(), 0, DAY)["shop"]["crops"] if g["key"] == "pumpkin")
        self.assertEqual(pumpkin["needs"][0]["crop"], "bloom")


class Helper(unittest.TestCase):
    CODE = ('def row():\n    for i in range(3):\n        harvest()\n        plant("berry")\n        east()\n'
            'def helper():\n    row()\nrow()\n')

    def farm(self):
        f = fresh(rover_level=1, field_level=1, battery_level=1)
        f["field"] = [[["berry", 1, 0] for _ in range(3)] for _ in range(2)]
        return f

    def test_the_second_rover_runs_helper_from_the_bottom_corner_in_turn(self):
        f = self.farm()
        out = day(f, self.CODE)
        self.assertIsNone(out["error"])
        self.assertTrue(out["helper"])
        self.assertEqual(out["picked"], {"berry": 6})
        moves = [(fr.get("r", 0), fr["y"]) for fr in out["frames"]]
        self.assertEqual(moves[:4], [(0, 1), (1, 2), (0, 1), (1, 2)])
        self.assertEqual(f["field"], [[["berry", 1, 0]] * 3] * 2)   # planted by both, grown overnight

    def test_they_share_the_field_and_each_has_a_battery(self):
        f = self.farm()
        f["field"] = [[["berry", 1, 0], None, None], [None] * 3]
        # Both drive to the same berry: whoever gets there first picks it.
        out = day(f, "def helper():\n    north()\n    harvest()\nwait()\nharvest()\n")
        self.assertEqual(out["picked"], {"berry": 1})
        out = day(self.farm(), "def helper():\n    while True:\n        wait()\nwhile True:\n    wait()\n")
        self.assertIsNone(out["error"])
        self.assertEqual(out["ticks"], 2 * farm_rules.BATTERIES[1][0])

    def test_a_helper_mistake_says_it_was_the_helper(self):
        out = day(self.farm(), 'def helper():\n    jump("east")\nharvest()\n')
        self.assertTrue(out["error"].startswith("🤖 Helper rover 2"), out["error"])
        self.assertEqual(out["error_in"], "main")   # its lines are in the rover's own code
        self.assertEqual(out["line"], 2)

    def test_up_to_four_rovers_start_in_the_corners_and_know_which_they_are(self):
        f = fresh(rover_level=3, field_level=3, battery_level=2)
        f["field"] = [[["berry", 1, 0] for _ in range(5)] for _ in range(4)]
        out = day(f, "def helper():\n    print(rover())\n    harvest()\nprint(rover())\nharvest()\n")
        self.assertIsNone(out["error"])
        self.assertEqual([p["text"] for p in out["prints"]], ["1", "2", "3", "4"])
        self.assertEqual([(fr.get("r", 0), fr["x"], fr["y"]) for fr in out["frames"]],
                         [(0, 1, 1), (1, 1, 4), (2, 5, 1), (3, 5, 4)])
        out = day(f, 'def helper():\n    if rover() == 4:\n        jump("east")\nwait()\n')
        self.assertTrue(out["error"].startswith("🤖 Helper rover 4:"), out["error"])
        self.assertEqual(out["line"], 3)

    def test_the_last_rovers_wait_for_rare_crops(self):
        f = fresh(coins=10 ** 7, rover_level=1, picked={"pumpkin": 99})
        self.assertIn("1 more 🎃", farm_rules.buy(f, "upgrade", "rover", DAY)["error"])
        f["picked"]["pumpkin"] = 100
        self.assertNotIn("error", farm_rules.buy(f, "upgrade", "rover", DAY))
        self.assertIn("💎", farm_rules.buy(f, "upgrade", "rover", DAY)["error"])
        self.assertIn("💎", farm_rules.buy(f, "crop", "galaxy", DAY)["error"])

    def test_without_def_helper_it_waits_and_says_so(self):
        out = day(self.farm(), "harvest()\n")
        self.assertFalse(out["helper"])
        self.assertIn("🤖 Helpers tab", out["say"][-1])

    def test_helpers_can_have_a_code_box_of_their_own(self):
        f = fresh(rover_level=3, field_level=3, battery_level=3, memory_level=2)
        f["field"] = [[["berry", 1, 0] for _ in range(5)] for _ in range(4)]
        out = farm_rules.run_day(f, "for i in range(4):\n    harvest()\n    east()\n", 0, DAY,
                                 farm_rules.HELPER_START)
        self.assertIsNone(out["error"])
        self.assertTrue(out["helper_box"])
        # Yours picks 4 along the top, helper 2 the bottom row, helper 3 what's left of the top.
        self.assertEqual(out["picked"], {"berry": 4 + 5 + 1})
        self.assertIn("for", out["ideas"])
        self.assertEqual(f["helper_code"], farm_rules.HELPER_START)
        self.assertEqual(farm_rules.view(f, 0, DAY)["helper_code"], farm_rules.HELPER_START)
        day(f, "wait()")   # no helper code sent: the saved one is kept and used
        self.assertEqual(f["helper_code"], farm_rules.HELPER_START)

    def test_a_mistake_in_the_helper_box_says_so_and_where(self):
        f = fresh(rover_level=2, field_level=3)
        f["field"] = [[None] * 5 for _ in range(4)]
        out = farm_rules.run_day(f, "harvest()", 0, DAY, "east(\n")
        self.assertEqual((out["error_in"], out["line"], out["counted"]), ("helper", 1, False))
        self.assertTrue(out["error"].startswith("🤖 Helper code"))
        out = farm_rules.run_day(f, "harvest()", 0, DAY, 'if rover() == 3:\n    jump("east")\nwait()\n')
        self.assertEqual((out["error_in"], out["line"]), ("helper", 2))
        self.assertTrue(out["error"].startswith("🤖 Helper rover 3"))
        out = farm_rules.run_day(f, 'jump("east")', 0, DAY, "wait()")
        self.assertEqual(out["error_in"], "main")
        out = farm_rules.run_day(f, "harvest()", 0, DAY, "wait()\n" * 11)
        self.assertEqual((out["error_in"], out["memory_full"]), ("helper", True))

    def test_one_rover_ignores_the_helper_box(self):
        f = fresh()
        out = farm_rules.run_day(f, "harvest()", 0, DAY, 'jump("east")')
        self.assertIsNone(out["error"])
        self.assertFalse(out["helper"])
        self.assertFalse(any(fr.get("r") for fr in out["frames"]))


class Quotas(unittest.TestCase):
    def test_the_weekly_quota_is_the_crop_picked_least_and_pays_with_a_crate(self):
        f = fresh(crops=["berry", "carrot", "bloom"], picked={"berry": 400, "carrot": 50, "bloom": 3})
        quota = farm_rules.view(f, 0, DAY)["quota"]
        self.assertEqual(quota["crop"], "bloom")
        self.assertEqual(quota["week"], "2026-W46")
        f["field"] = [[["bloom", 1, 0], None, ["bloom", 1, 0]]]
        f["quota"]["need"] = 2
        out = day(f, "harvest()\neast(2)\nharvest()\n")
        self.assertTrue(out["quota"]["done"])
        self.assertIsNotNone(out["quota"]["crate"])
        self.assertEqual(f["quotas"], 1)

    def test_a_new_week_brings_a_new_quota_and_jobs_come_first(self):
        f = fresh(crops=["berry", "carrot"])
        farm_rules.view(f, 0, DAY)
        f["quota"]["have"] = 5
        farm_rules.view(f, 0, "2026-11-16")   # a Monday
        self.assertEqual((f["quota"]["week"], f["quota"]["have"]), ("2026-W47", 0))
        learner = farm_rules.new_farm(1)
        self.assertIsNone(farm_rules.view(learner, 0, DAY)["quota"])

    def test_orders_for_a_crop_that_grows_alone_ask_for_half_as_many(self):
        f = fresh(field_level=4, crops=["bloom"])
        g = fresh(field_level=4, crops=["berry"])
        self.assertLess(farm_rules.next_order(f)["need"], farm_rules.next_order(g)["need"])


class Goals(unittest.TestCase):
    def test_a_goal_pays_once_the_day_it_is_reached(self):
        f = fresh(picked={"berry": 499})
        f["field"] = [[["berry", 1, 0], None, None]]
        coins = f["coins"]
        out = day(f, "harvest()")
        self.assertEqual([g["text"] for g in out["goals"]], ["Pick 500 glowberries"])
        self.assertEqual(f["coins"] - coins, 1 + 300)
        self.assertEqual(day(f, "wait()")["goals"], [])
        board = farm_rules.view(f, 0, DAY)["goals"]
        self.assertTrue(next(g for g in board if g["key"] == "berry500")["done"])

    def test_beginners_do_not_see_the_board(self):
        self.assertIsNone(farm_rules.view(farm_rules.new_farm(1), 0, DAY)["goals"])

    def test_every_goal_names_a_count_the_farm_keeps(self):
        f = farm_rules.new_farm(1)
        keys = [g["key"] for g in farm_rules.GOALS]
        self.assertEqual(len(keys), len(set(keys)))
        for goal in farm_rules.GOALS:
            self.assertIsInstance(farm_rules.stat(f, goal["stat"]), int, goal["key"])
            crop = goal["stat"][7:] if goal["stat"].startswith("picked:") else None
            self.assertTrue(crop is None or crop in farm_rules.CROPS, goal["key"])

    def test_a_farm_saved_before_all_this_still_runs(self):
        old = {k: v for k, v in farm_rules.new_farm(1).items()
               if k not in ("tank_level", "rover_level", "crop_levels", "perfects", "drills", "giants",
                            "quotas", "goals", "quota", "skipped_on")}
        old["job"] = len(farm_rules.JOBS)
        json.dumps(farm_rules.view(old, 0, DAY))
        self.assertIsNone(day(old, "harvest()")["error"])


class Forever(unittest.TestCase):
    """There's always a next thing to work towards."""

    def test_tools_change_the_rules(self):
        hot = farm_rules.hot_crop(DAY)
        f = fresh(market_level=2, crops=["berry", hot])
        f["field"] = [[[hot, farm_rules.CROPS[hot]["days"], 0], None, None]]
        self.assertEqual(day(f, "harvest()")["income"], farm_rules.CROPS[hot]["pay"] * 4)
        self.assertEqual(farm_rules.view(f, 0, DAY)["hot"]["times"], 4)
        lucky = sum(farm_rules.Field(fresh(luck_level=5), "x").gold_odds == 4 for _ in range(1))
        self.assertEqual(lucky, 1)
        f = fresh(drill_level=2)
        f["field"] = [[None, ["rock", 0, 0], None]]
        self.assertEqual(day(f, 'drill("east")')["income"], 8 * 1)
        f = fresh(magnet_level=2, field_level=4, job=len(farm_rules.JOBS))
        nights = 0
        for n in range(10):
            f["day"] = n
            nights += bool(farm_rules.meteors(f))
            f["field"] = [[None] * 6 for _ in range(5)]
        self.assertEqual(nights, 10)

    def test_grapes_grow_twice_as_fast_beside_a_grape(self):
        f = fresh(crops=["berry", "grape"], field_level=1)
        f["field"] = [[["grape", 0, 0], ["grape", 0, 0], None], [None, None, ["grape", 0, 0]]]
        farm_rules.grow(f)
        self.assertEqual([f["field"][0][0][1], f["field"][0][1][1], f["field"][1][2][1]], [2, 2, 1])

    def test_crop_levels_never_run_out(self):
        f = fresh(coins=10 ** 15, picked={"berry": 10 ** 9})
        pays = []
        for _ in range(10):
            self.assertNotIn("error", farm_rules.buy(f, "level", "berry", DAY))
            pays.append(farm_rules.crop_pay(f["crop_levels"], "berry"))
        self.assertEqual(pays, sorted(pays))
        costs = [farm_rules.level_price(n, "berry") for n in range(12)]
        self.assertEqual(costs, sorted(set(costs)))

    def test_a_ladder_always_has_a_next_goal(self):
        f = fresh(earned=4999999)
        f["goals"] = [g["key"] for g in farm_rules.GOALS if g["key"] != "earn5m"]
        f["earned"] = 25 * 10 ** 6
        reached = farm_rules.check_goals(f)
        self.assertEqual([g["text"] for g in reached],
                         ["Earn 5,000,000 coins", "Earn 10,000,000 coins", "Earn 20,000,000 coins"])
        board = [g for g in farm_rules.view(f, 0, DAY)["goals"] if g["stat"] == "earned" and not g["done"]]
        self.assertEqual([g["need"] for g in board], [40 * 10 ** 6])

    def test_there_is_always_a_next_thing_to_buy(self):
        f = fresh(coins=100)
        nxt = farm_rules.view(f, 0, DAY)["next_up"]
        self.assertTrue(nxt["cost"] > 100 or any(n["have"] < n["need"] for n in nxt["needs"]), nxt)
        # Every upgrade at the top, every seed bought, every yard thing bought: the
        # crop levels still go on.
        f = fresh(coins=10 ** 9, picked={c: 10 ** 6 for c in farm_rules.CROPS}, crops=list(farm_rules.CROPS),
                  crop_levels={c: 8 for c in farm_rules.CROPS}, decor=[d["key"] for d in farm_rules.DECOR])
        for key, up in farm_rules.UPGRADES.items():
            f[f"{key}_level"] = len(up["levels"]) - 1
        nxt = farm_rules.view(f, 0, DAY)["next_up"]
        self.assertIn("⭐ 10", nxt["name"])
        self.assertGreater(nxt["cost"], 10 ** 9)
        self.assertIsNone(farm_rules.view(fresh(job=2), 0, DAY)["next_up"])


class Tables(unittest.TestCase):
    """Adding a row to a table should be all it takes: these catch a bad row."""

    def test_prices_rise_and_the_first_of_each_is_free(self):
        for levels in (farm_rules.FIELDS, farm_rules.BATTERIES, farm_rules.MEMORIES, farm_rules.TANKS, farm_rules.ROVERS):
            costs = [level[-1] for level in levels]
            self.assertEqual(costs[0], 0)
            self.assertEqual(costs, sorted(costs))
            self.assertEqual([level[0] for level in levels], sorted(level[0] for level in levels))

    def test_every_crop_and_yard_thing_is_whole(self):
        for key, crop in farm_rules.CROPS.items():
            self.assertTrue({"icon", "name", "days", "pay", "cost", "about"} <= set(crop), key)
        keys = [d["key"] for d in farm_rules.DECOR]
        self.assertEqual(len(keys), len(set(keys)))
        for d in farm_rules.DECOR:
            self.assertTrue({"icon", "name", "say"} <= set(d), d["key"])
            self.assertTrue(("cost" in d) != bool(d.get("crate")), d["key"])
            self.assertEqual("from" in d, "until" in d, d["key"])

    def test_the_whole_field_fits_the_biggest_battery_and_memory(self):
        """The biggest field can be farmed in one day by a program that fits."""
        f = fresh(field_level=len(farm_rules.FIELDS) - 1, battery_level=len(farm_rules.BATTERIES) - 1,
                  memory_level=2)
        w, h = farm_rules.FIELDS[-1][:2]
        f["field"] = [[["berry", 1, 0] for _ in range(w)] for _ in range(h)]
        code = ('for r in range(height()):\n    for i in range(width() - 1):\n        harvest()\n'
                '        plant("berry")\n        if r % 2 == 0:\n            east()\n        else:\n'
                '            west()\n    harvest()\n    plant("berry")\n    south()\n')
        out = day(f, code)
        self.assertIsNone(out["error"])
        self.assertEqual(out["picked"], {"berry": w * h})

    def test_a_view_is_json_and_names_what_can_be_bought(self):
        f = fresh(coins=50)
        view = farm_rules.view(f, 12, DAY)
        json.dumps(view)
        can = {g["key"] for kind in view["shop"].values() for g in kind if g["can"]}
        self.assertEqual(can, {"field", "battery", "memory", "carrot", "sign", "tree"})


class Routes(unittest.TestCase):
    """The farm over HTTP, on a server of its own with a save in a temp folder."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.patches = [mock.patch.object(server, "STATE_FILE", os.path.join(cls.folder.name, "s.json")),
                       mock.patch.object(server, "players", {}),
                       mock.patch.object(server, "FARM_GAP", 0),
                       mock.patch.dict(server.planet_class_settings, {"farm": True})]
        for p in cls.patches:
            p.start()
        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        for p in cls.patches:
            p.stop()
        cls.folder.cleanup()

    def post(self, path, data):
        req = Request(self.base + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
        return json.load(urlopen(req))

    def get(self, path):
        return json.load(urlopen(self.base + path))

    def test_a_student_farms_buys_and_is_visited(self):
        ada = self.post("/join", {"name": "Ada"})["id"]
        bo = self.post("/join", {"name": "Bo"})["id"]
        view = self.get(f"/planet/farm/state?id={ada}")
        self.assertTrue(view["open"])
        self.assertEqual([view["w"], view["h"], view["coins"]], [3, 1, 0])
        self.assertNotIn("Ada", [f["name"] for f in view["class_farms"]])   # not your own, and Ada has no farm yet
        out = self.post("/planet/farm/run", {"id": ada, "code": ROW})
        self.assertEqual(out["picked"], {"berry": 3})
        self.assertEqual(out["badges"][0]["name"], "Green Wheels")
        self.assertEqual(out["farm"]["day"], 1)
        with server.lock:
            server.farm_of(server.players[ada])["coins"] = 100
        self.assertEqual(self.post("/planet/farm/buy", {"id": ada, "kind": "decor", "key": "sign"})["bought"], "Farm sign")
        # Bo sees Ada's farm by a handle, never by her id (an id is a login).
        friends = self.get(f"/planet/farm/state?id={bo}")["class_farms"]
        self.assertIn("Ada", [f["name"] for f in friends])
        who = next(f["who"] for f in friends if f["name"] == "Ada")
        self.assertNotEqual(who, ada)
        seen = self.get(f"/planet/farm/visit?id={bo}&who={who}")
        self.assertEqual(seen["name"], "Ada")
        self.assertEqual(seen["decor"][0]["key"], "sign")
        self.assertNotIn("code", seen)
        self.assertNotIn("coins", seen)
        self.assertIn("error", self.get(f"/planet/farm/visit?id={bo}&who=nobody"))
        self.assertEqual(self.get("/planet/farm/state?id=nobody"), {"error": "join"})
        # The class record, and beating it.
        self.assertEqual(self.get(f"/planet/farm/state?id={bo}")["record"], {"coins": 3, "name": "Ada"})
        with server.lock:
            server.farm_of(server.players[ada])["best"] = 1
        out = self.post("/planet/farm/run", {"id": bo, "code": ROW})
        self.assertTrue(out["record"])
        self.assertEqual(out["farm"]["record"]["name"], "Bo")
        # A job done is news on the class screen.
        self.assertIn(f"🌱 Ada finished farm job 2 of {len(farm_rules.JOBS)}: Drive and pick", [m["text"] for m in server.planet_feed])
        # The teacher's list.
        with server.lock:
            rows = server.farm_class()
        self.assertIn(("Ada", 1, ["for"]), [(r["name"], r["days"], r["ideas"]) for r in rows])
        ada_row = next(r for r in rows if r["name"] == "Ada")
        # Counted from 1, as Ada's own job card says it: two jobs done, so job 3.
        self.assertEqual((ada_row["job"], ada_row["jobs_done"], ada_row["job_days"]), (3, False, 0))
        self.assertEqual(self.get(f"/planet/farm/state?id={ada}")["job"]["n"], 3)

    def test_a_closed_farm_runs_nothing_and_keeps_everything(self):
        cy = self.post("/join", {"name": "Cy"})["id"]
        self.post("/planet/farm/run", {"id": cy, "code": "harvest()"})
        with mock.patch.dict(server.planet_class_settings, {"farm": False}):
            self.assertEqual(self.get(f"/planet/farm/state?id={cy}")["open"], False)
            self.assertEqual(self.post("/planet/farm/run", {"id": cy, "code": "harvest()"}), {"open": False})
            self.assertEqual(self.post("/planet/farm/buy", {"id": cy, "kind": "decor", "key": "sign"}), {"open": False})
            self.assertFalse(self.get(f"/planet/ping?id={cy}")["farm"])
        self.assertEqual(self.get(f"/planet/farm/state?id={cy}")["day"], 1)
        self.assertTrue(self.get(f"/planet/state?id={cy}")["farm"])

    def test_days_cannot_be_run_faster_than_the_gap(self):
        di = self.post("/join", {"name": "Di"})["id"]
        with mock.patch.object(server, "FARM_GAP", 60):
            self.assertIn("picked", self.post("/planet/farm/run", {"id": di, "code": "harvest()"}))
            self.assertEqual(self.post("/planet/farm/run", {"id": di, "code": "harvest()"}), {"wait": True})

    def test_the_class_screen_gets_fresh_farm_days(self):
        ed = self.post("/join", {"name": "Ed"})["id"]
        with mock.patch.object(server, "farm_days", []):
            self.post("/planet/farm/run", {"id": ed, "code": ROW})
            days = self.get("/planet/overview")["farm_days"]
            self.assertEqual([d["name"] for d in days], ["Ed"])
            self.assertEqual(days[0]["coins"], 3)
            self.assertEqual(days[0]["code"], ROW)
            self.assertTrue(days[0]["frames"])
            # A day that never moved (code that can't be read) isn't shown.
            self.post("/planet/farm/run", {"id": ed, "code": "harvest("})
            self.assertEqual(len(self.get("/planet/overview")["farm_days"]), 1)
            # Stale days, and a closed farm, show nothing.
            with mock.patch.object(server, "FARM_DAY_FRESH", 0):
                self.assertEqual(self.get("/planet/overview")["farm_days"], [])
            with mock.patch.dict(server.planet_class_settings, {"farm": False}):
                self.assertEqual(self.get("/planet/overview")["farm_days"], [])

    def test_an_invisible_name_joins_as_a_player_name(self):
        """Some students joined with only zero-width characters: a blank on every screen."""
        out = self.post("/join", {"name": "\u200c\u200c"})
        self.assertTrue(out["name"].startswith("Player"), out["name"])
        self.assertEqual(self.post("/join", {"name": "Zoë 🚀"})["name"], "Zoë 🚀")

    def test_the_pages_are_served(self):
        for path in ("/planet/farm", "/planet/farm.js", "/planet/farm/yard.js"):
            self.assertEqual(urlopen(self.base + path).status, 200)


if __name__ == "__main__":
    unittest.main()
