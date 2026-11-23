"""🎨 Your turn: other right ways a kid might do each one are accepted too (found Nov 23, night 6).

The ways a kid could misread a turn (and break the mission) are steered off by its words; see
test_the_words_say_where_to_put_it."""
import unittest

import pixel

WAYS = {
    'h3': ['feel("sad")\nwait(1)\nfeel("cool")\nwait(1)\nfeel("happy")'],
    't2': ['look("left")\nwait(1)\nlook("right")\nwait(1)\nlook("up")\nwait(1)\nlook("down")\nwait(1)\nlook("front")\nsay("Oh, hello!")'],
    'k1': ['def on_click():\n    jump()\n    say("Hee hee!")\n    spin()', 'def on_click():\n    jump()\n    say("Hee hee!")\n    wave()\n    dance()'],
    'c1': ['while x() < 10:\n    right(1)\nsay("The edge!")\nwhile x() > 0:\n    left(1)', 'while x() < 10:\n    right(1)\nsay("The edge!")\nwhile x() != 0:\n    left(1)\nsay("Home!")'],
    's1': ['points = 0\nfor i in range(5):\n    jump()\n    points += 5\n    say(points)\ncheer()', 'points = 0\nfor i in range(5):\n    jump()\n    points = points + 5\n    say(points)\ncheer()'],
    's2': ['roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nelif roll >= 4:\n    jump()\nelif roll == 1:\n    spin()\nelse:\n    feel("sad")', 'roll = randint(1, 6)\nsay(roll)\nif roll == 1:\n    spin()\nelif roll == 6:\n    cheer()\nelif roll >= 4:\n    jump()\nelse:\n    feel("sad")'],
    's3': ['def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop(4)\nhop(6)', 'def hop(n):\n    for i in range(n):\n        jump()\n    say(f"{n} hops!")\nhop(2)\nhop(4)\nhop(5)'],
    'j2': ['guests = ["Ana"]\nguests.append("Ben")\nguests.append("Cy")\nguests.append("Mia")\nfor guest in guests:\n    say("Hi " + guest)\nwave()'],
    'j3': ['moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[1])\nfeel(moods[-1])\nsay("Last: " + moods[-1])', 'moods = ["happy", "sad", "silly"]\nfeel(moods[0])\nsay("First: " + moods[0])\nfeel(moods[1])\nsay("Middle: " + moods[1])\nfeel(moods[-1])\nsay("Last: " + moods[-1])'],
    'l2': ['for name in ["Ana", "Ben", "Cy", "Mia"]:\n    say("Hi " + name)\n    jump()'],
    'v1': ['name = "Sparkle"\nsay("I am " + name)\nsay(name.upper() + " IS HERE")', 'name = "Mia"\nsay("I am " + name)\nsay(name.upper() + " IS HERE")'],
    'e2': ['pet("kitten")\nfor i in range(5):\n    pet_trick("fetch")\nsay("Good kitty!")\npet_trick("love")', 'pet("kitten")\nfor i in range(5):\n    pet_trick("fetch")\npet_trick("love")\nsay("Good kitty!")'],
    'e3': ['pet("bunny")\nfor i in range(2):\n    pet_trick("hop")\n    pet_trick("spin")\n    pet_trick("nap")\npet_trick("love")'],
    'n1': ['for round in range(4):\n    for i in range(3):\n        wave()\n    jump()'],
    'n3': ['for step in range(4):\n    for i in range(step + 1):\n        right(1)\n    jump()'],
    'k2': ['def on_click():\n    say(clicks())\n    if clicks() == 3:\n        cheer()\n        spin()\n    else:\n        jump()', 'def on_click():\n    say(clicks())\n    if clicks() == 3:\n        spin()\n        cheer()\n    else:\n        jump()'],
    'u2': ['tune = ["C", "C", "G", "G", "A", "A", "C2"]\nfor n in tune:\n    note(n)\nnote("G", 2)'],
    'w1': ['def boogie():\n    jump()\n    spin()\n    jump()\nboogie()\nboogie()\nboogie()', 'def boogie():\n    jump()\n    spin()\n    jump()\nfor i in range(3):\n    boogie()'],
    'r1': ['mood = choice(["happy", "silly", "cool", "sleepy"])\nfeel(mood)\nsay("I feel " + mood)'],
    'r3': ['jumps = randint(5, 10)\nfor i in range(jumps):\n    jump()\nsay(f"{jumps} lucky jumps!")'],
    'g1': ['def double(n):\n    return n * 2\nsay(double(3))\nsay(double(5))\nsay(double(2))'],
    'g2': ['def jumps_for(word):\n    return len(word)\nfor i in range(jumps_for("Pip")):\n    jump()\nsay(jumps_for("Pip"))'],
    'g3': ['def mood_for(points):\n    if points >= 5:\n        return "happy"\n    return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))\nfeel(mood_for(5))', 'def mood_for(points):\n    if points > 4:\n        return "happy"\n    return "sad"\nfeel(mood_for(8))\nfeel(mood_for(2))\nfeel(mood_for(5))'],
    'p1': ['name = "Mia"\nsay(name * 3)\ncheer()'],
    'p2': ['word = "Pixel"\nsay(len(word))\nfor i in range(len(word)):\n    jump()', 'word = "Sparkles"\nsay(len(word))\nfor i in range(len(word)):\n    jump()'],
    'p3': ['word = "Luna"\nsay(word[0])\nfor letter in word:\n    say(letter)\nsay(word)\ncheer()'],
    'b1': ['for i in range(10):\n    jump()', 'for i in range(12):\n    jump()'],
    'd3': ['wear("tiara")\nfor i in range(5):\n    spin()\nfeel("happy")'],
    'l1': ['for i in range(10):\n    say(i + 1)\n    jump()', 'for i in range(1, 11):\n    say(i)\n    jump()'],
    'c2': ['n = 10\nwhile n > 0:\n    say(n)\n    n = n - 1\ncheer()', 'n = 10\nwhile n > 0:\n    say(n)\n    n -= 1\ncheer()'],
    'n2': ['for i in range(1, 5):\n    for j in range(1, 5):\n        say(f"{i} x {j} = {i * j}")'],
    'u3': ['def beat():\n    note("C")\n    note("rest")\n    note("G")\nfor i in range(5):\n    beat()\nnote("C", 2)'],
    'w2': ['for i in range(1, 6):\n    say(i)\n    if i == 5:\n        jump()'],
    'r2': ['roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nif roll == 1:\n    jump()', 'roll = randint(1, 6)\nsay(roll)\nif roll == 6:\n    cheer()\nelif roll == 1:\n    jump()'],
    'v2': ['jumps = 7\nfor i in range(jumps):\n    jump()\ngrow()\nsay(f"{jumps} jumps!")'],
    'j1': ['snacks = ["cake", "apple", "pie", "taco"]\nfor snack in snacks:\n    say("Yum, " + snack)\nsay(len(snacks))'],
}


class OtherRightWays(unittest.TestCase):
    def test_each_is_a_finished_mission_and_a_finished_turn(self):
        for key, codes in WAYS.items():
            for code in codes:
                with self.subTest(level=key, code=code):
                    out = pixel.run_level(pixel.LEVEL_BY_KEY[key], code, pixel.PIP)
                    self.assertIsNone(out["error"])
                    self.assertTrue(out["stars"][0], out["reply"])
                    self.assertTrue(out["remix"])

    def test_the_words_say_where_to_put_it(self):
        self.assertIn("middle", pixel.REMIXES["h3"][0])             # changing the first feeling breaks the mission
        self.assertIn("Keep left and right", pixel.REMIXES["t2"][0])
        self.assertIn("At the bottom", pixel.REMIXES["g1"][0])      # say(double(2)) first breaks the mission
        self.assertIn("jumps_for", pixel.REMIXES["g2"][0])          # say(len("Pip")) is right, but not the turn


CHEST_WAYS = [
    ('Count 1, 2, 3 with say(). Use a loop!', 'for i in range(1, 4):\n    say(i)'),
    ('Count 1 to 5 with say(). Use a loop!', 'n = 1\nwhile n <= 5:\n    say(n)\n    n += 1'),
    ('Count down 3, 2, 1 with a loop. Then cheer!', 'for i in range(3, 0, -1):\n    say(i)\ncheer()'),
    ('Say "Hi" 3 times in one bubble.', 'say("Hi Hi Hi")'),
    ('Say "Hello!", then jump.', 'say("hello")\njump()'),
    ('Jump 10 times! Use a loop.', 'for i in range(5):\n    jump()\n    jump()'),
    ('Sing C 3 times. Use a loop!', 'for i in range(3):\n    note("c")'),           # sings a C on stage, so it's a C here too
    ('Sing C, then E, then G. Do that 2 times with a loop!', 'for i in range(2):\n    note("c")\n    note("e")\n    note("g")'),
    ('Bring a pet, then make it hop 2 times.', 'pet("puppy")\nfor i in range(2):\n    pet_trick("hop")'),
]


class ChestOtherWays(unittest.TestCase):
    def test_other_right_ways_open_the_chest(self):
        jobs = {j["job"]: j for tier in pixel.CHEST_JOBS for j in tier}
        jobs.update({j["job"]: j for j in pixel.PET_CHEST_JOBS})
        for job, code in CHEST_WAYS:
            with self.subTest(job=job, code=code):
                out = pixel.race_check(jobs[job], code)
                self.assertTrue(out["ok"], out["message"])

    def test_a_wrong_note_still_does_not(self):
        job = next(j for tier in pixel.CHEST_JOBS for j in tier if j["job"] == "Sing C 3 times. Use a loop!")
        self.assertFalse(pixel.race_check(job, 'for i in range(3):\n    note("D")')["ok"])


if __name__ == "__main__":
    unittest.main()
