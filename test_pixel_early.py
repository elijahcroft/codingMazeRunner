"""What a miss says on the early missions, where nearly the whole class is: it names what the pal
really did and the one thing to change."""
import unittest

import pixel


def reply(key, code):
    out = pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)
    return out["stars"][0], out.get("error") or out.get("reply") or ""


class EarlyMisses(unittest.TestCase):
    def test_spotlight_says_where_the_pal_walked_to(self):
        won, said = reply("a3", 'right(3)\nsay("hi")\nleft(3)')
        self.assertFalse(won)
        self.assertIn("walked to spot 5", said)           # it used to say "stopped on spot 2", where it ended up
        self.assertIn("2 more", said)
        self.assertIn("past the light", reply("a3", "right(7)")[1])
        self.assertIn("didn't walk to the right yet", reply("a3", 'say("hi")')[1])
        self.assertTrue(reply("a3", "right(5)")[0])

    def test_counting_from_0_and_letters_in_quotes(self):
        self.assertIn("i starts at 0", reply("l1", "for i in range(5):\n    say(i)")[1])
        self.assertIn("Take the quotes off", reply("l1", 'for i in range(5):\n    say("i + 1")')[1])
        self.assertTrue(reply("l1", "say(1)\nsay(2)")[1].endswith("I need 1 to 5."))

    def test_a_name_inside_the_quotes(self):
        won, said = reply("v1", 'name = "Luna"\nsay("I am name")')
        self.assertFalse(won)
        self.assertIn("inside the quotes", said)
        self.assertIn('say("I am " + name)', said)
        self.assertIn("inside the quotes", reply("l2", 'for name in ["Ana", "Ben", "Cy"]:\n    say("Hi name")')[1])
        self.assertEqual(reply("l2", 'say("Hi")')[1], "I need three different hellos.")

    def test_name_tag_says_the_next_step(self):
        self.assertIn("First keep the name", reply("v1", 'say("I am Luna")')[1])
        self.assertIn("You made  pal  . Now use it", reply("v1", 'pal = "Bo"\nsay("hello")')[1])
        self.assertTrue(reply("v1", 'name = "Luna"\nsay("my name is " + name)')[0])     # the word "name" said on purpose is fine


if __name__ == "__main__":
    unittest.main()
