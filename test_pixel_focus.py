"""🔕 Focus (item 34): on the Code screen, news a kid didn't cause waits until they leave Code.
The browser behaviour was checked by hand (Dec 8); this keeps the pieces from going missing."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).parent


class Focus(unittest.TestCase):
    page = (HERE / "pixel_page.js").read_text(encoding="utf-8")

    def test_the_switch_is_on_the_code_screen(self):
        self.assertRegex((HERE / "pixel.html").read_text(encoding="utf-8"), r'class="btn stage-only" id="focus"')

    def test_toasts_and_friend_asks_wait_and_come_back_off_code(self):
        self.assertIn("if (!now && focusHolding())", self.page)
        self.assertIn("if (focusHolding()) { focusAsk = ask; return; }", self.page)
        self.assertIn('if (name !== "stage") focusRelease();', self.page)

    def test_the_teachers_messages_never_go_through_the_hold(self):
        joy = (HERE / "pixel_joy.js").read_text(encoding="utf-8")
        note = re.search(r"function teacherNote\(.*?\n  }", joy, re.S)
        self.assertIsNotNone(note)
        self.assertNotIn("flashToast(", note.group(0))          # 📣 its own card, never a toast that could wait


if __name__ == "__main__":
    unittest.main()
