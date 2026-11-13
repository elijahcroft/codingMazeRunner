"""Prop Hunt: the Squeak mission lock, drawing and freezing, privacy, seeking, squeaks and the reveal."""
import random
import unittest
from unittest.mock import patch

import pixel
import pixel_prop
import server


def drawing(n, colour="#2fa84f"):
    return {"palette": [colour], "frame": "0" * n + "." * (pixel_prop.SIZE ** 2 - n)}


class PropHunt(unittest.TestCase):
    def setUp(self):
        self.saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players = {}
        server.pixel_class = {"open": 3}
        server.pixel_feed = []
        self.clock = 1000.
        self.time = patch.object(server.time, "time", side_effect=lambda: self.clock)
        self.save = patch.object(server, "pixel_save_soon")
        self.time.start()
        self.save.start()
        self.addCleanup(self.time.stop)
        self.addCleanup(self.save.stop)
        self.addCleanup(self.restore)
        self.kids = [self.kid(name) for name in ("Mia", "Ben", "Alex")]

    def restore(self):
        server.pixel_room, server.players, server.pixel_class, server.pixel_feed = self.saved

    def kid(self, name, squeak=True):
        p = {"id": "private-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["solved"].update({k: [True] * 3 for k in ("a1", "a2", "a3")})
        if squeak:
            entry["squeak"] = pixel.LEVEL_BY_KEY["p1"]["reference"]
        self.assertTrue(server.room_do(p, {"what": "join"})["ok"])
        return p

    def do(self, p, action, **extra):
        return server.room_do(p, dict(what="game", action=action, **extra))

    def seat(self, p):
        return server.pixel_room["here"][p["id"]]["seat"]

    def begin(self, count=3):
        """Mia hosts. The seeker is always the last kid to join."""
        self.assertTrue(self.do(self.kids[0], "create", kind="prop")["ok"])
        for kid in self.kids[1:count]:
            self.assertTrue(self.do(kid, "join")["ok"])
        with patch.object(server.random, "choice", side_effect=lambda rows: rows[-1]):
            self.assertTrue(self.do(self.kids[0], "start")["ok"])
        self.seeker = self.kids[count - 1]
        self.hiders = self.kids[:count - 1]
        return server.pixel_room["game"]

    def advance(self, seconds):
        self.clock += seconds
        for spot in server.pixel_room["here"].values():
            spot["seen"] = self.clock
        server.room_keep_up()

    def move(self, kid, x, y):
        return server.room_do(kid, dict(what="walk", x=x, y=y))

    def view(self, kid, after=-1):
        return server.room_view(kid, after)

    def seek(self, game):
        """Both hiders freeze and the seeker skips the decoy, so seeking starts at once."""
        for kid in self.hiders:
            self.assertTrue(self.do(kid, "freeze", drawing=drawing(20))["ok"])
        self.assertTrue(self.do(self.seeker, "decoy", skip=True)["ok"])
        self.assertEqual(game["phase"], "playing")

    def walk_to(self, kid, q):
        self.move(kid, q["x"], q["y"])
        self.advance(8)

    # ---- the coding comes first ---------------------------------------------------------
    def test_needs_the_squeak_mission_to_create_or_join(self):
        newbie = self.kid("Zoe", squeak=False)
        out = self.do(newbie, "create", kind="prop")
        self.assertEqual(out.get("need"), "p1")
        self.assertIn("Squeak", out["error"])
        self.do(self.kids[0], "create", kind="prop")
        self.assertEqual(self.do(newbie, "join").get("need"), "p1")
        self.assertTrue(self.do(newbie, "create", kind="hide").get("error"))       # one game at a time, as before

    def test_squeak_mission_opens_with_the_hang_out_and_keeps_the_code(self):
        fresh = {"id": "private-New", "name": "New"}
        server.players[fresh["id"]] = fresh
        server.pixel_class["open"] = 0
        self.assertFalse(server.pixel_is_open(server.pixel_entry(fresh), "p1"))
        self.assertTrue(server.pixel_is_open(server.pixel_entry(self.kids[0]), "p1"))
        lv = pixel.LEVEL_BY_KEY["p1"]
        out = pixel.run_level(lv, lv["reference"], pixel.PIP)
        self.assertEqual(out["stars"], [True] * 3)
        server.pixel_entry(self.kids[0]).pop("squeak")
        rewards = server.pixel_record(self.kids[0], "p1", lv["reference"], out)
        self.assertTrue(rewards["squeak"])
        self.assertEqual(server.pixel_entry(self.kids[0])["squeak"], lv["reference"])
        open_flags = {lv["key"]: lv["open"] for ch in server.pixel_state(self.kids[0])["chapters"] for lv in ch["levels"]}
        self.assertTrue(open_flags["p1"])

    # ---- drawing and hiding -------------------------------------------------------------
    def test_drawing_phase_privacy(self):
        game = self.begin()
        self.assertEqual(game["phase"], "drawing")
        decoys = len(game["props"])
        self.assertGreaterEqual(decoys, pixel_prop.DECOYS_MIN)
        self.assertTrue(self.do(self.kids[0], "freeze", drawing=drawing(20))["ok"])
        mine = game["frozen"][self.seat(self.kids[0])]
        self.assertEqual(self.view(self.kids[0])["game"]["mine"], mine)
        self.assertIn(mine, [q["id"] for q in self.view(self.kids[0])["game"]["props"]])
        self.assertEqual(len(self.view(self.kids[1])["game"]["props"]), decoys)          # the other hider
        self.assertEqual(self.view(self.seeker)["game"]["props"], [])                     # behind the curtain
        self.assertEqual(server.room_view(None, -1)["game"]["props"], [])                 # the class screen
        for viewer in (self.kids[1], self.seeker, None):
            data = server.room_view(viewer, -1)
            row = next(r for r in data["game_members"] if r["seat"] == self.seat(self.kids[0]))
            self.assertTrue(row["concealed"])
            self.assertIsNone(data["game"]["mine"])
            self.assertNotIn("private-", str(data))

    def test_freeze_needs_enough_squares_and_walking_unfreezes(self):
        game = self.begin()
        self.assertIn("error", self.do(self.kids[0], "freeze", drawing=drawing(3)))
        self.assertIn("error", self.do(self.kids[0], "freeze", drawing={"palette": ["red"], "frame": "0"}))
        self.assertIn("error", self.do(self.seeker, "freeze", drawing=drawing(20)))
        self.assertTrue(self.do(self.kids[0], "freeze", drawing=drawing(20))["ok"])
        self.assertTrue(self.move(self.kids[0], 300, .5)["ok"])
        self.assertNotIn(self.seat(self.kids[0]), game["frozen"])
        self.assertFalse(any(q["kind"] == "hider" for q in game["props"]))
        self.assertIn("error", self.move(self.seeker, 300, .5))

    def test_ends_early_when_everyone_is_ready(self):
        game = self.begin()
        self.do(self.kids[0], "freeze", drawing=drawing(20))
        self.do(self.kids[1], "freeze", drawing=drawing(20))
        self.assertEqual(game["phase"], "drawing")                    # the seeker is still drawing
        self.assertTrue(self.do(self.seeker, "decoy", drawing=drawing(30, "#e8294f"))["ok"])
        self.assertEqual(game["phase"], "playing")
        self.assertEqual(sum(q["kind"] == "seeker" for q in game["props"]), 1)
        self.assertEqual(sum(q["kind"] == "hider" for q in game["props"]), 2)

    def test_time_up_freezes_everyone_and_gives_a_look_alike_to_empty_drawings(self):
        game = self.begin()
        self.do(self.kids[0], "draft", drawing=drawing(20))
        self.do(self.kids[1], "draft", drawing=drawing(2))
        self.advance(pixel_prop.DRAW_SECONDS)
        self.assertEqual(game["phase"], "playing")
        self.assertEqual(len(game["frozen"]), 2)
        self.assertEqual(game["fallback"], [self.seat(self.kids[1])])
        self.assertTrue(self.view(self.kids[1])["game"]["fallback"])
        self.assertEqual(pixel_prop.squares(next(q for q in game["props"] if q.get("seat") == self.seat(self.kids[0]))["pal"]), 20)

    # ---- seeking ------------------------------------------------------------------------
    def test_seek_views_never_say_which_prop_is_a_friend(self):
        game = self.begin()
        self.seek(game)
        for viewer in (self.seeker, self.kids[0], None):
            data = server.room_view(viewer, -1)
            for q in data["game"]["props"]:
                self.assertEqual(set(q), {"id", "x", "y", "pal"})
            self.assertNotIn("private-", str(data))
            self.assertNotIn("Mia", str(data["game"]["props"]))
            self.assertNotIn("reveal", data["game"])
        self.assertIn("error", self.move(self.kids[0], 10, .5))          # props stay still

    def test_checking_needs_reach_pauses_on_a_decoy_and_finds_a_friend(self):
        game = self.begin()
        self.seek(game)
        decoy = next(q for q in game["props"] if q["kind"] == "decoy")
        friend = next(q for q in game["props"] if q.get("seat") == self.seat(self.kids[0]))
        self.assertIn("error", self.do(self.kids[0], "check", piece=friend["id"]))
        if server.game_distance(game["motion"][self.seat(self.seeker)], decoy) > pixel_prop.CHECK_REACH:
            self.assertIn("Walk closer", self.do(self.seeker, "check", piece=decoy["id"])["error"])
        self.walk_to(self.seeker, decoy)
        out = self.do(self.seeker, "check", piece=decoy["id"])
        self.assertFalse(out["found"])
        self.assertIn("Nope", out["message"])
        self.assertEqual(self.view(self.seeker)["game"]["checked"], [decoy["id"]])
        self.assertNotIn("checked", self.view(self.kids[0])["game"])
        self.walk_to(self.seeker, friend)
        self.assertTrue(self.do(self.seeker, "check", piece=friend["id"])["found"])
        self.assertIn(self.seat(self.kids[0]), game["found"])
        row = next(r for r in self.view(self.seeker)["game_members"] if r["seat"] == self.seat(self.kids[0]))
        self.assertFalse(row["concealed"])
        self.assertEqual(row["role"], "FOUND")
        self.assertTrue(self.move(self.kids[0], 100, .5)["ok"])          # found friends can walk and cheer

    def test_a_wrong_check_costs_a_pause(self):
        game = self.begin()
        self.seek(game)
        decoys = [q for q in game["props"] if q["kind"] == "decoy"]
        self.walk_to(self.seeker, decoys[0])
        self.do(self.seeker, "check", piece=decoys[0]["id"])
        self.assertIn("Wait", self.do(self.seeker, "check", piece=decoys[0]["id"])["error"])

    def test_finding_everyone_wins_for_the_seeker_and_the_reveal_names_everyone(self):
        game = self.begin()
        self.seek(game)
        for kid in self.hiders:
            friend = next(q for q in game["props"] if q.get("seat") == self.seat(kid))
            self.walk_to(self.seeker, friend)
            self.do(self.seeker, "check", piece=friend["id"])
        self.assertEqual(game["phase"], "results")
        self.assertTrue(game["rewards"][self.seat(self.seeker)]["won"])
        self.assertFalse(game["rewards"][self.seat(self.kids[0])]["won"])
        reveal = self.view(None)["game"]["reveal"]
        self.assertEqual(sorted(r["by"] for r in reveal), ["Ben", "Mia"])
        self.assertTrue(all(r["found"] for r in reveal))
        self.assertIn("play_prop", server.pixel_entry(self.kids[0])["badges"])

    def test_hiders_left_at_time_up_win(self):
        game = self.begin()
        self.seek(game)
        self.advance(pixel_prop.SEEK_SECONDS)
        self.assertEqual(game["phase"], "results")
        self.assertIn("Mia and Ben", game["message"])
        self.assertTrue(game["rewards"][self.seat(self.kids[0])]["won"])
        self.assertFalse(game["rewards"][self.seat(self.seeker)]["won"])
        self.advance(pixel_prop.RESULTS_SECONDS)
        self.assertIsNone(server.pixel_room["game"])

    def test_warmer_colder_is_only_for_the_seeker_after_halfway(self):
        game = self.begin()
        self.seek(game)
        self.assertNotIn("heat", self.view(self.seeker)["game"])
        self.advance(pixel_prop.SEEK_SECONDS / 2)
        self.assertIn(self.view(self.seeker)["game"]["heat"], ["HOT!", "Warm", "Cold", "Freezing"])
        self.assertNotIn("heat", self.view(self.kids[0])["game"])
        self.assertNotIn("heat", self.view(None)["game"])
        self.assertEqual(pixel_prop.heat(10), "HOT!")
        self.assertEqual(pixel_prop.heat(500), "Freezing")

    # ---- squeaks ------------------------------------------------------------------------
    def test_squeak_runs_their_code_waits_and_pays_three_times(self):
        game = self.begin()
        self.assertIn("error", self.do(self.kids[0], "squeak"))          # not yet a prop
        self.seek(game)
        self.assertIn("error", self.do(self.seeker, "squeak"))
        coins = server.pixel_entry(self.kids[0])["coins"]
        out = self.do(self.kids[0], "squeak")
        self.assertEqual(out["coins"], 1)
        event = server.pixel_room["events"][-1]
        self.assertEqual(event["kind"], "squeak")
        self.assertNotIn("seat", event)
        self.assertEqual([s["do"] for s in event["steps"]], ["shake", "sound", "say"])    # "Find me!" is on the Hiding list
        self.assertIn("error", self.do(self.kids[0], "squeak"))
        for _ in range(4):
            self.advance(pixel_prop.SQUEAK_GAP)
            self.do(self.kids[0], "squeak")
        self.assertEqual(server.pixel_entry(self.kids[0])["coins"], coins + pixel_prop.SQUEAK_PAID)
        self.assertEqual(game["squeaks"][self.seat(self.kids[0])], 5)

    def test_squeak_words_from_the_hiding_list_show(self):
        steps = pixel_prop.squeak_steps('say("Find me!")\nsay("rude words")', pixel_prop.starters()[0]["pal"], False)
        self.assertEqual([s.get("text") for s in steps], ["Find me!"])
        self.assertEqual(pixel_prop.squeak_steps("hide()", pixel_prop.starters()[0]["pal"], True), pixel_prop.SQUEAK_PLAIN)

    # ---- after the round ----------------------------------------------------------------
    def test_disguises_join_the_pool_and_can_be_kept(self):
        game = self.begin()
        self.do(self.kids[0], "freeze", drawing=drawing(20))
        self.do(self.kids[1], "draft", drawing=drawing(1))
        self.do(self.seeker, "decoy", drawing=drawing(30, "#e8294f"))
        self.advance(pixel_prop.DRAW_SECONDS)
        self.advance(pixel_prop.SEEK_SECONDS)
        self.assertEqual(game["phase"], "results")
        pool = server.pixel_class["prop_pool"]
        self.assertEqual(len(pool), 2)                                       # Mia's and the seeker's; Ben's look-alike isn't his
        self.assertNotIn("prop_last", server.pixel_entry(self.kids[1]))
        entry = server.pixel_entry(self.kids[0])
        before = len(entry["drawings"])
        self.assertTrue(server.room_do(self.kids[0], {"what": "prop_keep"})["ok"])
        self.assertEqual(len(entry["drawings"]), before + 1)
        self.assertIn("error", server.room_do(self.kids[0], {"what": "prop_keep"}))
        entry = server.pixel_entry(self.seeker)
        entry["drawings"][:] = [dict(d, key=f"d{i}") for i, d in enumerate([entry["prop_last"] | {"title": "", "speed": 6, "names": [""], "guide": ""}] * pixel.MAX_DRAWINGS)]
        self.assertIn("full", server.room_do(self.seeker, {"what": "prop_keep"})["error"])
        self.assertTrue(server.pixel_teacher({"action": "prop_pool_clear"})["ok"])
        self.assertEqual(server.pixel_class["prop_pool"], [])

    def test_keeping_a_disguise_does_not_change_your_pal(self):
        entry = server.pixel_entry(self.kids[0])
        pixel.save_drawing(entry["drawings"], {"key": "kitty", "title": "Kitty", "size": 16, "speed": 6,
                                               "palette": ["#ff8fc7"], "frames": ["0" * 256], "names": [""]})
        self.assertEqual(server.pixel_pal(entry)["key"], "kitty")
        entry["prop_last"] = pixel_prop.clean(drawing(20))
        self.assertTrue(server.prop_keep(self.kids[0])["ok"])
        self.assertEqual(server.pixel_pal(entry)["key"], "kitty")

    def test_one_class_drawing_turns_up_at_most_twice(self):
        pool = [{"pal": pixel_prop.clean(drawing(20)), "place": "park", "name": ""}]
        for seed in range(20):
            picks = pixel_prop.pick_decoys(pool, 14, random.Random(seed))
            self.assertLessEqual(sum(d["pal"] is pool[0]["pal"] for d in picks), 2)

    def test_pool_is_capped_and_look_alikes_suit_the_place(self):
        pool = []
        for i in range(pixel_prop.POOL_MAX + 5):
            pixel_prop.pool_add(pool, pixel_prop.clean(drawing(20)), i * 10)
        self.assertEqual(len(pool), pixel_prop.POOL_MAX)
        pixel_prop.pool_add(pool, pixel_prop.clean(drawing(2)), 10)
        self.assertEqual(len(pool), pixel_prop.POOL_MAX)
        for d in pixel_prop.pick_decoys([], 10):
            names = {i["name"] for i in pixel_prop.IDEAS[pixel_prop.place_of(d["x"])]}
            self.assertIn(d["name"], names)
            self.assertTrue(8 <= d["x"] <= 632)

    def test_a_hider_leaving_takes_their_prop_away(self):
        game = self.begin()
        self.seek(game)
        server.pixel_room["here"][self.kids[0]["id"]]["seen"] = self.clock - 20
        self.clock += 1
        server.pixel_room["here"][self.kids[1]["id"]]["seen"] = self.clock
        server.pixel_room["here"][self.seeker["id"]]["seen"] = self.clock
        server.room_keep_up()
        self.assertEqual(sum(q["kind"] == "hider" for q in game["props"]), 1)


class Ideas(unittest.TestCase):
    def test_every_idea_is_16_by_16_and_paints(self):
        for ideas in pixel_prop.IDEAS.values():
            for idea in ideas:
                self.assertEqual(len(idea["rows"]), 16, idea["key"])
                self.assertTrue(all(len(r) == 16 for r in idea["rows"]), idea["key"])
                self.assertIsNotNone(pixel_prop.clean({"palette": pixel_prop.outline(idea)["palette"],
                                                       "frame": pixel_prop.outline(idea)["frames"][0]}))
        for s in pixel_prop.starters():
            self.assertIsNotNone(pixel.clean_drawing(dict(s["pal"], key="x", speed=6)))


if __name__ == "__main__":
    unittest.main()
