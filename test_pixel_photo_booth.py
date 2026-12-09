"""📸 A class photo the kids take themselves.

Anyone outside presses 📸 Class photo. Friends tap Get in the photo and line up,
everyone picks a pose, and when the countdown ends there's a flash: the projector
and everyone in it get the picture. The teacher's 📸 Class photo does the same,
with everyone outside already in it.
"""
import unittest

import pixel
import server
from test_pixel_photos import PhotoBase


class KidsPhoto(PhotoBase):
    def setUp(self):
        super().setUp()
        self.ana, self.ben, self.cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")

    def spot(self, p):
        return server.pixel_room["here"][p["id"]]

    def test_anyone_outside_can_start_one_where_they_stand(self):
        self.assertTrue(self.do(self.ana, "go", name="beach")["ok"])
        out = self.do(self.ana, "photo", do="start")
        self.assertTrue(out["ok"], out)
        middle = server.hang_places().index("beach") * pixel.PLACE_W + pixel.PLACE_W // 2
        self.assertEqual((self.spot(self.ana)["x"], self.spot(self.ana)["y"]), (middle, .5))
        ready = self.photos()[-1]
        self.assertEqual((ready["style"], ready["by_name"], ready["x"]), ("ready", "Ana", middle))
        view = server.room_view(self.ben, -1)["photo"]
        self.assertEqual((view["by"], view["in"], view["count"]), ("Ana", False, 1))
        self.assertTrue(server.room_view(self.ana, -1)["photo"]["in"])

    def test_friends_get_in_and_line_up_side_by_side(self):
        self.do(self.ana, "photo", do="start")
        self.assertTrue(self.do(self.ben, "photo", do="join")["ok"])
        self.assertTrue(self.do(self.cy, "photo", do="join")["ok"])
        spots = [self.spot(p) for p in (self.ana, self.ben, self.cy)]
        self.assertEqual(len({s["x"] for s in spots}), 3)          # nobody on top of anybody
        self.assertEqual({s["y"] for s in spots}, {.5})
        self.assertEqual([s["x"] for s in spots], sorted(s["x"] for s in spots))      # in the order they got in

    def test_a_pose_is_seen_by_everyone_and_only_from_the_photo(self):
        self.do(self.ana, "photo", do="start")
        self.assertIn("Get in the photo", self.do(self.ben, "photo", do="pose", name="peace")["error"])
        self.assertTrue(self.do(self.ana, "photo", do="pose", name="peace")["ok"])
        self.assertEqual(self.do(self.ana, "photo", do="pose", name="moonwalk")["error"], "bad")
        rows = {r["seat"]: r for r in server.room_view(self.cy, -1)["members"]}
        self.assertEqual(rows[self.seat(self.ana)]["pose"], "peace")
        self.assertIsNone(rows[self.seat(self.ben)]["pose"])
        self.assertEqual(server.room_view(self.ana, -1)["photo"]["pose"], "peace")

    def test_the_countdown_ends_in_a_flash_then_the_poses_go(self):
        self.do(self.ana, "photo", do="start")
        self.do(self.ben, "photo", do="join")
        self.do(self.ben, "photo", do="pose", name="silly")
        self.advance(server.PHOTO_READY_SECONDS - 1)
        self.assertEqual(self.photos()[-1]["style"], "ready")       # not yet
        self.advance(1)
        snap = self.photos()[-1]
        self.assertEqual(snap["style"], "snap")
        self.assertEqual(snap["caption"], "📸 Our class photo · 18 Nov 2026")
        self.assertEqual(snap["who"], [self.seat(self.ana), self.seat(self.ben)])
        self.assertEqual(snap["count"], 2)
        self.assertIsNone(server.room_view(self.cy, -1)["photo"])
        self.assertIn("already taken", self.do(self.cy, "photo", do="join")["error"])
        self.assertEqual(self.spot(self.ben)["pose"], "silly")       # held a moment after the flash
        self.advance(server.PHOTO_HOLD_SECONDS)
        self.assertNotIn("pose", self.spot(self.ben))
        self.assertIsNone(server.pixel_room["photo"])
        self.assertEqual([e for e in server.pixel_room["events"] if e["kind"] == "pose"][-1]["clear"], True)

    def test_one_photo_at_a_time_and_the_camera_rests_between(self):
        self.do(self.ana, "photo", do="start")
        self.assertIn("happening", self.do(self.ben, "photo", do="start")["error"])
        self.advance(server.PHOTO_READY_SECONDS + server.PHOTO_HOLD_SECONDS)
        self.assertIn("rest", self.do(self.ben, "photo", do="start")["error"])
        self.advance(server.PHOTO_GAP_SECONDS)
        self.assertTrue(self.do(self.ben, "photo", do="start")["ok"])

    def test_admin_does_not_wait_for_the_camera(self):
        self.do(self.ana, "photo", do="start")
        self.advance(server.PHOTO_READY_SECONDS + server.PHOTO_HOLD_SECONDS)
        server.pixel_entry(self.ben)["admin"] = True
        self.assertTrue(self.do(self.ben, "photo", do="start")["ok"])

    def test_no_photo_in_a_game_or_from_inside_a_home(self):
        server.room_do(self.ana, {"what": "home"})
        self.assertIn("outside", self.do(self.ana, "photo", do="start")["error"])
        self.assertTrue(self.do(self.ben, "game", action="create", kind="tag")["ok"])
        self.assertIn("game", self.do(self.cy, "photo", do="start")["error"])

    def test_nobody_left_means_no_flash(self):
        self.do(self.ana, "photo", do="start")
        server.room_leave(self.ana["id"])
        self.advance(server.PHOTO_READY_SECONDS)
        self.assertEqual([e["style"] for e in self.photos()], ["ready"])
        self.assertIsNone(server.pixel_room["photo"])


class TeachersPhoto(PhotoBase):
    def test_the_teachers_photo_has_everyone_in_it_ready_to_pose(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.assertTrue(server.pixel_teacher({"action": "photo"})["ok"])
        self.assertEqual([(e.get("style"), e["seconds"]) for e in self.photos()], [(None, server.PHOTO_READY_SECONDS)])
        self.assertTrue(server.room_view(ben, -1)["photo"]["in"])
        self.assertTrue(self.do(ana, "photo", do="pose", name="star")["ok"])
        self.advance(server.PHOTO_READY_SECONDS)
        self.assertEqual(self.photos()[-1]["count"], 2)
        self.assertEqual(self.photos()[-1]["x"], pixel.PLACE_W // 2)


if __name__ == "__main__":
    unittest.main()
