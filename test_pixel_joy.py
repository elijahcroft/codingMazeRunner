"""⭐ Pal level and the 🎡 prize wheel: every coin earned fills the level, and each level up is a spin."""
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_more_fun import Room


def slot_of(kind, coins=None):
    return next(i for i, s in enumerate(pixel.SPIN_SLOTS) if s[0] == kind and (coins is None or s[1] == coins))


class Levels(unittest.TestCase):
    def test_the_first_levels_come_quickly_and_then_each_needs_a_bit_more(self):
        self.assertEqual(pixel.pal_level(0), (1, 0, pixel.LEVEL_FIRST))
        self.assertEqual(pixel.pal_level(pixel.LEVEL_FIRST - 1), (1, pixel.LEVEL_FIRST - 1, pixel.LEVEL_FIRST))
        self.assertEqual(pixel.pal_level(pixel.LEVEL_FIRST), (2, 0, pixel.LEVEL_FIRST + pixel.LEVEL_STEP))
        two_more = pixel.LEVEL_FIRST + pixel.LEVEL_FIRST + pixel.LEVEL_STEP
        self.assertEqual(pixel.pal_level(two_more + 5), (3, 5, pixel.LEVEL_FIRST + 2 * pixel.LEVEL_STEP))

    def test_one_mission_is_enough_for_the_first_level_up(self):
        self.assertGreaterEqual(pixel.COINS_FIRST + 3 * pixel.COINS_STAR, pixel.LEVEL_FIRST)

    def test_the_wheel_has_eight_slots_and_every_one_wins(self):
        self.assertEqual(len(pixel.SPIN_SLOTS), 8)
        for kind, coins, weight in pixel.SPIN_SLOTS:
            self.assertIn(kind, ("coins", "wear", "egg"))
            self.assertGreater(weight, 0)
            if kind == "coins":
                self.assertGreater(coins, 0)

    def test_the_page_draws_the_same_slots_in_the_same_order(self):
        js = open("pixel_joy.js", encoding="utf-8").read()
        drawn = [word for word in __import__("re").findall(r'\["(?:🪙|🎁|🥚|💰)", "([^"]+)"', js)]
        want = [str(c) if k == "coins" and c != 50 else "50!" if k == "coins" else {"wear": "Gift", "egg": "Egg"}[k]
                for k, c, _ in pixel.SPIN_SLOTS]
        self.assertEqual(drawn, want)


class Spins(Room):
    def lv(self, p):
        return server.pixel_level_view(server.pixel_entry(p))

    def spin(self, p, slot):
        with patch.object(server.random, "choices", return_value=[slot]):
            return server.pixel_spin(p)

    def test_a_new_student_is_level_one_with_nothing_to_spin(self):
        self.assertEqual(self.lv(self.mia), {"level": 1, "into": 0, "need": pixel.LEVEL_FIRST, "spins": 0})
        self.assertIn("error", server.pixel_spin(self.mia))

    def test_earning_coins_fills_the_level_and_spending_never_empties_it(self):
        server.pixel_pay(self.mia, 25, play=False)
        self.assertEqual(self.lv(self.mia)["into"], 25)
        server.pixel_entry(self.mia)["coins"] -= 20          # bought something
        self.assertEqual(self.lv(self.mia)["into"], 25)
        server.pixel_pay(self.mia, 10, play=False)
        self.assertEqual(self.lv(self.mia), {"level": 2, "into": 5, "need": pixel.LEVEL_FIRST + pixel.LEVEL_STEP, "spins": 1})

    def test_play_coins_past_the_daily_limit_count_for_nothing(self):
        server.pixel_pay(self.mia, pixel.PLAY_COINS_DAY + 50)
        self.assertEqual(server.pixel_entry(self.mia)["earned"], pixel.PLAY_COINS_DAY)

    def test_a_spin_wins_coins_that_do_not_count_towards_the_level(self):
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST, play=False)
        coins = server.pixel_entry(self.mia)["coins"]
        out = self.spin(self.mia, slot_of("coins", 50))
        self.assertTrue(out["ok"])
        self.assertTrue([f for f in server.pixel_feed if "JACKPOT" in str(f)])
        self.assertEqual(out["prize"], {"slot": slot_of("coins", 50), "kind": "coins", "coins": 50})
        self.assertEqual(out["coins"], coins + 50)
        self.assertEqual(out["lv"], {"level": 2, "into": 0, "need": pixel.LEVEL_FIRST + pixel.LEVEL_STEP, "spins": 0})
        self.assertIn("error", server.pixel_spin(self.mia))      # one spin for one level

    def test_two_levels_at_once_are_two_spins(self):
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST * 2 + pixel.LEVEL_STEP, play=False)
        self.assertEqual(self.lv(self.mia)["spins"], 2)
        self.assertTrue(self.spin(self.mia, 0)["ok"])
        self.assertTrue(self.spin(self.mia, 0)["ok"])
        self.assertFalse([f for f in server.pixel_feed if "JACKPOT" in str(f)])
        self.assertIn("error", server.pixel_spin(self.mia))

    def test_the_gift_slot_gives_something_new_to_wear_or_coins_when_there_is_nothing_left(self):
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST * 2 + pixel.LEVEL_STEP, play=False)
        out = self.spin(self.mia, slot_of("wear"))
        self.assertEqual(out["prize"]["kind"], "wear")
        self.assertIn(out["prize"]["key"], pixel.BOX_GIFTS)
        self.assertIn(out["prize"]["key"], out["gifts"])
        server.pixel_entry(self.mia)["gifts"].extend(pixel.BOX_GIFTS)
        coins = server.pixel_entry(self.mia)["coins"]
        out = self.spin(self.mia, slot_of("wear"))
        self.assertEqual((out["prize"]["kind"], out["prize"]["coins"]), ("coins", pixel.SPIN_WEAR_COINS))
        self.assertEqual(out["coins"], coins + pixel.SPIN_WEAR_COINS)

    def test_the_egg_slot_gives_an_egg_or_coins_when_the_nest_is_full(self):
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST * 2 + pixel.LEVEL_STEP, play=False)
        out = self.spin(self.mia, slot_of("egg"))
        self.assertEqual(out["prize"]["kind"], "egg")
        self.assertEqual(out["eggs"][-1], {"egg": "egg", "warm": 0})
        server.pixel_entry(self.mia)["eggs"] = [{"egg": "egg", "warm": 0}] * pixel.EGG_MAX
        out = self.spin(self.mia, slot_of("egg"))
        self.assertEqual((out["prize"]["kind"], out["prize"]["coins"]), ("coins", pixel.SPIN_EGG_COINS))
        self.assertEqual(len(server.pixel_entry(self.mia)["eggs"]), pixel.EGG_MAX)

    def test_the_spin_for_every_fifth_level_is_golden_and_doubles_coins(self):
        need = sum(pixel.LEVEL_FIRST + pixel.LEVEL_STEP * i for i in range(pixel.SPIN_GOLDEN_EVERY - 1))
        server.pixel_pay(self.mia, need, play=False)                    # level 5: four spins waiting
        for _ in range(pixel.SPIN_GOLDEN_EVERY - 2):
            self.assertNotIn("golden", self.lv(self.mia))
            self.assertNotIn("golden", self.spin(self.mia, slot_of("coins", 10))["prize"])
        self.assertTrue(self.lv(self.mia)["golden"])                    # the last one is level 5's
        coins = server.pixel_entry(self.mia)["coins"]
        out = self.spin(self.mia, slot_of("coins", 10))
        self.assertEqual(out["prize"], {"slot": slot_of("coins", 10), "kind": "coins", "coins": 20, "golden": True})
        self.assertEqual(out["coins"], coins + 20)
        self.assertNotIn("golden", out["lv"])

    def test_a_student_from_before_levels_starts_from_their_coins_with_one_hello_spin(self):
        p = {"id": "private-Old", "name": "Old", "pixel": {"coins": 400, "solved": {}}}
        server.players[p["id"]] = p
        view = self.lv(p)
        self.assertEqual(server.pixel_entry(p)["earned"], 400)
        self.assertEqual(view["level"], pixel.pal_level(400)[0])
        self.assertEqual(view["spins"], 1)

    def test_a_level_up_in_the_hang_out_shows_on_the_name_tag_for_everyone(self):
        self.assertEqual(server.room_row(self.spot(self.mia))["lv"], 1)
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST, play=False)
        self.assertEqual(self.events("levelup")[-1]["level"], 2)
        self.assertEqual(self.events("levelup")[-1]["seat"], self.spot(self.mia)["seat"])
        self.assertEqual(server.room_row(self.spot(self.mia))["lv"], 2)
        server.pixel_pay(self.mia, 3, play=False)       # no new level, no news
        self.assertEqual(len(self.events("levelup")), 1)

    def test_friends_can_clap_for_a_level_up_for_a_little_while(self):
        seat = self.spot(self.mia)["seat"]
        self.assertIn("error", server.room_do(self.ben, {"what": "clap", "seat": seat}))       # nothing to clap for yet
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST, play=False)
        self.assertEqual(self.events("levelup")[-1]["by"], "Mia")
        self.assertNotIn("error", server.room_do(self.ben, {"what": "clap", "seat": seat}))
        self.assertEqual(self.events("clap")[-1]["claps"], 1)
        self.assertIn("error", server.room_do(self.mia, {"what": "clap", "seat": seat}))       # not for yourself
        self.clock += server.LEVELUP_CLAP
        self.assertIn("error", server.room_do(self.zoe, {"what": "clap", "seat": seat}))

    def test_the_class_feed_hears_about_every_fifth_level(self):
        need = sum(pixel.LEVEL_FIRST + pixel.LEVEL_STEP * i for i in range(4))     # level 5
        server.pixel_pay(self.mia, need - 1, play=False)
        self.assertFalse([f for f in server.pixel_feed if "level" in str(f)])
        server.pixel_pay(self.mia, 1, play=False)
        self.assertTrue([f for f in server.pixel_feed if "level 5" in str(f)])

    def test_the_recap_counts_level_ups_and_cheers_the_highest_pal(self):
        server.pixel_pay(self.mia, pixel.LEVEL_FIRST * 2 + pixel.LEVEL_STEP, play=False)      # level 3
        server.pixel_pay(self.ben, pixel.LEVEL_FIRST, play=False)                             # level 2
        view = server.pixel_recap_view()
        self.assertEqual(view["levels"], 3)
        self.assertIn("Mia's pal reached level 3 today ⭐", [s["text"] for s in view["shoutouts"]])

    def test_state_and_the_hang_out_both_carry_the_level(self):
        self.assertEqual(server.pixel_state(self.mia)["lv"], self.lv(self.mia))
        self.assertEqual(server.room_view(self.mia, -1)["lv"], self.lv(self.mia))
        self.assertNotIn("lv", server.room_view(None, -1))


class Drawing(Room):
    def save(self, p, painted, key="d1", guide=""):
        frame = "0" * painted + "." * (256 - painted)
        d = {"key": key, "title": "", "size": 16, "speed": 6, "palette": ["#000000"], "frames": [frame], "names": [""], "guide": guide}
        return server.pixel_post("/pixel/save", {"id": p["id"], "drawing": d})

    def test_drawing_more_squares_pays_a_few_play_coins_once_for_each_step(self):
        coins = server.pixel_entry(self.mia)["coins"]
        self.assertNotIn("coins", self.save(self.mia, 100))             # a gallery pal starts full: nothing yet
        self.assertNotIn("coins", self.save(self.mia, 100 + pixel.DRAW_SQUARES - 1))
        out = self.save(self.mia, 100 + pixel.DRAW_SQUARES)
        self.assertEqual(out["coins"], pixel.COINS_DRAW)
        self.assertEqual(out["lv"], server.pixel_level_view(server.pixel_entry(self.mia)))
        self.assertNotIn("coins", self.save(self.mia, 100))             # rubbing out and drawing again pays nothing more
        self.assertNotIn("coins", self.save(self.mia, 100 + pixel.DRAW_SQUARES))
        self.assertEqual(self.save(self.mia, 100 + 3 * pixel.DRAW_SQUARES)["coins"], 2 * pixel.COINS_DRAW)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], coins + 3 * pixel.COINS_DRAW)

    def test_drawing_coins_are_play_coins_with_the_daily_limit(self):
        server.pixel_pay(self.mia, pixel.PLAY_COINS_DAY)
        self.save(self.mia, 0)
        self.assertNotIn("coins", self.save(self.mia, 250))

    def test_finishing_colour_by_numbers_pays(self):
        guide = "0" * 256
        self.save(self.mia, 10, key="g1", guide=guide)
        self.assertNotIn("coins", self.save(self.mia, 20, key="g1", guide=guide))
        self.assertEqual(self.save(self.mia, 30, key="g1", guide="")["coins"], pixel.COINS_NUMBERS)


class Lucky(Room):
    def finish(self, roll):
        with patch.object(server.random, "random", return_value=roll), patch.object(server, "day_job"):
            return server.pixel_record(self.mia, "b1", "x", {"stars": [True, True, False], "error": None, "steps": []})

    def test_now_and_then_a_mission_pays_double(self):
        out = self.finish(pixel.LUCKY_CHANCE - .01)
        self.assertTrue(out["lucky"])
        self.assertTrue([f for f in server.pixel_feed if "Mia got LUCKY" in str(f)])      # the class hears about it
        self.assertEqual(out["coins"], 2 * (pixel.COINS_FIRST + 2 * pixel.COINS_STAR))

    def test_most_of_the_time_it_pays_the_usual(self):
        out = self.finish(pixel.LUCKY_CHANCE)
        self.assertNotIn("lucky", out)
        self.assertEqual(out["coins"], pixel.COINS_FIRST + 2 * pixel.COINS_STAR)

    def test_a_run_that_earns_nothing_is_never_lucky(self):
        self.finish(.5)
        with patch.object(server.random, "random", return_value=0), patch.object(server, "day_job"):
            out = server.pixel_record(self.mia, "b1", "x", {"stars": [True, True, False], "error": None, "steps": []})
        self.assertNotIn("lucky", out)
        self.assertEqual(out["coins"], 0)



class DoubleCoins(Room):
    def setUp(self):
        super().setUp()
        self.addCleanup(lambda: server.pixel_rush.update(until=0))

    def finish(self, key, roll=.99):
        with patch.object(server.random, "random", return_value=roll), patch.object(server, "day_job"):
            return server.pixel_record(self.mia, key, "x", {"stars": [True, True, False], "error": None, "steps": []})

    def test_the_teacher_turns_on_double_coins_for_a_few_minutes(self):
        self.assertEqual(server.pixel_get("/pixel/rush", {})["left"], 0)
        out = server.pixel_teacher({"action": "rush", "on": True})
        self.assertEqual(out["left"], pixel.RUSH_SECONDS)
        self.assertEqual(self.events("rush")[-1]["left"], pixel.RUSH_SECONDS)
        self.assertTrue([f for f in server.pixel_feed if "Double coins" in str(f)])
        got = self.finish("b1")
        self.assertTrue(got["rush"])
        self.assertEqual(got["coins"], 2 * (pixel.COINS_FIRST + 2 * pixel.COINS_STAR))
        self.clock += pixel.RUSH_SECONDS
        self.assertEqual(server.pixel_get("/pixel/rush", {})["left"], 0)
        got = self.finish("b2")
        self.assertNotIn("rush", got)
        self.assertEqual(got["coins"], pixel.COINS_FIRST + 2 * pixel.COINS_STAR)

    def test_lucky_and_double_coins_together_are_four_times(self):
        server.pixel_teacher({"action": "rush", "on": True})
        self.assertEqual(self.finish("b1", roll=0)["coins"], 4 * (pixel.COINS_FIRST + 2 * pixel.COINS_STAR))

    def test_the_teacher_can_stop_it(self):
        server.pixel_teacher({"action": "rush", "on": True})
        self.assertEqual(server.pixel_teacher({"action": "rush", "on": False})["left"], 0)
        self.assertNotIn("rush", self.finish("b1"))

    def test_play_coins_are_not_doubled(self):
        server.pixel_teacher({"action": "rush", "on": True})
        self.assertEqual(server.pixel_pay(self.mia, 5), 5)



class MysteryBox(Room):
    def test_it_costs_coins_and_gives_something_new_to_wear(self):
        entry = server.pixel_entry(self.mia)
        entry["coins"] = pixel.MYSTERY_PRICE + 5
        out = server.room_do(self.mia, {"what": "mystery"})
        self.assertTrue(out["ok"])
        self.assertIn(out["key"], pixel.BOX_GIFTS)
        self.assertIn(out["key"], out["gifts"])
        self.assertEqual(out["name"], pixel.GIFTS[out["key"]]["name"])
        self.assertEqual(out["coins"], 5)
        self.assertIn("error", server.room_do(self.mia, {"what": "mystery"}))       # 5 coins isn't enough
        self.assertEqual(entry["coins"], 5)

    def test_it_never_gives_one_you_have_and_stops_when_you_have_them_all(self):
        entry = server.pixel_entry(self.mia)
        entry["gifts"].extend(pixel.BOX_GIFTS[1:])
        entry["coins"] = 3 * pixel.MYSTERY_PRICE
        out = server.room_do(self.mia, {"what": "mystery"})
        self.assertEqual((out["key"], out["left"]), (pixel.BOX_GIFTS[0], 0))
        self.assertIn("every", server.room_do(self.mia, {"what": "mystery"})["error"])
        self.assertEqual(entry["coins"], 2 * pixel.MYSTERY_PRICE)


class TheCardWaits(unittest.TestCase):
    def test_a_level_up_from_a_quiz_answer_waits_till_the_quiz_is_closed(self):
        # 🔮 A right answer pays coins, and they can be a level up: the wheel used to open under
        # the quiz, with confetti over the code being read.
        with open("pixel_joy.js", encoding="utf-8") as f:
            js = f.read()
        busy = js[js.index("function busy()"):js.index("setInterval(", js.index("function busy()"))]
        self.assertIn(".quiz-sheet", busy)
        with open("pixel_room.js", encoding="utf-8") as f:
            self.assertIn('sheet.className = "quiz-sheet"', f.read())


if __name__ == "__main__":
    unittest.main()
