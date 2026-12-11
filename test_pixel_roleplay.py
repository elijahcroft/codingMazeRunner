"""🎭 The play-pretend places in the Hang out: 🍕 Pizza place, 🏫 School, 🩺 Pal doctor and, in winter,
🎅 Santa's workshop. Each has a board that hands the same card to everyone, a second toy and its own words."""
import os
import re
import unittest

import pixel
import server
from test_pixel_more_fun import Room

HERE = os.path.dirname(os.path.abspath(__file__))
BOARDS = {"pizza": ("order", "oven"), "school": ("lesson", "schoolbell"), "doctor": ("checkup", "plaster"), "workshop": ("wish", "sleigh")}
WORDS = {"pizza": "Pizza", "school": "School", "doctor": "Doctor", "workshop": "Christmas"}


def source(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class Places(Room):
    winter = True

    def toy(self, p, place, name):
        left = server.hang_places().index(place) * pixel.PLACE_W
        self.clock += 2          # toys have a gap between them
        return server.room_do(p, {"what": "toy", "name": name, "x": left + 100, "y": .2})

    def test_open_from_the_start_and_together(self):
        places = server.hang_places()
        at = places.index("pizza")
        self.assertEqual(places[at:at + 4], ["pizza", "school", "doctor", "court"])
        for place in pixel.ROLE_PLACES:
            self.assertNotIn(place, pixel.HANG_WORLD)       # no gems or chests wait there
            self.assertTrue(server.room_do(self.mia, {"what": "go", "name": place})["ok"], place)

    def test_santas_workshop_is_only_there_in_winter(self):
        self.assertTrue(server.room_do(self.mia, {"what": "go", "name": "workshop"})["ok"])
        self.winter = False
        self.assertNotIn("workshop", server.hang_places())
        for place in pixel.ROLE_PLACES:
            self.assertIn(place, server.hang_places())

    def test_each_board_hands_out_a_card_from_its_own_list(self):
        for place, (board, other) in BOARDS.items():
            seen = set()
            for _ in range(30):
                self.assertTrue(self.toy(self.mia, place, board)["ok"], board)
                seen.add(server.pixel_room["events"][-1]["text"])
            self.assertLessEqual(seen, set(pixel.PLACE_CARDS[board]), board)
            self.assertGreater(len(seen), 1, board)
            self.assertTrue(self.toy(self.mia, place, other)["ok"], other)
            self.assertNotIn("text", server.pixel_room["events"][-1])

    def test_cards_are_short_enough_to_say(self):
        for board, cards in pixel.PLACE_CARDS.items():
            self.assertGreaterEqual(len(cards), 12, board)
            for card in cards:
                self.assertLessEqual(len(pixel.CARD_ICONS[board] + " " + card), pixel.LIVE_WORDS_MAX, card)

    def test_each_place_has_words_to_say(self):
        for group in WORDS.values():
            for text in pixel.ROOM_WORDS[group]:
                self.clock += 5
                self.assertTrue(server.room_do(self.mia, {"what": "say", "text": text})["ok"], text)

    def test_a_pal_can_sit_anywhere_in_them(self):
        left = server.hang_places().index("school") * pixel.PLACE_W
        self.assertTrue(server.room_do(self.mia, {"what": "rest", "name": "sit", "x": left + 60, "y": .06})["ok"])
        self.assertEqual(self.spot(self.mia)["rest"], "sit")


class Pages(unittest.TestCase):
    def test_every_page_knows_the_places(self):
        hangout, room, stage = source("pixel_hangout.js"), source("pixel_room.js"), source("pixel_stage.js")
        for place, (board, other) in BOARDS.items():
            self.assertIn(f"    {place}: {{", hangout)                     # the scene art
            self.assertRegex(hangout, rf'\n    {place}: \[.*"{board}"\].*"{other}"\]')     # TOYS
            self.assertIn(f'{place}: "', hangout)                          # PLACE_LABEL
            self.assertIn(f"{place}: [", room)                             # PLACE_NAMES
            self.assertIn(f'{place}: "{WORDS[place]}"', room)              # its words first in Say
            self.assertIn(f'{place}: "', source("pixel_show.html"))
            self.assertIn(f'{place}: "', source("pixel_teacher.html"))
            self.assertIn(f'[data-place="{place}"]', source("pixel.html"))
            self.assertIn(place, server.PLACE_WORDS)
            for toy in (board, other):
                self.assertIn(toy, pixel.HANG_TOYS)
                self.assertIn(toy, server.TOY_WORDS)
                self.assertRegex(stage, rf"\b{toy}: \{{ink:")
        for board, icon in pixel.CARD_ICONS.items():
            self.assertIn(f'{board}: "{icon}"', stage)

    def test_seats_give_a_part_to_play(self):
        hangout = source("pixel_hangout.js")
        for part in ("👩‍🍳 Chef", "🍽️ Customer", "🍎 Teacher", "🎒 Pupil", "🩺 Doctor", "🤒 Patient", "🎅 Santa", "🧝 Elf", "⚖️ Judge"):
            self.assertIn(f'"{part}"', hangout)
        self.assertIn("partAt", source("pixel_stage.js"))
        self.assertRegex(hangout, r"return \{start,.*\bpartAt\b")


if __name__ == "__main__":
    unittest.main()
