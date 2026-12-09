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
        self.assertIn(".bar.tighter #starCount .stars-part { display: none; }", self.html)     # still too wide: coins only, never "🪙 …"
        self.assertIn('bar.classList.toggle("tighter", bar.scrollWidth > bar.clientWidth + 1)', self.page)
        self.assertIn('const c = to.querySelector(".star-coins"); if (c) c.textContent = value;', self.joy)


class OneWayToCode(unittest.TestCase):
    html = (HERE / "pixel.html").read_text(encoding="utf-8")

    def test_pip_waits_while_next_mission_shows_unless_he_has_a_quiz(self):
        self.assertIn('.hang-view:has(#nextMission:not([hidden])) #pipQuest:not(:has(#pipQuiz:not([hidden]))) { display: none; }', self.html)
        self.assertIn("@media (min-height: 651px) { .hang-view:has(#nextMission", self.html)     # short screens hide the button: Pip stays


class ShorterLists(unittest.TestCase):
    quest = (HERE / "pixel_quest.js").read_text(encoding="utf-8")
    room = (HERE / "pixel_room.js").read_text(encoding="utf-8")

    def test_do_shows_two_rows_of_magic_then_all(self):
        self.assertIn("const MAGIC_SHOWN = 7;", self.quest)
        self.assertIn("const keys = recent.concat(won.reverse().filter(k => !recent.includes(k)));", self.quest)
        self.assertIn('data-magic-all="1">${allMagic ? "▲ Fewer" : `✨ All my magic (${keys.length})`}', self.quest)

    def test_me_shows_the_title_you_wear_and_change_opens_the_rest(self):
        self.assertIn("if (!allTitles && n) return head;", self.quest)
        self.assertIn("else if (t) { allTitles = false; wearTitle(t.dataset.title); }", self.quest)

    def test_shop_says_how_many_you_have_with_a_tick(self):
        self.assertIn("`🪙 ${item.price}${have ? ` · ✔ ${have}` : \"\"}`", self.room)
        self.assertNotIn("you have ${have} of", self.room)

    def test_todays_jobs_fold_to_one_line(self):
        self.assertIn("let jobsOpen = false;", self.room)
        self.assertIn('if (!jobsOpen) return `<div class="jobs folded">${head}</div>`;', self.room)
        self.assertIn('if (e.target.closest("[data-jobs-open]")) { jobsOpen = !jobsOpen; buildRoomButtons(); return; }', self.room)


if __name__ == "__main__":
    unittest.main()
