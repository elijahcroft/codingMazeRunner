"""Beginner mistakes get a message that says what to type, in that line's own words."""
import re
import unittest

import pixel


def error(code):
    return pixel.public(pixel.perform(code)).get("error") or ""


class MistakesSayWhatToType(unittest.TestCase):
    def test_a_word_without_quotes_in_a_command_names_that_command(self):
        self.assertIn('feel("happy")', error("feel(happy)"))
        self.assertIn('look("left")', error("look(left)"))

    def test_a_word_in_a_walking_command_asks_for_a_number(self):
        self.assertIn("needs a number", error("right(five)"))
        self.assertIn("right(3)", error("right(five)"))

    def test_say_still_offers_both_quotes_and_a_variable(self):
        e = error("say(hello)")
        self.assertIn('say("hello")', e)
        self.assertIn("hello = 3", e)

    def test_two_words_side_by_side_ask_for_a_comma_or_a_plus(self):
        self.assertIn('comma between  "apple"  and  "pie"', error('snacks = ["cake", "apple" "pie"]\nsay(snacks[0])'))
        self.assertIn("+", error('say("Hi" "there")'))
        self.assertEqual(error('say("Hi " + "there")\nsay(f"a{1}")'), "")

    def test_a_whole_list_joined_to_words_points_at_the_loop_name(self):
        e = error('snacks = ["cake", "pie"]\nfor snack in snacks:\n    say("Yum, " + snacks)')
        self.assertIn("whole list", e)
        self.assertIn("snack", e)

    def test_your_own_command_without_brackets_shows_its_number(self):
        self.assertIn("double(3)", error("def double(n):\n    return n * 2\nsay(double)"))

    def test_a_slash_where_the_closing_bracket_goes(self):        # a real one from the class save, on Name tag
        e = error('name = "tree"\nsay(name.upper() + " IS HERE"/')
        self.assertIn("Change the  /  to  )", e)
        self.assertIn("missing after the sign", error('say("Hi" +'))

    def test_more_mistakes_from_breaking_every_mission(self):      # ~/pixel-night7/mutate.py
        self.assertIn("Did you mean  for", error("fpr i in range(4):\n    jump()"))
        self.assertIn("Did you mean  def", error("eef boogie():\n    jump()\nboogie()"))
        self.assertIn("Did you mean  if", error("roll = 6\nig roll == 6:\n    jump()"))
        self.assertIn("randint(1, 6)", error("roll = randint(1 6)"))
        self.assertIn('between  "C"  and  2', error('note("C" 2)'))
        self.assertIn("never closes", error("say(len(word)"))
        self.assertNotIn("quotes", error("say(clicks()"))
        self.assertIn("no  [  at the start", error('for name in "Ana", "Ben"]:\n    say(name)'))
        self.assertIn("word[0]", error('word = "Luna"\nsay(word0])'))
        self.assertIn("too far to the right", error('name = "Luna"\n say(name * 3)'))

    def test_dot_len_says_to_use_len(self):
        self.assertIn("len(word)", error('word = "Luna"\nsay(word.len())'))

    def test_a_word_without_quotes_in_a_variable_keeps_the_variable(self):
        self.assertIn('name = "Luna"', error("name = Luna\nsay(name)"))

    def test_capitals_in_a_name(self):
        e = error('name = "Luna"\nsay("I am " + Name)')
        self.assertIn("Capital letters matter", e)
        self.assertIn("name", e)

    def test_words_and_a_name_with_no_plus(self):
        self.assertIn("+", error('name = "Luna"\nsay("I am " name)'))

    def test_using_a_def_before_it_is_made(self):
        e = error("boogie()\ndef boogie():\n    jump()")
        self.assertIn("further down", e)
        self.assertIn("def boogie():", e)

    def test_a_command_nobody_made_still_offers_def(self):
        self.assertIn("def zoom():", error("zoom()"))

    def test_two_equals_on_a_line_of_its_own_means_one(self):
        e = error('name == "Luna"\nsay(name)')
        self.assertIn('name = "Luna"', e)
        self.assertIn("one  =", e)

    def test_the_name_on_the_wrong_side(self):
        e = error('"Luna" = name')
        self.assertIn('name = "Luna"', e)
        self.assertNotIn("==", e)

    def test_a_for_loop_with_no_counter(self):
        self.assertIn("for i in range(5):", error("for in range(5):\n    jump()"))

    def test_a_colon_line_with_nothing_under_it(self):
        e = error("for i in range(5):")
        self.assertIn("needs a line under it", e)

    def test_a_spelling_slip_in_a_name_they_made(self):
        e = error('name = "Luna"\nsay(f"Hi {nam}")')
        self.assertIn("Did you mean  name", e)
        e = error('jumps = 3\nfor i in range(jumsp):\n    jump()')
        self.assertIn("Did you mean  jumps", e)

    def test_long_words_say_what_to_do(self):
        self.assertIn("split them into two", error('say("' + "la " * 80 + '")'))
        self.assertIn('name = "Luna"', error("name = input()"))

    def test_a_long_bubble_shows_it_was_cut(self):
        steps = pixel.public(pixel.perform('say("' + "la " * 30 + '")'))["steps"]
        said = next(s["text"] for s in steps if s["do"] == "say")
        self.assertTrue(said.endswith("…"))
        self.assertLessEqual(len(said), pixel.MAX_SAY)

    def test_a_semicolon_where_the_colon_goes(self):
        for code in ("for i in range(5);\n    jump()", "def boogie();\n    jump()", "if 5 > 3;\n    jump()"):
            e = error(code)
            self.assertIn("a  :  not a  ;", e, code)
            self.assertNotIn("spelling", e)
        self.assertEqual(error('say("Hello"); jump()'), "")         # Python allows it, so the pal does too

    def test_the_wrong_brackets(self):
        for code in ("jump{}", "jump[]"):
            self.assertIn("Write  jump()", error(code))
            self.assertIn("round brackets", error(code))
        for code in ('say["Hi there"]', 'say{"Hi there"}'):
            self.assertIn('Write  say("Hi there")', error(code))    # their own words, not the example
        self.assertEqual(error('names = ["Ana", "Ben"]\nsay(names[0])'), "")

    def test_a_command_with_no_open_bracket(self):
        for code in ('say"Hello")', 'say"Hello"'):
            self.assertIn('Put a  (  straight after say. Write  say("Hello")', error(code))

    def test_too_many_quote_marks(self):
        for code in ('say(""Hello"")', 'say(""Hello")', 'say("Hello"")'):
            self.assertIn("Just one  \"  at each end", error(code), code)
        e = error('say("I said "hi" to you")')
        self.assertIn("in the middle", e)
        self.assertNotIn("+", e)
        self.assertIn("+", error('name = "Luna"\nsay("I am " name)'))

    def test_marks_outside_the_quotes(self):
        self.assertIn('Put the  !  inside the  "  marks, like  say("Hello!")', error('say("Wheee"!)'))
        self.assertIn('Put the  ?  inside', error('say("How are you"?)'))
        self.assertIn("Delete the  !", error("jump()!"))
        self.assertIn("not", error("n = 1\nif !n:\n    jump()"))
        for code in ("jump()!", "!jump()", 'say("Wheee"!)', "n = 1\nif !n:\n    jump()"):
            self.assertNotIn("wall_ahead", error(code))         # that's another game

    def test_a_word_to_pick_spelled_wrong_or_with_a_capital(self):
        e = error('feel("Sad")')
        self.assertIn('Did you mean  feel("sad")', e)
        self.assertIn("small letters", e)
        self.assertIn('Did you mean  feel("happy")', error('feel("hapy")'))
        self.assertIn('Did you mean  look("left")', error('look("lft")'))
        self.assertIn('Did you mean  scene("beach")', error('scene("beech")'))
        self.assertIn('Did you mean  sound("ding")', error('sound("Ding")'))
        self.assertIn('Did you mean  everyone("dance")', error('everyone("danse")'))
        self.assertIn('Did you mean  friend("cat")', error('friend("catt")'))
        e = error('feel("zzzz")')
        self.assertNotIn("Did you mean", e)
        self.assertIn("The feelings are", e)
        self.assertIn("The feelings are", error("feel()"))

    def test_what_it_says_to_write_works_when_they_write_it(self):
        before = 'pet("puppy")\n'
        for code in ('say["Hi there"]', 'say["don\'t stop"]', 'say{"it\'s me"}', "say[1]", "jump[0]", "jump[]", "jump{}", "right[3]", "say[]",
                     "dance{2}", 'feel["happy"]', 'note["C"]', 'say"Hello"', 'feel("Sad")', 'feel("hapy")', 'look("lft")', 'scene("beech")', 'sound("Ding")',
                     'everyone("danse")', 'friend("catt")', 'pet_trick("hopp")', 'put("satr")', 'put("gemm", 4)', 'say("Wheee"!)', "right[]", 'say["a", "b"]'):
            said = error(before + code)
            told = re.search(r"(?:Write|Did you mean|like)  (\w+\(.*\))", said)
            self.assertTrue(told, (code, said))
            self.assertEqual(error(before + told[1]), "", (code, said))

    def test_range_mistakes(self):
        self.assertIn("Write  range(5)", error("for i in range[5]:\n    jump()"))
        self.assertIn("Did you mean  range(5)", error("for i in rang(5):\n    jump()"))
        self.assertIn("Take the quotes off:  5", error('for i in range("5"):\n    jump()'))
        e = error('jumps = "4"\nfor i in range(jumps):\n    jump()')
        self.assertIn("a word, not a number", e)

    def test_list_mistakes(self):
        self.assertIn('["Ana", "Ben"]', error('for name in [Ana, Ben]:\n    say(name)'))
        self.assertIn("Add a  ]", error('for name in ["Ana", "Ben":\n    say(name)'))

    def test_a_command_used_for_a_variable_with_a_close_name(self):
        self.assertIn("Did you mean  jumps", error('jumps = 4\nsay(f"{jump} jumps!")'))

    def test_random_points_to_randint(self):
        self.assertIn("randint(1, 6)", error("roll = random(1, 6)"))

    def test_a_number_in_quotes_is_a_word(self):
        out = pixel.run_level(pixel.LEVEL_BY_KEY["w2"], 'for i in range(1, 6):\n    say(i)\n    if i == "3":\n        jump()', pixel.PIP)
        self.assertIn("Take the quotes off:  == 3", out["reply"])

    def test_while_mistakes(self):
        self.assertIn("can't walk any further", error("while x() <= 10:\n    right(1)"))
        self.assertIn("has to change each time round", error("n = 5\nwhile n > 0:\n    say(n)"))
        self.assertIn("n = n - 1", error("n = 5\nwhile n > 0:\n    say(n)\n    n - 1"))
        self.assertIn("n = n - 1", error("n = 5\nwhile n > 0:\n    say(n)\n    n--"))

    def test_working_code_has_no_error(self):
        for lv in pixel.LEVELS:
            self.assertEqual(error(lv["reference"]), "", lv["key"])


class NightSixMistakes(unittest.TestCase):
    """Found by breaking every mission's answer the way beginners do (Nov 23)."""

    def test_an_exclamation_mark_without_quotes_asks_for_quotes_not_the_word_not(self):
        e = error("say(Wheee!)")
        self.assertIn('say("Wheee!")', e)
        self.assertNotIn("not", e)

    def test_curly_quotes_are_named_even_round_an_exclamation_mark(self):
        e = error("say(\u201cWheee!\u201d)")
        self.assertIn("curly quotes", e)
        self.assertTrue(e.startswith("Line 1: This line"))

    def test_a_sentence_with_no_quotes_gets_them_back(self):
        self.assertIn('say("I am so happy to be here")', error("say(I am so happy to be here)"))
        self.assertIn('say("I am " + name)', error('name = "Luna"\nsay(I am + name)'))
        self.assertIn('say("First: " + moods[0])', error('moods = ["a"]\nsay(First: + moods[0])'))
        self.assertIn('feel("very happy")', error("feel(very happy)"))

    def test_an_f_string_with_no_quotes(self):
        self.assertIn('say(f"{i} x {j}")', error("i = 1\nj = 2\nsay(f{i} x {j})"))

    def test_a_semicolon_where_the_colon_goes(self):
        for code in ("for i in range(5);\n    jump()", "if 1 == 1;\n    jump()", "while x() < 3;\n    right(1)"):
            e = error(code)
            self.assertRegex(e, r"needs a  :|should be a  :", code)          # the loop agent's words or mine
            self.assertNotIn("doesn't understand", e)

    def test_a_missing_bracket_after_words_is_not_taken_for_a_missing_plus(self):
        e = error('for name in ["Ana", "Ben"]:\n    say("Hi " + name\n    jump()')
        self.assertIn("never closes", e)
        self.assertIn('To join words and a name', error('say("I am" name)'))

    def test_a_list_example_uses_the_students_own_list(self):
        self.assertIn('["cake", "apple", "pie"]', error('snacks = [cake, "apple", "pie"]\nsay(snacks)'))

    def test_a_word_handed_to_append_keeps_the_append(self):
        self.assertIn('guests.append("Ben")', error('guests = ["Ana"]\nguests.append(Ben)'))


    def test_a_list_or_words_with_brackets_after_them(self):
        e = error('snacks = ["cake"]\nsay(snacks(0))')
        self.assertIn("snacks is a list", e)
        self.assertIn("snacks[0]", e)
        self.assertNotIn("further down", e)
        self.assertIn("say(name)", error('name = "Luna"\nname()'))
        self.assertIn("further down", error("boogie()\ndef boogie():\n    jump()"))

    def test_adding_to_a_name_that_has_nothing_yet(self):
        e = error("points += 2")
        self.assertIn("points = 0", e)
        self.assertNotIn("point()", e)

    def test_an_answer_worked_out_in_a_def_and_dropped_asks_for_return(self):
        self.assertIn("return n * 2", error("def double(n):\n    n * 2\nsay(double(3))"))
        self.assertIn("n = n + 1", error("n = 1\nn + 1"))          # outside a def it's still about keeping it

    def test_a_near_miss_says_what_the_pal_did_first(self):
        reply = lambda k, c: pixel.run_level(pixel.LEVEL_BY_KEY[k], c, pixel.PIP)["reply"]
        self.assertIn("Your pal said 2, 3, 4, 5. I want 1, 2, 3, 4, 5.", reply("w2", "for i in range(2, 6):\n    say(i)\n    if i == 3:\n        jump()"))
        self.assertIn("I heard the beat 2 times. I need 3.", reply("u3", 'def beat():\n    note("C")\n    note("rest")\n    note("G")\nfor i in range(2):\n    beat()\nnote("C", 2)'))
        self.assertIn("Your pal said LunaLuna.", reply("p1", 'name = "Luna"\nsay(name * 2)\ncheer()'))

    def test_habits_from_other_languages(self):
        self.assertIn("if not (i == 3):", error("i = 1\nif !(i == 3):\n    jump()"))
        self.assertNotIn("wall_ahead", error("i = 1\nif !(i == 3):\n    jump()"))
        self.assertIn("like  if i == 3:", error("i = 3\nif (i == 3) {\n    jump()\n}"))
        self.assertIn("def boogie():", error("function boogie() {\n    jump()\n}"))
        self.assertIn('Just write  name = "Luna"', error('let name = "Luna"\nsay(name)'))

    def test_an_f_string_missing_its_f_or_its_braces(self):
        reply = lambda c: pixel.run_level(pixel.LEVEL_BY_KEY["v2"], c, pixel.PIP)
        out = reply('jumps = 4\nfor i in range(jumps):\n    jump()\ngrow()\nsay("{jumps} jumps!")')
        self.assertIn("Put an f just before the quotes", out["reply"])
        out = reply('jumps = 4\nfor i in range(jumps):\n    jump()\ngrow()\nsay(f"jumps jumps!")')
        self.assertFalse(out["stars"][1])               # an f with nothing filled in is not the f-string star
        self.assertIn("Yours has no { } yet", out["reply"])


if __name__ == "__main__":
    unittest.main()
