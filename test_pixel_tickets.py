"""🎟️ Golden tickets: one for each new mission beyond what the lesson asks, spent at the Ticket booth."""
import unittest
from unittest.mock import patch

import pixel
import pixel_items
import pixel_tickets
import server


class Base(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved)])
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1, "checks_off": True}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.p = {"id": "id-Ana", "name": "Ana"}
        server.players[self.p["id"]] = self.p
        self.entry = server.pixel_entry(self.p)
        self.entry["hang_let_in"] = True

    def win(self, n):
        """Finishes the mission at place n with Pip's own answer; returns its rewards."""
        key = pixel.LEVEL_ORDER[n]
        out = server.pixel_post("/pixel/run", {"id": self.p["id"], "level": key, "code": pixel.LEVEL_BY_KEY[key]["reference"]})
        self.assertTrue(out["stars"][0], out.get("error"))
        return out["rewards"]


class Winning(Base):
    def test_lesson_time_off_each_new_mission_after_the_second_that_day(self):
        self.assertEqual(self.win(0)["ticket"], {"won": 0, "have": 0, "to_go": 2})
        self.assertEqual(self.win(1)["ticket"], {"won": 0, "have": 0, "to_go": 1})
        self.assertEqual(self.win(2)["ticket"], {"won": 1, "have": 1, "to_go": 1})
        self.assertEqual(self.win(3)["ticket"], {"won": 1, "have": 2, "to_go": 1})
        self.assertEqual(self.entry["tickets"], 2)

    def test_a_replay_never_pays(self):
        for n in range(3):
            self.win(n)
        self.assertNotIn("ticket", self.win(0))
        self.assertNotIn("ticket", self.win(2))
        self.assertEqual(self.entry["tickets"], 1)

    def test_yesterdays_missions_do_not_count_today(self):
        self.entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:5]}
        self.assertEqual(self.win(5)["ticket"]["won"], 0)

    def test_lesson_time_on_each_new_mission_after_the_needed_number(self):
        self.win(0)
        server.lesson_start(3)
        self.assertEqual(self.win(1)["ticket"], {"won": 0, "have": 0, "to_go": 3})
        self.assertEqual(self.win(2)["ticket"], {"won": 0, "have": 0, "to_go": 2})
        self.assertEqual(self.win(3)["ticket"], {"won": 0, "have": 0, "to_go": 1})      # the 3 the lesson asked for
        self.assertEqual(self.win(4)["ticket"], {"won": 1, "have": 1, "to_go": 1})
        self.assertEqual(self.win(5)["ticket"], {"won": 1, "have": 2, "to_go": 1})

    def test_a_lesson_of_one_pays_from_the_second(self):
        server.lesson_start(1)
        self.assertEqual(self.win(0)["ticket"]["won"], 0)
        self.assertEqual(self.win(1)["ticket"]["won"], 1)

    def test_a_student_let_go_from_the_lesson_follows_the_everyday_rule(self):
        server.lesson_start(5)
        server.pixel_class["lesson"]["let_go"].append(self.p["id"])
        self.assertIsNone(server.ticket_lesson(self.p))
        self.assertEqual([self.win(n)["ticket"]["won"] for n in range(3)], [0, 0, 1])

    def test_it_reads_done_and_need_when_lesson_of_still_answers_after_enough(self):
        """The other half of this round keeps lesson_of answering (with minutes left) once done >= need."""
        server.lesson_start(2)
        with patch.object(server, "lesson_of", return_value={"done": 3, "need": 2, "mins_left": 4}):
            self.assertEqual(server.ticket_lesson(self.p), {"done": 3, "need": 2, "mins_left": 4})
            self.assertEqual(self.win(0)["ticket"]["won"], 1)

    def test_the_state_has_the_count_the_booth_and_what_is_to_go(self):
        view = server.pixel_state(self.p)["tickets"]
        self.assertEqual(view, {"have": 0, "shop": pixel_tickets.TICKET_SHOP, "to_go": 3})
        for n in range(3):
            self.win(n)
        self.assertEqual(server.pixel_state(self.p)["tickets"]["have"], 1)
        self.assertEqual(server.pixel_state(self.p)["tickets"]["to_go"], 1)


class Giving(unittest.TestCase):
    def test_ticket_give_adds_and_keeps_why(self):
        entry = {}
        self.assertEqual(pixel_tickets.ticket_give(entry, 2, "beat the Bug monster"), 2)
        self.assertEqual(pixel_tickets.ticket_give(entry, 1, "an extra mission"), 3)
        self.assertEqual(entry["tickets"], 3)
        self.assertEqual(entry["ticket_log"], [["beat the Bug monster", 2], ["an extra mission", 1]])
        self.assertEqual(pixel_tickets.ticket_give(entry, 0, "nothing"), 3)
        self.assertEqual(pixel_tickets.ticket_give(entry, -4, "never takes"), 3)
        for i in range(20):
            pixel_tickets.ticket_give(entry, 1, f"why {i}")
        self.assertEqual(len(entry["ticket_log"]), pixel_tickets.TICKET_LOG)


class Booth(Base):
    def setUp(self):
        super().setUp()
        self.assertTrue(server.room_do(self.p, {"what": "join"})["ok"])

    def buy(self, key):
        return server.room_do(self.p, {"what": "ticketbuy", "key": key})

    def test_about_eight_golden_things_priced_one_to_five(self):
        shop = pixel_tickets.TICKET_SHOP
        self.assertEqual(len(shop), 8)
        self.assertEqual((min(shop.values()), max(shop.values())), (1, 5))
        for key in shop:
            gift = pixel.GIFTS[key]
            self.assertIn("Golden", gift["name"])
            self.assertIn(gift["slot"], pixel.ROOM_SLOTS)
            self.assertNotIn(key, pixel.SHOP)                 # coins can't buy it
            self.assertNotIn(key, pixel.BOX_GIFTS)            # and it never comes out of a gift box
            self.assertFalse(any(gift.get(k) for k in ("price", "goal", "level", "class", "admin")))
            self.assertNotIn(key, server.pixel_owned(self.entry))

    def test_buying_takes_tickets_and_it_can_be_worn(self):
        pixel_tickets.ticket_give(self.entry, 3, "test")
        coins = self.entry["coins"]
        out = self.buy("tk_board")
        self.assertTrue(out["ok"])
        self.assertEqual((out["tickets"], self.entry["tickets"], self.entry["coins"]), (1, 1, coins))
        self.assertIn("tk_board", out["gifts"])
        self.assertTrue(server.room_do(self.p, {"what": "wear", "slot": "ride", "item": "tk_board"}).get("ok", True))
        self.assertEqual(self.entry["wear"]["ride"], "tk_board")
        self.assertIn("already have", self.buy("tk_board")["error"])
        self.assertEqual(self.entry["tickets"], 1)

    def test_not_enough_tickets_says_how_many_more(self):
        pixel_tickets.ticket_give(self.entry, 1, "test")
        error = self.buy("tk_unicorn")["error"]
        self.assertIn("4 more golden tickets", error)
        self.assertEqual(self.entry["tickets"], 1)
        self.assertNotIn("tk_unicorn", self.entry["gifts"])

    def test_only_booth_things(self):
        pixel_tickets.ticket_give(self.entry, 9, "test")
        for key in ("pirate", "nope", None, 3):
            self.assertIn("error", self.buy(key))
        self.assertEqual(self.entry["tickets"], 9)

    def test_tickets_cannot_be_worn_before_buying(self):
        self.assertIn("error", server.room_do(self.p, {"what": "wear", "slot": "hat", "item": "tk_duckhat"}))


class Pages(unittest.TestCase):
    def read(self, name):
        with open(name, encoding="utf-8") as f:
            return f.read()

    def test_every_booth_thing_has_a_golden_picture(self):
        js = self.read("pixel_items.js")
        for key in pixel_tickets.TICKET_SHOP:
            self.assertIn(key, js)
        self.assertIn("goldPad", js)

    def test_page_hooks(self):
        html, page, room, quest = (self.read(n) for n in ("pixel.html", "pixel_page.js", "pixel_room.js", "pixel_quest.js"))
        self.assertIn('<script src="/pixel/tickets.js"></script>', html)
        self.assertLess(html.index("/pixel/tickets.js"), html.index("/pixel/page.js"))
        self.assertIn('id="ticketBar"', html)
        self.assertIn('id="ticketCount"', html)
        self.assertIn("ticketsPaint();", page)
        self.assertIn("ticketBoothHtml()", room)
        self.assertIn("item.tickets", room)
        self.assertIn("ticketLine(r)", quest)
        js = self.read("pixel_tickets.js")
        self.assertIn('tap("ticketbuy", {key})', js)
        self.assertIn("= 🎟️ a golden ticket", js)
        self.assertIn("/pixel/tickets.js", server.PAGES)


if __name__ == "__main__":
    unittest.main()
