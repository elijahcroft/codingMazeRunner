"""🗂️ Fact Cards: the chapter after Give It Back, where a { } card keeps facts by name."""
import os
import unittest

import pixel
import pixel_magic
import server
from test_pixel import StudioOverHttp, drawing
from test_pixel_power import Base as RoomBase


def run(key, code=None):
    lv = pixel.LEVEL_BY_KEY[key]
    return pixel.run_level(lv, lv["reference"] if code is None else code, pixel.PIP)


def report(code):
    return pixel.perform(code)["report"]


def error(code):
    return pixel.perform(code)["error"]


class TheChapter(unittest.TestCase):
    def test_it_comes_after_give_it_back(self):
        self.assertEqual(pixel.CHAPTERS[20], {"key": "f", "name": "Fact Cards", "icon": "🗂️"})     # after 🔀 And, Or, Not
        self.assertEqual(pixel.LEVEL_ORDER[51:54], ["f1", "f2", "f3"])
        self.assertEqual({lv["chapter"] for lv in pixel.LEVELS[51:54]}, {20})

    def test_each_reference_earns_all_three_stars(self):
        for key in ("f1", "f2", "f3"):
            with self.subTest(level=key):
                out = run(key)
                self.assertIsNone(out["error"])
                self.assertEqual(out["stars"], [True, True, True], out["reply"])

    def test_hardcoded_answers_earn_nothing(self):
        for key, code in {"f1": 'pet("puppy")\nsay("Hi, Rex!")',
                          "f2": 'feel("happy")\nfeel("silly")',
                          "f3": 'for sky in ["sun", "rain"]:\n    say(sky)\nfeel("happy")\nfeel("sad")'}.items():
            with self.subTest(level=key):
                self.assertEqual(run(key, code)["stars"], [False, False, False])

    def test_it_has_magic_a_title_gifts_and_chips(self):
        self.assertEqual(pixel_magic.SPELLS["f"]["name"], "Card trick")
        for key in ("cardhat", "filehat", "cardspark"):
            self.assertIn(key, pixel.BOX_GIFTS)
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "pixel_page.js"), encoding="utf-8") as f:
            page = f.read()
        self.assertIn("card: [", page)
        self.assertIn("cardset: [", page)
        with open(os.path.join(here, "pixel_stage.js"), encoding="utf-8") as f:
            stage = f.read()
        for key in ("cardhat:", "filehat:", "cardspark:"):
            self.assertIn(key, stage)
        with open(os.path.join(here, "pixel_magic.js"), encoding="utf-8") as f:
            self.assertIn("function cards(", f.read())


class Cards(unittest.TestCase):
    def test_read_change_add_count_and_loop(self):
        r = report('c = {"a": 1}\nc["a"] += 2\nc["b"] = 5\nsay(c["a"])\nsay(len(c))\nfor k in c:\n    say(k)\nif "b" in c:\n    jump()')
        self.assertEqual(r.said, ["3", "2", "a", "b"])
        self.assertEqual(r.n("jump"), 1)
        self.assertEqual(r.card_sets, 2)

    def test_a_card_shows_its_facts(self):
        self.assertEqual(report('c = {"name": "Rex", "age": 3}\nsay(c)').said, ["{name: Rex, age: 3}"])

    def test_the_report_counts_reads_lookups_and_sets(self):
        r = report(pixel.LEVEL_BY_KEY["f3"]["reference"])
        self.assertEqual((r.card_lookups, r.card_reads, r.biggest_card), (1, 0, 2))
        r = report(pixel.LEVEL_BY_KEY["f2"]["reference"])
        self.assertEqual((r.card_reads, r.card_sets, r.read_in["feel"]), (2, 1, 2))


class CardMistakes(unittest.TestCase):
    def test_a_fact_that_isnt_there_lists_what_is(self):
        e = error('card = {"name": "Rex"}\nsay(card["food"])')
        self.assertTrue(e.startswith("Line 2:"), e)
        self.assertIn('"name"', e)
        self.assertIn('card["food"] = ', e)

    def test_a_near_miss_is_named(self):
        self.assertIn('Did you mean  "name"', error('card = {"name": "Rex"}\nsay(card["Name"])'))
        self.assertIn('Did you mean  "name"', error('card = {"name": "Rex"}\nsay(card["nmae"])'))

    def test_a_position_on_a_card(self):
        self.assertIn("no positions", error('card = {"name": "Rex"}\nsay(card[0])'))

    def test_quotes_round_a_loop_variable(self):
        e = error(pixel.FIXES["f3"][1])
        self.assertIn("Take the quotes off", e)
        self.assertIn("moods[sky]", e)

    def test_a_fact_name_with_no_quotes(self):
        self.assertIn("A fact name needs quotes", error('card = {name: "Rex"}'))
        self.assertIn('like  "Rex"', error('card = {"name": Rex}'))

    def test_a_comma_instead_of_a_colon(self):
        self.assertIn("a colon", error('card = {"name", "Rex"}'))

    def test_writing_over_the_whole_card(self):
        self.assertIn("not  card = ...", error(pixel.FIXES["f2"][1]))

    def test_a_fact_name_on_a_list(self):
        self.assertIn("Only a card", error('names = ["Ana"]\nsay(names["Ana"])'))

    def test_methods_a_sum_and_calling_it(self):
        self.assertIn("for key in card", error('card = {"a": 1}\nsay(card.keys())'))
        self.assertIn("whole card", error('card = {"a": 1}\nsay(card + "x")'))
        self.assertIn('card["a"]', error('card = {"a": 1}\ncard()'))

    def test_a_list_still_cant_change_one_thing(self):
        self.assertIn("isn't part of Pixel Pals", error('names = ["Ana"]\nnames[0] = "Bo"'))

    def test_a_card_cant_grow_forever(self):
        self.assertIn("too long", error('card = {}\nfor i in range(500):\n    card[i] = i'))


class CardTypos(unittest.TestCase):
    """What a card line that can't be read says (found by breaking each answer on purpose)."""
    def says(self, code, words):
        e = error(code)
        self.assertTrue(e.startswith("Line "), e)
        self.assertIn(words, e)

    def test_a_missing_colon_or_comma(self):
        self.says('card = {"kind" "puppy", "name": "Rex"}', 'Put a colon  :  between  "kind"  and  "puppy"')
        self.says('card = {"mood" "happy"}', 'Put a colon  :  between  "mood"  and  "happy"')
        self.says('card = {"kind": "puppy" "name": "Rex"}', 'Put a comma between  "puppy"  and  "name"')

    def test_an_equals_instead_of_a_colon(self):
        self.says('card = {"kind" = "puppy"}', 'a colon  :  not  =')

    def test_a_missing_or_mixed_up_curly_bracket(self):
        self.says('card = {"kind": "puppy"', "never closes it. Add a  }")
        self.says('card = "kind": "puppy"}', "no  {  at the start")
        self.says('card = ["kind": "puppy"}', "Make both ends curly")
        self.says('scores = {3, 9, 4]', "Make both ends square")
        self.says('scores = (3, 9, 4]', "Make both ends square")

    def test_reading_a_fact_with_curly_brackets(self):
        self.says('card = {"kind": "puppy"}\npet(card{"kind"])', 'square brackets on both sides, like  card["kind"]')
        self.says('moods = {"sun": "happy"}\nfor sky in ["sun"]:\n    feel(moods{sky])', "moods[sky]")

    def test_a_missing_square_bracket_after_the_card(self):
        self.says('scores = {"Ana": 3}\nfor name in scores:\n    if scoresname] > 2:\n        say(name)', "like  scores[name]")

    def test_a_missing_quote_still_says_quotes(self):
        self.says('card = {"kind: "puppy"}', 'Words need a  "  at both ends')

    def test_a_dot_on_a_card(self):
        self.says('card = {"kind": "puppy"}\npet(card.kind)', 'card["kind"]')

    def test_curly_brackets_in_an_f_string_are_left_alone(self):
        self.assertEqual(report('name = "Mo"\nsay(f"Hi {name}")').said, ["Hi Mo"])


class TheFixIts(unittest.TestCase):
    def test_each_bug_misses_and_the_guide_fixes_it(self):
        for key in ("f1", "f2", "f3"):
            with self.subTest(level=key):
                self.assertFalse(run(key, pixel.FIXES[key][1])["fix"])
                self.assertTrue(run(key)["fix"])


class MyCard(RoomBase):
    """🗂️ After Pet card, a student codes a card about themselves; a friend's high-five shows it."""
    def solve_f1(self, p):
        server.pixel_entry(p)["solved"]["f1"] = [True, True, True]

    def test_it_opens_with_the_pet_card_mission(self):
        self.assertIn("Pet card", self.do("card", code='me = {"food": "pizza"}')["error"])
        self.assertFalse(server.pixel_entry(self.ana).get("card"))
        self.solve_f1(self.ana)
        out = self.do("card", code='me = {"food": "pizza", "age": 9}')
        self.assertEqual(out["card"], [["food", "pizza"], ["age", "9"]])
        self.assertEqual([b["name"] for b in out["badges"]], ["Card Maker"])      # 🏆 the first card wins a trophy, once
        self.assertEqual(self.do("card", code='me = {"food": "tacos"}')["badges"], [])

    def test_friends_see_it_in_the_room(self):
        self.solve_f1(self.ana)
        self.do("card", code='me = {"pet": "cat"}')
        event = [e for e in server.pixel_room["events"] if e["kind"] == "card"][-1]
        self.assertEqual(event["card"], [["pet", "cat"]])
        spot = server.pixel_room["here"][self.ana["id"]]
        self.assertEqual(server.room_row(spot)["card"], [["pet", "cat"]])

    def test_it_comes_back_next_time(self):
        self.solve_f1(self.ana)
        self.do("card", code='me = {"pet": "cat"}')
        self.do("leave")
        server.room_do(self.ana, {"what": "join"})
        self.assertEqual(server.room_row(server.pixel_room["here"][self.ana["id"]])["card"], [["pet", "cat"]])

    def test_it_saves_from_code_outside_the_hang_out(self):
        self.solve_f1(self.ana)
        server.pixel_room["open"] = False
        self.assertTrue(server.room_do(self.ana, {"what": "card", "code": 'me = {"pet": "dog"}'})["ok"])

    def test_what_is_wrong_with_a_card(self):
        self.solve_f1(self.ana)
        for code, words in [('say("hi")', "called  me"), ('me = "Ana"', "called  me"), ("me = {}", "Put a fact"),
                            ('me = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6}', "5 facts"),
                            ('me = {"food": pizza}', "quotes"), ('me = {"word": "stupid"}', "other words"),
                            ('me = {"sh1t": "x"}', "other words"), ('me = {"🍕": "x"}', "letters and numbers"),
                            ("x" * 700, "too much")]:
            with self.subTest(code=code[:30]):
                self.assertIn(words, self.do("card", code=code)["error"])

    def test_long_facts_are_cut_short(self):
        self.solve_f1(self.ana)
        out = self.do("card", code='me = {"food": "' + "pizza " * 10 + '"}')
        self.assertLessEqual(len(out["card"][0][1]), pixel.MADE_NAME_MAX)

    def test_show_my_card_says_it_over_the_pal(self):
        self.assertIn("Make your card", self.do("cardshow")["error"])
        self.solve_f1(self.ana)
        self.do("card", code='me = {"food": "pizza", "pet": "cat"}')
        self.assertTrue(self.do("cardshow")["ok"])
        said = [e for e in server.pixel_room["events"] if e["kind"] == "say"][-1]
        self.assertEqual(said["text"], "🗂️ food: pizza · pet: cat")
        self.assertIn("still showing", self.do("cardshow")["error"])

    def test_a_long_card_is_cut_to_fit_a_bubble(self):
        self.solve_f1(self.ana)
        self.do("card", code='me = {"aaaaaaaaaaaa": "bbbbbbbbbbbbbbbbbbbb", "cccccccccccc": "dddddddddddddddddddd", "e": "f"}')
        self.do("cardshow")
        said = [e for e in server.pixel_room["events"] if e["kind"] == "say"][-1]["text"]
        self.assertLessEqual(len(said), pixel.LIVE_WORDS_MAX)
        self.assertIn("aaaaaaaaaaaa", said)

    def test_the_teacher_sees_every_card_and_can_clear_one(self):
        self.solve_f1(self.ana)
        self.do("card", code='me = {"pet": "cat"}')
        out = server.pixel_teacher({"key": server.ADMIN_KEY, "action": "made_list"})
        self.assertEqual(out["cards"], [{"id": self.ana["id"], "student": "Ana", "card": [["pet", "cat"]], "hid": False}])
        self.assertTrue(server.pixel_teacher({"key": server.ADMIN_KEY, "action": "card_clear", "id": self.ana["id"]})["ok"])
        self.assertIsNone(server.room_row(server.pixel_room["here"][self.ana["id"]])["card"])
        self.assertEqual([e["card"] for e in server.pixel_room["events"] if e["kind"] == "card"][-1], None)
        self.assertIn("error", server.pixel_teacher({"key": server.ADMIN_KEY, "action": "card_clear", "id": self.ana["id"]}))
        self.assertIn("me = {", server.pixel_state(self.ana)["hang"]["card_code"])

    def test_whose_card_goes_on_the_board_then_the_name(self):
        self.solve_f1(self.ana)
        self.do("card", code='me = {"pet": "cat"}')
        teach = lambda action: server.pixel_teacher({"key": server.ADMIN_KEY, "action": action, "id": self.ana["id"]})
        self.assertTrue(teach("card_board")["ok"])
        lesson = server.pixel_lesson["lesson"]
        self.assertEqual((lesson["kind"], lesson["card"], lesson["name"]), ("card", [["pet", "cat"]], ""))
        self.assertTrue(teach("card_reveal")["ok"])
        self.assertEqual(server.pixel_lesson["lesson"]["name"], "Ana")
        self.assertGreater(server.pixel_lesson["lesson"]["lesson_id"], lesson["lesson_id"])
        teach("card_clear")
        self.assertIn("error", teach("card_board"))

    def test_the_page_gets_the_card_and_a_start(self):
        state = server.pixel_state(self.ana)["hang"]
        self.assertFalse(state["card_open"])
        self.assertFalse(state["card_near"])          # a beginner doesn't see a lock for something 50 missions away
        server.pixel_entry(self.ana)["solved"]["g3"] = [True, False, False]
        self.assertTrue(server.pixel_state(self.ana)["hang"]["card_near"])
        self.assertIn("me = {", state["card_code"])


class CountItUp(unittest.TestCase):
    """🧮 The chapter after Fact Cards: loops through cards, counting, and an if on each fact."""
    def test_it_comes_after_fact_cards(self):
        self.assertEqual(pixel.CHAPTERS[21], {"key": "y", "name": "Count It Up", "icon": "🧮"})     # 🔍 Find It comes after it
        self.assertEqual(pixel.LEVEL_ORDER[54:57], ["y1", "y2", "y3"])
        self.assertEqual({lv["chapter"] for lv in pixel.LEVELS[54:57]}, {21})
        self.assertEqual(pixel_magic.SPELLS["y"]["title"], "Data Wizard")
        for key in ("abacushat", "scorehat", "numberspark"):
            self.assertIn(key, pixel.BOX_GIFTS)

    def test_each_reference_earns_all_three_stars(self):
        for key in ("y1", "y2", "y3"):
            with self.subTest(level=key):
                out = run(key)
                self.assertEqual(out["stars"], [True, True, True], out["reply"])

    def test_hardcoded_answers_earn_nothing(self):
        for key, code in {"y1": 'say("kind is kitten")\nsay("trick is spin")', "y2": "say(2)\nsay(1)",
                          "y3": 'say("Ben")\ncheer()\nsay("Cy")\ncheer()'}.items():
            with self.subTest(level=key):
                self.assertEqual(run(key, code)["stars"], [False, False, False])

    def test_a_loop_that_skips_the_card_misses(self):
        out = run("y3", 'scores = {"Ana": 3, "Ben": 7, "Cy": 5}\nfor name in ["Ben", "Cy"]:\n    say(name)\n    cheer()')
        self.assertFalse(out["stars"][0])

    def test_counting_needs_a_start(self):
        self.assertIn('no  "pie"', error('votes = {"cake": 0}\nfor snack in ["cake", "pie"]:\n    votes[snack] += 1'))

    def test_the_fixes(self):
        for key in ("y1", "y2", "y3"):
            with self.subTest(level=key):
                self.assertFalse(run(key, pixel.FIXES[key][1])["fix"])
                self.assertTrue(run(key)["fix"])
        self.assertIn("card[key]", run("y1", pixel.FIXES["y1"][1])["error"])


class CardsOverHttp(unittest.TestCase):
    setUp, tearDown, post, get = StudioOverHttp.setUp, StudioOverHttp.tearDown, StudioOverHttp.post, StudioOverHttp.get

    def test_the_new_missions_play_through_the_server(self):
        me = self.post("/join", {"name": "Mia"})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing()})
        server.pixel_entry(server.players[me])["solved"].update(
            {key: [True] * 3 for key in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("f1")]})
        for key in ("f1", "f2", "f3"):
            with self.subTest(level=key):
                out = self.post("/pixel/run", {"id": me, "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})
                self.assertEqual(out["stars"], [True, True, True], out.get("reply"))
        state = self.get(f"/pixel/state?id={me}")
        self.assertEqual(state["chapters"][20]["name"], "Fact Cards")
        self.assertEqual(len(state["chapters"][20]["levels"]), 3)


if __name__ == "__main__":
    unittest.main()
