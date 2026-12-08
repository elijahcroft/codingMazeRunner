"""🎓 Pet school: a student codes a little routine for the pet that's out, in real Python.

The pet does it in the Hang out for everyone, and again when a friend pats it.
Only pet_trick() and wait() work here, with loops, if, choice() and randint().
"""
import re

import pixel

COMMANDS = ("pet", "pet_trick", "wait")
CODE_MAX = 500
MOST = 8                 # tricks in one routine
WAIT_MOST = 3            # beats one wait() can rest
SHOW_GAP = 4             # seconds between one student's runs
PAT_SHOW_GAP = 20        # seconds between a pet's routines started by friends' pats
FIRST_COINS = 15         # the first routine that works
CHIPS = ('pet_trick("hop")', 'pet_trick("spin")', 'pet_trick("fetch")', 'pet_trick("love")', 'pet_trick("nap")', "wait(1)")


def starter(loops):
    """What the code box starts with: plain lines, or a loop once the student has met loops in missions."""
    if loops:
        return 'for i in range(2):\n    pet_trick("hop")\npet_trick("love")\n'
    return 'pet_trick("hop")\npet_trick("spin")\npet_trick("love")\n'


def run(code):
    """The routine as a list: trick names, and numbers for rests in beats. Returns (routine, error)."""
    out = pixel.perform('pet("puppy")\n' + code, commands=COMMANDS)
    error = out["error"]
    if error:
        closed = re.search(r"(\w+)\(\) isn't open yet", error)
        if closed:
            error = f"A pet can't {closed[1]}(). It can do  pet_trick(\"hop\")  and the other tricks, and  wait(1)"
        error = re.sub(r"\b([Ll]ine )(\d+)", lambda m: m[1] + str(max(1, int(m[2]) - 1)), error)
        return [], error
    routine = []
    for s in out["steps"]:
        if s["do"] == "pet_trick":
            routine.append(s["name"])
        elif s["do"] == "wait" and routine:
            routine.append(min(WAIT_MOST, max(1, int(s.get("beats") or 1))))
    tricks = [r for r in routine if isinstance(r, str)]
    if not tricks:
        return [], 'Your pet needs a trick. Add a line like  pet_trick("hop")'
    if len(tricks) > MOST:
        return [], f"That's {len(tricks)} tricks! A pet can do {MOST} in a row. Make the loop go round fewer times."
    while routine and not isinstance(routine[-1], str):
        routine.pop()
    return routine, None


# 🐣 Class pets: after the classes chapter, a routine can be a class. The self.name it keeps becomes the
# pet's name, but only a name from the list (pet names are picked, never typed).
CLASS_PET_AFTER = "cl1"
CLASS_PET_COINS = 15     # the first time a class names a pet


def class_example(name):
    return (f'class MyPet:\n    def __init__(self, name):\n        self.name = name\n    def show(self):\n'
            f'        pet_trick("hop")\n        pet_trick("spin")\n        pet_trick("love")\nbuddy = MyPet("{name}")\nbuddy.show()\n')


def class_name(code):
    """The name a class routine keeps in self.name, or None when the routine isn't a class with a method."""
    out = pixel.perform('pet("puppy")\n' + code, commands=COMMANDS)
    r = out["report"]
    if out["error"] or not r.classes or not r.methods_made:
        return None
    names = [t.fields.get("name") for t in r.things if isinstance(t.fields.get("name"), str)]
    return names[0] if names else None


def used_loop(code):
    return bool(re.search(r"^\s*(for|while)\b", code, re.M))
