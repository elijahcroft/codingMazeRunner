"""💌 Code postcards: a tiny program sent to a friend, who watches the sender's pal do it."""
import unittest
from unittest.mock import patch

import pixel
import pixel_postcards
import server


class Base(unittest.TestCase):
    def setUp(self):
        saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        self.addCleanup(lambda: [setattr(server, k, v) for k, v in zip(("pixel_room", "players", "pixel_class", "pixel_feed"), saved)])
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players, server.pixel_feed = {}, []
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.ana, self.ben, self.cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        for a, b in ((self.ana, self.ben), (self.ben, self.ana)):
            server.pixel_entry(a)["friends"].append(b["name"])

    def kid(self, name):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["hang_let_in"] = True
        entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:3]}
        return p

    def card(self, p, **data):
        return server.pixel_post("/pixel/postcard", dict(data, id=p["id"]))

    def send(self, code='say("Hello!")\njump()', p=None, to="Ben"):
        return self.card(p or self.ana, do="send", code=code, to=to)

    def box(self, p):
        return server.pixel_entry(p).get("postcards", [])


class Writing(Base):
    def test_try_plays_it_and_sends_nothing(self):
        out = self.card(self.ana, do="try", code='say("Hello!")\njump()')
        self.assertTrue(out["ok"])
        self.assertEqual([s["do"] for s in out["steps"]], ["say", "jump"])
        self.assertEqual(self.box(self.ben), [])

    def test_one_to_six_lines(self):
        self.assertIn("error", self.send(""))
        self.assertIn("error", self.send("   \n"))
        self.assertTrue(self.send("\n".join(["jump()"] * 6))["ok"])
        error = self.send("\n".join(["jump()"] * 7))["error"]
        self.assertIn("6 lines", error)
        self.assertIn("7", error)

    def test_only_commands_they_have_learned(self):
        self.assertEqual(pixel_postcards.postcard_commands(server.pixel_entry(self.ana)["solved"]), ("say", "jump", "right", "left"))
        self.assertIn("dance() isn't open yet", self.send("dance()")["error"])
        self.assertEqual(server.postcard_view(self.ana)["chips"], ['say("Hello")', "jump()", "right(3)", "left(3)"])

    def test_mistakes_use_the_games_plain_words(self):
        out = self.send("jump()\njmp()")
        self.assertIn("Did you mean  jump()", out["error"])
        self.assertEqual(out["line"], 2)
        self.assertIn("Nothing happens", self.send("n = 3")["error"])
        self.assertEqual(self.box(self.ben), [])

    def test_words_go_through_the_word_check(self):
        self.assertIn("off today", self.send('say("see you at lunch")')["error"])       # typing is the teacher's switch
        self.assertIn("off today", self.send("jump()  # see you at lunch")["error"])
        server.pixel_room["words"] = True
        self.assertTrue(self.send('say("see you at lunch")')["ok"])
        for rude in ('say("you are stupid")', "jump()  # stupid", "stupid = 1\njump()"):
            self.assertIn("different words", self.send(rude)["error"], rude)
        self.assertEqual(len(self.box(self.ben)), 1)


class Sending(Base):
    def test_only_to_a_friend(self):
        for to in ("Cy", "Nobody", "Ana", None, 3):
            self.assertIn("friend", self.send(to=to)["error"])
        self.assertIn("friend", self.send(p=self.cy, to="Ana")["error"])       # Cy has no friends yet
        self.assertEqual(self.box(self.cy) + self.box(self.ana), [])

    def test_it_lands_in_the_friends_box(self):
        out = self.send()
        self.assertTrue(out["ok"])
        self.assertEqual(out["to"], "Ben")
        card = self.box(self.ben)[0]
        self.assertEqual((card["from"], card["by"], card["code"], card["seen"]), ("id-Ana", "Ana", 'say("Hello!")\njump()', False))
        self.assertEqual(server.pixel_state(self.ben)["postcards"]["got"], [{"id": card["id"], "by": "Ana", "day": card["day"], "seen": False}])

    def test_three_a_day(self):
        self.assertEqual(server.postcard_view(self.ana)["left"], 3)
        for left in (2, 1, 0):
            self.assertEqual(self.send()["postcards"]["left"], left)
        self.assertIn("3 postcards today", self.send()["error"])
        self.assertEqual(len(self.box(self.ben)), 3)
        with patch.object(server, "pixel_day_name", return_value="2099-01-01"):
            self.assertTrue(self.send()["ok"])

    def test_the_first_one_each_day_pays(self):
        entry = server.pixel_entry(self.ana)
        before = entry["coins"]
        self.assertEqual(self.send()["coins"], pixel_postcards.POSTCARD_COINS)
        self.assertEqual(self.send()["coins"], 0)
        self.assertEqual(entry["coins"], before + pixel_postcards.POSTCARD_COINS)

    def test_the_newest_ten_are_kept(self):
        ana = server.pixel_entry(self.ana)
        for i in range(12):
            ana["postcard_sent"] = ["", 0]
            self.assertTrue(self.send(f"right({i % 3 + 1})")["ok"])
        box = self.box(self.ben)
        self.assertEqual(len(box), pixel_postcards.POSTCARD_KEEP)
        self.assertEqual([c["id"] for c in box], list(range(3, 13)))

    def test_a_friend_in_the_hang_out_hears_about_it(self):
        self.assertTrue(server.room_do(self.ben, {"what": "join"})["ok"])
        self.send()
        event = server.pixel_room["events"][-1]
        self.assertEqual((event["kind"], event["for_seat"], event["by"], event["loc"]), ("postcard", server.pixel_room["here"]["id-Ben"]["seat"], "Ana", None))

    def test_lesson_time_comes_first(self):
        server.lesson_start(2)
        self.assertIn("lesson time", self.send()["error"])


class Opening(Base):
    def test_opening_plays_the_senders_pal_and_shows_the_code(self):
        self.send()
        card = self.box(self.ben)[0]
        out = self.card(self.ben, do="open", card=card["id"])
        self.assertEqual((out["by"], out["code"], out["reply"]), ("Ana", 'say("Hello!")\njump()', "Ana"))
        self.assertEqual([s["do"] for s in out["steps"]], ["say", "jump"])
        self.assertEqual(out["pal"], server.pixel_pal(server.pixel_entry(self.ana)))
        self.assertTrue(card["seen"])
        self.assertTrue(out["postcards"]["got"][0]["seen"])

    def test_only_your_own_postcards_open(self):
        self.send()
        self.assertIn("error", self.card(self.cy, do="open", card=self.box(self.ben)[0]["id"]))
        self.assertIn("error", self.card(self.ben, do="open", card=99))

    def test_a_postcard_can_be_thrown_away(self):
        self.send()
        self.assertTrue(self.card(self.ben, do="del", card=self.box(self.ben)[0]["id"])["ok"])
        self.assertEqual(self.box(self.ben), [])


class Teacher(Base):
    def test_the_teacher_sees_them_and_can_take_one_away(self):
        self.send()
        self.send("jump()", p=self.ben, to="Ana")
        cards = server.pixel_teacher({"action": "postcard_list"})["cards"]
        self.assertEqual({(c["from"], c["to"], c["code"]) for c in cards}, {("Ana", "Ben", 'say("Hello!")\njump()'), ("Ben", "Ana", "jump()")})
        one = next(c for c in cards if c["to"] == "Ben")
        self.assertTrue(server.pixel_teacher({"action": "postcard_del", "id": one["to_id"], "card": one["card"]})["ok"])
        self.assertEqual(self.box(self.ben), [])
        self.assertIn("error", server.pixel_teacher({"action": "postcard_del", "id": one["to_id"], "card": one["card"]}))

    def test_the_switch_turns_them_off_and_keeps_them(self):
        self.send()
        self.assertTrue(server.pixel_overview()["postcards_on"])
        server.pixel_teacher({"action": "postcards", "on": False})
        self.assertFalse(server.pixel_overview()["postcards_on"])
        self.assertFalse(server.pixel_state(self.ben)["postcards"]["on"])
        for do in ("try", "send", "open"):
            self.assertIn("resting", self.card(self.ana, do=do, code="jump()", to="Ben", card=1)["error"])
        server.pixel_teacher({"action": "postcards", "on": True})
        self.assertEqual(len(self.box(self.ben)), 1)


class Pages(unittest.TestCase):
    def read(self, name):
        with open(name, encoding="utf-8") as f:
            return f.read()

    def test_student_page_hooks(self):
        html, page, room, js = (self.read(n) for n in ("pixel.html", "pixel_page.js", "pixel_room.js", "pixel_postcards.js"))
        for hook in ('id="postcardSheet"', 'id="postcardCode"', 'id="postcardChips"', 'id="postcardTry"', 'id="postcardSend"', 'id="postcardReply"',
                     'id="postcardCanvas"', '<script src="/pixel/postcards.js"></script>'):
            self.assertIn(hook, html)
        self.assertIn("postcardsPaint();", page)
        self.assertIn("postcardMeHtml(friends)", room)
        self.assertIn("postcardEvent(e)", room)
        self.assertIn("💌 Send a code postcard", js)
        self.assertIn("PalStage.create($(\"postcardCanvas\")", js)
        self.assertIn("/pixel/postcards.js", server.PAGES)

    def test_teacher_page_hooks(self):
        html = self.read("pixel_teacher.html")
        for hook in ('id="postcardsOn"', 'action: "postcards"', 'action: "postcard_list"', 'action: "postcard_del"', 'id="postcardList"', 'id="postcardLook"'):
            self.assertIn(hook, html)


if __name__ == "__main__":
    unittest.main()
