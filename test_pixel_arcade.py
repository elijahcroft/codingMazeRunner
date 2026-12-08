"""🕹️ The Arcade: games in real Python that students post for the class to play.

The games themselves run in the browser (pixel_arcade_frame.html), so these tests are about
what the server keeps: who can get in, saving and posting, plays, coins and high scores."""
import json
import time
import unittest
from unittest.mock import patch

import pixel
import pixel_arcade
import server


class Base(unittest.TestCase):
    def setUp(self):
        saved = server.players, server.pixel_feed, dict(server.pixel_arcade_show), dict(server.pixel_arcade_plays)
        def back():
            server.players, server.pixel_feed = saved[0], saved[1]
            server.pixel_arcade_show.clear(); server.pixel_arcade_show.update(saved[2])
            server.pixel_arcade_plays.clear(); server.pixel_arcade_plays.update(saved[3])
        self.addCleanup(back)
        server.players, server.pixel_feed = {}, []
        server.pixel_arcade_plays.clear()
        for name in ("pixel_save_soon", "save_state"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        self.leo = self.kid("Leo", done=True)
        self.mia = self.kid("Mia")

    def kid(self, name, done=False, hang=True):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["hang_let_in"] = hang
        if done:
            entry["solved"] = {key: [True, False, False] for key in pixel.LEVEL_ORDER}
        return p

    def do(self, p, action, **more):
        return server.arcade_do(p, dict(more, action=action))

    def posted(self, code=None, title="Space Dodge", p=None):
        p = p or self.leo
        gid = self.do(p, "new", starter="blank")["gid"]       # 🆕 has no 🎯 missions to do first
        self.do(p, "save", gid=gid, title=title, code=pixel_arcade.DODGE + "\nmade_by_me = True\n" if code is None else code)
        out = self.do(p, "post", gid=gid)
        self.assertTrue(out.get("ok"), out)
        return gid


class Opening(Base):
    def test_it_opens_after_game_loop_and_stays_open(self):
        self.assertTrue(server.arcade_view(self.leo)["open"])
        view = server.arcade_view(self.mia)
        self.assertFalse(view["open"])
        self.assertEqual(view["needs"], pixel.LEVEL_ORDER.index("gl3") + 1)
        self.assertIn("🔒", self.do(self.mia, "new")["error"])
        server.arcade_view(self.leo)       # once won, a new chapter added later doesn't lock it again
        server.pixel_entry(self.leo)["solved"].pop("gl3")
        self.assertTrue(server.arcade_view(self.leo)["open"])

    def test_game_loop_opens_it_before_the_last_chapters(self):
        entry = server.pixel_entry(self.mia)
        for key in pixel.LEVEL_ORDER[:pixel.LEVEL_ORDER.index("gl3")]:
            entry["solved"][key] = [True, True, True]
        self.assertEqual(server.arcade_view(self.mia)["needs"], 1)
        entry["solved"]["gl3"] = [True, True, True]
        self.assertTrue(server.arcade_view(self.mia)["open"])

    def test_who_had_it_before_the_new_chapters_keeps_it(self):
        entry = server.pixel_entry(self.mia)
        entry["arcade"] = {"won": True}         # opened after 🏁 Big Challenge, back when that was the end
        self.assertTrue(server.arcade_view(self.mia)["open"])

    def test_the_teacher_can_let_one_student_in_early_and_lock_again(self):
        with patch.object(server, "ADMIN_KEY", "k"):
            self.assertTrue(server.pixel_teacher({"action": "arcade_let_in", "name": "Mia", "on": True})["ok"])
            self.assertTrue(server.arcade_view(self.mia)["open"])
            row = next(r for r in server.pixel_overview()["students"] if r["name"] == "Mia")
            self.assertEqual(row["arcade"], {"open": True, "let_in": True, "games": 0, "posted": 0})
            server.pixel_teacher({"action": "arcade_let_in", "name": "Mia", "on": False})
            self.assertFalse(server.arcade_view(self.mia)["open"])

    def test_the_state_says_whether_it_is_open(self):
        self.assertEqual(server.pixel_state(self.leo)["arcade"], {"open": True, "play": True, "needs": 0})
        self.assertFalse(server.pixel_state(self.mia)["arcade"]["open"])

    def test_the_teacher_can_keep_playing_to_the_makers(self):
        saved = dict(server.pixel_class)
        self.addCleanup(lambda: (server.pixel_class.clear(), server.pixel_class.update(saved)))
        gid = self.posted()
        self.assertTrue(server.arcade_view(self.mia)["play"])
        server.pixel_teacher({"action": "arcade_play", "on": False})
        self.assertFalse(server.arcade_view(self.mia)["play"])
        self.assertIn("🔒", self.do(self.mia, "play", gid=gid)["error"])
        self.assertTrue(server.arcade_view(self.leo)["play"])          # a maker still has it all
        self.assertFalse(server.pixel_overview()["arcade_play_on"])
        server.pixel_teacher({"action": "arcade_play", "on": True})
        self.assertTrue(server.arcade_view(self.mia)["play"])

    def test_with_the_hang_out_and_a_posted_game_anyone_can_play_but_not_make(self):
        ivy = self.kid("Ivy", hang=False)
        self.assertFalse(server.arcade_view(self.mia)["play"])      # the Hang out, but nothing to play yet
        gid = self.posted()
        view = server.arcade_view(self.mia)
        self.assertEqual((view["open"], view["play"], [g["title"] for g in view["class"]]), (False, True, ["Space Dodge"]))
        self.assertTrue(server.pixel_state(self.mia)["arcade"]["play"])
        self.assertIn("code", server.arcade_game(self.mia, gid))
        self.assertTrue(self.do(self.mia, "play", gid=gid)["ok"])
        self.assertTrue(self.do(self.mia, "score", gid=gid, score=3)["ok"])
        self.assertIn("🔒", self.do(self.mia, "new", remix=gid)["error"])
        self.assertFalse(server.arcade_view(ivy)["play"])           # no Hang out yet
        self.assertIn("🔒", server.arcade_game(ivy, gid)["error"])
        self.assertIn("🔒", self.do(ivy, "play", gid=gid)["error"])


class Making(Base):
    def test_new_games_from_a_starter_an_empty_page_or_a_remix(self):
        out = self.do(self.leo, "new", starter="snake")
        game = out["mine"][0]
        self.assertEqual(game["title"], "Snake")
        self.assertIn("def on_key", game["code"])
        self.assertIn("def update", self.do(self.leo, "new")["mine"][0]["code"])
        gid = self.posted(p=self.leo)
        server.arcade_of(server.pixel_entry(self.mia))["let_in"] = True
        mine = self.do(self.mia, "new", remix=gid)["mine"][0]
        self.assertEqual(mine["title"], "Space Dodge remix")
        self.assertTrue(mine["code"].startswith("# 🔁 A remix of Space Dodge by Leo"))
        self.assertFalse(mine["posted"])

    def test_at_most_max_games(self):
        for i in range(pixel_arcade.MAX_GAMES):
            self.assertTrue(self.do(self.leo, "new")["ok"])
        self.assertIn("Delete one", self.do(self.leo, "new")["error"])

    def test_save_tidies_the_title_and_the_code(self):
        gid = self.do(self.leo, "new")["gid"]
        game = self.do(self.leo, "save", gid=gid, title="  <Boss>   Rush!! ", code="x = 1\r\n\tdef f(): pass")["game"]
        self.assertEqual(game["title"], "Boss Rush!!")
        self.assertEqual(game["code"], "x = 1\n    def f(): pass")
        long = self.do(self.leo, "save", gid=gid, code="#" * (pixel_arcade.MAX_CODE + 50))["game"]["code"]
        self.assertEqual(len(long), pixel_arcade.MAX_CODE)

    def test_delete(self):
        gid = self.do(self.leo, "new")["gid"]
        self.assertEqual(self.do(self.leo, "delete", gid=gid)["mine"], [])
        self.assertIn("isn't there", self.do(self.leo, "save", gid=gid, code="")["error"])

    def test_someone_else_cannot_change_your_game(self):
        gid = self.do(self.leo, "new")["gid"]
        server.arcade_of(server.pixel_entry(self.mia))["let_in"] = True
        self.assertIn("isn't there", self.do(self.mia, "save", gid=gid, code="boom")["error"])
        self.assertIn("isn't there", self.do(self.mia, "delete", gid=gid)["error"])


class Posting(Base):
    def test_posting_puts_it_in_the_class_arcade_with_a_badge_and_a_feed_line(self):
        gid = self.do(self.leo, "new", starter="dodge")["gid"]
        self.do(self.leo, "save", gid=gid, title="Rock Rain", code=pixel_arcade.DODGE.replace("player.x -= 7", "player.x -= 9"))
        out = self.do(self.leo, "post", gid=gid)
        self.assertTrue(out["game"]["posted"])
        self.assertIn("🕹️", [b["icon"] for b in out["badges"]])
        self.assertIn("🕹️ Leo posted a new game: Rock Rain!", [f["text"] for f in server.pixel_feed])
        row = server.arcade_list("id-Mia")[0]
        self.assertEqual((row["title"], row["by"], row["mine"], row["plays"]), ("Rock Rain", "Leo", False, 0))

    def test_changes_need_posting_again_to_reach_the_class(self):
        gid = self.posted()
        self.do(self.leo, "save", gid=gid, code="def draw():\n    clear('red')\n")
        mine = server.arcade_view(self.leo)["mine"][0]
        self.assertTrue(mine["changed"])
        self.assertIn("rock", server.arcade_game(self.mia, gid)["code"])
        self.do(self.leo, "post", gid=gid)
        self.assertEqual(server.arcade_game(self.mia, gid)["code"], "def draw():\n    clear('red')\n")
        self.assertIn("🕹️ Leo posted a new game: Space Dodge!", [f["text"] for f in server.pixel_feed])

    def test_back_to_posted_throws_away_changes(self):
        gid = self.do(self.leo, "new")["gid"]
        self.assertIn("isn't posted", self.do(self.leo, "revert", gid=gid)["error"])
        self.do(self.leo, "save", gid=gid, title="Good", code="def draw():\n    clear()\n")
        self.do(self.leo, "post", gid=gid)
        self.do(self.leo, "save", gid=gid, title="Oops", code="broken(")
        game = self.do(self.leo, "revert", gid=gid)["game"]
        self.assertEqual((game["title"], game["code"], game["changed"]), ("Good", "def draw():\n    clear()\n", False))

    def test_no_name_no_code_or_unkind_words_cannot_be_posted(self):
        gid = self.do(self.leo, "new")["gid"]
        self.do(self.leo, "save", gid=gid, title="")
        self.assertIn("name", self.do(self.leo, "post", gid=gid)["error"])
        self.do(self.leo, "save", gid=gid, title="Stupid game")
        self.assertIn("different name", self.do(self.leo, "post", gid=gid)["error"])
        self.do(self.leo, "save", gid=gid, title="Fine", code="   ")
        self.assertIn("no code", self.do(self.leo, "post", gid=gid)["error"])
        self.do(self.leo, "save", gid=gid, code='x = 1\ntext("you are an idiot", 0, 0)\n')
        out = self.do(self.leo, "post", gid=gid)
        self.assertEqual(out["line"], 2)
        self.do(self.leo, "save", gid=gid, code='x = 1  # hell yeah\n')
        self.assertEqual(self.do(self.leo, "post", gid=gid)["line"], 1)
        self.do(self.leo, "save", gid=gid, code='class Shell:\n    pass\nbutton = "Pass"\n')       # names in the code are fine
        self.assertTrue(self.do(self.leo, "post", gid=gid)["ok"])

    def test_a_game_takes_only_the_pictures_it_names_plus_pal_and_pip(self):
        entry = server.pixel_entry(self.leo)
        blank = "." * 256
        art = "1" * 256
        entry["drawings"] = [{"key": k, "title": t, "size": 16, "speed": 6, "palette": ["#000000", "#ff0000"], "frames": [art]}
                             for k, t in (("a1", "Rocket"), ("a2", "Blob"), ("a3", "Rocket"))]
        entry["drawings"].append({"key": "a4", "title": "Empty", "size": 16, "speed": 6, "palette": ["#000000"], "frames": [blank]})
        entry["pal"] = "a2"
        names = server.arcade_view(self.leo)["pics"]
        self.assertEqual(sorted(names), ["blob", "pal", "pip", "rocket", "rocket 2"])
        gid = self.posted(code='def draw():\n    sprite("Rocket", 0, 0)\n')
        self.assertEqual(sorted(server.arcade_game(self.mia, gid)["pics"]), ["pal", "pip", "rocket"])

    def test_with_no_pal_drawn_pal_is_pip_so_the_starters_work(self):
        self.assertEqual(server.pixel_entry(self.leo)["drawings"], [])
        pics = server.arcade_view(self.leo)["pics"]
        self.assertEqual(pics["pal"], pics["pip"])
        gid = self.posted()
        self.assertIn("pal", server.arcade_game(self.mia, gid)["pics"])

    def test_low_score_wins_is_read_from_the_code(self):
        gid = self.posted(code="LOW_SCORE_WINS = True   # it's a race\ndef draw():\n    clear()\n")
        self.assertTrue(server.arcade_game(self.mia, gid)["low"])

    def test_two_games_can_have_the_same_title(self):
        a = self.posted(title="Same name")
        b = self.posted(title="Same name")
        rows = server.arcade_list()
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["gid"] for row in rows}, {a, b})
        self.assertEqual({row["title"] for row in rows}, {"Same name"})

    def test_unpost_and_the_teacher_removing_it(self):
        gid = self.posted()
        self.assertFalse(self.do(self.leo, "unpost", gid=gid)["game"]["posted"])
        self.assertEqual(server.arcade_list(), [])
        gid = self.posted(title="Again")
        server.pixel_teacher({"action": "arcade_big", "gid": gid})
        listed = server.pixel_teacher({"action": "arcade_list"})["games"]
        self.assertEqual([(g["title"], g["by"], bool(g.get("draft"))) for g in listed], [("Again", "Leo", False), ("Space Dodge", "Leo", True)])
        self.assertIn("rock", listed[0]["code"])
        self.assertIn("isn't in the Arcade", server.pixel_teacher({"action": "arcade_big", "gid": listed[1]["gid"]})["error"])   # a draft can't go up
        self.assertTrue(server.pixel_teacher({"action": "arcade_remove", "gid": gid})["ok"])
        self.assertEqual(server.arcade_list(), [])
        self.assertIsNone(server.pixel_arcade_show["game"])
        self.assertEqual(len(server.arcade_view(self.leo)["mine"]), 2)     # the maker keeps it
        self.assertTrue(self.do(self.leo, "post", gid=gid)["ok"])           # and can post it again
        self.assertEqual([g["gid"] for g in server.arcade_list()], [gid])


class Playing(Base):
    def test_plays_count_once_a_minute_and_new_players_pay_the_maker(self):
        gid = self.posted()
        coins = server.pixel_entry(self.leo)["coins"]
        self.assertEqual(self.do(self.mia, "play", gid=gid)["paid"], pixel_arcade.MAKER_PAY)
        self.do(self.mia, "play", gid=gid)
        self.assertEqual(server.arcade_game(self.mia, gid)["plays"], 1)
        server.pixel_arcade_plays[("id-Mia", gid)] -= pixel_arcade.PLAY_GAP + 1
        self.assertEqual(self.do(self.mia, "play", gid=gid)["paid"], 0)       # pays once per player
        self.assertEqual(server.arcade_game(self.mia, gid)["plays"], 2)
        self.assertEqual(server.pixel_entry(self.leo)["coins"], coins + pixel_arcade.MAKER_PAY)
        self.assertEqual(self.do(self.leo, "play", gid=gid)["paid"], 0)       # playing your own pays nothing

    def test_maker_pay_stops_at_the_daily_cap(self):
        gid = self.posted()
        paid = 0
        for i in range(20):
            paid += self.do(self.kid(f"Kid{i}"), "play", gid=gid)["paid"]
        self.assertEqual(paid, pixel_arcade.MAKER_PAY_DAY)

    def test_replays_count_once_a_minute_even_when_they_keep_playing(self):
        gid = self.posted()
        key = ("id-Mia", gid)
        self.do(self.mia, "play", gid=gid)
        server.pixel_arcade_plays[key] = time.time() - pixel_arcade.PLAY_GAP - 1
        self.do(self.mia, "play", gid=gid)
        self.assertEqual(server.arcade_game(self.mia, gid)["plays"], 2)
        server.pixel_arcade_plays[key] = time.time() - pixel_arcade.PLAY_GAP / 2
        self.do(self.mia, "play", gid=gid)                       # too soon: not counted
        server.pixel_arcade_plays[key] -= pixel_arcade.PLAY_GAP / 2 + 1
        self.do(self.mia, "play", gid=gid)                       # a minute after the last count: counted
        self.assertEqual(server.arcade_game(self.mia, gid)["plays"], 3)

    def test_high_scores_keep_each_players_best(self):
        gid = self.posted()
        self.assertTrue(self.do(self.mia, "score", gid=gid, score=50)["best"])
        self.assertFalse(self.do(self.mia, "score", gid=gid, score=20)["best"])
        out = self.do(self.leo, "score", gid=gid, score=80)
        self.assertEqual(out["rank"], 1)
        self.assertEqual([(r["name"], r["score"], r["me"]) for r in out["scores"]], [("Leo", 80, True), ("Mia", 50, False)])
        self.assertEqual(server.arcade_list()[0]["top"], [{"name": "Leo", "score": 80}, {"name": "Mia", "score": 50}])
        for bad in ("9", 1.5, True, 10 ** 10, None):
            self.assertEqual(self.do(self.mia, "score", gid=gid, score=bad), {"error": "bad"})

    def test_low_score_wins_tables_and_the_table_is_short(self):
        gid = self.posted(code="LOW_SCORE_WINS = True\ndef draw():\n    clear()\n")
        self.do(self.mia, "score", gid=gid, score=30)
        self.assertTrue(self.do(self.mia, "score", gid=gid, score=12)["best"])
        for i in range(15):
            self.do(self.kid(f"K{i}"), "score", gid=gid, score=100 + i)
        scores = server.arcade_game(self.mia, gid)["scores"]
        self.assertEqual(len(scores), pixel_arcade.SCORES_KEPT)
        self.assertEqual(scores[0]["name"], "Mia")
        self.assertFalse(self.do(self.kid("Slow"), "score", gid=gid, score=999)["best"])

    def test_the_teacher_can_remove_a_score_that_cant_be_right(self):
        gid = self.posted()
        self.do(self.mia, "score", gid=gid, score=999999)
        self.do(self.leo, "score", gid=gid, score=40)
        server.pixel_entry(self.mia)["hide_name"] = True
        listed = server.pixel_teacher({"action": "arcade_list"})["games"][0]["scores"]
        self.assertEqual([(r["name"], r["score"]) for r in listed], [("Mia", 999999), ("Leo", 40)])     # real names for the teacher
        self.assertTrue(server.pixel_teacher({"action": "arcade_score_remove", "gid": gid, "pid": "id-Mia"})["ok"])
        self.assertEqual([r["name"] for r in server.arcade_game(self.leo, gid)["scores"]], ["Leo"])
        self.assertTrue(self.do(self.mia, "score", gid=gid, score=12)["best"])       # she can play again for a real one

    def test_crashes_players_hit_go_to_the_maker_until_it_is_posted_again(self):
        gid = self.posted()
        for i in range(3):
            self.assertTrue(self.do(self.mia, "crash", gid=gid, text="ZeroDivisionError: division by zero", line=30)["ok"])
        self.do(self.mia, "crash", gid=gid, text="The game froze in update() or draw().", line=None)
        for i in range(10):
            self.do(self.mia, "crash", gid=gid, text=f"Other {i}", line=i)
        bugs = server.arcade_view(self.leo)["mine"][0]["bugs"]
        self.assertEqual(len(bugs), pixel_arcade.BUGS_KEPT)
        self.assertEqual(bugs[0], {"text": "ZeroDivisionError: division by zero", "line": 30, "count": 3})
        self.assertEqual(self.do(self.mia, "crash", gid=gid, text="x", line="30"), {"error": "bad"})
        self.do(self.leo, "post", gid=gid)                       # a new version starts clean
        self.assertEqual(server.arcade_view(self.leo)["mine"][0]["bugs"], [])

    def test_a_crash_report_keeps_the_plain_tip_the_player_saw(self):
        gid = self.posted()
        self.assertTrue(self.do(self.mia, "crash", gid=gid, text="NameError: name 'z' is not defined", line=3,
                                tip="Python doesn't know z yet." + "!" * 500)["ok"])
        self.assertEqual(server.arcade_view(self.leo)["mine"][0]["bugs"][0]["tip"], ("Python doesn't know z yet." + "!" * 500)[:240])
        self.assertEqual(self.do(self.mia, "crash", gid=gid, text="x", line=1, tip=5), {"error": "bad"})

    def test_a_hidden_name_stays_hidden(self):
        gid = self.posted()
        server.pixel_entry(self.mia)["hide_name"] = True
        self.do(self.mia, "score", gid=gid, score=5)
        self.assertEqual(server.arcade_game(self.leo, gid)["scores"][0]["name"], "Secret pal")

    def test_hiding_a_name_later_hides_old_scores_too(self):
        gid = self.posted()
        self.do(self.mia, "score", gid=gid, score=5)
        server.pixel_entry(self.mia)["hide_name"] = True
        self.assertEqual(server.arcade_game(self.leo, gid)["scores"][0]["name"], "Secret pal")
        self.assertEqual(server.arcade_list()[0]["top"][0]["name"], "Secret pal")

    def test_anyone_can_play_but_a_gone_game_says_so(self):
        gid = self.posted()
        self.assertEqual(server.arcade_game(self.mia, gid)["by"], "Leo")
        self.do(self.leo, "unpost", gid=gid)
        self.assertIn("isn't in the Arcade", server.arcade_game(self.mia, gid)["error"])
        self.assertIn("isn't in the Arcade", self.do(self.mia, "play", gid=gid)["error"])
        self.assertIn("isn't in the Arcade", server.arcade_game(self.mia, "nope")["error"])

    def test_a_score_after_a_take_down_is_not_kept(self):
        gid = self.posted()
        self.do(self.mia, "play", gid=gid)
        self.assertTrue(server.pixel_teacher({"action": "arcade_big", "gid": gid})["ok"])
        self.assertTrue(server.pixel_teacher({"action": "arcade_remove", "gid": gid})["ok"])
        self.assertIn("isn't in the Arcade", self.do(self.mia, "score", gid=gid, score=5)["error"])
        self.assertEqual(server.pixel_arcade_show["game"], None)

    def test_equal_scores_keep_the_one_that_got_there_first(self):
        gid = self.posted()
        self.do(self.mia, "score", gid=gid, score=50)
        ivy = self.kid("Ivy")
        self.do(ivy, "score", gid=gid, score=50)
        self.assertEqual([(r["name"], r["score"]) for r in server.arcade_game(self.leo, gid)["scores"]],
                         [("Mia", 50), ("Ivy", 50)])

    def test_the_projector_gets_the_game_the_teacher_picked(self):
        gid = self.posted()
        self.assertNotIn("code", server.pixel_get("/pixel/arcade/show", {"after": ["0"]}))
        server.pixel_teacher({"action": "arcade_big", "gid": gid})
        show = server.pixel_get("/pixel/arcade/show", {"after": ["0"]})
        self.assertEqual((show["title"], show["by"]), ("Space Dodge", "Leo"))
        self.assertNotIn("code", server.pixel_get("/pixel/arcade/show", {"after": [str(show["show_id"])]}))
        other = self.posted(title="Second")
        self.assertTrue(server.pixel_teacher({"action": "arcade_big", "gid": other})["ok"])
        second = server.pixel_get("/pixel/arcade/show", {"after": [str(show["show_id"])]})
        self.assertEqual((second["title"], second["show_id"] > show["show_id"]), ("Second", True))


class Refresh(Base):
    def test_a_refresh_with_nothing_new_is_tiny(self):
        view = server.arcade_view(self.leo)
        self.assertEqual(server.arcade_view(self.leo, view["n"]), {"same": True, "n": view["n"]})
        gid = self.do(self.leo, "new")["gid"]
        server.pixel_post("/pixel/arcade", {"id": "id-Leo", "action": "save", "gid": gid, "code": "x"})
        self.assertTrue(server.arcade_view(self.leo, view["n"])["same"])        # your own typing: the page has it
        self.do(self.leo, "save", gid=gid, title="T", code="def draw():\n    clear()\n")
        server.pixel_post("/pixel/arcade", {"id": "id-Leo", "action": "post", "gid": gid})
        fresh = server.arcade_view(self.mia, view["n"])
        self.assertNotIn("same", fresh)                                            # a new game: everything again
        server.pixel_post("/pixel/arcade", {"id": "id-Mia", "action": "score", "gid": gid, "score": 3})
        self.assertNotIn("same", server.arcade_view(self.mia, fresh["n"]))       # a new score too
        n = server.arcade_view(self.mia)["n"]
        server.pixel_teacher({"action": "arcade_play", "on": True})
        self.assertNotIn("same", server.arcade_view(self.mia, n))                # and the teacher's switches


class Extras(Base):
    def test_likes_one_each_a_second_tap_takes_it_back_and_not_your_own(self):
        gid = self.posted()
        self.assertEqual(self.do(self.mia, "like", gid=gid), {"ok": True, "likes": 1, "liked": True})
        self.assertEqual(server.arcade_list("id-Mia")[0]["likes"], 1)
        self.assertTrue(server.arcade_game(self.mia, gid)["liked"])
        self.assertEqual(self.do(self.mia, "like", gid=gid)["likes"], 0)
        self.assertIn("your own", self.do(self.leo, "like", gid=gid)["error"])
        self.do(self.mia, "like", gid=gid)
        self.do(self.leo, "post", gid=gid)                      # posting again keeps the likes
        self.assertEqual(server.arcade_list()[0]["likes"], 1)

    def test_the_word_check_reads_the_whole_game_like_a_classmate_would(self):
        def line(code):
            return server.arcade_words_bad(code)
        self.assertIsNone(line("is_hit = True\nhas_hit = False\nclass Shell:\n    pass\nbutton = 'Pass the ball'\n"))
        self.assertEqual(line('x = 1\nmsg = """\nhello\nyou are stupid\n"""\n'), 4)      # inside a multi-line string
        self.assertEqual(line("x = 1\ndef idiot():\n    pass\n"), 2)                     # a name
        self.assertEqual(line("x = 1\nshow_dumb_face = 1\n"), 2)                          # a piece of a name
        self.assertEqual(line('n = 2\nt = f"you {n} loser"\n'), 2)                        # an f-string
        self.assertEqual(line("x = 1  # hell yeah\n"), 1)
        self.assertEqual(line('x = (\n"you idiot"\n'), 2)                               # code that won't tokenize

    def test_a_card_picture_is_kept_only_if_it_is_a_small_jpeg(self):
        gid = self.do(self.leo, "new", starter="dodge")["gid"]
        self.do(self.leo, "save", gid=gid, title="Pic", code=pixel_arcade.DODGE.replace("player.x -= 7", "player.x -= 9"))
        good = "data:image/jpeg;base64," + "A" * 100
        self.do(self.leo, "post", gid=gid, snap=good)
        self.assertEqual(server.arcade_list()[0]["snap"], good)
        for bad in ("javascript:alert(1)", "data:image/svg+xml;base64,AAAA", "data:image/jpeg;base64,<b>",
                    "data:image/jpeg;base64," + "A" * pixel_arcade.SNAP_MAX, 5):
            self.do(self.leo, "post", gid=gid, snap=bad)
            self.assertEqual(server.arcade_list()[0]["snap"], good, bad)       # a bad one leaves the last good one


class Restarts(unittest.TestCase):
    def test_arcade_counters_start_from_the_clock_so_an_old_page_is_never_ahead(self):
        # A page (or the projector) keeps the last number across a server restart. If the new server
        # started again at 0 or 1, a new show or change could have the same number and be missed.
        now = int(time.time() * 1000)
        self.assertGreater(server.pixel_arcade_seq["n"], now - 120000)
        self.assertGreater(server.pixel_arcade_show["n"], now - 120000)


class Backup(unittest.TestCase):
    def test_the_game_box_and_the_download_script_use_the_same_python(self):
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_arcade_frame.html"), encoding="utf-8") as f:
            frame = f.read()
        self.assertIn(f'const PYODIDE = "{pixel_arcade.PYODIDE_CDN}"', frame)
        self.assertIn('new URL("/pixel/pyodide/", location.href)', frame)

    def test_only_the_backup_files_are_served(self):
        for name in pixel_arcade.PYODIDE_FILES:
            self.assertIn(name.rsplit(".", 1)[1], ("js", "wasm", "zip", "json"))
            self.assertNotIn("/", name)


def kit_play(code, script):
    """Runs a game with the real game kit (the Python in pixel_arcade_frame.html) in plain Python,
    in a child process because the kit takes over print(). `script` is Python run after the game
    starts, with tick(keys, new) to play one frame and `ns` the game's globals. Returns what it printed
    to the real stdout."""
    import os, re, subprocess, sys, json, textwrap
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "pixel_arcade_frame.html"), encoding="utf-8") as f:
        page = f.read()
    kit = re.search(r'<script id="kit" type="text/x-python">(.*?)</script>', page, re.S).group(1)
    pics = json.dumps({"pal": [16, 16, 4], "pip": [16, 16, 4]})
    prog = kit + textwrap.dedent(f"""
        import sys as _s, json as _j
        _real = _s.__stdout__
        _r = _j.loads(_start({code!r}, {pics!r}))
        if "error" in _r:
            _real.write("START ERROR " + _j.dumps(_r["error"]) + "\\n"); raise SystemExit
        ns = _game["ns"]
        def tick(keys=(), new=()):
            r = _j.loads(_tick(_j.dumps({{"keys": list(keys), "new": list(new), "mx": 240, "my": 300, "md": False, "mc": False, "dt": 1 / 30}})))
            if "error" in r:
                _real.write("TICK ERROR " + _j.dumps(r["error"]) + "\\n"); raise SystemExit
            return r
        def say(*a):
            _real.write(" ".join(map(str, a)) + "\\n")
    """) + textwrap.dedent(script)
    out = subprocess.run([sys.executable, "-I", "-c", prog], capture_output=True, text=True, timeout=60)
    return out.stdout + out.stderr


def kit_error(out):
    """The error the kit stopped with, from a kit_play() run that wrote ... ERROR {...}."""
    return json.loads(out.split(" ERROR ", 1)[1].splitlines()[0])


class HelpExamples(unittest.TestCase):
    """📖 Every runnable example in the Arcade's Game kit help still runs in the real kit."""

    def help_source(self):
        """The 📖 help sheet's part of pixel_arcade.js (its <pre> blocks are the examples)."""
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_arcade.js"),
                  encoding="utf-8") as f:
            js = f.read()
        return js[js.index("const HELP"):js.index("function openHelp", js.index("const HELP"))]

    def examples(self):
        import html
        import re
        return [html.unescape(pre).strip()
                for pre in re.findall(r"<pre>(.*?)</pre>", self.help_source(), re.S)]

    def test_every_example_that_parses_runs_in_the_kit(self):
        import ast
        import textwrap
        blocks = self.examples()
        self.assertTrue(blocks, "no <pre> examples found in HELP")
        ran = 0
        for i, block in enumerate(blocks, 1):
            try:
                ast.parse(block)
            except SyntaxError:
                continue          # a fragment: a def with no body, or several expressions side by side
            ran += 1
            # The sheet is an example, not a whole game: give the names it writes (x, y, the enemy to
            # bump into, the score to end with) ordinary values, then run the example every frame.
            setup = textwrap.dedent("""
                x = y = w = h = r = 10
                x1 = y1 = 0
                x2 = y2 = 20
                score = 5
                enemy = Actor(None, 200, 200, w=10, h=10, color="cyan")
                hero = Actor("pal", 100, 100, size=48)
                """)
            code = setup + "\ndef update():\n" + textwrap.indent(block, "    ") + "\n"
            with self.subTest(example=i, first=block.splitlines()[0]):
                out = kit_play(code, "tick()\nsay('OK')")
                self.assertEqual(out.strip().splitlines()[-1:], ["OK"], out)
                self.assertNotIn(" ERROR {", out)
        self.assertGreaterEqual(ran, 4)


class KitPlays(unittest.TestCase):
    def test_every_starter_plays_ten_seconds_with_keys_held(self):
        script = """
        for i in range(300):
            k = ["right", "space"] if i % 40 < 20 else ["left"]
            tick(k, ["space", "up", "right"] if i % 15 == 0 else [])
        say("OK")
        """
        for s in pixel_arcade.STARTERS:
            self.assertEqual(kit_play(s["code"], script).strip().splitlines()[-1:], ["OK"], s["key"])

    def test_the_platformer_lands_runs_and_jumps(self):
        out = kit_play(pixel_arcade.PLATFORMER, """
        for i in range(60):
            tick()
        p = ns["player"]
        say("landed", ns["on_ground"], p.y + p.h == 11 * ns["TILE"])
        x = p.x
        for i in range(30):
            tick(["right"])
        say("ran", p.x > x + 50, p.flip)
        tick(["space"], ["space"])
        tick()
        say("jumped", p.vy < 0, not ns["on_ground"])
        """)
        self.assertIn("landed True True", out)
        self.assertIn("ran True False", out)
        self.assertIn("jumped True True", out)

    def test_a_simple_bot_can_finish_the_platformer_level(self):
        out = kit_play(pixel_arcade.PLATFORMER, """
        p = ns["player"]; T = ns["TILE"]
        for i in range(1500):
            c, r = int(p.cx) // T, int(p.y + p.h - 1) // T
            danger = any(a in ns["spikes"] or a in ns["solid"] for a in ((c + 1, r), (c + 2, r))) or (c + 1, r + 1) not in ns["solid"]
            out = tick(["right"], ["space"] if danger and ns["on_ground"] else [])
            if out["over"]:
                say("over", (int(p.cx) // T, int(p.cy) // T) == ns["flag"], out["over"]["score"] > 0)
                break
        """)
        self.assertIn("over True True", out)

    def test_a_simple_bot_can_win_the_pong_match(self):
        out = kit_play(pixel_arcade.PONG, """
        for i in range(900):
            b = ns["ball_y"] + ns["BALL"] / 2
            ns["left_y"] = max(0, min(ns["HEIGHT"] - ns["PADDLE"], b - ns["PADDLE"] / 2))
            r = tick()
            if r["over"]:
                say("over", ns["left_score"], ns["right_score"], r["over"]["score"])
                break
        """)
        self.assertIn("over 5 0 5", out)

    def test_a_simple_bot_keeps_the_breakout_ball_alive_and_breaks_bricks(self):
        out = kit_play(pixel_arcade.BREAKOUT, """
        best = 0
        for i in range(600):
            x = ns["ball_x"] + ns["BALL"] / 2
            ns["paddle_x"] = max(0, min(ns["WIDTH"] - ns["PADDLE"], x - ns["PADDLE"] / 2))
            r = tick()
            best = max(best, ns["score"])
        say("bricks", best > 0, ns["lives"] > 0, not r["over"])
        """)
        self.assertIn("bricks True True True", out)

    def test_a_fixed_path_finds_the_key_opens_the_door_and_wins_the_maze(self):
        out = kit_play(pixel_arcade.MAZE, """
        names = {"D": "down", "R": "right", "U": "up"}
        r = None
        for key in "DDDDRRRUURRRDDDDRRUUR":
            r = tick([], [names[key]])
        say("won", r["over"]["score"] if r["over"] else None, ns["has_key"], ns["door_open"], ns["steps"])
        """)
        self.assertIn("won 21 True True 21", out)
        self.assertTrue(pixel_arcade.low_wins(pixel_arcade.MAZE))

    def test_a_bot_can_click_the_cookie_buy_an_upgrade_and_come_back_to_it(self):
        game = pixel_arcade.CLICKER
        out = kit_play(game, f"""
        for i in range(12):
            ns["on_click"](ns["cookie_x"], ns["cookie_y"])
            tick()
        ns["on_click"](300, 80)
        r = tick()
        before = ns["cookies"]
        for i in range(31):
            tick()
        say("bought", ns["owned"]["Spoon"], ns["cookies"] < 12, r["save"] is not None, ns["cookies"] > before)
        _j.loads(_start({game!r}, '{{}}', r["save"]))
        again = _game["ns"]
        say("saved", again["owned"]["Spoon"], again["cookies"] > 0)
        """)
        self.assertIn("bought 1 True True True", out)
        self.assertIn("saved 1 True", out)

    def test_a_mistake_comes_with_a_plain_tip(self):
        cases = {
            "print(scroe)\n": ("NameError", "scroe"),
            "n = 0\ndef update():\n    n += 1\n": ("UnboundLocalError", "global n"),
            "x = 'a' + 1\n": ("TypeError", "str("),
            "a = [1, 2]\nprint(a[5])\n": ("IndexError", "len("),
            "d = {}\nprint(d['hp'])\n": ("KeyError", ".get("),
            "print(1 / 0)\n": ("ZeroDivisionError", "0"),
            "if True\n    pass\n": ("SyntaxError", ":"),
            "def f():\nreturn 1\n": ("IndentationError", "spaces"),
            "p = Actor('pal', 0, 0)\np.jmup()\n": ("AttributeError", "Game kit"),
        }
        for code, (kind, bit) in cases.items():
            out = kit_play(code + "def draw():\n    clear()\n", "tick()")
            self.assertIn(" ERROR {", out, code)
            err = json.loads(out.split(" ERROR ", 1)[1].splitlines()[0])
            self.assertIn(kind, err["text"], code)
            self.assertIn(bit, err.get("tip", ""), (code, err))

    def test_the_kit_finds_while_loops_for_a_frozen_game(self):
        game = "n = 0\nwhile n < 3:\n    n += 1\ndef update():\n    x = 0\n    while x < 10:\n        pass\n"
        out = kit_play("def draw():\n    clear()\n", f"say(_loops({game!r}))\nsay('bad', _loops('def update(:'))")
        self.assertIn('[{"line": 2, "in_def": false}, {"line": 6, "in_def": true}]', out)
        self.assertIn("bad []", out)

    def test_tone_takes_numbers_and_note_names(self):
        out = kit_play("def update():\n    tone('A4'); tone('C4', 0.5, 'sine'); tone(880)\n", "say(tick()['sounds'])")
        self.assertIn("[[440.0, 0.2, 'square'], [261.63, 0.5, 'sine'], [880.0, 0.2, 'square']]", out)
        self.assertIn("like 'C4'", kit_play("def update():\n    tone('H2')\n", "tick()"))

    def test_a_misspelled_color_is_refused_instead_of_drawn_invisible(self):
        for bad in ("bleu", "#12", "", "not a colour", 5, None):
            out = kit_play(f"def update():\n    rect(0, 0, 10, 10, {bad!r})\n", "tick()")
            self.assertIn(" ERROR {", out, bad)
            err = kit_error(out)
            self.assertIn("rect() color", err["text"], bad)
            self.assertIn("Colors are a word", err["tip"], bad)
        self.assertIn("Did you mean 'blue'", kit_error(kit_play(
            "def update():\n    clear('bleu')\n", "tick()"))["text"])
        out = kit_play("""def update():
            clear("skyblue")
            rect(0, 0, 1, 1, "#f80")
            rect(0, 0, 1, 1, "#ff8800")
            rect(0, 0, 1, 1, (255, 0, 0))
            rect(0, 0, 1, 1, (0, 0, 255, 0.5))
            rect(0, 0, 1, 1, "rgb(1, 2, 3)")
        """, "say(tick()['cmds'])")
        for good in ("skyblue", "#f80", "#ff8800", "rgba(255,0,0,1.0)", "rgba(0,0,255,0.5)", "rgb(1, 2, 3)"):
            self.assertIn(good, out)

    def test_silly_sizes_are_clamped_so_the_game_still_draws(self):
        out = kit_play("""def update():
            sprite("pal", 0, 0, 0)
            sprite("pal", 0, 0, 100000)
            circle(0, 0, 0)
            circle(0, 0, -5)
            circle(0, 0, 100000)
            line(0, 0, 1, 1, width=-5)
            line(0, 0, 1, 1, width=100000)
        """, "r = tick()['cmds']\n"
             "say([c[4] for c in r if c[0] == 's'], [c[3] for c in r if c[0] == 'c'], "
             "[c[6] for c in r if c[0] == 'l'])")
        self.assertIn("[1.0, 2000.0] [1.0, 5.0, 2000.0] [5.0, 100.0]", out)
        out = kit_play("def update():\n    a = Actor(None, 0, 0, size=-5)\n    a.draw()\n", "say(tick()['cmds'])")
        self.assertIn("0.0, 0.0, 5.0, 5.0", out)

    def test_an_actor_checks_its_numbers_when_it_is_made(self):
        err = kit_error(kit_play('def update():\n    a = Actor("pal", "0", 0)\n    a.draw()\n', "tick()"))
        self.assertIn("Actor() x needs a number", err["text"])
        self.assertEqual(err["line"], 2)
        self.assertIn("quote marks", err["tip"])
        err = kit_error(kit_play('def update():\n    Actor("pal", 0, 0, w="5")\n', "tick()"))
        self.assertIn("Actor() w needs a number", err["text"])
        self.assertEqual(err["line"], 2)

    def test_touching_overlap_and_distance_say_what_they_need(self):
        err = kit_error(kit_play('def update():\n    a = Actor("pal", 0, 0)\n    a.touching(5)\n', "tick()"))
        self.assertIn("touching() needs Actors", err["text"])
        self.assertIn("box is an Actor", err["tip"])
        err = kit_error(kit_play('def update():\n    overlap((0, 0, "a", 10), (0, 0, 10, 10))\n', "tick()"))
        self.assertIn("overlap() box needs a number", err["text"])
        err = kit_error(kit_play('def update():\n    distance("a", 0, 1, 1)\n', "tick()"))
        self.assertIn("distance() x1 needs a number", err["text"])
        err = kit_error(kit_play('def update():\n    distance(0, 0, float("nan"), 1)\n', "tick()"))
        self.assertIn("distance() x2 needs a real number", err["text"])
        self.assertIn("NaN", err["tip"])

    def test_key_typos_and_capitals_are_understood(self):
        err = kit_error(kit_play("def update():\n    if keys.spcae:\n        pass\n", "tick()"))
        self.assertIn("Did you mean keys.space", err["text"])
        self.assertIn("lowercase", err["tip"])
        err = kit_error(kit_play("def update():\n    pressed(5)\n", "tick()"))
        self.assertIn("pressed() needs a key name", err["text"])
        self.assertIn("lowercase", err["tip"])
        out = kit_play("held = False\ndef update():\n    global held\n    held = keys.Space\n",
                       "tick(['space']); say(ns['held'])")
        self.assertIn("True", out)
        out = kit_play("hit = False\ndef update():\n    global hit\n    hit = pressed('Space')\n",
                       "tick([], ['space']); say(ns['hit'])")
        self.assertIn("True", out)
        out = kit_play("inside = False\ndef update():\n    global inside\n    inside = 'SPACE' in keys\n",
                       "tick(['space']); say(ns['inside'])")
        self.assertIn("True", out)

    def test_kit_mistakes_get_a_plain_tip(self):
        cases = [
            ('def update():\n    sprite("nope", 0, 0)\n', "no picture called", "pictures()"),
            ('def update():\n    sound("nope")\n', "no sound called", "sound('coin')"),
            ('def update():\n    tone("H9")\n', "a note is a letter", "'C4'"),
            ('def update():\n    save("x" * 5000)\n', "too much to save", "small"),
            ('def update():\n    save({1, 2})\n', "save() keeps numbers", "lists or dicts"),
            ('def update():\n    for i in range(10000):\n        rect(i, i, 2, 2)\n',
             "too many things drawn", "6000"),
            ('def update():\n    rect(float("nan"), 0, 0, 1, 1)\n', "needs a real number", "NaN"),
            ('def update():\n    rect(10, 20)\n', "missing", "Game kit"),
            ('def update():\n    game_over("abc")\n', "game_over() score needs a number", "quote marks"),
            ('def update():\n    tone(440, wave="buzzy")\n', "wave must be", "square, sine"),
            ('def update():\n    input()\n', "input() can't", "keys"),
            ('def draw():\n    picture("p", ["ab", "c"], {"a": "red"})\n', "picture rows", "same number"),
            ('def draw():\n    picture("p", ["b"], {"b": "bleu"})\n', "picture() color for 'b'", "Colors are a word"),
        ]
        for code, text, tip in cases:
            out = kit_play(code, "tick()")
            self.assertIn(" ERROR {", out, code)
            err = kit_error(out)
            self.assertIn(text, err["text"], code)
            self.assertIn(tip, err["tip"], code)
        err = kit_error(kit_play('def update():\n    rect(10**400, 0, 1, 1)\n', "tick()"))
        self.assertIn("too big to use", err["text"])
        self.assertIn("too big", err["tip"])

    def test_polygon_reads_its_points_once_and_says_the_limit(self):
        self.assertIn("polygon() needs", kit_error(kit_play(
            "def update():\n    polygon((p for p in [(0, 0, 9), (1, 1), (2, 2)]))\n", "tick()"))["text"])
        out = kit_play("def update():\n    polygon((p for p in [(0, 0), (40, 0), (20, 30)]))\n",
                       "say(tick()['cmds'])")
        self.assertIn("[0.0, 0.0, 40.0, 0.0, 20.0, 30.0]", out)
        err = kit_error(kit_play("def update():\n    polygon([(i, i) for i in range(501)])\n", "tick()"))
        self.assertIn("at most 500", err["text"])
        self.assertIn("Give polygon", err["tip"])

    def test_save_and_load_carry_over_to_next_time(self):
        game = "visits = load(0) + 1\nsave(visits)\ndef draw():\n    clear()\n"
        out = kit_play(game, f"""
        r = _j.loads(_start({game!r}, '{{}}', None))
        say("first", r["save"])
        r = _j.loads(_start({game!r}, '{{}}', r["save"]))
        say("second", r["save"])
        """)
        self.assertIn("first 1", out)
        self.assertIn("second 2", out)
        self.assertIn("too much to save", kit_play("def update():\n    save('x' * 5000)\n", "tick()"))
        self.assertIn("save() keeps numbers", kit_play("def update():\n    save(object())\n", "tick()"))

    def test_one_game_changing_the_kit_cannot_break_the_next(self):
        bad = "import math\nActor.draw = None\nActor.spin = 5\nmath.pi = 3\ndef draw():\n    clear()\n"
        good = "import math\nok = (callable(Actor.draw), hasattr(Actor, 'spin'), math.pi > 3.14)\ndef draw():\n    clear()\n"
        out = kit_play(bad, f"""
        say("broke", Actor.draw)
        _j.loads(_start({good!r}, '{{}}', None))
        say("next", _game["ns"]["ok"])
        """)
        self.assertIn("broke None", out)
        self.assertIn("next (True, False, True)", out)

    def test_kit_mistakes_say_their_line(self):
        out = kit_play("def update():\n    rekt(1, 2, 3, 4)\n", "tick()")
        self.assertIn("Did you mean: 'rect'", out)
        self.assertIn('"line": 2', out)
        self.assertIn("input() can't", kit_play("def update():\n    input()\n", "tick()"))


class Saves(Base):
    def test_each_player_keeps_their_own_save_for_each_game(self):
        gid = self.posted()
        self.assertIsNone(server.arcade_game(self.mia, gid)["saved"])
        self.assertTrue(self.do(self.mia, "keep", gid=gid, data='{"coins": 5}')["ok"])
        self.assertEqual(server.arcade_game(self.mia, gid)["saved"], '{"coins": 5}')
        self.assertIsNone(server.arcade_game(self.leo, gid)["saved"])           # Leo's is his own
        self.assertIsNone(server.arcade_game(None, gid)["saved"])               # the projector has none
        self.do(self.leo, "keep", gid=gid, data="7")
        self.assertEqual(server.arcade_view(self.leo)["saves"], {gid: "7"})     # the maker testing their own
        self.do(self.mia, "keep", gid=gid, data="null")                          # save(None) forgets
        self.assertIsNone(server.arcade_game(self.mia, gid)["saved"])

    def test_one_player_keeps_a_save_for_each_game(self):
        a = self.posted(title="A")
        b = self.posted(title="B")
        self.do(self.leo, "keep", gid=a, data='{"level": 3}')
        self.do(self.leo, "keep", gid=b, data='{"level": 7}')
        self.assertEqual(server.arcade_view(self.leo)["saves"], {a: '{"level": 3}', b: '{"level": 7}'})
        self.assertEqual(server.arcade_game(self.leo, a)["saved"], '{"level": 3}')
        self.assertEqual(server.arcade_game(self.leo, b)["saved"], '{"level": 7}')

    def test_a_full_save_is_kept(self):
        gid = self.posted()
        full = json.dumps("x" * (pixel_arcade.SAVE_MAX - 2))       # exactly SAVE_MAX characters
        self.assertEqual(len(full), pixel_arcade.SAVE_MAX)
        self.assertTrue(self.do(self.mia, "keep", gid=gid, data=full)["ok"])
        self.assertEqual(server.arcade_game(self.mia, gid)["saved"], full)

    def test_saves_have_limits(self):
        gid = self.posted()
        self.assertEqual(self.do(self.mia, "keep", gid=gid, data="x" * (pixel_arcade.SAVE_MAX + 1)), {"error": "bad"})
        self.assertEqual(self.do(self.mia, "keep", gid=gid, data=5), {"error": "bad"})
        ivy = self.kid("Ivy", hang=False)
        self.assertIn("isn't in the Arcade", self.do(ivy, "keep", gid=gid, data="1")["error"])
        draft = self.do(self.leo, "new")["gid"]
        self.assertIn("isn't in the Arcade", self.do(self.mia, "keep", gid=draft, data="1")["error"])   # not posted, not hers
        saves = server.arcade_of(server.pixel_entry(self.mia))["saves"]
        for i in range(pixel_arcade.SAVES_KEPT + 5):
            saves[f"gold{i}"] = "1"
        self.do(self.mia, "keep", gid=gid, data="2")
        self.assertEqual(len(saves), pixel_arcade.SAVES_KEPT)
        self.assertEqual(saves[gid], "2")


class Starters(unittest.TestCase):
    def test_every_starter_is_python_and_has_a_frame_function(self):
        import ast
        for s in pixel_arcade.STARTERS:
            tree = ast.parse(s["code"])
            names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
            self.assertTrue(names & {"update", "draw"}, s["key"])

    def test_every_starter_passes_the_word_check(self):
        for s in pixel_arcade.STARTERS:
            self.assertIsNone(server.arcade_words_bad(s["code"]), s["key"])

    def test_scores_and_picture_names(self):
        table = []
        pixel_arcade.score_add(table, "a", "A", 5, False)
        pixel_arcade.score_add(table, "b", "B", 9, False)
        self.assertEqual([r["name"] for r in table], ["B", "A"])
        self.assertTrue(pixel_arcade.low_wins("x = 1\nLOW_SCORE_WINS = True\n"))
        self.assertFalse(pixel_arcade.low_wins("# LOW_SCORE_WINS = True\n"))



class FirstGameSteps(unittest.TestCase):
    """📘 First game, step by step: the page shows the first step whose checks don't all match."""

    def step_at(self, code):
        import re
        for i, st in enumerate(pixel_arcade.STEPS):
            if not all(re.search(c, code, re.M) for c in st["checks"]):
                return i
        return len(pixel_arcade.STEPS)

    def test_it_is_the_first_starter_and_starts_at_step_one(self):
        self.assertEqual(pixel_arcade.STARTERS[0]["key"], "steps")
        self.assertTrue(pixel_arcade.STEPS_START.startswith(pixel_arcade.STEPS_MARK))
        self.assertEqual(self.step_at(pixel_arcade.STEPS_START), 0)

    def test_each_step_done_moves_on_to_the_next(self):
        for i, st in enumerate(pixel_arcade.STEPS):
            self.assertEqual(self.step_at(st["full"]), i + 1, st["title"])
            self.assertTrue(st["full"].startswith(pixel_arcade.STEPS_MARK))

    def test_the_lines_to_type_are_in_the_step_done(self):
        for st in pixel_arcade.STEPS:
            for part in st["parts"]:
                self.assertIn(part["lines"], st["full"], st["title"])

    def test_every_line_to_type_says_what_it_does(self):
        for st in pixel_arcade.STEPS:
            self.assertTrue(st["why"], st["title"])
            for part in st["parts"]:
                self.assertEqual(len(part["lines"].split("\n")), len(part["says"]), part["lines"])
                self.assertTrue(all(part["says"]), part["lines"])

    def test_each_part_points_at_a_line_in_the_code_before_it(self):
        import re
        # the code a kid has when the step shows: the step before's whole program
        before = [pixel_arcade.STEPS_START] + [st["full"] for st in pixel_arcade.STEPS]
        for i, st in enumerate(pixel_arcade.STEPS):
            lines = before[i].split("\n")
            for part in st["parts"]:
                how, what = part["at"].split(":", 1)
                self.assertIn(how, ("on", "above", "after", "end"), part["at"])
                pat = rf"^def {what}\b" if how == "end" else what
                self.assertTrue(any(re.search(pat, l) for l in lines), (st["title"], part["at"]))

    def test_step_one_accepts_the_long_way_to_move(self):
        full = pixel_arcade.STEPS[0]["full"]
        good = full.replace("x -= 6", "x = x - 6").replace("x += 6", "x = x + 6")
        self.assertEqual(self.step_at(good), 1)
        no_minus = full.replace("x -= 6", "x = x * 6").replace("x += 6", "x = x + 6")
        self.assertEqual(self.step_at(no_minus), 0)
        no_plus = full.replace("x -= 6", "x = x - 6").replace("x += 6", "x = x * 6")
        self.assertEqual(self.step_at(no_plus), 0)

    def test_step_two_accepts_extra_spaces_and_a_space_before_circle(self):
        full = pixel_arcade.STEPS[1]["full"]
        good = full.replace("import random", "import  random").replace("circle(star_x", "circle (star_x")
        self.assertEqual(self.step_at(good), 2)
        no_import = full.replace("import random", "import randoms")
        self.assertEqual(self.step_at(no_import), 1)
        no_circle = full.replace("circle(star_x, star_y", "circle (star_x, star_z")
        self.assertEqual(self.step_at(no_circle), 1)

    def test_step_three_accepts_the_long_way_to_add_to_star_y(self):
        full = pixel_arcade.STEPS[2]["full"]
        good = full.replace("    star_y += 4", "    star_y = star_y + 4")
        self.assertEqual(self.step_at(good), 3)
        wrong = full.replace("    star_y += 4", "    star_y = star_y * 4")
        self.assertEqual(self.step_at(wrong), 2)

    def test_step_four_accepts_a_different_starting_score(self):
        full = pixel_arcade.STEPS[3]["full"]
        self.assertEqual(self.step_at(full.replace("score = 0", "score = 5", 1)), 4)
        self.assertEqual(self.step_at(full.replace("score = 0", 'score = "five"', 1)), 3)

    def test_step_four_accepts_a_space_before_the_text_call(self):
        full = pixel_arcade.STEPS[3]["full"]
        self.assertEqual(self.step_at(full.replace('text(f"Score', 'text (f"Score')), 4)
        self.assertEqual(self.step_at(full.replace('text(f"Score', 'label(f"Score')), 3)

    def test_step_five_accepts_a_space_after_distance(self):
        full = pixel_arcade.STEPS[4]["full"]
        self.assertEqual(self.step_at(full.replace("distance(x", "distance (x")), 5)
        self.assertEqual(self.step_at(full.replace("distance(x", "near(x")), 4)

    def test_step_five_accepts_the_long_way_to_add_to_score(self):
        full = pixel_arcade.STEPS[4]["full"]
        self.assertEqual(self.step_at(full.replace("score += 1", "score = score + 1")), 5)
        self.assertEqual(self.step_at(full.replace("score += 1", "score = score * 1")), 4)

    def test_step_six_accepts_a_space_before_the_game_over_call(self):
        full = pixel_arcade.STEPS[5]["full"]
        self.assertEqual(self.step_at(full.replace("game_over(score)", "game_over (score)")), 6)
        self.assertEqual(self.step_at(full.replace("game_over(score)", "finish(score)")), 5)

    def test_every_step_runs_in_the_kit(self):
        for st in [{"full": pixel_arcade.STEPS_START, "title": "start"}] + pixel_arcade.STEPS:
            out = kit_play(st["full"], """
            for i in range(120):
                tick(["left"] if i % 30 < 15 else ["right"])
            say("OK")
            """)
            self.assertIn("OK", out, st["title"] + out)

    def test_the_finished_game_scores_and_ends(self):
        out = kit_play(pixel_arcade.STEPS[-1]["full"], """
        caught = 0
        for i in range(2000):
            sx = ns["star_x"]
            r = tick(["left"] if ns["x"] + 32 > sx + 4 else ["right"] if ns["x"] + 32 < sx - 4 else [])
            if r["over"]:
                break
        say("score", ns["score"] > 3)
        for i in range(400):
            r = tick()
            if r["over"]:
                say("over", r["over"]["score"])
                break
        """)
        self.assertIn("score True", out)
        self.assertIn("over", out)

    def test_the_server_sends_the_steps(self):
        import json
        json.dumps(pixel_arcade.STEPS)      # the page gets them as JSON
        for st in pixel_arcade.STEPS:
            self.assertLessEqual(len(st["do"]), 70, st["title"])


class KitKeepsInts(unittest.TestCase):
    def test_an_actor_keeps_int_positions_for_grid_lookups(self):
        out = kit_play("a = Actor(None, 64, 32, size=32)\ngrid = [[0] * 10 for _ in range(10)]\ndef update():\n    grid[a.y // 32][a.x // 32] = 1\ndef draw():\n    a.draw()\n", """
        tick(); say("types", type(ns["a"].x).__name__, type(ns["a"].w).__name__)
        """)
        self.assertIn("types int int", out)


class ChangeItMissions(Base):
    """🎯 Each starter (but 📘 and 🆕) has 3 missions. One must be done before the game can be posted."""

    def test_every_starter_but_steps_and_blank_has_three(self):
        keys = {s["key"] for s in pixel_arcade.STARTERS} - {"steps", "blank"}
        self.assertEqual(set(pixel_arcade.MISSIONS), keys)
        for k, ms in pixel_arcade.MISSIONS.items():
            self.assertEqual(len(ms), 3, k)

    def test_the_starter_does_none_and_each_sample_does_its_own(self):
        for k, ms in pixel_arcade.MISSIONS.items():
            start = pixel_arcade.STARTER_BY_KEY[k]["code"]
            self.assertEqual(pixel_arcade.missions_done(start, k), 0, k)
            for m in ms:
                sample = pixel_arcade.mission_sample(k, m)
                self.assertNotEqual(sample, start, (k, m["title"]))
                self.assertTrue(pixel_arcade.checks_pass(sample, m["checks"]), (k, m["title"]))
                for part in m["parts"]:
                    self.assertEqual(len(part["lines"].split("\n")), len(part["says"]), (k, m["title"]))
                    for line in part["lines"].split("\n"):
                        self.assertIn(line, sample, (k, m["title"]))

    def test_each_part_points_at_a_line_in_the_starter(self):
        import re
        for k, ms in pixel_arcade.MISSIONS.items():
            start = pixel_arcade.STARTER_BY_KEY[k]["code"]
            for m in ms:
                for part in m["parts"]:
                    how, what = part["at"].split(":", 1)
                    self.assertIn(how, ("on", "above", "after", "end"))
                    self.assertTrue(re.search(rf"^def {what}\b" if how == "end" else what, start, re.M), (k, part["at"]))

    def test_every_sample_plays_in_the_kit(self):
        for k, ms in pixel_arcade.MISSIONS.items():
            for m in ms:
                out = kit_play(pixel_arcade.mission_sample(k, m), """
                for i in range(120):
                    tick(["left", "space"] if i % 30 < 15 else ["right", "up"], ["space"] if i % 10 == 0 else [])
                say("OK")
                """)
                self.assertIn("OK", out, (k, m["title"], out[-400:]))

    def test_a_check_with_bang_must_not_match(self):
        self.assertTrue(pixel_arcade.checks_pass("a = 2\n", [r"^a =", "!^a = 1$"]))
        self.assertFalse(pixel_arcade.checks_pass("a = 1\n", [r"^a =", "!^a = 1$"]))

    def test_any_new_number_counts_not_only_the_sample(self):
        code = pixel_arcade.SNAKE.replace("if wait < 4:", "if wait < 3:")
        self.assertEqual(pixel_arcade.missions_done(code, "snake"), 1)

    def test_one_mission_unlocks_post(self):
        gid = self.do(self.leo, "new", starter="snake")["gid"]
        self.assertEqual(self.do(self.leo, "save", gid=gid, title="Fast snake",
                                 code=pixel_arcade.SNAKE.replace("if wait < 4:", "if wait < 2:")).get("ok"), True)
        self.assertTrue(self.do(self.leo, "post", gid=gid).get("ok"))

    def test_a_game_rewritten_into_something_else_needs_no_mission(self):
        self.assertTrue(pixel_arcade.needs_mission(pixel_arcade.SNAKE + "\nx = 1\n", "snake"))
        gid = self.do(self.leo, "new", starter="snake")["gid"]
        self.do(self.leo, "save", gid=gid, title="Mine", code="def update():\n    pass\n\ndef draw():\n    clear(\"pink\")\n")
        self.assertTrue(self.do(self.leo, "post", gid=gid).get("ok"))

    def test_the_page_gets_missions_without_samples(self):
        import json
        view = json.dumps(pixel_arcade.MISSIONS_VIEW)
        self.assertNotIn('"sample"', view)
        self.assertIn("Faster snake", view)

    def test_a_new_game_remembers_its_starter(self):
        out = self.do(self.leo, "new", starter="maze")
        self.assertEqual(next(g for g in out["mine"] if g["gid"] == out["gid"])["starter"], "maze")
        out = self.do(self.leo, "new", starter="blank")
        self.assertIsNone(next(g for g in out["mine"] if g["gid"] == out["gid"])["starter"])


class IdeaHelper(Base):
    """💭 A kid types a game idea and gets a plan from DeepSeek (faked here: no internet in tests)."""

    PLAN = {"ok": True, "title": "Fish Catch", "say": "A great first game!", "steps": [
        {"title": "Move the cat", "do": "Move your pal with the arrow keys.", "why": "update() runs 30 times a second.",
         "kit": ["sprite", "keys", "teleport"], "example": "if keys.right:\n    hero_x += 5"},
        {"title": "A falling fish", "do": "Make a fish fall.", "why": "Bigger y is lower.", "kit": ["circle"], "example": "fish_y += 3"},
        {"title": "Catch it", "do": "Score when you touch it.", "why": "distance() says how close.", "kit": ["distance"],
         "example": "this is not python at all"},
        {"title": "Game over", "do": "End when one gets past.", "why": "game_over() ends it.", "kit": ["game_over"],
         "example": "a = 1\nb = 2\nc = 3\nd = 4"}]}

    def setUp(self):
        super().setUp()
        for target, value in ((server.arcade_ai, "key"), ):
            k = patch.object(server.arcade_ai, "key", return_value="test-key")
            k.start(); self.addCleanup(k.stop)
        was = dict(server.pixel_class)
        self.addCleanup(lambda: (server.pixel_class.clear(), server.pixel_class.update(was)))
        server.pixel_class["arcade_ideas_on"] = True
        self.posted()                       # the helper unlocks after a first posted game
        self.asked = []

    check_ok = True              # what the 🛡️ second look says (True, False, or an exception)

    def ai(self, *replies):
        replies = list(replies)
        self.checked = []
        def ask(system, user):
            if system == server.arcade_ai.CHECK_SYSTEM:
                self.checked.append(user)
                if isinstance(self.check_ok, Exception):
                    raise self.check_ok
                return {"ok": self.check_ok}
            self.asked.append((system, user))
            r = replies.pop(0) if replies else self.PLAN
            if isinstance(r, Exception):
                raise r
            return r
        p = patch.object(server.arcade_ai, "ask", side_effect=ask)
        p.start(); self.addCleanup(p.stop)

    def idea(self, text="A cat that catches falling fish", p=None):
        return server.pixel_post("/pixel/arcade/ai", {"id": (p or self.leo)["id"], "action": "idea", "text": text})

    def test_an_idea_makes_a_new_game_with_the_plan_checked(self):
        self.ai()
        out = self.idea()
        self.assertTrue(out.get("ok"), out)
        g = next(g for g in out["mine"] if g["gid"] == out["gid"])
        self.assertEqual(g["title"], "Fish Catch")
        self.assertEqual(g["code"], pixel_arcade.clean_code(server.arcade_ai.START))
        self.assertNotIn("keys", g["code"])                                   # step 1 is theirs to write
        plan = g["plan"]
        self.assertEqual((plan["idea"], plan["at"], len(plan["steps"])), ("A cat that catches falling fish", 0, 4))
        self.assertEqual(plan["steps"][0]["kit"], ["sprite", "keys"])            # a made-up kit name is dropped
        self.assertEqual(plan["steps"][2]["example"], "")                        # an example that isn't Python is dropped
        self.assertEqual(plan["steps"][3]["example"], "")                        # so is one longer than 3 lines
        self.assertEqual(plan["steps"][0]["example"], "if keys.right:\n    hero_x += 5")

    def test_only_the_idea_is_sent_no_names(self):
        self.ai()
        self.idea("Leo's frog hops over cars")
        system, user = self.asked[0]
        self.assertEqual(user, "The student's game idea: Leo's frog hops over cars")
        self.assertNotIn("id-Leo", system + user)

    def test_a_not_ok_idea_gets_a_kinder_one_and_no_game(self):
        self.ai({"ok": False, "say": "How about a knight who saves dragon eggs?", "steps": []})
        games = len(server.arcade_of(server.pixel_entry(self.leo))["games"])
        out = self.idea("something not ok")
        self.assertEqual(out.get("kinder"), "How about a knight who saves dragon eggs?")
        self.assertEqual(len(server.arcade_of(server.pixel_entry(self.leo))["games"]), games)

    def test_a_bad_reply_is_asked_again_then_gives_up_kindly(self):
        self.ai({"nonsense": 1}, self.PLAN)
        self.assertTrue(self.idea().get("ok"))
        self.ai({"nonsense": 1}, {"steps": "no"})
        out = self.idea()
        self.assertIn("didn't answer", out["error"])

    def test_no_internet_says_so_and_doesnt_use_up_an_idea(self):
        self.ai(server.arcade_ai.Unavailable("URLError"))
        self.assertIn("didn't answer", self.idea()["error"])
        self.assertEqual(server.arcade_ai_day(server.arcade_of(server.pixel_entry(self.leo)))["ideas"], 0)

    def test_five_ideas_a_day(self):
        self.ai()
        for i in range(5):
            self.assertTrue(self.idea(f"idea number {i}").get("ok"))
        self.assertIn("5 ideas today", self.idea()["error"])

    def test_off_locked_rude_or_empty_ideas_are_turned_away_before_asking(self):
        self.ai()
        self.assertIn("Tell me a bit more", self.idea("hi")["error"])
        self.assertIn("aren't OK", self.idea("a game about a stupid idiot")["error"])
        server.arcade_of(server.pixel_entry(self.mia))["let_in"] = True
        self.assertIn("Post a game first", self.idea(p=self.mia)["error"])
        server.pixel_class["arcade_ideas_on"] = False
        self.assertIn("off right now", self.idea()["error"])
        self.assertEqual(self.asked, [])

    def test_an_empty_planned_game_cannot_be_posted(self):
        self.ai()
        gid = self.idea()["gid"]
        self.assertIn("still empty", self.do(self.leo, "post", gid=gid)["error"])

    def test_school_topics_only_not_ok_themes_never_leave_the_classroom(self):
        self.ai()
        for idea in ("a zombie game where you kill zombies", "a horror game with jump scares", "a game with guns",
                     "my crush likes me", "lots of blood everywhere"):
            out = self.idea(idea)
            self.assertEqual(out.get("kinder"), server.arcade_ai.REDIRECT, idea)
        self.assertEqual(self.asked, [])
        ideas = server.pixel_teacher({"action": "arcade_ideas_list"})["ideas"]
        self.assertTrue(all(i["stopped"] for i in ideas[:5]))           # the teacher sees what was typed

    def test_personal_details_are_never_sent(self):
        self.ai()
        for idea in ("call me on 555-123-4567", "I live at 12 Oak Street", "email me at a@b.com"):
            self.assertEqual(self.idea(idea)["error"], server.arcade_ai.PRIVATE)
        self.assertEqual(self.asked, [])

    def test_every_plan_gets_a_second_look_before_a_kid_sees_it(self):
        self.ai()
        self.assertTrue(self.idea().get("ok"))
        self.assertIn("Move the cat", self.checked[0])

    def test_a_plan_the_second_look_turns_down_is_never_shown(self):
        self.check_ok = False
        self.ai()
        games = len(server.arcade_of(server.pixel_entry(self.leo))["games"])
        self.assertIn("didn't answer", self.idea()["error"])
        self.assertEqual(len(server.arcade_of(server.pixel_entry(self.leo))["games"]), games)

    def test_no_second_look_means_no_plan(self):
        self.check_ok = server.arcade_ai.Unavailable("timeout")
        self.ai()
        self.assertIn("didn't answer", self.idea()["error"])

    def test_a_plan_with_a_not_ok_word_is_never_shown_even_if_the_check_says_yes(self):
        bad = dict(self.PLAN, say="A game with a gun in it!")
        self.ai(bad, bad)
        self.assertIn("didn't answer", self.idea()["error"])

    def test_a_kinder_idea_that_fails_the_second_look_is_swapped_for_ours(self):
        self.check_ok = False
        self.ai({"ok": False, "say": "How about a scary haunted house?", "steps": []})
        self.assertEqual(self.idea("something odd")["kinder"], server.arcade_ai.REDIRECT)

    def test_a_hint_that_fails_the_second_look_is_never_shown(self):
        self.ai(self.PLAN, {"hint": "Try this.", "line": None, "example": ""}, {"hint": "Try that.", "line": None, "example": ""})
        gid = self.idea()["gid"]
        self.check_ok = False
        out = server.pixel_post("/pixel/arcade/ai", {"id": "id-Leo", "action": "stuck", "gid": gid})
        self.assertIn("didn't answer", out["error"])

    def test_the_kid_moves_through_the_steps(self):
        self.ai()
        gid = self.idea()["gid"]
        out = self.do(self.leo, "plan_step", gid=gid, at=1)
        self.assertEqual(out["plan"]["at"], 1)
        self.assertEqual(self.do(self.leo, "plan_step", gid=gid, at=99)["plan"]["at"], 1)   # out of range: unchanged

    def test_im_stuck_sends_the_step_and_code_and_returns_one_hint(self):
        self.ai(self.PLAN, {"hint": "Put global fish_y at the top of update().", "line": 7, "example": ""})
        gid = self.idea()["gid"]
        self.do(self.leo, "save", gid=gid, code="x = 1\ndef update():\n    fish_y += 3\n")
        out = server.pixel_post("/pixel/arcade/ai", {"id": "id-Leo", "action": "stuck", "gid": gid, "error": "UnboundLocalError"})
        self.assertEqual(out["hint"], "Put global fish_y at the top of update().")
        self.assertIsNone(out["line"])                       # line 7 doesn't exist in 3 lines of code
        system, user = self.asked[-1]
        self.assertIn("  3|     fish_y += 3", user)
        self.assertIn("Move the cat", user)
        self.assertIn("UnboundLocalError", user)

    def test_the_lock_is_free_while_deepseek_thinks(self):
        seen = []
        def ask(system, user):
            seen.append(server.lock.locked())
            return self.PLAN
        p = patch.object(server.arcade_ai, "ask", side_effect=ask); p.start(); self.addCleanup(p.stop)
        self.assertTrue(self.idea().get("ok"))
        self.assertEqual(seen, [False, False])            # the plan, then its 🛡️ second look

    def test_the_teacher_sees_every_idea(self):
        self.ai()
        self.idea("A frog that hops over cars")
        out = server.pixel_teacher({"action": "arcade_ideas_list"})
        self.assertEqual(out["ideas"][0]["idea"], "A frog that hops over cars")
        self.assertEqual(out["ideas"][0]["name"], server.hang_name(self.leo))


class IdeaHelperCall(unittest.TestCase):
    """The real HTTP call, against tools/fake_deepseek.py on a spare port."""

    def test_a_plan_comes_back_through_http_with_the_key(self):
        import os
        import socket
        import subprocess
        import sys
        import tempfile
        import time
        here = os.path.dirname(os.path.abspath(__file__))
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0)); port = sk.getsockname()[1]
        log = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False).name
        proc = subprocess.Popen([sys.executable, os.path.join(here, "tools", "fake_deepseek.py"), "--port", str(port), "--log", log])
        self.addCleanup(lambda: (proc.kill(), proc.wait()))
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close(); break
            except OSError:
                time.sleep(0.1)
        env = patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-key", "PIXEL_AI_URL": f"http://127.0.0.1:{port}/chat/completions"})
        env.start(); self.addCleanup(env.stop)
        out = server.arcade_ai.plan("A cat that catches falling fish")
        self.assertEqual(out["title"], "Fish Catch")
        self.assertFalse(server.arcade_ai.plan("lots of blood")["ok"])
        self.assertTrue(server.arcade_ai.school_safe("a cat catching fish"))
        self.assertFalse(server.arcade_ai.school_safe("something unsafe"))
        import json
        sent = json.loads(open(log).readline())
        self.assertEqual(sent["model"], "deepseek-chat")
        self.assertEqual(sent["messages"][1]["content"], "The student's game idea: A cat that catches falling fish")


class PostOnlyChanged(Base):
    """Posting a starter (or a classmate's game) with nothing changed is turned away."""

    def test_an_unchanged_starter_cannot_be_posted(self):
        gid = self.do(self.leo, "new", starter="pong")["gid"]
        self.do(self.leo, "save", gid=gid, title="My Pong")
        out = self.do(self.leo, "post", gid=gid)
        self.assertIn("Finish one 🎯 mission first", out.get("error", ""))

    def test_an_unchanged_empty_game_cannot_be_posted(self):
        gid = self.do(self.leo, "new", starter="blank")["gid"]
        self.do(self.leo, "save", gid=gid, title="My game")
        out = self.do(self.leo, "post", gid=gid)
        self.assertIn("Change something first: it's still the Empty game starter", out.get("error", ""))

    def test_only_notes_or_spaces_changed_still_counts_as_unchanged(self):
        code = "# my game!\n" + pixel_arcade.PONG.replace("\n\n", "\n\n\n") + "   \n"
        self.assertEqual(pixel_arcade.unchanged_from(code, []), "the Pong starter")

    def test_one_number_changed_is_enough(self):
        code = pixel_arcade.PONG.replace("PADDLE, BALL = 40, 18", "PADDLE, BALL = 60, 18")
        self.assertIsNone(pixel_arcade.unchanged_from(code, []))
        gid = self.do(self.leo, "new", starter="pong")["gid"]
        self.do(self.leo, "save", gid=gid, title="My Pong", code=code)
        self.assertTrue(self.do(self.leo, "post", gid=gid).get("ok"))

    def test_the_step_by_step_game_can_be_posted_as_it_is(self):
        gid = self.do(self.leo, "new", starter="steps")["gid"]
        self.do(self.leo, "save", gid=gid, title="Star Catch", code=pixel_arcade.STEPS[-1]["full"])
        self.assertTrue(self.do(self.leo, "post", gid=gid).get("ok"))

    def test_two_students_can_both_post_the_step_by_step_game(self):
        server.arcade_of(server.pixel_entry(self.mia))["let_in"] = True
        for p in (self.leo, self.mia):
            gid = self.do(p, "new", starter="steps")["gid"]
            self.do(p, "save", gid=gid, title="Star Catch", code=pixel_arcade.STEPS[-1]["full"])
            self.assertTrue(self.do(p, "post", gid=gid).get("ok"), p["name"])

    def test_an_unchanged_remix_of_a_classmate_cannot_be_posted(self):
        server.arcade_of(server.pixel_entry(self.mia))["let_in"] = True
        self.posted(title="Rocks")
        theirs = next(g for g in server.arcade_view(self.mia)["class"] if g["title"] == "Rocks")
        if not server.arcade_view(self.mia)["open"]:
            self.skipTest("Mia can't make games in this setup")
        gid = self.do(self.mia, "new", remix=theirs["gid"])["gid"]
        self.do(self.mia, "save", gid=gid, title="Rocks two")
        out = self.do(self.mia, "post", gid=gid)
        self.assertIn("Change something first: it's still Rocks by", out.get("error", ""))


if __name__ == "__main__":
    unittest.main()
