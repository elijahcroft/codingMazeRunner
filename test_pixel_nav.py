"""🗺️ Getting around the Hang out: the corner says where you are, 🗺️ Map opens a big map of every
place (and home and island), and the buttons under the picture come in three groups.
The browser behaviour was checked by hand (Dec 8, 1366x768 and 1024x600); this keeps the pieces from going missing."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class HangoutNav(unittest.TestCase):
    html = (HERE / "pixel.html").read_text(encoding="utf-8")
    room = (HERE / "pixel_room.js").read_text(encoding="utf-8")

    def test_the_big_map_sits_over_the_picture(self):
        host = self.html[self.html.index('id="roomHost"'):self.html.index('id="roomTabs"')]
        self.assertIn('<div id="bigMap" role="dialog"', host)

    def test_the_tabs_come_in_three_groups_with_places_together(self):
        tabs = self.html[self.html.index('id="roomTabs"'):self.html.index('id="soonTab"')]
        groups = [re.findall(r'data-pane="(\w+)"', g) for g in tabs.split('class="tab-split"')]
        self.assertEqual(groups, [["games", "do", "say", "party"], ["home", "island"],
                                  ["me", "shop", "pets", "art", "make", "unlock"]])

    def test_every_way_in_opens_the_big_map(self):
        self.assertIn('if (b.dataset.mmMap) { openBigMap(); return; }', self.room)      # 🗺️ Map in the corner
        self.assertNotIn('data-pane="place"', self.html)      # no 🗺️ Go to tab: the corner Map is the one way in (Dec 8)
        self.assertIn('if (where === "map") { openBigMap(); return; }', self.room)       # ✨ the news card's Show me

    def test_a_card_goes_there_and_the_market_is_one_place(self):
        self.assertIn('tap("go", {name: d.bmGo})', self.room)
        self.assertIn('return n === "street" ? "market" : n;', self.room)
        self.assertIn('if (d.bmHome) { if (!myHome()) goHome("mine"); return; }', self.room)
        self.assertIn('if (d.bmIsle) { if (!myIsland()) goIsland({}); return; }', self.room)

    def test_wasd_walks_like_the_arrows_but_not_while_typing_or_painting(self):
        self.assertIn('a: "left", d: "right", w: "up", s: "down"', self.room)
        self.assertIn('e.target.matches("input, textarea, select, [contenteditable]")', self.room)
        self.assertIn('document.querySelector(".sheet:not([hidden])") || studioIsOpen()', self.room)

    def test_the_side_panel_is_title_and_coins_then_buttons_then_coding(self):
        side = self.html[self.html.index('<section class="hang-side">'):self.html.index('id="hangNews"')]
        order = [side.index(x) for x in ('class="side-head"', 'id="paneTitle"', 'id="coinBar"', 'id="roomButtons"', 'class="side-code"', 'id="nextMission"', 'id="myMove"')]
        self.assertEqual(order, sorted(order))
        self.assertIn(".room-buttons { flex: 1; min-height: 0; overflow: hidden auto; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));", self.html)

    def test_home_and_island_tabs_take_you_there(self):
        self.assertIn('if (b && b.dataset.pane === "home" && !b.classList.contains("soon-tab") && !shutLeft("home") && !atHome()) { freshTabs(null, "home"); goHome("mine"); return; }', self.room)
        self.assertIn('if (b && b.dataset.pane === "island" && !b.classList.contains("soon-tab") && !shutLeft("island") && !onIsland()) { freshTabs(null, "island"); goIsland({}); return; }', self.room)
        self.assertNotIn('Go to my island<small>Your house stands on it!</small>', self.room)     # the Home page no longer sends you to the island

    def test_back_outside_the_side_panel_goes_back_to_do(self):
        self.assertIn('if (wasInside && ["home", "island"].includes(roomPane)) { roomPane = "do"; buildRoomButtons(); }', self.room)

    def test_the_big_map_has_friends_on_it(self):
        self.assertNotIn('roomPane === "place"', self.room)
        self.assertIn('data-bm-friend="${m.seat}"', self.room)
        self.assertIn('if (d.bmFriend) { tap("go", {seat: +d.bmFriend})', self.room)


if __name__ == "__main__":
    unittest.main()
