"""🎓 Pet school: a student codes a routine for the pet that's out, and it shows in the Hang out."""
import os
import unittest

import pixel
import pixel_petschool
import server
from test_pixel_power import Base


class Run(unittest.TestCase):
    def test_lines_loops_and_rests_make_the_routine(self):
        self.assertEqual(pixel_petschool.run('pet_trick("hop")\npet_trick("spin")'), (["hop", "spin"], None))
        self.assertEqual(pixel_petschool.run('for i in range(2):\n    pet_trick("hop")\n    wait(1)\npet_trick("love")')[0],
                         ["hop", 1, "hop", 1, "love"])

    def test_mistakes_get_the_usual_plain_message_on_the_right_line(self):
        routine, error = pixel_petschool.run('pet_trick("hop")\nfor i in range(2)\n    pet_trick("spin")')
        self.assertEqual(routine, [])
        self.assertTrue(error.startswith("Line 2:"), error)
        self.assertIn(":", error)
        self.assertIn("pet_trick", pixel_petschool.run("jump()")[1])
        self.assertIn("needs a trick", pixel_petschool.run("wait(1)")[1])
        self.assertIn("8 in a row", pixel_petschool.run('for i in range(20):\n    pet_trick("hop")')[1])

    def test_the_starter_and_every_chip_work(self):
        for loops in (0, 1):
            self.assertIsNone(pixel_petschool.run(pixel_petschool.starter(loops))[1])
        for chip in pixel_petschool.CHIPS:
            self.assertIsNone(pixel_petschool.run('pet_trick("hop")\n' + chip)[1], chip)


class School(Base):
    def setUp(self):
        super().setUp()
        entry = server.pixel_entry(self.ana)
        entry["pets"] = [{"kind": "puppy", "name": "Rex"}]
        entry["pet_out"] = 0
        self.spot = server.pixel_room["here"][self.ana["id"]]
        self.spot["pet"] = server.pet_row(entry)

    def school(self, code=None, p=None):
        (server.pixel_room["here"][(p or self.ana)["id"]]).pop("schooled", None)
        return self.do("pet", p=p, do="school", **({} if code is None else {"code": code}))

    def test_opening_gives_the_starter_and_the_chips(self):
        out = self.school()
        self.assertTrue(out["ok"])
        self.assertIn("pet_trick", out["code"])
        self.assertEqual(out["chips"], list(pixel_petschool.CHIPS))

    def test_a_routine_plays_for_everyone_is_kept_and_the_first_pays(self):
        n = len(server.pixel_room["events"])
        out = self.school('for i in range(2):\n    pet_trick("hop")')
        self.assertTrue(out["ran"])
        self.assertEqual(out["paid"], pixel_petschool.FIRST_COINS)
        self.assertIn("🎓", [b["icon"] for b in out["badges"]])
        shows = [e for e in server.pixel_room["events"][n:] if e["kind"] == "petshow"]
        self.assertEqual(shows[-1]["names"], ["hop", "hop"])
        pet = server.pixel_entry(self.ana)["pets"][0]
        self.assertEqual(pet["routine"], ["hop", "hop"])
        self.assertEqual(self.school()["code"], 'for i in range(2):\n    pet_trick("hop")')
        self.assertNotIn("paid", self.school('pet_trick("spin")'))

    def test_a_mistake_names_its_bug_and_fixing_it_catches_it(self):
        out = self.school('pet_trick("hop"')
        self.assertFalse(out["ran"])
        self.assertEqual(out["bug"]["key"], "bracket")
        out = self.school('pet_trick("hop")')
        self.assertEqual(out["bug"]["key"], "bracket")
        self.assertEqual(server.pixel_entry(self.ana)["bugs"], {"bracket": 1})

    def test_after_classes_a_routine_can_be_a_class_that_names_the_pet(self):
        self.assertIsNone(self.school()["class_example"])              # 🐣 not before the classes chapter
        entry = server.pixel_entry(self.ana)
        entry["solved"][pixel_petschool.CLASS_PET_AFTER] = [True, False, False]
        example = self.school()["class_example"]
        self.assertIn("class MyPet", example)
        self.school('pet_trick("hop")')                                # the first routine's coins, out of the way
        name = pixel.PET_NAMES[2]
        out = self.school(example.replace('MyPet("Rex")', f'MyPet("{name}")'))
        self.assertTrue(out["ran"], out)
        self.assertEqual(out["named"], name)
        self.assertEqual(entry["pets"][0]["name"], name)
        self.assertEqual(out["paid"], pixel_petschool.CLASS_PET_COINS)
        self.assertEqual(entry["pets"][0]["routine"], ["hop", "spin", "love"])
        self.assertNotIn("paid", self.school(example))                # paid once

    def test_a_typed_name_that_is_not_on_the_list_is_not_used(self):
        entry = server.pixel_entry(self.ana)
        entry["solved"][pixel_petschool.CLASS_PET_AFTER] = [True, False, False]
        out = self.school(pixel_petschool.class_example("Zzzbob"))
        self.assertTrue(out["ran"])
        self.assertNotIn("named", out)
        self.assertEqual(entry["pets"][0]["name"], "Rex")
        self.assertIn("from the list", out["message"])

    def test_no_pet_out_no_school(self):
        server.pixel_entry(self.ana)["pet_out"] = -1
        self.assertIn("error", self.school())

    def test_a_friends_pat_shows_the_routine_but_not_too_often(self):
        ben = self.kid("Ben")
        self.school('pet_trick("spin")')
        self.spot["petshow_at"] = 0
        n = len(server.pixel_room["events"])
        self.do("pet", p=ben, do="pat", seat=self.spot["seat"])
        shows = [e for e in server.pixel_room["events"][n:] if e["kind"] == "petshow"]
        self.assertEqual(shows[-1]["names"], ["spin"])
        server.pixel_room["here"][ben["id"]]["patted"] = 0
        n = len(server.pixel_room["events"])
        self.do("pet", p=ben, do="pat", seat=self.spot["seat"])
        self.assertFalse([e for e in server.pixel_room["events"][n:] if e["kind"] == "petshow"])

    def test_the_page_has_it(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "pixel_pets.js"), encoding="utf-8") as f:
            self.assertIn("data-school-open", f.read())
        with open(os.path.join(here, "pixel_stage.js"), encoding="utf-8") as f:
            self.assertIn('e.kind === "petshow"', f.read())


if __name__ == "__main__":
    unittest.main()
