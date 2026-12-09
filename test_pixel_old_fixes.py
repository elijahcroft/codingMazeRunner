"""Small fixes found in old worktrees that were never merged (Dec 8 merge-old pass).
The browser behaviour was checked by hand (Dec 8, 1024x600 and 1366x768); this keeps them from going missing."""
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class OldFixes(unittest.TestCase):
    room = (HERE / "pixel_room.js").read_text(encoding="utf-8")
    hang = (HERE / "pixel_hangout.js").read_text(encoding="utf-8")
    games = (HERE / "pixel_games.js").read_text(encoding="utf-8")
    cake_js = (HERE / "cake_page.js").read_text(encoding="utf-8")
    cake_html = (HERE / "cake.html").read_text(encoding="utf-8")

    def test_a_title_sign_moves_out_from_under_the_place_bar(self):
        # 🛍️ MARKET STREET was half under 📍 Market Street 🗺️ Map at 1024x600 (from pq-island-polish, Dec 2)
        self.assertIn("roomStage.state.topBar = box.hidden || !bar.width ? null :", self.room)
        self.assertIn("if (!bar || x - wide / 2 > bar.right + 2 || t[2] > bar.bottom) { sign(g, x, t[1], t[2], t[3]); return; }", self.hang)
        self.assertIn("if (bar.right + wide + 8 < W) sign(g, bar.right + 4 + wide / 2, t[1], t[2], t[3]);", self.hang)

    def test_the_down_stairs_sign_can_be_clicked(self):
        # the ⬇️ sign is drawn at ROOM_FLOOR - 26, so the stairs take clicks from there (from pq-pixel-ds-worldhunt, Nov 18)
        self.assertIn("sign(g, dx, `⬇️ ${down.name}`, ROOM_FLOOR - 26, 6)", self.hang)
        self.assertIn('&& y > ROOM_FLOOR - 30 && y < ROOM_FLOOR + 22) return "down";', self.hang)

    def test_hide_and_seek_reach_uses_the_real_ground_depth(self):
        # the ground grew from 42 to 66 deep; a hard-coded 42 made far-back covers easier to reach than front ones
        self.assertIn("(mine.y - cover.y) * PalStage.GROUND_DEEP) > 12", self.games)
        self.assertNotIn("(mine.y - cover.y) * 42)", self.games)


    def test_a_friends_home_page_still_takes_you_home(self):
        # Dec 8: 🏠 Home goes straight home from outside, but in a friend's home it opens their page (the ❤️),
        # so that page needs its own way home (e2e_openhouse caught it after the merge)
        self.assertIn('`${(!home || !home.mine) && !shutLeft("home") ? `<button class="wide" data-home="mine"><span>🏠</span>Go to my home</button>` : ""}`', self.room)
        self.assertIn('`${home ? `<button class="wide" data-home="out"><span>🚪</span>Go back outside</button>` : ""}`', self.room)


    def test_the_bake_level_row_shows_there_is_more_and_scrolls_with_the_wheel(self):
        # Dec 8: at 1024 the 🎂 row stopped at "3c 🍬" with no scrollbar: Patterns, Recipes and the Bake-Off were out of sight
        self.assertIn('r.classList.toggle("more-right", r.scrollLeft + r.clientWidth < r.scrollWidth - 2);', self.cake_js)
        self.assertIn('$("route").addEventListener("wheel", e => {', self.cake_js)
        self.assertIn(".route.more-right { mask-image:", self.cake_html)


if __name__ == "__main__":
    unittest.main()
