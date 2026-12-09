"""🏷️ A display name: kids pick the name classmates see in Pixel Pals; they still log in with their own."""
import unittest

import server
import test_pixel_birthday


class Nick(unittest.TestCase):
    B = test_pixel_birthday.Birthday           # its class helpers, not its tests
    setUp, restore, kid, spot, do, entry = B.setUp, B.restore, B.kid, B.spot, B.do, B.entry

    def test_a_display_name_shows_to_the_class(self):
        ana = self.kid("Ana")
        out = self.do(ana, "nick", name="  Star  Coder ")
        self.assertEqual(out, {"ok": True, "nick": "Star Coder"})
        self.assertEqual(self.spot(ana)["name"], "Star Coder")
        self.assertEqual(self.spot(ana)["real"], "Ana")
        self.assertEqual(server.room_view(None, -1)["members"][0]["name"], "Star Coder")
        self.assertEqual(server.hang_name(ana), "Star Coder")
        self.assertEqual(server.pixel_state(ana)["hang"]["nick"], "Star Coder")
        self.assertEqual(server.pixel_state(ana)["you"]["name"], "Ana")      # login stays the same
        self.assertEqual(server.find_player_by_name("Ana"), ana)

    def test_empty_goes_back_to_the_login_name(self):
        ana = self.kid("Ana")
        self.do(ana, "nick", name="Star")
        self.assertEqual(self.do(ana, "nick", name="   ")["nick"], "")
        self.assertEqual(self.spot(ana)["name"], "Ana")

    def test_rude_or_taken_names_are_refused(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.assertIn("different name", self.do(ana, "nick", name="sh1t")["error"])
        self.assertIn("different name", self.do(ana, "nick", name="Secret Pal")["error"])
        self.assertIn("already has", self.do(ana, "nick", name="ben")["error"])
        self.do(ben, "nick", name="Rocket")
        self.assertIn("already has", self.do(ana, "nick", name="ROCKET")["error"])
        self.assertTrue(self.do(ben, "nick", name="rocket")["ok"])       # your own name, new letters
        self.assertEqual(self.spot(ana)["name"], "Ana")

    def test_a_long_name_is_cut(self):
        ana = self.kid("Ana")
        self.assertEqual(len(self.do(ana, "nick", name="A" * 50)["nick"]), 20)

    def test_hiding_still_wins(self):
        ana = self.kid("Ana")
        self.do(ana, "nick", name="Star")
        self.do(ana, "hidename", on=True)
        self.assertEqual(self.spot(ana)["name"], "Secret pal")
        self.do(ana, "hidename", on=False)
        self.assertEqual(self.spot(ana)["name"], "Star")

    def test_the_feed_uses_it(self):
        ana = self.kid("Ana")
        self.do(ana, "nick", name="Star")
        server.pixel_feed_add(f"⭐ {server.hang_name(ana)} finished it")
        self.assertNotIn("Ana", server.pixel_feed[-1]["text"])

    def test_the_teacher_sees_both_and_can_take_it_away(self):
        ana = self.kid("Ana")
        self.do(ana, "nick", name="Star")
        row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Ana")
        self.assertEqual(row["nick"], "Star")
        self.assertTrue(server.pixel_teacher({"action": "nick_clear", "name": "Ana"})["ok"])
        self.assertEqual(self.spot(ana)["name"], "Ana")
        self.assertEqual(self.entry(ana)["nick"], "")
        self.assertIn("error", server.pixel_teacher({"action": "nick_clear", "name": "Nobody"}))


if __name__ == "__main__":
    unittest.main()
