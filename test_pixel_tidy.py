"""🧹 Less clutter (Dec 8): the top bar always fits, one way back to coding in the Hang out, and shorter
lists in the side panel. The browser behaviour was checked by hand at 1024 to 1920 wide; this keeps the pieces
from going missing."""
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class TopBarFits(unittest.TestCase):
    html = (HERE / "pixel.html").read_text(encoding="utf-8")
    page = (HERE / "pixel_page.js").read_text(encoding="utf-8")
    joy = (HERE / "pixel_joy.js").read_text(encoding="utf-8")

    def test_the_bar_measures_itself_and_goes_icons_only(self):
        self.assertIn('bar.classList.toggle("tight", bar.scrollWidth > bar.clientWidth + 1);', self.page)
        self.assertIn("new ResizeObserver(() => fitBar())", self.page)
        self.assertIn(".bar.tight :is(#mute, #ejPowers, #calm, #openGallery, #focus, #palPick, #logOut, #tabBake) .w", self.html)

    def test_the_count_drops_the_extras_first_and_coins_still_count_up(self):
        self.assertIn('<span class="of-all"> of ${S.max_stars}</span>', self.page)
        self.assertIn(".bar.tight #starCount .of-all, .bar.tight #starCount .gems { display: none; }", self.html)
        self.assertIn('const c = to.querySelector(".star-coins"); if (c) c.textContent = value;', self.joy)


if __name__ == "__main__":
    unittest.main()
