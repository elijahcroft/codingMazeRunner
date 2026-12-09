"""💻 The projector's board: everyone here, their missions, and their newest shows."""
import json
import unittest
from unittest.mock import patch

import cake
import pixel
import server


class Board(unittest.TestCase):
    def setUp(self):
        self.saved = (server.pixel_room, server.players, server.pixel_class, server.pixel_feed, server.pixel_online, server.pixel_shows, server.cake_last)
        server.cake_last = {}
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_class, server.pixel_feed, server.pixel_online = {}, {"open": 0}, [], {}
        server.pixel_shows = {"n": 0, "list": [], "ran": {}}
        for p in (patch.object(server, "pixel_save_soon"), patch.object(server, "save_state")):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.restore)

    def restore(self):
        (server.pixel_room, server.players, server.pixel_class, server.pixel_feed, server.pixel_online, server.pixel_shows, server.cake_last) = self.saved

    def kid(self, name="Mia", view="stage", mission="a1", lines="1"):
        p = {"id": "private-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)
        server.pixel_get("/pixel/rush", {"id": [p["id"]], "v": [view], "m": [mission], "l": [lines]})
        return p

    def run_code(self, p, code, key="a1"):
        return server.pixel_post("/pixel/run", {"id": p["id"], "level": key, "code": code})

    def board(self, after=0, have=""):
        return server.pixel_get("/pixel/class", {"after": [str(after)], "have": [have]})

    def test_a_coding_student_shows_with_their_mission_and_lines(self):
        self.kid()
        row = self.board()["kids"][0]
        self.assertEqual((row["name"], row["view"], row["mission"]), ("Mia", "stage", pixel.LEVEL_BY_KEY["a1"]["name"]))
        self.assertEqual(row["lines"], [1, 2])
        self.assertEqual((row["chapter"], row["here"]), ([False, False, False], 0))

    def test_silly_line_counts_are_ignored(self):
        for lines, want in (("x", 0), ("-4", 0), ("", 0), ("²", 0), ("99999999", pixel.LINES_MAX)):
            self.kid(lines=lines)
            self.assertEqual(self.board()["kids"][0]["lines"][0], want, lines)

    def test_students_who_have_gone_are_not_there(self):
        p = self.kid()
        server.pixel_online[p["id"]]["seen"] -= server.ONLINE_GONE + 1
        self.assertEqual(self.board()["kids"], [])

    def test_only_students_currently_coding_are_on_the_board(self):
        self.kid("Mia", view="stage")
        self.kid("Zoe", view="draw")
        noa = self.kid("Noa", view="hang", mission="")
        server.pixel_room["here"][noa["id"]] = {"seat": 7, "loc": 0}
        self.assertEqual([row["name"] for row in self.board()["kids"]], ["Mia"])

    def test_no_login_and_nothing_about_mistakes_travels(self):
        p = self.kid()
        for _ in range(4):
            self.run_code(p, "jmup()")
        data = self.board()
        text = json.dumps(data)
        for word in ("private-", "jmup", "misses", "error", "need"):
            self.assertNotIn(word, text)
        self.assertEqual(data["shows"], [])
        self.assertEqual((data["kids"][0]["ran"]["what"], data["kids"][0]["ran"]["stars"]), ("", 0))

    def test_a_finished_mission_is_a_show_with_its_code(self):
        p = self.kid()
        self.run_code(p, pixel.LEVEL_BY_KEY["a1"]["reference"])
        show = self.board()["shows"][0]
        self.assertEqual((show["name"], show["what"], show["stars"], show["code"]), ("Mia", "first", 3, pixel.LEVEL_BY_KEY["a1"]["reference"]))
        self.assertEqual([s["text"] for s in show["steps"] if s["do"] == "say"], ["Hello", "I am so happy to be here"])
        self.assertEqual(self.board()["kids"][0]["ran"]["what"], "first")
        self.assertEqual(self.board(after=show["n"])["shows"], [])

    def test_words_a_student_typed_are_covered_until_the_teacher_lets_them(self):
        p = self.kid()
        self.run_code(p, 'say("purple elephants")\nsay("Hello")  # my secret')
        show = self.board()["shows"][0]
        self.assertEqual(show["code"], 'say("...")\nsay("Hello")  # ...')
        self.assertNotIn("elephants", json.dumps(show))
        server.pixel_room["words"] = True
        self.run_code(p, 'say("purple elephants")\nsay("Hello")')
        self.assertIn("purple elephants", json.dumps(self.board()["shows"][0]))

    def test_a_rude_word_never_goes_up(self):
        rude = pixel.NAME_ANYWHERE[0] if not isinstance(pixel.NAME_ANYWHERE, (set, frozenset)) else sorted(pixel.NAME_ANYWHERE)[0]
        server.pixel_room["words"] = True
        p = self.kid()
        self.run_code(p, f'say("{rude}")\nsay("Hello")')
        self.assertNotIn(rude, json.dumps(self.board()))
        self.run_code(p, f'{rude} = 1\nsay("Hello")\nsay("Hello")')         # as a variable: the whole show stays off
        self.assertNotIn(rude, json.dumps(self.board()))

    def test_a_hidden_name_stays_hidden(self):
        p = self.kid()
        self.run_code(p, pixel.LEVEL_BY_KEY["a1"]["reference"])
        server.pixel_entry(p)["hide_name"] = True
        data = self.board()
        self.assertEqual((data["kids"][0]["name"], data["shows"][0]["name"]), ("Secret pal", "Secret pal"))
        self.assertNotIn("Mia", json.dumps(data))

    def test_only_the_newest_show_of_each_student_is_kept(self):
        mia, zoe = self.kid("Mia"), self.kid("Zoe")
        for p in (mia, zoe, mia):
            self.run_code(p, pixel.LEVEL_BY_KEY["a1"]["reference"])
        self.assertEqual([s["name"] for s in self.board()["shows"]], ["Zoe", "Mia"])

    def test_each_picture_travels_once_and_the_order_never_changes(self):
        for name in ("Zoe", "Ava", "Mia"):
            self.kid(name)
        data = self.board()
        self.assertEqual([k["name"] for k in data["kids"]], ["Ava", "Mia", "Zoe"])
        self.assertEqual(len(data["pals"]), 1)
        self.assertEqual(self.board(have=",".join(data["pals"]))["pals"], {})

    def test_someone_in_the_hang_out_is_not_on_the_coding_board(self):
        p = self.kid("Mia", view="hang", mission="")
        server.pixel_room["here"][p["id"]] = {"seat": 7, "loc": 0}
        self.assertEqual(self.board()["kids"], [])

    def test_every_chapter_and_coder_says_its_python(self):
        self.kid()
        data = self.board()
        self.assertEqual([ch["py"] for ch in data["chapters"]], [pixel.CHAPTER_PY[ch["key"]] for ch in pixel.CHAPTERS])
        self.assertEqual(data["kids"][0]["py"], "functions")        # a new student starts on the first mission

    def test_today_counts_the_lines_of_working_python(self):
        p = self.kid()
        self.run_code(p, "jmup()")
        self.assertEqual(self.board()["today"]["lines"], 0)
        self.run_code(p, 'say("Hello")\nsay("I am so happy to be here")')
        self.assertEqual(self.board()["today"]["lines"], 2)
        self.run_code(p, 'say("Hello")\nsay("I am so happy to be here")')      # only the first finish counts
        self.assertEqual(self.board()["today"]["lines"], 2)

    def test_the_free_stage_says_so(self):
        self.kid(mission="free")
        row = self.board()["kids"][0]
        self.assertEqual((row["mission"], row["chapter"], row["lines"]), (pixel.FREE["name"], None, None))

    def test_the_missions_own_code_is_never_covered(self):
        for lv in pixel.LEVELS:
            self.assertEqual(server.pixel_show_code(lv["reference"]), (lv["reference"], False), lv["key"])


    # 🎂 Kids on the Bake tab get their own box on the projector, with their newest cake.
    def bake(self, p, code, key="1a"):
        lv = cake.LEVEL_BY_KEY[key]
        return server.cake_record(p, key, code, cake.run_level(lv, code))

    def test_a_baker_is_in_the_bakery_not_on_the_coding_board(self):
        self.kid("Mia", view="bake", mission="")
        data = self.board()
        self.assertEqual(data["kids"], [])
        row = data["bakers"][0]
        lv = cake.LEVEL_BY_KEY["1a"]
        self.assertEqual((row["name"], row["level"], row["face"], row["stars"], row["bake"]),
                         ("Mia", lv["name"], lv["customers"][0]["face"], [False] * 3, None))

    def test_the_newest_bake_travels_with_its_stars(self):
        p = self.kid("Mia", view="bake", mission="")
        self.bake(p, cake.LEVEL_BY_KEY["1a"]["reference"])
        row = self.board()["bakers"][0]
        self.assertEqual((row["stars"], row["bake"]["n"], row["bake"]["happy"]), ([True] * 3, 1, True))
        self.assertEqual(row["bake"]["cake"][0]["layers"], ["lemon", "lemon"])
        self.assertEqual([s["do"] for s in row["bake"]["steps"]], ["layer", "layer", "frosting", "sprinkles"])
        self.bake(p, cake.LEVEL_BY_KEY["1a"]["reference"])
        self.assertEqual(self.board()["bakers"][0]["bake"]["n"], 2)

    def test_a_miss_shows_the_customer_still_waiting_and_nothing_about_the_code(self):
        p = self.kid("Mia", view="bake", mission="")
        self.bake(p, 'layer("lemon")\nlayer("lemon")\nfrosting("white")\nfrostting()')
        data = self.board()
        row = data["bakers"][0]
        self.assertEqual((row["face"], row["bake"]["happy"]), (cake.LEVEL_BY_KEY["1a"]["customers"][0]["face"], False))
        for word in ("private-", "frostting", "error", "misses", "code"):
            self.assertNotIn(word, json.dumps(data["bakers"]))

    def test_words_on_a_cake_are_covered_unless_from_the_ticket_or_the_teacher_lets_them(self):
        p = self.kid("Mia", view="bake", mission="")
        self.bake(p, 'layer(order["flavour"])\nwrite("purple elephants")')
        self.assertNotIn("elephants", json.dumps(self.board()))
        self.assertEqual(self.board()["bakers"][0]["bake"]["cake"][0]["text"], "...")
        self.bake(p, 'layer(order["flavour"])\nwrite(order["name"].upper())')
        self.assertEqual(self.board()["bakers"][0]["bake"]["cake"][0]["text"], "SAM")
        server.pixel_room["words"] = True
        self.bake(p, 'layer(order["flavour"])\nwrite("purple elephants")')
        self.assertEqual([s["arg"] for s in self.board()["bakers"][0]["bake"]["steps"] if s["do"] == "write"], ["purple elephants"])

    def test_a_rude_word_on_a_cake_never_goes_up(self):
        rude = sorted(pixel.NAME_ANYWHERE)[0] if isinstance(pixel.NAME_ANYWHERE, (set, frozenset)) else pixel.NAME_ANYWHERE[0]
        server.pixel_room["words"] = True
        p = self.kid("Mia", view="bake", mission="")
        self.bake(p, f'layer(order["flavour"])\nwrite("{rude}")')
        self.assertNotIn(rude, json.dumps(self.board()))

    def test_the_teacher_sees_baking(self):
        self.kid("Mia", view="bake", mission="")
        self.assertEqual(server.pixel_online["private-Mia"]["view"], "bake")


if __name__ == "__main__":
    unittest.main()
