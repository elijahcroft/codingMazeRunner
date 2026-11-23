"""🔮 Pip's Quiz "which line has the bug?": the right line is the one with the bug (night 6, Nov 23)."""
import unittest

import pixel


class QuizBugLines(unittest.TestCase):
    def test_the_bug_line_is_the_one_with_the_bug(self):
        self.assertEqual(pixel.quiz_bug_lines("v2"), [1])           # range(4), not  jumps = 7  which Pip meant
        self.assertEqual(pixel.quiz_bug_lines("s1"), [1])           # points = 0 inside the loop, not the for line
        self.assertEqual(pixel.quiz_bug_lines("a3"), [0, 2])        # both numbers are wrong
        self.assertEqual(pixel.quiz_bug_lines("w1"), [4, 5])        # both calls lack ( )

    def test_every_bug_quiz_has_one_bug_line_unless_two_lines_are_broken(self):
        for key in pixel.FIXES:
            with self.subTest(level=key):
                self.assertIn(len(pixel.quiz_bug_lines(key)), (0, 1) if key not in ("a3", "w1") else (2,))


if __name__ == "__main__":
    unittest.main()
